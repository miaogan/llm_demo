"""
FastAPI应用主文件
基于MTV架构重构的LangChain API服务
"""

import asyncio
import logging
from contextlib import asynccontextmanager

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

# 加载环境变量
load_dotenv()

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# 导入路由
from api.chat_routes import router as chat_router
from api.agent_routes import router as agent_router
from api.workflow_routes import router as workflow_router
from api.common_routes import router as common_router

# 导入服务
from service.agent_service import AgentService
from service.common_service import CommonService


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理器"""
    # 启动时的操作
    print("🚀 LangChain API服务启动中...")
    print("📝 API文档地址: http://0.0.0.0:8080/docs")
    print("📘 ReDoc文档地址: http://0.0.0.0:8080/redoc")
    
    # 初始化服务
    common_service = CommonService()
    await common_service.initialize_mcp_connections()
    
    # 初始化Agent服务
    global agent_service
    agent_service = AgentService(
        mcp_server=common_service.mcp_server,
        mcp_connected=common_service.mcp_connected
    )
    
    # 注入Agent服务到路由
    import api.agent_routes
    api.agent_routes.agent_service = agent_service
    
    yield
    
    # 关闭时的操作
    print("🛑 LangChain API服务正在关闭...")
    await common_service.cleanup_mcp_connections()


# 创建FastAPI应用实例
app = FastAPI(
    title="LangChain API Service",
    description="基于LangChain的AI服务API，支持聊天、Agent和工作流功能",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan
)

# 配置CORS中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 生产环境中应该限制具体域名
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册路由
app.include_router(common_router)
app.include_router(chat_router)
app.include_router(agent_router)
app.include_router(workflow_router)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8080, reload=True)