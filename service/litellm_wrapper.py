"""
LiteLLM包装器模块
提供统一的LLM调用接口，简化多模型提供商管理
"""

import os
import logging
from typing import Dict, Any, List, Optional, Union, AsyncGenerator
from dotenv import load_dotenv

# LiteLLM相关导入
import litellm
from litellm import completion, acompletion
from litellm.utils import get_llm_provider

# LangChain消息类型导入
from langchain_core.messages import (
    HumanMessage, 
    AIMessage, 
    SystemMessage,
    BaseMessage
)

logger = logging.getLogger(__name__)

# 加载环境变量
load_dotenv()

class LiteLLMWrapper:
    """LiteLLM包装器类，统一管理不同模型提供商"""
    
    def __init__(self):
        """初始化LiteLLM包装器"""
        # 配置LiteLLM环境变量
        self._setup_environment()
        
        # 支持的模型映射
        self.model_mappings = {
            "zhipu": {
                "glm-4": "zhipu/glm-4",
                "glm-3-turbo": "zhipu/glm-3-turbo",
                "default": "zhipu/glm-4"
            },
            "dashscope": {
                "qwen-max": "dashscope/qwen-max",
                "qwen-mt-lite": "dashscope/qwen-mt-lite",
                "deepseek-v3.1": "dashscope/deepseek-v3.1",
                "default": "dashscope/qwen-max"
            },
            "ollama": {
                "qwen3:8b": "ollama/qwen3:8b",
                "gpt-oss:20b": "ollama/gpt-oss:20b",
                "default": "ollama/qwen3:8b"
            }
        }
        
        # 模型配置缓存
        self.model_configs = {}
        
    def _setup_environment(self):
        """设置LiteLLM所需的环境变量"""
        # 智谱AI配置
        if os.getenv("ZHIPUAI_API_KEY"):
            litellm.zhipu_key = os.getenv("ZHIPUAI_API_KEY")
            logger.info("已配置智谱AI API密钥")
            
        # 阿里云百炼配置
        if os.getenv("DASHSCOPE_API_KEY"):
            litellm.aliyun_key = os.getenv("DASHSCOPE_API_KEY")
            logger.info("已配置阿里云百炼 API密钥")
            
        # Ollama配置
        ollama_base_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
        litellm.drop_params = True  # 忽略不支持的参数
        
        logger.info(f"LiteLLM环境配置完成，Ollama地址: {ollama_base_url}")
    
    def get_model_name(self, provider: str, model: Optional[str] = None) -> str:
        """
        获取完整的模型名称
        
        Args:
            provider: 提供商名称 (zhipu, dashscope, ollama)
            model: 具体模型名称，如不指定则使用默认模型
            
        Returns:
            完整的模型标识符
        """
        if provider not in self.model_mappings:
            raise ValueError(f"不支持的提供商: {provider}")
            
        provider_models = self.model_mappings[provider]
        if model and model in provider_models:
            return provider_models[model]
        else:
            return provider_models["default"]
    
    def convert_messages(self, messages: List[Union[BaseMessage, Dict]]) -> List[Dict[str, str]]:
        """
        转换LangChain消息格式为LiteLLM兼容格式
        
        Args:
            messages: LangChain消息列表或字典列表
            
        Returns:
            LiteLLM兼容的消息格式列表
        """
        converted_messages = []
        
        for msg in messages:
            if isinstance(msg, BaseMessage):
                # LangChain消息对象
                if isinstance(msg, SystemMessage):
                    role = "system"
                elif isinstance(msg, HumanMessage):
                    role = "user"
                elif isinstance(msg, AIMessage):
                    role = "assistant"
                else:
                    role = "user"  # 默认为用户消息
                
                converted_messages.append({
                    "role": role,
                    "content": msg.content
                })
            elif isinstance(msg, dict):
                # 字典格式消息
                converted_messages.append(msg)
            else:
                # 其他类型，尝试转换
                converted_messages.append({
                    "role": "user",
                    "content": str(msg)
                })
        
        return converted_messages
    
    async def acompletion(self, 
                         messages: List[Union[BaseMessage, Dict]], 
                         provider: str,
                         model: Optional[str] = None,
                         stream: bool = False,
                         **kwargs) -> Any:
        """
        异步调用LLM完成接口
        
        Args:
            messages: 消息列表
            provider: 提供商名称
            model: 具体模型名称
            stream: 是否启用流式响应
            **kwargs: 其他参数
            
        Returns:
            LLM响应结果
        """
        try:
            # 获取完整模型名称
            full_model_name = self.get_model_name(provider, model)
            
            # 转换消息格式
            converted_messages = self.convert_messages(messages)
            
            # 设置默认参数
            default_params = {
                "temperature": float(os.getenv("TEMPERATURE", "0.7")),
                "max_tokens": 2048,
            }
            
            # 合并参数
            call_params = {**default_params, **kwargs}
            
            logger.debug(f"调用模型: {full_model_name}")
            logger.debug(f"消息数量: {len(converted_messages)}")
            logger.debug(f"流式模式: {stream}")
            
            # 异步调用LiteLLM
            response = await acompletion(
                model=full_model_name,
                messages=converted_messages,
                stream=stream,
                **call_params
            )
            
            return response
            
        except Exception as e:
            logger.error(f"LiteLLM调用失败: {e}")
            raise
    
    def completion(self, 
                   messages: List[Union[BaseMessage, Dict]], 
                   provider: str,
                   model: Optional[str] = None,
                   stream: bool = False,
                   **kwargs) -> Any:
        """
        同步调用LLM完成接口
        
        Args:
            messages: 消息列表
            provider: 提供商名称
            model: 具体模型名称
            stream: 是否启用流式响应
            **kwargs: 其他参数
            
        Returns:
            LLM响应结果
        """
        try:
            # 获取完整模型名称
            full_model_name = self.get_model_name(provider, model)
            
            # 转换消息格式
            converted_messages = self.convert_messages(messages)
            
            # 设置默认参数
            default_params = {
                "temperature": float(os.getenv("TEMPERATURE", "0.7")),
                "max_tokens": 2048,
            }
            
            # 合并参数
            call_params = {**default_params, **kwargs}
            
            logger.debug(f"调用模型: {full_model_name}")
            logger.debug(f"消息数量: {len(converted_messages)}")
            logger.debug(f"流式模式: {stream}")
            
            # 同步调用LiteLLM
            response = completion(
                model=full_model_name,
                messages=converted_messages,
                stream=stream,
                **call_params
            )
            
            return response
            
        except Exception as e:
            logger.error(f"LiteLLM调用失败: {e}")
            raise
    
    def get_supported_providers(self) -> List[str]:
        """获取支持的提供商列表"""
        return list(self.model_mappings.keys())
    
    def get_supported_models(self, provider: str) -> List[str]:
        """获取指定提供商支持的模型列表"""
        if provider in self.model_mappings:
            models = list(self.model_mappings[provider].keys())
            models.remove("default")  # 移除默认标记
            return models
        return []
    
    def validate_provider_model(self, provider: str, model: Optional[str] = None) -> bool:
        """
        验证提供商和模型是否有效
        
        Args:
            provider: 提供商名称
            model: 模型名称（可选）
            
        Returns:
            是否有效
        """
        if provider not in self.model_mappings:
            return False
            
        if model and model not in self.model_mappings[provider]:
            # 不包括"default"键
            available_models = [k for k in self.model_mappings[provider].keys() if k != "default"]
            if model not in available_models:
                return False
                
        return True
    
    async def acompletion_stream(self, 
                                messages: List[Union[BaseMessage, Dict]], 
                                provider: str,
                                model: Optional[str] = None,
                                **kwargs) -> AsyncGenerator[str, None]:
        """
        异步流式调用LLM完成接口
        
        Args:
            messages: 消息列表
            provider: 提供商名称
            model: 具体模型名称
            **kwargs: 其他参数
            
        Yields:
            流式的响应内容块
        """
        try:
            # 获取完整模型名称
            full_model_name = self.get_model_name(provider, model)
            
            # 转换消息格式
            converted_messages = self.convert_messages(messages)
            
            # 设置默认参数
            default_params = {
                "temperature": float(os.getenv("TEMPERATURE", "0.7")),
                "max_tokens": 2048,
            }
            
            # 合并参数
            call_params = {**default_params, **kwargs}
            
            logger.debug(f"调用模型(流式): {full_model_name}")
            logger.debug(f"消息数量: {len(converted_messages)}")
            
            # 使用同步流式调用，然后在异步上下文中处理
            # 这样可以避免不同提供商间的异步兼容性问题
            response = completion(
                model=full_model_name,
                messages=converted_messages,
                stream=True,
                **call_params
            )
            
            # 处理流式响应 - 兼容不同格式
            for chunk in response:
                content = self._extract_content_from_chunk(chunk)
                if content:
                    yield content
                        
        except Exception as e:
            logger.error(f"LiteLLM流式调用失败: {e}")
            yield f"错误: {str(e)}"
    
    def _extract_content_from_chunk(self, chunk) -> Optional[str]:
        """
        从流式响应块中提取内容
        
        Args:
            chunk: 响应块
            
        Returns:
            提取的内容字符串，如果没有内容则返回None
        """
        try:
            # 处理对象格式的chunk
            if hasattr(chunk, 'choices') and chunk.choices:
                choice = chunk.choices[0]
                # 处理delta对象
                if hasattr(choice, 'delta'):
                    delta = choice.delta
                    if hasattr(delta, 'content') and delta.content:
                        return delta.content
                # 处理直接的content属性
                elif hasattr(choice, 'content') and choice.content:
                    return choice.content
            
            # 处理字典格式的chunk
            elif isinstance(chunk, dict):
                if 'choices' in chunk and chunk['choices']:
                    choice = chunk['choices'][0]
                    # 处理delta
                    if 'delta' in choice:
                        delta = choice['delta']
                        if isinstance(delta, dict) and 'content' in delta:
                            content = delta['content']
                            if content:
                                return content
                    # 处理直接content
                    elif 'content' in choice:
                        content = choice['content']
                        if content:
                            return content
            
            return None
            
        except Exception as e:
            logger.warning(f"提取chunk内容时出错: {e}")
            return None

# 全局实例
lite_llm_wrapper = LiteLLMWrapper()

def get_lite_llm_wrapper() -> LiteLLMWrapper:
    """获取LiteLLM包装器实例"""
    return lite_llm_wrapper