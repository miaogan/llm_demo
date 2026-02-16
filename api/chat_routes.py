"""聊天相关路由"""

from fastapi import APIRouter, HTTPException, status, Depends
from fastapi.responses import StreamingResponse
from typing import Dict, Any

from service.chat_service import ChatService
from models.schemas import ChatRequest, ChatResponse
from models.config import ConfigManager

router = APIRouter(prefix="/chat", tags=["Chat"])

# 创建聊天服务实例
chat_service = ChatService()


def validate_provider(provider: str):
    """验证提供商是否有效且已启用"""
    if not ConfigManager.validate_provider(provider):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"不支持的提供商 '{provider}' 或该提供商未正确配置"
        )
    return provider


@router.post("", response_model=ChatResponse)
async def chat_endpoint(request: ChatRequest):
    """
    聊天会话接口
    
    - **message**: 用户发送的消息
    - **session_id**: 会话ID，用于维护对话历史
    - **provider**: AI提供商 ('zhipu', 'dashscope' 或 'ollama')
    - **model**: 具体模型名称，如不指定则使用默认模型
    - **stream**: 是否启用流式响应
    """
    try:
        if request.stream:
            # 流式响应
            chat_session = chat_service.get_or_create_session(
                request.provider, request.session_id, request.model
            )
            return StreamingResponse(
                chat_service.stream_chat_response(chat_session, request),
                media_type="text/event-stream"
            )
        else:
            # 普通响应
            return await chat_service.process_chat(request)
            
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"聊天处理失败: {str(e)}"
        )


@router.get("/history/{session_id}")
async def get_chat_history(session_id: str, provider: str = "ollama"):
    """
    获取聊天历史记录
    
    - **session_id**: 会话ID
    - **provider**: AI提供商
    """
    try:
        validate_provider(provider)
        return chat_service.get_history(provider, session_id)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取历史记录失败: {str(e)}"
        )


@router.delete("/history/{session_id}")
async def clear_chat_history(session_id: str, provider: str = "ollama"):
    """
    清空聊天历史记录
    
    - **session_id**: 会话ID
    - **provider**: AI提供商
    """
    try:
        validate_provider(provider)
        return chat_service.clear_history(provider, session_id)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"清空历史记录失败: {str(e)}"
        )