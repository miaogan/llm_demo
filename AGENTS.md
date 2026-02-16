# Agent智能代理开发指南

## 🚀 开发环境搭建

### 项目安装
```bash
# 可编辑模式安装
pip install -e .

# 或使用uv（推荐）
uv pip install -e .
```

### 服务启动
```bash
# 启动FastAPI服务
python api.py

# 开发模式自动重载
uvicorn api:app --reload --host 0.0.0.0 --port 8080

# 模块测试运行
python service/chat_with_history.py
python service/workflows.py
python service/agents.py
```

### 测试套件
```bash
# 运行全部测试
pytest

# 指定测试文件
pytest tests/test_module.py

# 运行特定测试函数
pytest tests/test_module.py::test_function_name

# 生成覆盖率报告
pytest --cov=service --cov-report=html
```

### 代码质量
```bash
# 代码格式化
black .

# 快速语法检查
ruff check .

# 类型检查
mypy service/
```

## 📝 编码规范

### 导入顺序
```python
# 1. 标准库导入
import os
import logging
from typing import Dict, List, Optional, Any

# 2. 第三方库导入
import asyncio
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

# 3. 本地模块导入
from service.chat_with_history import SimpleChatSession
from service.workflows import SimpleWorkflow
```

### 命名约定
- **类名**: PascalCase (`SimpleChatSession`, `ConfigManager`, `WorkflowState`)
- **函数/方法**: snake_case (`chat`, `get_history`, `handle_input`)
- **变量**: snake_case (`session_id`, `user_message`, `response`)
- **常量**: UPPER_SNAKE_CASE (`PROVIDERS`, `DEFAULT_TEMPERATURE`)
- **私有属性**: 单下划线前缀 (`_client`, `_connected`)

### 类型提示
为所有函数参数和返回值使用类型提示：
```python
from typing import Dict, Any

def chat(self, message: str, session_id: str = "default") -> str:
    """与AI助手聊天"""
    pass

async def run(self, user_input: str, thread_id: str = "default") -> Dict[str, Any]:
    """执行工作流"""
    pass
```

结构化字典使用 `TypedDict`：
```python
from typing import TypedDict, Annotated
from langgraph.graph.message import add_messages

class WorkflowState(TypedDict):
    messages: Annotated[list, add_messages]
    user_input: str
    analysis_result: Dict[str, Any]
    task_status: str
```

### 错误处理
API错误使用 `HTTPException` 并指定状态码，无效输入使用 `ValueError`，始终记录错误：
```python
import logging
from fastapi import HTTPException, status

logger = logging.getLogger(__name__)

try:
    # 执行操作
    pass
except Exception as e:
    logger.error(f"操作失败: {e}")
    raise HTTPException(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        detail=f"操作失败: {str(e)}"
    )
```

### 文档字符串
使用三引号字符串。对于复杂函数，包含Args和Returns部分：
```python
def chat(self, message: str, session_id: str = "default") -> str:
    """
    执行聊天对话
    
    Args:
        message: 用户输入消息
        session_id: 会话ID，用于对话历史
        
    Returns:
        AI响应消息
    """
    pass
```

### 异步编程
对I/O密集型操作使用 `async/await`（FastAPI端点、数据库/API调用、工作流操作）：
```python
from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()

class ChatRequest(BaseModel):
    message: str
    session_id: str = "default"

async def some_async_operation():
    # 模拟异步操作
    pass

@app.post("/chat")
async def chat_endpoint(request: ChatRequest):
    response = await some_async_operation()
    return response
```

### 配置管理
在模块级别使用 `dotenv` 加载环境变量：
```python
from dotenv import load_dotenv
import os

load_dotenv()

api_key = os.getenv("API_KEY", "default_key")
temperature = float(os.getenv("TEMPERATURE", "0.7"))
```

### Pydantic模型
使用Pydantic BaseModel进行FastAPI请求/响应验证：
```python
from pydantic import BaseModel

class ChatRequest(BaseModel):
    message: str
    session_id: str = "default"
    provider: str = "zhipu"
```

### AI提供商支持
支持三个AI提供商：**zhipu**（GLM模型）、**dashscope**（Qwen模型）、**ollama**（本地模型）。始终验证提供商选择：
```python
SUPPORTED_PROVIDERS = ["zhipu", "dashscope", "ollama"]

provider = "zhipu"  # 示例提供商
if provider not in SUPPORTED_PROVIDERS:
    raise ValueError(f"不支持的提供商: {provider}")
```

### 日志配置
使用Python的logging模块，保持一致的格式：
```python
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)
```

### 类设计模式
- 使用dataclasses作为简单的数据容器
- 使用异步上下文管理器（`__aenter__`, `__aexit__`）进行资源管理
- 保持方法专注和单一职责
```python
import logging
from some_client_library import Client

class MyMCPServer:
    def __init__(self, server_url: str):
        self._client = Client(server_url)
        self._connected = False
        self._logger = logging.getLogger(__name__)
    
    async def __aenter__(self):
        await self._client.__aenter__()
        self._connected = True
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self._client.__aexit__(exc_type, exc_val, exc_tb)
        self._connected = False
```

## ✅ 最佳实践

1. 在模块级别使用 `dotenv` 加载环境变量
2. 在FastAPI中对所有I/O操作使用 `async/await`
3. 使用Pydantic模型验证API端点输入
4. 使用logging模块记录带有上下文的错误
5. 为所有函数参数和返回值使用类型提示
6. 保持函数专注（单一职责原则）
7. 使用适当的HTTP状态码优雅地处理异常
8. 通过异步上下文管理器为MCP客户端使用连接池
9. 将配置与业务逻辑分离（参见api.py中的ConfigManager）
10. 使用LiteLLM包装器进行统一的LLM提供商管理

## 📋 提供商特定说明

- **智谱AI**: 默认模型 `glm-4`，需要基于角色的字典消息格式
- **阿里云百炼**: 默认模型 `qwen-max`，OpenAI风格的消息格式
- **Ollama**: 默认模型 `qwen3:8b`，基础URL `http://localhost:11434`，无需API密钥