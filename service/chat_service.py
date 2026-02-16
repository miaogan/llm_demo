"""聊天服务"""

import logging
from typing import Dict, Any, Optional, AsyncGenerator

from service.chat_with_history import SimpleChatSession
from models.schemas import ChatRequest, ChatResponse, ChatStreamChunk
from models.config import ConfigManager

logger = logging.getLogger(__name__)


class ChatService:
    """聊天服务类"""
    
    def __init__(self):
        self.chat_sessions: Dict[str, SimpleChatSession] = {}
    
    def get_or_create_session(self, provider: str, session_id: str, model: Optional[str] = None) -> SimpleChatSession:
        """获取或创建聊天会话"""
        session_key = f"{provider}_{session_id}"
        if session_key not in self.chat_sessions:
            self.chat_sessions[session_key] = SimpleChatSession(provider=provider, model=model)
        return self.chat_sessions[session_key]
    
    async def process_chat(self, request: ChatRequest) -> ChatResponse:
        """处理聊天请求"""
        # 处理默认provider
        provider = request.provider or ConfigManager.get_default_provider()
        
        # 验证提供商
        if not ConfigManager.validate_provider(provider):
            raise ValueError(f"不支持的提供商: {provider}")
        
        # 获取会话
        chat_session = self.get_or_create_session(provider, request.session_id, request.model)
        
        # 处理聊天
        response = chat_session.chat(request.message, request.session_id)
        
        return ChatResponse(
            message=request.message,
            session_id=request.session_id,
            provider=provider,
            model=request.model or chat_session.model,
            response=response
        )
    
    def get_history(self, provider: str, session_id: str) -> Dict[str, Any]:
        """获取聊天历史"""
        session_key = f"{provider}_{session_id}"
        if session_key not in self.chat_sessions:
            raise ValueError(f"会话 {session_id} 不存在")
        
        chat_session = self.chat_sessions[session_key]
        history = chat_session.get_history(session_id)
        
        return {
            "session_id": session_id,
            "provider": provider,
            "history": history,
            "message_count": len(history)
        }
    
    def clear_history(self, provider: str, session_id: str) -> Dict[str, str]:
        """清空聊天历史"""
        session_key = f"{provider}_{session_id}"
        if session_key in self.chat_sessions:
            self.chat_sessions[session_key].clear_history(session_id)
            return {"message": f"会话 {session_id} 的历史记录已清空"}
        else:
            raise ValueError(f"会话 {session_id} 不存在")
    
    async def stream_chat_response(self, chat_session: SimpleChatSession, request: ChatRequest) -> AsyncGenerator[str, None]:
        """流式聊天响应"""
        try:
            # 处理默认provider
            provider = request.provider or ConfigManager.get_default_provider()
            
            async for chunk in chat_session.stream_chat(request.message, request.session_id):
                stream_chunk = ChatStreamChunk(
                    chunk=chunk,
                    finished=False,
                    session_id=request.session_id,
                    provider=provider,
                    model=request.model or chat_session.model
                )
                yield f"data: {stream_chunk.model_dump_json()}\n\n"
            
            # 发送结束标记
            final_chunk = ChatStreamChunk(
                chunk="",
                finished=True,
                session_id=request.session_id,
                provider=provider,
                model=request.model or chat_session.model
            )
            yield f"data: {final_chunk.model_dump_json()}\n\n"
            
        except Exception as e:
            logger.error(f"流式聊天处理失败: {e}")
            error_chunk = ChatStreamChunk(
                chunk=f"处理错误: {str(e)}",
                finished=True,
                session_id=request.session_id,
                provider=provider,
                model=request.model or chat_session.model
            )
            yield f"data: {error_chunk.model_dump_json()}\n\n"