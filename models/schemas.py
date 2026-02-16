"""API请求和响应模型定义"""
import os
from typing import Dict, Any, List, Optional

from pydantic import BaseModel


class ChatRequest(BaseModel):
    """聊天请求模型"""
    message: str
    session_id: str = "default"
    provider: Optional[str] = None  # zhipu, dashscope 或 ollama，如不指定则使用默认provider
    model: Optional[str] = None  # 具体模型名称，如不指定则使用默认模型
    stream: bool = False  # 是否启用流式响应


class ChatResponse(BaseModel):
    """聊天响应模型"""
    message: str
    session_id: str
    provider: str
    model: Optional[str] = None  # 实际使用的模型名称
    response: str


class ChatStreamChunk(BaseModel):
    """聊天流式响应块模型"""
    chunk: str
    finished: bool = False
    session_id: str
    provider: str
    model: Optional[str] = None


class AgentRequest(BaseModel):
    """Agent请求模型 - 简化版本"""
    message: str
    provider: Optional[str] = None  # zhipu, dashscope 或 ollama，如不指定则使用默认provider
    model: Optional[str] = None  # 具体模型名称，如不指定则使用默认模型
    chat_history: Optional[list] = None  # 对话历史（可选）
    stream: bool = False  # 是否启用流式响应


class AgentResponse(BaseModel):
    """Agent响应模型"""
    message: str
    provider: str
    model: Optional[str] = None  # 实际使用的模型名称
    response: str
    used_tools: Optional[List[Dict[str, Any]]] = None  # 使用的工具列表
    tool_detected: bool = False  # 是否检测到工具需求
    execution_success: bool = True  # 执行是否成功
    iterations: int = 0  # 实际迭代次数
    tool_matches: Optional[List[Dict[str, Any]]] = None  # 工具匹配结果
    execution_details: Optional[Dict[str, Any]] = None  # 执行详情
    confidence_scores: Optional[Dict[str, float]] = None  # 置信度分数
    warnings: Optional[List[str]] = None  # 警告信息


class AgentStreamChunk(BaseModel):
    """Agent流式响应块模型"""
    chunk: str
    finished: bool = False
    message: str
    provider: str
    model: Optional[str] = None
    used_tools: Optional[List[Dict[str, Any]]] = None
    tool_detected: bool = False


class WorkflowRequest(BaseModel):
    """工作流请求模型"""
    input_text: str
    thread_id: str = "default"
    provider: Optional[str] = None  # zhipu, dashscope 或 ollama，如不指定则使用默认provider
    model: Optional[str] = None  # 具体模型名称，如不指定则使用默认模型
    stream: bool = False  # 是否启用流式响应


class WorkflowResponse(BaseModel):
    """工作流响应模型"""
    input_text: str
    thread_id: str
    provider: str
    model: Optional[str] = None  # 实际使用的模型名称
    final_response: str
    task_status: str
    analysis_result: Dict[str, Any]


class WorkflowStreamChunk(BaseModel):
    """工作流流式响应块模型"""
    chunk: str
    finished: bool = False
    input_text: str
    thread_id: str
    provider: str
    model: Optional[str] = None
    task_status: str = "processing"


class HealthCheck(BaseModel):
    """健康检查响应模型"""
    status: str
    service: str
    version: str


class ToolInfo(BaseModel):
    """工具信息模型"""
    name: str
    description: str
    input_schema: Optional[Dict[str, Any]] = None
    tags: Optional[List[str]] = None
    meta: Optional[Dict[str, Any]] = None


class ToolCallRequest(BaseModel):
    """工具调用请求模型"""
    tool_name: str
    arguments: Dict[str, Any]


class ToolCallResponse(BaseModel):
    """工具调用响应模型"""
    tool_name: str
    arguments: Dict[str, Any]
    result: Any
    success: bool
    error: Optional[str] = None
