"""
简单的带历史记录会话示例（LiteLLM版本）
使用 LangChain 的聊天模型和消息历史，通过LiteLLM统一管理
"""

import os
import logging
from typing import Dict, List, Optional, Any, AsyncGenerator

from dotenv import load_dotenv
from langchain_community.chat_message_histories import ChatMessageHistory
from langchain_core.chat_history import BaseChatMessageHistory
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage

# 导入LiteLLM包装器
from service.litellm_wrapper import get_lite_llm_wrapper

logger = logging.getLogger(__name__)


class SimpleChatSession:
    """简单的聊天会话类，支持历史记录（LiteLLM版本）"""

    def __init__(self, provider=None, model=None):
        # 加载环境变量
        load_dotenv()

        # 初始化LiteLLM包装器
        self.lite_llm = get_lite_llm_wrapper()
        
        # 处理默认provider
        from models.config import ConfigManager
        if provider is None:
            self.provider = ConfigManager.get_default_provider()
        else:
            self.provider = provider
        
        # 处理默认model
        if model is None:
            self.model = ConfigManager.get_default_model(self.provider)
        else:
            self.model = model
        
        # 验证提供商和模型
        if not self.lite_llm.validate_provider_model(self.provider, self.model):
            raise ValueError(f"不支持的提供商或模型组合: {self.provider}/{self.model}")

        # 存储会话历史
        self.session_histories: Dict[str, ChatMessageHistory] = {}

        # 系统提示词
        self.system_prompt = SystemMessage(content="""
        你是一个友好的AI助手。请用简洁明了的方式回答用户问题。
        如果需要，可以参考之前的对话历史来提供更准确的回答。
        """)

    def get_session_history(self, session_id: str) -> BaseChatMessageHistory:
        """获取指定会话的历史记录"""
        if session_id not in self.session_histories:
            self.session_histories[session_id] = ChatMessageHistory()
        return self.session_histories[session_id]

    def chat(self, message: str, session_id: str = "default") -> str:
        """
        进行聊天对话
        
        Args:
            message: 用户输入的消息
            session_id: 会话ID，默认为"default"
            
        Returns:
            AI的回复
        """
        # 获取该会话的历史记录
        history = self.get_session_history(session_id)

        # 添加系统提示（如果还没有的话）
        if not history.messages or not isinstance(history.messages[0], SystemMessage):
            history.add_message(self.system_prompt)

        # 添加用户消息
        user_message = HumanMessage(content=message)
        history.add_message(user_message)

        # 构建消息列表（包含系统提示和历史）
        messages = history.messages.copy()

        try:
            # 使用LiteLLM统一调用
            response = self.lite_llm.completion(
                messages=messages,
                provider=self.provider,
                model=self.model,
                stream=False  # 非流式调用
            )
            
            # 提取回复内容
            if hasattr(response, 'choices') and response.choices:
                reply_content = response.choices[0].message.content
            elif isinstance(response, dict) and 'choices' in response:
                reply_content = response['choices'][0]['message']['content']
            else:
                reply_content = str(response)
                
        except Exception as e:
            logger.error(f"调用LLM失败: {e}")
            reply_content = f"抱歉，我遇到了一些问题: {str(e)}"

        # 添加AI回复到历史
        ai_message = AIMessage(content=reply_content)
        history.add_message(ai_message)

        return reply_content
    
    async def chat_stream(self, message: str, session_id: str = "default") -> AsyncGenerator[str, None]:
        """
        进行流式聊天对话
        
        Args:
            message: 用户输入的消息
            session_id: 会话ID，默认为"default"
            
        Yields:
            流式的AI回复内容
        """
        # 获取该会话的历史记录
        history = self.get_session_history(session_id)

        # 添加系统提示（如果还没有的话）
        if not history.messages or not isinstance(history.messages[0], SystemMessage):
            history.add_message(self.system_prompt)

        # 添加用户消息
        user_message = HumanMessage(content=message)
        history.add_message(user_message)

        # 构建消息列表（包含系统提示和历史）
        messages = history.messages.copy()

        full_response = ""
        stream_success = False
        
        try:
            logger.info(f"开始流式聊天: provider={self.provider}, model={self.model}, session={session_id}")
            
            # 使用LiteLLM流式调用
            async for chunk in self.lite_llm.acompletion_stream(
                messages=messages,
                provider=self.provider,
                model=self.model
            ):
                full_response += chunk
                yield chunk
                stream_success = True
                
            logger.info(f"流式聊天完成: 接收到 {len(full_response)} 个字符")
                
        except Exception as e:
            logger.error(f"流式调用LLM失败: {e}", exc_info=True)
            error_msg = f"抱歉，我在生成回复时遇到了问题: {str(e)}"
            yield error_msg
            full_response = error_msg
        
        finally:
            # 只有在成功接收到内容时才添加到历史
            if stream_success and full_response and full_response.strip():
                try:
                    ai_message = AIMessage(content=full_response)
                    history.add_message(ai_message)
                    logger.debug(f"已将回复添加到历史记录")
                except Exception as e:
                    logger.warning(f"添加消息到历史记录失败: {e}")
            elif not stream_success:
                logger.warning(f"流式调用失败，未添加回复到历史记录")

    def get_history(self, session_id: str = "default") -> List:
        """获取指定会话的完整历史"""
        history = self.get_session_history(session_id)
        return [(msg.type, msg.content) for msg in history.messages]

    def clear_history(self, session_id: str = "default"):
        """清空指定会话的历史记录"""
        if session_id in self.session_histories:
            del self.session_histories[session_id]


def demo_simple_chat():
    """演示简单的聊天功能"""
    print("=== 简单聊天会话演示（LiteLLM版本）===\n")

    chat_session = SimpleChatSession()

    # 测试对话
    test_messages = [
        "你好！",
        "我叫小明，我喜欢编程。",
        "你能告诉我一些Python的学习建议吗？",
        "谢谢你的建议！"
    ]

    session_id = "demo_session"

    for i, message in enumerate(test_messages, 1):
        print(f"第{i}轮对话:")
        print(f"用户: {message}")
        response = chat_session.chat(message, session_id)
        print(f"AI: {response}\n")

    # 显示历史记录
    print("=== 对话历史记录 ===")
    history = chat_session.get_history(session_id)
    for msg_type, content in history:
        role = "系统" if msg_type == "system" else "用户" if msg_type == "human" else "AI"
        print(f"{role}: {content}")


if __name__ == "__main__":
    demo_simple_chat()