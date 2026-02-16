"""工作流相关路由"""

from fastapi import APIRouter, HTTPException, status
from fastapi.responses import StreamingResponse

from service.workflow_service import WorkflowService
from models.schemas import WorkflowRequest, WorkflowResponse
from models.config import ConfigManager

router = APIRouter(prefix="/workflow", tags=["Workflow"])

# 创建工作流服务实例
workflow_service = WorkflowService()


def validate_provider(provider: str):
    """验证提供商是否有效且已启用"""
    if not ConfigManager.validate_provider(provider):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"不支持的提供商 '{provider}' 或该提供商未正确配置"
        )
    return provider


@router.post("", response_model=WorkflowResponse)
async def workflow_endpoint(request: WorkflowRequest):
    """
    工作流执行接口
    
    - **input_text**: 输入文本
    - **thread_id**: 线程ID
    - **provider**: AI提供商
    - **model**: 具体模型名称
    - **stream**: 是否启用流式响应
    """
    try:
        validate_provider(request.provider)
        
        if request.stream:
            # 流式响应
            return StreamingResponse(
                workflow_service.stream_workflow_response(request),
                media_type="text/event-stream"
            )
        else:
            # 普通响应
            return await workflow_service.process_workflow(request)
            
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"工作流处理失败: {str(e)}"
        )