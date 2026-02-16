"""通用服务"""

import logging
import os
from typing import Dict, Any, Optional

from service.agents import MyMCPServer
from models.config import ConfigManager
from models.schemas import HealthCheck, ToolInfo, ToolCallRequest, ToolCallResponse

logger = logging.getLogger(__name__)


class CommonService:
    """通用服务类"""
    
    def __init__(self):
        self.mcp_server: Optional[MyMCPServer] = None
        self.mcp_connected: bool = False
    
    async def initialize_mcp_connections(self):
        """初始化MCP服务器连接"""
        mcp_url = os.getenv("MCP_URL")
        if mcp_url:
            try:
                logger.info(f"正在连接MCP服务器: {mcp_url}")
                self.mcp_server = MyMCPServer(mcp_url)
                await self.mcp_server.__aenter__()
                
                # 执行健康检查
                is_healthy = await self.mcp_server.health_check()
                if is_healthy:
                    self.mcp_connected = True
                    logger.info("✅ MCP服务器连接成功")
                else:
                    logger.warning("⚠️ MCP服务器健康检查失败")
                    self.mcp_connected = False
                    
            except Exception as e:
                logger.error(f"❌ 连接MCP服务器失败: {e}")
                self.mcp_connected = False
                self.mcp_server = None
        else:
            logger.info("ℹ️ MCP服务器未配置")
            self.mcp_connected = False
    
    async def cleanup_mcp_connections(self):
        """清理MCP服务器连接"""
        if self.mcp_server is not None:
            try:
                await self.mcp_server.__aexit__(None, None, None)
                logger.info("已断开MCP服务器连接")
            except Exception as e:
                logger.error(f"断开MCP服务器连接时出错: {e}")
        
        self.mcp_server = None
        self.mcp_connected = False
    
    def get_health_status(self) -> HealthCheck:
        """获取健康状态"""
        return HealthCheck(
            status="healthy",
            service="LangChain API Service",
            version="1.0.0"
        )
    
    def get_mcp_status(self) -> Dict[str, Any]:
        """获取MCP服务连接状态"""
        try:
            mcp_url = os.getenv("MCP_URL", "未配置")
            return {
                "mcp_connection": {
                    "connected": self.mcp_connected,
                    "server_url": mcp_url
                },
                "overall_status": "healthy" if self.mcp_connected else "disconnected"
            }
        except Exception as e:
            logger.error(f"获取MCP状态失败: {e}")
            raise Exception(f"获取MCP状态失败: {str(e)}")
    
    def get_service_config(self) -> Dict[str, Any]:
        """获取服务配置"""
        return ConfigManager.get_service_config()
    
    def get_providers(self) -> Dict[str, Any]:
        """获取可用提供商列表"""
        providers = ConfigManager.get_enabled_providers()
        return {
            "providers": [
                {
                    "name": provider.name,
                    "display_name": provider.display_name,
                    "model": provider.model,
                    "mcp_enabled": provider.mcp_enabled
                }
                for provider in providers
            ],
            "count": len(providers)
        }
    
    async def get_mcp_tools(self, provider: str) -> Dict[str, Any]:
        """获取MCP工具列表"""
        if not self.mcp_connected or self.mcp_server is None:
            raise Exception("MCP服务器未连接")
        
        try:
            tools = await self.mcp_server.list_tools()
            return {
                "provider": provider,
                "tools": [
                    ToolInfo(
                        name=tool.name,
                        description=tool.description,
                        input_schema=tool.input_schema,
                        tags=tool.tags
                    ).model_dump()
                    for tool in tools
                ],
                "count": len(tools)
            }
        except Exception as e:
            logger.error(f"获取MCP工具失败: {e}")
            raise Exception(f"获取MCP工具失败: {str(e)}")
    
    async def call_mcp_tool(self, provider: str, request: ToolCallRequest) -> ToolCallResponse:
        """调用MCP工具"""
        if not self.mcp_connected or self.mcp_server is None:
            raise Exception("MCP服务器未连接")
        
        try:
            result = await self.mcp_server.call_tool(
                tool_name=request.tool_name,
                arguments=request.arguments
            )
            
            return ToolCallResponse(
                tool_name=request.tool_name,
                arguments=request.arguments,
                result=result,
                success=True
            )
        except Exception as e:
            logger.error(f"调用MCP工具失败: {e}")
            return ToolCallResponse(
                tool_name=request.tool_name,
                arguments=request.arguments,
                result=None,
                success=False,
                error=str(e)
            )