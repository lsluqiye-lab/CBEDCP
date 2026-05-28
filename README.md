# CBEDCP (Cross-Border E-Commerce Data Cleaning Pipeline)

## 简介
这是一个专为跨境电商（独立站、Shopify、Amazon、Shein 模式）卖家打造的**多语言商品属性智能清洗流水线**。

该项目基于 Gemini 2.5 Flash 的强推理能力和 **Structured Outputs (结构化输出)**，旨在解决跨境圈子中一个隐蔽但巨大的痛点：将每天从上游（供应商、1688、海外竞品网站）导入的成千上万条极其肮脏、夹杂竞品品牌、短长不一和无序标签的原始商品数据，全自动清洗为标准化的、经过 SEO 优化、支持多语言本地化的结构化 JSON 数据，以便于无缝导入 Shopify/ERP。

## 核心特性
- **类目级专家清洗**: 强推理属性解构 (Attribute Extraction)，提取 `Color`, `Material`, `Size_System` 等。
- **极度严格的去品牌化**: 智能识别并剔除诸如 `Shein`, `Amazon`, `OEM`, `Baseus` 等第三方品牌及杂乱的 WhatsApp/Warranty 售后信息。
- **强制结构化 JSON**: 绑定严格的 Strict JSON Schema，100% 保证输出格式一致，无 Markdown 包裹符。
- **生产级鲁棒性与并发 (Asyncio & Linux 哲学)**:
  - **高并发**: 采用 `asyncio` 和 `Semaphore` 实现协程并发处理，大幅提升处理吞吐量。
  - **断点续传 & 原子写入**: 文件锁保证 Append-only (追加写入) 安全，支持大规模批量处理。即使崩溃，重启后也会自动跳过已跑完的数据。
  - **日志监控**: 标准化 `logging` 模块，同时输出到控制台和 `pipeline.log`。

## 安装与使用

### 方式一：本地 Python 环境
```bash
pip install -r requirements.txt
export GEMINI_API_KEY="your_api_key_here"

# 运行流水线，设置并发为 3，调用间隔 1.5 秒
python pipeline.py -i test_data/input.jsonl -o output.jsonl -c 3 -s 1.5
```

### 方式二：Docker 容器化部署 (推荐)
直接构建并运行 Docker，无需在宿主机安装依赖。
```bash
docker build -t cbedcp-pipeline .

docker run --rm -v $(pwd):/app -e GEMINI_API_KEY="your_api_key_here" cbedcp-pipeline -i test_data/input.jsonl -o output.jsonl -c 3 -s 1.5
```

## 测试用例
在 `test_data/input.jsonl` 中，我们准备了 3 条包含极端痛点的 Mock 数据（如包含别人品牌的汽车配件、乱标尺码的连衣裙、混杂法语要求的手机支架）。你可以直接运行以观察清洗效果。
