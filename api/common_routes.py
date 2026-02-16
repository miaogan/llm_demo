"""通用路由"""

from fastapi import APIRouter, HTTPException, status, Depends
from typing import Dict, Any

from service.common_service import CommonService
from models.schemas import (
    HealthCheck, ToolCallRequest, ToolCallResponse
)

router = APIRouter(tags=["Health"])

# 创建通用服务实例
common_service = CommonService()


@router.get("/")
async def root():
    """根路径，返回API基本信息"""
    return {
        "message": "欢迎使用LangChain API服务",
        "version": "1.0.0",
        "docs": "/docs",
        "redoc": "/redoc"
    }


@router.get("/health", response_model=HealthCheck)
async def health_check():
    """健康检查端点"""
    return common_service.get_health_status()


@router.get("/mcp-status")
async def get_mcp_status():
    """
    获取MCP服务连接状态
    """
    try:
        return common_service.get_mcp_status()
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取MCP状态失败: {str(e)}"
        )


@router.get("/config")
async def get_config():
    """获取服务配置信息"""
    try:
        return common_service.get_service_config()
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取配置失败: {str(e)}"
        )


@router.get("/providers")
async def get_providers():
    """获取可用AI提供商列表"""
    try:
        return common_service.get_providers()
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取提供商列表失败: {str(e)}"
        )


@router.get("/mcp/tools/{provider}")
async def get_mcp_tools(provider: str):
    """
    获取MCP工具列表
    
    - **provider**: AI提供商
    """
    try:
        tools = await common_service.get_mcp_tools(provider)
        return tools
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取MCP工具失败: {str(e)}"
        )


@router.post("/mcp/tools/call", response_model=ToolCallResponse)
async def call_mcp_tool(provider: str, request: ToolCallRequest):
    """
    调用MCP工具
    
    - **provider**: AI提供商
    - **tool_name**: 工具名称
    - **arguments**: 工具参数
    """
    try:
        return await common_service.call_mcp_tool(provider, request)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"调用MCP工具失败: {str(e)}"
        )