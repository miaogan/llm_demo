"""
工作流流式处理模块
为工作流接口提供流式响应支持
"""

import asyncio
import logging
import json
from typing import Dict, List, Any, Optional, AsyncGenerator
from service.litellm_wrapper import get_lite_llm_wrapper

logger = logging.getLogger(__name__)


class StreamableWorkflow:
    """支持流式的工作流类"""
    
    def __init__(self, provider=None, model=None):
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
    
    async def process_stream(self, input_text: str) -> AsyncGenerator[Dict[str, Any], None]:
        """
        流式处理工作流请求
        
        Args:
            input_text: 输入文本
            
        Yields:
            流式响应块，包含内容和状态信息
        """
        try:
            # 发送初始状态
            yield {
                "chunk": "📝 开始处理您的请求...",
                "finished": False,
                "task_status": "started",
                "stage": "initial"
            }
            
            # 第一步：输入处理和分析
            yield {
                "chunk": "🔍 正在分析您的请求...",
                "finished": False,
                "task_status": "analyzing",
                "stage": "analysis"
            }
            
            analysis_result = await self._analyze_input(input_text)
            
            yield {
                "chunk": f"📊 分析完成 - 类型: {analysis_result.get('request_type', '未知')}, 复杂度: {analysis_result.get('complexity', '中等')}",
                "finished": False,
                "task_status": "analyzed",
                "analysis_result": analysis_result,
                "stage": "analysis_complete"
            }
            
            # 第二步：任务处理
            yield {
                "chunk": "⚙️ 开始执行任务处理...",
                "finished": False,
                "task_status": "processing",
                "stage": "processing"
            }
            
            processing_result = await self._process_task(input_text, analysis_result)
            
            yield {
                "chunk": "✅ 任务处理完成",
                "finished": False,
                "task_status": "processed",
                "stage": "processing_complete"
            }
            
            # 第三步：生成最终响应
            yield {
                "chunk": "📄 正在生成最终响应...",
                "finished": False,
                "task_status": "generating",
                "stage": "response_generation"
            }
            
            # 流式生成最终响应
            final_prompt = self._build_final_response_prompt(input_text, analysis_result, processing_result)
            full_response = ""
            
            async for chunk in self._stream_generate_response(final_prompt):
                full_response += chunk
                yield {
                    "chunk": chunk,
                    "finished": False,
                    "task_status": "generating",
                    "stage": "final_response"
                }
            
            # 发送结束标记
            yield {
                "chunk": "",
                "finished": True,
                "task_status": "completed",
                "final_response": full_response,
                "analysis_result": analysis_result,
                "stage": "completed"
            }
            
        except Exception as e:
            logger.error(f"工作流流式处理失败: {e}", exc_info=True)
            yield {
                "chunk": f"❌ 处理过程中出现错误: {str(e)}",
                "finished": True,
                "task_status": "error",
                "stage": "error"
            }
    
    async def _analyze_input(self, input_text: str) -> Dict[str, Any]:
        """分析输入文本"""
        analysis_prompt = f"""
        请分析以下用户请求，并提供结构化分析：
        
        用户请求: "{input_text}"
        
        请按照以下格式回复JSON：
        {{
            "request_type": "请求类型（如：咨询、计算、创作等）",
            "complexity": "复杂度（简单/中等/复杂）",
            "required_steps": ["步骤1", "步骤2", "步骤3"],
            "estimated_time": "预估处理时间",
            "confidence": "分析置信度（0-100）"
        }}
        """
        
        messages = [{"role": "user", "content": analysis_prompt}]
        
        try:
            response = self.lite_llm.completion(
                messages=messages,
                provider=self.provider,
                model=self.model
            )
            
            # 提取内容
            if hasattr(response, 'choices') and response.choices:
                content = response.choices[0].message.content
            elif isinstance(response, dict) and 'choices' in response:
                content = response['choices'][0]['message']['content']
            else:
                content = str(response)
            
            # 解析JSON
            try:
                return json.loads(content)
            except:
                return {
                    "request_type": "通用请求",
                    "complexity": "中等",
                    "required_steps": ["理解需求", "处理请求", "生成回复"],
                    "estimated_time": "几分钟",
                    "confidence": "80"
                }
                
        except Exception as e:
            logger.error(f"输入分析失败: {e}")
            return {
                "request_type": "通用请求",
                "complexity": "中等",
                "required_steps": ["基础处理"],
                "estimated_time": "短时间",
                "confidence": "70"
            }
    
    async def _process_task(self, input_text: str, analysis_result: Dict[str, Any]) -> str:
        """处理任务"""
        processing_prompt = f"""
        基于以下分析结果处理用户请求：
        
        分析结果: {analysis_result}
        用户原始请求: "{input_text}"
        
        请执行具体的处理任务并提供详细的结果说明。
        """
        
        messages = [{"role": "user", "content": processing_prompt}]
        
        try:
            response = self.lite_llm.completion(
                messages=messages,
                provider=self.provider,
                model=self.model
            )
            
            # 提取内容
            if hasattr(response, 'choices') and response.choices:
                return response.choices[0].message.content
            elif isinstance(response, dict) and 'choices' in response:
                return response['choices'][0]['message']['content']
            else:
                return str(response)
                
        except Exception as e:
            logger.error(f"任务处理失败: {e}")
            return "任务处理完成"
    
    def _build_final_response_prompt(self, input_text: str, analysis_result: Dict[str, Any], processing_result: str) -> List[Dict[str, str]]:
        """构建最终响应提示"""
        return [
            {"role": "system", "content": "你是一个专业的AI助手，请基于提供的信息生成专业、友好的最终回复。"},
            {"role": "user", "content": f"""
            请基于以下信息生成最终回复：
            
            原始请求: "{input_text}"
            分析结果: {analysis_result}
            处理结果: {processing_result}
            
            回复应该包括：
            1. 对用户请求的直接回应
            2. 相关的补充信息
            3. 如果适用，提供下一步建议
            
            保持回复简洁明了，专业友好。
            """}
        ]
    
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


class WorkflowStreamProcessor:
    """工作流流式处理器 - 用于API端点"""
    
    @staticmethod
    async def process_workflow_request(workflow: StreamableWorkflow, 
                                     input_text: str,
                                     thread_id: str = "default") -> AsyncGenerator[str, None]:
        """
        处理工作流流式请求并格式化为SSE格式
        
        Args:
            workflow: StreamableWorkflow实例
            input_text: 输入文本
            thread_id: 线程ID
            
        Yields:
            SSE格式的响应数据
        """
        # 避免循环导入，在函数内部导入
        from models.schemas import WorkflowStreamChunk
        
        try:
            async for response_data in workflow.process_stream(input_text):
                # 创建响应块
                chunk = WorkflowStreamChunk(
                    chunk=response_data.get("chunk", ""),
                    finished=response_data.get("finished", False),
                    input_text=input_text,
                    thread_id=thread_id,
                    provider=workflow.provider,
                    model=workflow.model,
                    task_status=response_data.get("task_status", "processing")
                )
                
                # 转换为SSE格式
                yield f"data: {chunk.model_dump_json()}\n\n"
                
        except Exception as e:
            logger.error(f"工作流流式处理器错误: {e}")
            error_chunk = WorkflowStreamChunk(
                chunk=f"处理错误: {str(e)}",
                finished=True,
                input_text=input_text,
                thread_id=thread_id,
                provider=workflow.provider,
                model=workflow.model,
                task_status="error"
            )
            yield f"data: {error_chunk.model_dump_json()}\n\n"
