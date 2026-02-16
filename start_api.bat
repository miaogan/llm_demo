@echo off
REM LangChain API 服务启动脚本 (Windows)

echo 🚀 启动 LangChain API 服务...

REM 检查并激活虚拟环境
if exist ".venv\Scripts\activate.bat" (
    echo 📦 激活虚拟环境...
    call .venv\Scripts\activate.bat
)

REM 启动API服务
echo 🔧 启动 uvicorn 服务器...
uv run uvicorn main:app --host 0.0.0.0 --port 8080 --reload

echo 🛑 服务已停止
pause