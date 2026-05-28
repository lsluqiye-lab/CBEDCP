# CBEDCP (Cross-Border E-Commerce Data Cleaning Pipeline)

## 简介
这是一个专为跨境电商（独立站、Shopify、Amazon、Shein 模式）卖家打造的**多语言商品属性智能清洗流水线**。

该项目基于 Gemini 2.5 Flash 的强推理能力和 **Structured Outputs (结构化输出)**，旨在解决跨境圈子中一个隐蔽但巨大的痛点：将每天从上游（供应商、1688、海外竞品网站）导入的成千上万条极其肮脏、夹杂竞品品牌、短长不一和无序标签的原始商品数据，全自动清洗为标准化的、经过 SEO 优化、支持多语言本地化的结构化 JSON 数据，以便于无缝导入 Shopify/ERP。

## 为什么能成？（绝对竞争力）
* **超越传统通用 ERP 工具**：大公司的通用工具无法针对特定垂直类目（如“汽配”、“复古女装”）进行极度精准的属性提取。
* **降维打击人肉外包**：用 Linux 管道结合 Gemini CLI，几美金成本、一晚上交货解决外包几十美金和数天周期的繁杂工作。

## 核心特性
- **类目级专家清洗**: 强推理属性解构 (Attribute Extraction)，提取 `Color`, `Material`, `Size_System` 等。
- **强制结构化 JSON**: 绑定严格的 Strict JSON Schema，100% 保证输出格式一致，直接对接下游自动化脚本。
- **SEO 优化与去噪**: 自动剥离第三方品牌词、竞品店铺名，重构符合海外电商搜索习惯的标题（控制在 60 字符内），生成纯净的 Markdown Bullet Points 卖点。
- **生产级鲁棒性 (Linux 哲学)**:
  - `temperature = 0.1`：极低随机性，拒绝幻觉。
  - **断点续传 & 原子写入**：采用 Append-only (追加写入)，支持大规模批量处理。即使中途崩溃，重启后也会自动加载已完成数据的 Hash 记录进行 Skip。
  - **内置限流对抗**：强制 `sleep` 控制请求频率 (RPM)。

## 安装与使用

### 环境准备
```bash
pip install -r requirements.txt
export GEMINI_API_KEY="your_api_key_here"
```

### 运行 Pipeline
准备你的输入数据 `input.jsonl`（每行一条待清洗的原始数据 JSON 字符串或纯文本），然后执行：

```bash
python pipeline.py -i input.jsonl -o output.jsonl -s 2.5
```

- `-i`: 输入文件路径
- `-o`: 输出文件路径 (默认: output.jsonl，采用追加写入)
- `-s`: API 调用间隔休眠时间(秒)，用于避免触发 Rate Limit (默认: 2.0)

## 核心配置文件 `prompt.md`
`prompt.md` 包含了赋予大模型“资深跨境电商数据工程师”角色的全部核心处理逻辑和转换规则矩阵。这不仅是 Prompt，更是业务 SOP 的具象化。可以根据特定客户的类目需求随时微调该文件。
