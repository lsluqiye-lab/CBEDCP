import os
import json
import asyncio
import argparse
import logging
from google import genai
from google.genai import types

# 严格遵循 PDF 中定义的 JSON Schema 输出规范
OUTPUT_SCHEMA = {
    "type": "OBJECT",
    "properties": {
        "status": {
            "type": "STRING",
            "enum": ["SUCCESS", "FAILED_CRITICAL_MISSING"]
        },
        "cleaned_title": {
            "type": "STRING",
            "description": "经过 SEO 优化、去噪后的、符合目标语言习惯的新商品标题"
        },
        "seo_description_markdown": {
            "type": "STRING",
            "description": "干净的 Markdown 格式商品描述，只包含 Bullet Points 卖点"
        },
        "standard_attributes": {
            "type": "OBJECT",
            "properties": {
                "color": {"type": "STRING"},
                "material": {"type": "STRING"},
                "size_system": {"type": "STRING", "description": "如 US, EU, Universal"},
                "gender_or_audience": {"type": "STRING", "description": "如 Men, Women, Unisex, Kids"},
                "other_attributes_json": {
                    "type": "STRING",
                    "description": "根据具体类目动态提取的其他核心属性键值对，请输出为经过转义的 JSON 字符串格式，如 '{\"style\":\"Casual\"}'"
                }
            }
        },
        "search_keywords": {
            "type": "ARRAY",
            "items": {"type": "STRING"},
            "description": "最适合该商品的 5 个当地高频搜索关键词"
        }
    },
    "required": ["status", "cleaned_title", "seo_description_markdown", "standard_attributes"]
}

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("pipeline.log", encoding="utf-8"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

def load_system_instruction(filepath="prompt.md"):
    if not os.path.exists(filepath):
        raise FileNotFoundError(f"System instruction file not found: {filepath}")
    with open(filepath, "r", encoding="utf-8") as f:
        return f.read()

async def process_single_item(client, system_instruction, line, line_num, item_hash, f_out, lock, semaphore, sleep_time):
    async with semaphore:
        logger.info(f"[Process] 正在处理第 {line_num} 行...")
        try:
            # 调用 Gemini 模型 (异步)，强制使用 structured outputs 和 low temperature
            response = await client.aio.models.generate_content(
                model='gemini-2.5-flash',
                contents=line,
                config=types.GenerateContentConfig(
                    system_instruction=system_instruction,
                    temperature=0.1,
                    response_mime_type="application/json",
                    response_schema=OUTPUT_SCHEMA,
                ),
            )
            
            result_json = json.loads(response.text)
            result_json["_original_hash"] = item_hash
            
            # 使用文件锁进行原子追加写入
            async with lock:
                f_out.write(json.dumps(result_json, ensure_ascii=False) + "\n")
                f_out.flush()
            
            logger.info(f"[Success] 第 {line_num} 行清洗成功。")
            
        except Exception as e:
            logger.error(f"[Error] 第 {line_num} 行清洗失败: {e}")
            
        # 限流对抗：强制休眠
        await asyncio.sleep(sleep_time)

async def process_pipeline(input_file: str, output_file: str, sleep_time: float, concurrency: int):
    client = genai.Client()
    system_instruction = load_system_instruction()
    
    # 支持断点续传（通过对比原始数据 hash 记录已处理状态）
    processed_hashes = set()
    if os.path.exists(output_file):
        logger.info(f"检测到已有输出文件 {output_file}，正在加载历史记录以支持断点续传...")
        with open(output_file, "r", encoding="utf-8") as f:
            for line in f:
                if not line.strip(): continue
                try:
                    data = json.loads(line)
                    if "_original_hash" in data:
                        processed_hashes.add(data["_original_hash"])
                except json.JSONDecodeError:
                    pass
        logger.info(f"已加载 {len(processed_hashes)} 条历史处理记录。")
                    
    # 并发控制
    semaphore = asyncio.Semaphore(concurrency)
    file_lock = asyncio.Lock()
    tasks = []
    
    with open(input_file, "r", encoding="utf-8") as f_in, \
         open(output_file, "a", encoding="utf-8") as f_out:
         
        for line_num, line in enumerate(f_in, 1):
            line = line.strip()
            if not line:
                continue
            
            item_hash = str(hash(line))
            
            if item_hash in processed_hashes:
                logger.info(f"[Skip] 第 {line_num} 行已处理过，跳过。")
                continue
                
            task = asyncio.create_task(
                process_single_item(client, system_instruction, line, line_num, item_hash, f_out, file_lock, semaphore, sleep_time)
            )
            tasks.append(task)
            
        if tasks:
            await asyncio.gather(*tasks)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="CBEDCP - 跨境电商数据智能清洗 Pipeline (Async Version)")
    parser.add_argument("-i", "--input", required=True, help="输入的 JSONL 或文本文件")
    parser.add_argument("-o", "--output", default="output.jsonl", help="输出的 JSONL 文件 (追加写入)")
    parser.add_argument("-s", "--sleep", type=float, default=2.0, help="API 调用间隙休眠时间(秒)")
    parser.add_argument("-c", "--concurrency", type=int, default=3, help="并发请求数 (默认 3)")
    args = parser.parse_args()
    
    asyncio.run(process_pipeline(args.input, args.output, args.sleep, args.concurrency))