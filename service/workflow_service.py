"""工作流服务"""

import logging
from typing import Dict, Any, Optional, AsyncGenerator

from service.workflows import SimpleWorkflow
from service.workflow_streaming import WorkflowStreamProcessor
from models.schemas import WorkflowRequest, WorkflowResponse, WorkflowStreamChunk
from models.config import ConfigManager

logger = logging.getLogger(__name__)


class WorkflowService:
    """工作流服务类"""
    
    def __init__(self):
        self.workflows: Dict[str, SimpleWorkflow] = {}
    
    def get_or_create_workflow(self, provider: str, model: Optional[str] = None) -> SimpleWorkflow:
        """获取或创建工作流实例"""
        workflow_key = f"{provider}_{model or 'default'}"
        if workflow_key not in self.workflows:
            self.workflows[workflow_key] = SimpleWorkflow(provider=provider, model=model)
        return self.workflows[workflow_key]
    
    async def process_workflow(self, request: WorkflowRequest) -> WorkflowResponse:
        """处理工作流请求"""
        # 处理默认provider
        provider = request.provider or ConfigManager.get_default_provider()
        
        # 验证提供商
        if not ConfigManager.validate_provider(provider):
            raise ValueError(f"不支持的提供商: {provider}")
        
        # 获取工作流实例
        workflow = self.get_or_create_workflow(provider, request.model)
        
        # 执行工作流
        result = await workflow.run(request.input_text, request.thread_id)
        
        return WorkflowResponse(
            input_text=request.input_text,
            thread_id=request.thread_id,
            provider=provider,
            model=request.model or workflow.model,
            final_response=result.get("final_response", ""),
            task_status=result.get("task_status", "completed"),
            analysis_result=result.get("analysis_result", {})
        )
    
    async def stream_workflow_response(self, request: WorkflowRequest) -> AsyncGenerator[str, None]:
        """流式工作流响应"""
        try:
            # 处理默认provider
            provider = request.provider or ConfigManager.get_default_provider()
            
            # 获取工作流实例
            workflow = self.get_or_create_workflow(provider, request.model)
            
            # 使用流式处理器
            async for chunk in WorkflowStreamProcessor.process_workflow_request(
                workflow,
                request.input_text,
                request.thread_id
            ):
                yield chunk
                
        except Exception as e:
            logger.error(f"流式工作流处理失败: {e}")
            error_chunk = WorkflowStreamChunk(
                chunk=f"处理错误: {str(e)}",
                finished=True,
                input_text=request.input_text,
                thread_id=request.thread_id,
                provider=provider,
                model=request.model,
                task_status="error"
            )
            yield f"data: {error_chunk.model_dump_json()}\n\n"