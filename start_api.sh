#!/bin/bash
# LangChain API 服务启动脚本

echo "🚀 启动 LangChain API 服务..."

# 检查虚拟环境
if [ -d ".venv" ]; then
    echo "📦 激活虚拟环境..."
    source .venv/bin/activate
fi

# 启动API服务
echo "🔧 启动 uvicorn 服务器..."
uv run uvicorn main:app --host 0.0.0.0 --port 8080 --reload

echo "🛑 服务已停止"