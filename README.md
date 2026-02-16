# LLM Demo - 多模型AI服务平台

基于现代AI技术栈构建的多功能AI服务平台，支持多种大语言模型提供商和智能代理功能。

## 🎯 核心特性

- **多模型支持** - 集成智谱AI、阿里云百炼、Ollama等主流AI提供商
- **统一接口层** - 基于LiteLLM实现模型无关的API调用
- **智能Agent系统** - 支持工具调用和复杂任务处理
- **工作流引擎** - 基于LangGraph的状态机工作流
- **流式响应** - 实时逐字输出，提升用户体验
- **RESTful API** - 完整的FastAPI服务接口
- **MCP协议支持** - 与外部工具和服务集成
- **现代化架构** - 异步IO、类型提示、模块化设计

## 🏗️ 核心组件

### 1. 🤖 智能聊天系统
- 带历史记录的多会话聊天功能
- 自动上下文管理和记忆保持
- 支持多种AI模型切换
- 实时流式响应输出

### 2. 🛠️ 智能Agent平台
- 动态工具识别和调用
- MCP协议集成外部服务
- 复杂任务分解和执行
- 工具链式调用能力

### 3. ⚙️ 工作流引擎
- 基于状态图的任务编排
- 条件分支和路由控制
- 多步骤复杂任务处理
- 可扩展的节点体系

## 🌐 API服务架构

### FastAPI微服务
提供企业级RESTful API服务，支持所有核心AI功能：

```bash
# 启动API服务
python api.py

# 或使用便捷脚本
./start_api.sh      # Linux/Mac
start_api.bat       # Windows

# API文档地址
http://localhost:8080/docs    # Swagger UI
http://localhost:8080/redoc   # ReDoc文档
```

### 📡 核心API端点

#### 基础服务
- `POST /chat` - 智能聊天接口（多会话支持，流式响应）
- `GET /chat/history/{session_id}` - 查询聊天历史
- `DELETE /chat/history/{session_id}` - 清理会话历史
- `POST /workflow` - 工作流执行（流式响应）
- `POST /agent` - 智能代理接口（工具调用，流式响应）

#### 工具集成
- `GET /mcp/tools/{provider}` - MCP工具列表
- `POST /mcp/tools/call` - MCP工具调用
- `GET /mcp/prompts/{provider}` - 提示模板获取
- `GET /mcp-status` - MCP连接状态

#### 系统管理
- `GET /providers` - AI提供商列表
- `GET /config` - 服务配置信息
- `GET /health` - 健康检查
- `GET /stats` - 性能统计
- `GET /debug/info` - 调试信息

#### 维护操作
- `DELETE /sessions/clear-all` - 批量清理会话

### 💡 快速使用示例

#### 基础聊天
```bash
curl -X POST "http://localhost:8080/chat" \
  -H "Content-Type: application/json" \
  -d '{
    "message": "你好，介绍一下Python",
    "session_id": "session_001",
    "provider": "zhipu",
    "stream": false
  }'
```

#### 流式对话
```bash
curl -X POST "http://localhost:8080/chat" \
  -H "Content-Type: application/json" \
  -d '{
    "message": "请写一篇关于AI的文章",
    "session_id": "session_001",
    "provider": "ollama",
    "stream": true
  }'
```

#### 智能代理
```bash
curl -X POST "http://localhost:8080/agent" \
  -H "Content-Type: application/json" \
  -d '{
    "message": "请计算123乘以456等于多少",
    "provider": "ollama",
    "stream": true
  }'
```

#### 工作流执行
```bash
curl -X POST "http://localhost:8080/workflow" \
  -H "Content-Type: application/json" \
  -d '{
    "input_text": "分析人工智能发展趋势",
    "thread_id": "workflow_001",
    "provider": "dashscope",
    "stream": true
  }'
```

## 🧪 开发与测试

### 本地开发
```bash
# 安装开发依赖
pip install -e .

# 运行单元测试
pytest

# 启动开发服务器
uvicorn api:app --reload --host 0.0.0.0 --port 8080
```

### 模块化测试
```bash
# 测试聊天功能
python service/chat_with_history.py

# 测试工作流
python service/workflows.py

# 测试Agent
python service/agents.py
```

## 🌊 流式响应

所有AI接口均支持实时流式输出：

### 特性优势
- **实时体验**：内容逐字实时显示
- **灵活控制**：通过`stream`参数开关
- **统一协议**：标准SSE格式输出
- **容错机制**：完善的异常处理

### 支持范围
- `/chat` - 聊天对话流式输出
- `/agent` - Agent工具调用流式反馈
- `/workflow` - 工作流执行过程展示

## 🚀 快速入门

### 环境搭建
```bash
# 克隆项目
git clone <repository-url>
cd llm_demo

# 创建虚拟环境
python -m venv .venv
source .venv/bin/activate  # Linux/Mac
.venv\Scripts\activate     # Windows

# 安装依赖
pip install -e .
```

### 配置设置
创建 `.env` 配置文件：
```env
# AI提供商配置（至少配置一个）
ZHIPUAI_API_KEY=your-zhipuai-api-key
DASHSCOPE_API_KEY=your-dashscope-api-key

# 模型配置
ZHIPUAI_MODEL=glm-4
DASHSCOPE_MODEL=qwen-max
OLLAMA_MODEL=qwen3:8b

# MCP集成（可选）
MCP_URL=ws://localhost:3000

# 服务配置
TEMPERATURE=0.7
```

### 启动服务
```bash
# 启动API服务
python api.py

# 或使用启动脚本
./start_api.sh      # Linux/Mac
start_api.bat       # Windows
```

## 📖 核心模块使用

### 聊天会话
```python
from service.chat_with_history import SimpleChatSession

chat = SimpleChatSession()
response = chat.chat("你好！", session_id="my_session")
print(response)
```

### 智能Agent
```python
from service.agents import FastMCPAgent
import asyncio

async def main():
    agent = FastMCPAgent()
    await agent.initialize()
    response = await agent.chat("分析市场趋势")
    print(response)

asyncio.run(main())
```

### 工作流引擎
```python
from service.workflows import SimpleWorkflow
import asyncio

async def main():
    workflow = SimpleWorkflow()
    result = await workflow.run("制定营销策略")
    print(result["final_response"])

asyncio.run(main())
```

## 🛠️ 项目架构

```
llm_demo/
├── api.py                     # FastAPI主服务入口
├── service/                   # 核心业务模块
│   ├── chat_with_history.py   # 聊天会话管理
│   ├── workflows.py           # LangGraph工作流引擎
│   ├── agents.py              # 智能Agent核心
│   ├── agent_tools.py         # Agent工具集
│   ├── agent_streaming.py     # Agent流式处理
│   ├── workflow_streaming.py  # 工作流流式输出
│   └── litellm_wrapper.py     # 统一模型接口层
├── start_api.sh               # Linux启动脚本
├── start_api.bat              # Windows启动脚本
├── AGENTS.md                  # Agent开发规范
├── pyproject.toml             # 项目配置
└── README.md                  # 项目文档
```

## 🔧 开发规范

### 代码风格
- 遵循Python PEP 8规范
- 使用类型提示增强代码可读性
- 异步优先的设计原则
- 统一的日志格式和错误处理

### 扩展开发
```python
# 添加新工具
@tool
def custom_tool(param: str) -> str:
    """自定义工具描述"""
    return f"处理结果: {param}"

# 扩展工作流
def _build_workflow(self) -> StateGraph:
    workflow = StateGraph(WorkflowState)
    workflow.add_node("custom_node", self.custom_function)
    return workflow
```

## 📋 部署建议

### 生产环境
- 使用反向代理（Nginx/Traefik）
- 配置SSL证书
- 设置适当的CORS策略
- 启用请求限流和监控
- 定期备份配置和日志

### 安全注意事项
- 保护API密钥和敏感配置
- 限制外部访问权限
- 启用身份验证机制
- 定期更新依赖包

## 🤝 参与贡献

欢迎提交Issue和Pull Request！

## 📄 许可证

MIT License

---
**构建智能AI服务，赋能未来应用！ 🚀**