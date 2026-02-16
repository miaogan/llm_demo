"""
Agent流式处理模块
为Agent接口提供流式响应支持
"""

import asyncio
import logging
from typing import Dict, List, Any, Optional, AsyncGenerator
from service.litellm_wrapper import get_lite_llm_wrapper
from service.agent_tools import ToolRouter, ToolExecutor

logger = logging.getLogger(__name__)


class StreamableAgent:
    """支持流式的Agent类"""
    
    def __init__(self, provider=None, model=None, mcp_server=None):
        self.mcp_server = mcp_server
        self.lite_llm = get_lite_llm_wrapper()
        self.router = ToolRouter()
        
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
    
    async def process_stream(self, 
                           message: str, 
                           chat_history: Optional[List[Dict]] = None) -> AsyncGenerator[Dict[str, Any], None]:
        """
        流式处理Agent请求
        
        Args:
            message: 用户消息
            chat_history: 对话历史（可选）
            
        Yields:
            流式响应块，包含内容和元数据
        """
        try:
            # 工具识别
            tool_matches = self.router.analyze_user_intent(message)
            high_confidence_matches = [m for m in tool_matches if m.confidence > 0.1]
            tool_detected = len(high_confidence_matches) > 0
            
            # 发送初始状态
            yield {
                "chunk": "",
                "finished": False,
                "tool_detected": tool_detected,
                "tool_matches": [m.__dict__ for m in tool_matches[:3]],  # 只发送前3个匹配结果
                "stage": "initial"
            }
            
            if tool_detected and self.mcp_server:
                # 执行工具调用
                yield {
                    "chunk": "🔍 正在分析您的请求...",
                    "finished": False,
                    "stage": "tool_analysis"
                }
                
                executor = ToolExecutor(self.mcp_server, self.provider, self.model)
                execution_result = await executor.execute_tool_chain(
                    user_input=message,
                    tools_to_use=[m.tool_name for m in high_confidence_matches],
                    max_iterations=3
                )
                
                # 发送工具执行状态
                yield {
                    "chunk": f"⚙️ 已执行 {len(execution_result.get('tools_used', []))} 个工具",
                    "finished": False,
                    "used_tools": execution_result.get("tools_used", []),
                    "stage": "tool_execution"
                }
                
                # 如果工具执行成功，生成基于结果的自然语言响应
                if execution_result["success"] and "collected_tool_results" in execution_result:
                    llm_prompt = executor.generate_llm_prompt(
                        message,
                        execution_result["collected_tool_results"]
                    )
                    
                    # 流式生成最终响应
                    async for chunk in self._stream_generate_response(llm_prompt):
                        yield {
                            "chunk": chunk,
                            "finished": False,
                            "stage": "final_response"
                        }
                else:
                    # 工具执行失败，提供默认响应
                    default_response = execution_result.get("final_response", "工具执行完成")
                    yield {
                        "chunk": default_response,
                        "finished": False,
                        "stage": "fallback_response"
                    }
            else:
                # 无工具需求或MCP不可用，直接生成响应
                yield {
                    "chunk": "💭 正在思考您的问题...",
                    "finished": False,
                    "stage": "thinking"
                }
                
                # 构建上下文消息
                messages = []
                if chat_history:
                    messages.extend(chat_history)
                
                messages.append({"role": "user", "content": message})
                
                # 流式生成响应
                async for chunk in self._stream_generate_response(messages):
                    yield {
                        "chunk": chunk,
                        "finished": False,
                        "stage": "direct_response"
                    }
            
            # 发送结束标记
            yield {
                "chunk": "",
                "finished": True,
                "stage": "completed"
            }
            
        except Exception as e:
            logger.error(f"Agent流式处理失败: {e}", exc_info=True)
            yield {
                "chunk": f"❌ 处理过程中出现错误: {str(e)}",
                "finished": True,
                "stage": "error"
            }
    
    async def _stream_generate_response(self, messages) -> AsyncGenerator[str, None]:
        """
        流式生成LLM响应
        
        Args:
            messages: 消息列表
            
        Yields:
            响应内容块
        """
        try:
            async for chunk in self.lite_llm.acompletion_stream(
                messages=messages,
                provider=self.provider,
                model=self.model
            ):
                if chunk:  # 只yield非空内容
                    yield chunk
                    
        except Exception as e:
            logger.error(f"流式生成响应失败: {e}")
            yield f"生成响应时出错: {str(e)}"


class AgentStreamProcessor:
    """Agent流式处理器 - 用于API端点"""
    
    @staticmethod
    async def process_agent_request(agent: StreamableAgent, 
                                  message: str,
                                  chat_history: Optional[List[Dict]] = None) -> AsyncGenerator[str, None]:
        """
        处理Agent流式请求并格式化为SSE格式
        
        Args:
            agent: StreamableAgent实例
            message: 用户消息
            chat_history: 对话历史
            
        Yields:
            SSE格式的响应数据
        """
        # 避免循环导入，在函数内部导入
        from models.schemas import AgentStreamChunk
        
        try:
            async for response_data in agent.process_stream(message, chat_history):
                # 创建响应块
                chunk = AgentStreamChunk(
                    chunk=response_data.get("chunk", ""),
                    finished=response_data.get("finished", False),
                    message=message,
                    provider=agent.provider,
                    model=agent.model,
                    used_tools=response_data.get("used_tools"),
                    tool_detected=response_data.get("tool_detected", False)
                )
                
                # 转换为SSE格式
                yield f"data: {chunk.model_dump_json()}\n\n"
                
        except Exception as e:
            logger.error(f"Agent流式处理器错误: {e}")
            error_chunk = AgentStreamChunk(
                chunk=f"处理错误: {str(e)}",
                finished=True,
                message=message,
                provider=agent.provider,
                model=agent.model
            )
            yield f"data: {error_chunk.model_dump_json()}\n\n"