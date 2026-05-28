import os
import json
import time
import argparse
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
                "gender_or_audience": {"type": "STRING", "description": "如 Men, Women, Unisex, Kids"}
            },
            "additionalProperties": {
                "type": "STRING",
                "description": "根据具体类目动态提取的其他核心属性键值对"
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

def load_system_instruction(filepath="prompt.md"):
    if not os.path.exists(filepath):
        raise FileNotFoundError(f"System instruction file not found: {filepath}")
    with open(filepath, "r", encoding="utf-8") as f:
        return f.read()

def process_pipeline(input_file: str, output_file: str, sleep_time: float = 2.0):
    # 初始化 Gemini 客户端，它会自动读取 GEMINI_API_KEY 环境变量
    client = genai.Client()
    system_instruction = load_system_instruction()
    
    # 支持断点续传（通过对比原始数据 hash 记录已处理状态）
    processed_hashes = set()
    if os.path.exists(output_file):
        print(f"检测到已有输出文件 {output_file}，正在加载历史记录以支持断点续传...")
        with open(output_file, "r", encoding="utf-8") as f:
            for line in f:
                if not line.strip(): continue
                try:
                    data = json.loads(line)
                    if "_original_hash" in data:
                        processed_hashes.add(data["_original_hash"])
                except json.JSONDecodeError:
                    pass
        print(f"已加载 {len(processed_hashes)} 条历史处理记录。")
                    
    with open(input_file, "r", encoding="utf-8") as f_in, \
         open(output_file, "a", encoding="utf-8") as f_out:
         
        for line_num, line in enumerate(f_in, 1):
            line = line.strip()
            if not line:
                continue
            
            # 使用内容 hash 追踪记录，实际生产中推荐使用商品 ID
            item_hash = str(hash(line))
            
            if item_hash in processed_hashes:
                print(f"[Skip] 第 {line_num} 行已处理过，跳过。")
                continue
                
            print(f"[Process] 正在处理第 {line_num} 行...")
            
            try:
                # 调用 Gemini 模型，强制使用 structured outputs 和 low temperature
                response = client.models.generate_content(
                    model='gemini-2.5-flash',
                    contents=line,
                    config=types.GenerateContentConfig(
                        system_instruction=system_instruction,
                        temperature=0.1,  # 极低随机性，拒绝幻觉
                        response_mime_type="application/json",
                        response_schema=OUTPUT_SCHEMA,
                    ),
                )
                
                result_json = json.loads(response.text)
                result_json["_original_hash"] = item_hash
                
                # 原子追加写入 (Append-only)
                f_out.write(json.dumps(result_json, ensure_ascii=False) + "\n")
                f_out.flush() # 强制刷入磁盘，避免断电丢失
                
                print(f"[Success] 第 {line_num} 行清洗成功。")
                
            except Exception as e:
                print(f"[Error] 第 {line_num} 行清洗失败: {e}")
                
            # 限流对抗：强制休眠
            time.sleep(sleep_time)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="CBEDCP - 跨境电商数据智能清洗 Pipeline")
    parser.add_argument("-i", "--input", required=True, help="输入的 JSONL 或文本文件")
    parser.add_argument("-o", "--output", default="output.jsonl", help="输出的 JSONL 文件 (追加写入)")
    parser.add_argument("-s", "--sleep", type=float, default=2.0, help="API 调用间隙休眠时间(秒)")
    args = parser.parse_args()
    
    process_pipeline(args.input, args.output, args.sleep)