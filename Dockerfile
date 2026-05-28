FROM python:3.11-slim

WORKDIR /app

# 设置环境变量，避免 python 缓冲导致日志不即时输出
ENV PYTHONUNBUFFERED=1

# 复制依赖并安装
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 复制项目源代码
COPY . .

# 设定入口点
ENTRYPOINT ["python", "pipeline.py"]