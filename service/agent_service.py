"""Agent服务"""

import logging
from typing import AsyncGenerator

from models.config import ConfigManager
from models.schemas import AgentRequest, AgentResponse, AgentStreamChunk
from service.agent_streaming import StreamableAgent, AgentStreamProcessor
from service.agent_tools import ToolRouter, ToolExecutor

logger = logging.getLogger(__name__)


class AgentService:
    """Agent服务类"""
    
    def __init__(self, mcp_server=None, mcp_connected=False):
        self.mcp_server = mcp_server
        self.mcp_connected = mcp_connected
        self.router = ToolRouter()
    
    async def process_agent(self, request: AgentRequest) -> AgentResponse:
        """处理Agent请求"""
        # 处理默认provider
        provider = request.provider or ConfigManager.get_default_provider()
        
        # 验证提供商
        if not ConfigManager.validate_provider(provider):
            raise ValueError(f"不支持的提供商: {provider}")
        
        # 检查MCP连接
        if not self.mcp_connected or self.mcp_server is None:
            # MCP未连接时，回退到普通聊天模式
            from service.litellm_wrapper import get_lite_llm_wrapper
            lite_llm = get_lite_llm_wrapper()
            response = await lite_llm.acompletion(
                messages=[{"role": "user", "content": request.message}],
                provider=provider,
                model=request.model
            )
            
            return AgentResponse(
                message=request.message,
                provider=provider,
                model=request.model,
                response=response,
                used_tools=[],
                tool_detected=False,
                execution_success=True
            )
        
        # 工具识别
        tool_matches = self.router.analyze_user_intent(request.message)
        
        # 检测是否有高置信度的工具需求
        high_confidence_matches = [m for m in tool_matches if m.confidence > 0.1]
        tool_detected = len(high_confidence_matches) > 0
        
        if tool_detected:
            # 执行工具调用
            executor = ToolExecutor(self.mcp_server, provider, request.model)
            execution_result = await executor.execute_tool_chain(
                user_input=request.message,
                tools_to_use=[m.tool_name for m in high_confidence_matches],
                max_iterations=3
            )
            
            # 如果工具执行成功，生成基于工具结果的自然语言响应
            final_response = execution_result.get("final_response", "")
            if execution_result.get("success") and "collected_tool_results" in execution_result:
                # 生成大模型提示词
                llm_prompt = executor.generate_llm_prompt(
                    request.message,
                    execution_result["collected_tool_results"]
                )
                
                # 调用大模型生成自然语言响应
                from service.litellm_wrapper import get_lite_llm_wrapper
                lite_llm = get_lite_llm_wrapper()
                # 使用None作为model参数，让LiteLLM wrapper使用默认模型
                llm_response = await lite_llm.acompletion(
                    messages=[{"role": "user", "content": llm_prompt}],
                    provider=request.provider,
                    model=None
                )
                
                # 提取大模型响应内容
                if hasattr(llm_response, 'choices') and llm_response.choices:
                    final_response = llm_response.choices[0].message.content
                elif isinstance(llm_response, dict) and 'choices' in llm_response:
                    final_response = llm_response['choices'][0]['message']['content']
                else:
                    final_response = str(llm_response)
            
            return AgentResponse(
                message=request.message,
                provider=provider,
                model=request.model,
                response=final_response,
                used_tools=execution_result.get("tools_used", []),
                tool_detected=True,
                execution_success=execution_result.get("success", False),
                iterations=execution_result.get("iterations", 0),
                tool_matches=[m.__dict__ for m in tool_matches[:3]],
                execution_details=execution_result.get("details"),
                confidence_scores={m.tool_name: m.confidence for m in tool_matches},
                warnings=execution_result.get("warnings", [])
            )
        else:
            # 无工具需求，直接生成响应
            from service.litellm_wrapper import get_lite_llm_wrapper
            lite_llm = get_lite_llm_wrapper()
            response = await lite_llm.acompletion(
                messages=[{"role": "user", "content": request.message}],
                provider=provider,
                model=request.model
            )

            return AgentResponse(
                message=request.message,
                provider=provider,
                model=request.model,
                response=response,
                used_tools=[],
                tool_detected=False,
                execution_success=True
            )
    
    async def stream_agent_response(self, request: AgentRequest) -> AsyncGenerator[str, None]:
        """流式Agent响应"""
        try:
            # 处理默认provider
            provider = request.provider or ConfigManager.get_default_provider()
            
            # 创建流式Agent实例
            streamable_agent = StreamableAgent(
                provider=provider,
                model=request.model,
                mcp_server=self.mcp_server if self.mcp_connected else None
            )
            
            async for chunk in AgentStreamProcessor.process_agent_request(
                streamable_agent,
                request.message,
                request.chat_history
            ):
                yield chunk
                
        except Exception as e:
            logger.error(f"流式Agent处理失败: {e}")
            error_chunk = AgentStreamChunk(
                chunk=f"处理错误: {str(e)}",
                finished=True,
                message=request.message,
                provider=provider,
                model=request.model
            )
            yield f"data: {error_chunk.model_dump_json()}\n\n"