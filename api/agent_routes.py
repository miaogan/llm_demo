"""Agent相关路由"""

from fastapi import APIRouter, HTTPException, status, Depends
from fastapi.responses import StreamingResponse

from service.agent_service import AgentService
from models.schemas import AgentRequest, AgentResponse
from models.config import ConfigManager

router = APIRouter(prefix="/agent", tags=["Agent"])

# Agent服务实例将在应用启动时注入
agent_service: AgentService = None


def validate_provider(provider: str):
    """验证提供商是否有效且已启用"""
    if not ConfigManager.validate_provider(provider):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"不支持的提供商 '{provider}' 或该提供商未正确配置"
        )
    return provider


def require_mcp_connection():
    """要求MCP连接"""
    if not agent_service.mcp_connected or agent_service.mcp_server is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="MCP服务器未连接"
        )
    return True


@router.post("", response_model=AgentResponse)
async def agent_endpoint(request: AgentRequest):
    """
    Agent接口 - 支持工具调用的智能代理
    
    - **message**: 用户请求消息
    - **provider**: AI提供商，如不指定则使用默认provider(ollama)
    - **model**: 具体模型名称，如不指定则使用对应provider的默认模型
    - **chat_history**: 对话历史
    - **stream**: 是否启用流式响应
    """
    try:
        # 处理默认provider
        provider = request.provider or ConfigManager.get_default_provider()
        validate_provider(provider)
        
        # 创建修改后的请求对象
        from models.schemas import AgentRequest as AgentRequestModel
        modified_request = AgentRequestModel(
            message=request.message,
            provider=provider,
            model=request.model,
            chat_history=request.chat_history,
            stream=request.stream
        )
        
        if request.stream:
            # 流式响应
            return StreamingResponse(
                agent_service.stream_agent_response(modified_request),
                media_type="text/event-stream"
            )
        else:
            # 普通响应
            return await agent_service.process_agent(modified_request)
            
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Agent处理失败: {str(e)}"
        )


@router.get("/tools")
async def get_agent_tools():
    """
    获取Agent可用工具列表
    """
    try:

        require_mcp_connection()
        tools = await agent_service.mcp_server.list_tools()

        return {
            "tools": tools,
            "message": "工具列表功能待实现"
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取工具列表失败: {str(e)}"
        )