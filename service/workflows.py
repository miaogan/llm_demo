"""
简单的LangGraph Workflow示例
展示如何构建基本的工作流和状态管理
"""

import asyncio
import os
from typing import Annotated, Dict, Any

from dotenv import load_dotenv
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from typing_extensions import TypedDict

# 导入LiteLLM包装器
from service.litellm_wrapper import get_lite_llm_wrapper


class WorkflowState(TypedDict):
    """工作流状态定义"""
    messages: Annotated[list, add_messages]  # 消息历史
    user_input: str  # 当前用户输入
    analysis_result: Dict[str, Any]  # 分析结果
    task_status: str  # 任务状态
    final_response: str  # 最终响应


class SimpleWorkflow:
    """简单的LangGraph工作流（LiteLLM版本）"""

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

        # 构建工作流图
        self.workflow = self._build_workflow()

        # 设置内存检查点
        self.memory = MemorySaver()

        # 编译工作流
        self.app = self.workflow.compile(checkpointer=self.memory)

    def _build_workflow(self) -> StateGraph:
        """构建工作流图"""
        workflow = StateGraph(WorkflowState)

        # 添加节点
        workflow.add_node("input_handler", self.handle_input)
        workflow.add_node("analyzer", self.analyze_input)
        workflow.add_node("processor", self.process_task)
        workflow.add_node("responder", self.generate_response)

        # 设置边（流程控制）
        workflow.add_edge(START, "input_handler")
        workflow.add_edge("input_handler", "analyzer")
        workflow.add_edge("analyzer", "processor")
        workflow.add_edge("processor", "responder")
        workflow.add_edge("responder", END)

        return workflow

    def handle_input(self, state: WorkflowState) -> WorkflowState:
        """处理输入节点"""
        print("📝 处理用户输入...")

        user_input = state.get("user_input", "")
        messages = state.get("messages", [])

        # 添加系统提示
        system_message = SystemMessage(content="""
        你是一个智能工作流助手。你的任务是：
        1. 理解用户的请求
        2. 将请求分解为可执行的任务
        3. 提供清晰的分析结果
        """)

        if not messages or not isinstance(messages[0], SystemMessage):
            messages.insert(0, system_message)

        # 添加用户消息
        if user_input:
            messages.append(HumanMessage(content=user_input))

        return {
            "messages": messages,
            "task_status": "input_received"
        }

    def analyze_input(self, state: WorkflowState) -> WorkflowState:
        """分析输入节点"""
        print("🔍 分析用户请求...")

        user_input = state.get("user_input", "")
        messages = state.get("messages", []).copy()

        # 构建分析提示
        analysis_prompt = f"""
        请分析以下用户请求，并提供结构化分析：
        
        用户请求: "{user_input}"
        
        请按照以下格式回复JSON：
        {{
            "request_type": "请求类型（如：咨询、计算、创作等）",
            "complexity": "复杂度（简单/中等/复杂）",
            "required_steps": ["步骤1", "步骤2", "步骤3"],
            "estimated_time": "预估处理时间",
            "confidence": "分析置信度（0-100）"
        }}
        """

        messages.append(HumanMessage(content=analysis_prompt))

        # 使用LiteLLM调用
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
        except Exception as e:
            logger.error(f"LLM调用失败: {e}")
            content = "分析失败，请稍后重试"

        # 解析分析结果
        try:
            import json
            analysis_result = json.loads(content)
        except:
            # 如果解析失败，创建默认分析结果
            analysis_result = {
                "request_type": "通用请求",
                "complexity": "中等",
                "required_steps": ["理解需求", "处理请求", "生成回复"],
                "estimated_time": "几分钟",
                "confidence": "80"
            }

        print(f"分析结果: {analysis_result}")

        return {
            "messages": messages,
            "analysis_result": analysis_result,
            "task_status": "analyzed"
        }

    def process_task(self, state: WorkflowState) -> WorkflowState:
        """处理任务节点"""
        print("⚙️ 执行任务处理...")

        analysis_result = state.get("analysis_result", {})
        user_input = state.get("user_input", "")
        messages = state.get("messages", []).copy()

        # 根据分析结果执行相应处理
        request_type = analysis_result.get("request_type", "通用请求")

        processing_prompt = f"""
        基于以下分析结果处理用户请求：
        
        分析结果: {analysis_result}
        用户原始请求: "{user_input}"
        
        请执行具体的处理任务并提供详细的结果。
        """

        messages.append(HumanMessage(content=processing_prompt))

        # 使用LiteLLM调用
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
        except Exception as e:
            logger.error(f"LLM调用失败: {e}")
            content = "任务处理失败，请稍后重试"

        # 更新消息历史
        messages.append(AIMessage(content=content))

        print(f"任务处理完成")

        return {
            "messages": messages,
            "task_status": "processed"
        }

    def generate_response(self, state: WorkflowState) -> WorkflowState:
        """生成最终响应节点"""
        print("📄 生成最终响应...")

        messages = state.get("messages", []).copy()
        analysis_result = state.get("analysis_result", {})

        # 构建最终响应提示
        final_prompt = f"""
        请基于以上对话历史和分析结果，生成一个专业、友好的最终回复。
        
        回复应该包括：
        1. 对用户请求的直接回应
        2. 相关的补充信息
        3. 如果适用，提供下一步建议
        
        保持回复简洁明了。
        """

        messages.append(HumanMessage(content=final_prompt))

        # 使用LiteLLM调用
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
        except Exception as e:
            logger.error(f"LLM调用失败: {e}")
            content = "生成回复失败，请稍后重试"

        print("✅ 工作流执行完成")

        return {
            "messages": messages,
            "final_response": content,
            "task_status": "completed"
        }

    async def run(self, user_input: str, thread_id: str = "default") -> Dict[str, Any]:
        """
        运行工作流
        
        Args:
            user_input: 用户输入
            thread_id: 线程ID，用于状态跟踪
            
        Returns:
            工作流执行结果
        """
        # 配置线程
        config = {"configurable": {"thread_id": thread_id}}

        # 初始状态
        initial_state = {
            "user_input": user_input,
            "messages": [],
            "analysis_result": {},
            "task_status": "started",
            "final_response": ""
        }

        # 执行工作流
        final_state = await self.app.ainvoke(initial_state, config)

        return {
            "final_response": final_state["final_response"],
            "analysis_result": final_state["analysis_result"],
            "task_status": final_state["task_status"],
            "messages_count": len(final_state["messages"])
        }


class MultiStepWorkflow(SimpleWorkflow):
    """多步骤工作流示例 - 展示条件分支"""

    def __init__(self, provider="ollama", model=None):
        super().__init__(provider=provider, model=model)

    def _build_workflow(self) -> StateGraph:
        """构建带条件分支的工作流"""
        workflow = StateGraph(WorkflowState)

        # 添加节点
        workflow.add_node("input_handler", self.handle_input)
        workflow.add_node("classifier", self.classify_request)
        workflow.add_node("simple_processor", self.simple_process)
        workflow.add_node("complex_processor", self.complex_process)
        workflow.add_node("responder", self.generate_response)

        # 设置边
        workflow.add_edge(START, "input_handler")
        workflow.add_edge("input_handler", "classifier")

        # 条件边 - 根据复杂度选择处理器
        workflow.add_conditional_edges(
            "classifier",
            self.route_based_on_complexity,
            {
                "simple": "simple_processor",
                "complex": "complex_processor"
            }
        )

        # 连接到最终响应
        workflow.add_edge("simple_processor", "responder")
        workflow.add_edge("complex_processor", "responder")
        workflow.add_edge("responder", END)

        return workflow

    def classify_request(self, state: WorkflowState) -> WorkflowState:
        """分类请求节点"""
        print("🏷️ 分类请求...")

        user_input = state.get("user_input", "")
        messages = state.get("messages", []).copy()

        # 简单分类逻辑
        if any(word in user_input.lower() for word in ["简单", "quick", "fast", "hello", "hi"]):
            complexity = "simple"
        else:
            complexity = "complex"

        classification = {
            "complexity": complexity,
            "category": "general"
        }

        print(f"分类结果: {classification}")

        return {
            "messages": messages,
            "analysis_result": classification,
            "task_status": "classified"
        }

    def route_based_on_complexity(self, state: WorkflowState) -> str:
        """根据复杂度路由"""
        analysis_result = state.get("analysis_result", {})
        complexity = analysis_result.get("complexity", "simple")
        return complexity

    def simple_process(self, state: WorkflowState) -> WorkflowState:
        """简单处理节点"""
        print("⚡ 执行简单处理...")

        user_input = state.get("user_input", "")
        messages = state.get("messages", []).copy()

        # 简单处理逻辑
        simple_response = f"已快速处理您的请求: {user_input[:50]}..."
        messages.append(AIMessage(content=simple_response))

        return {
            "messages": messages,
            "task_status": "simple_processed"
        }

    def complex_process(self, state: WorkflowState) -> WorkflowState:
        """复杂处理节点"""
        print("🧠 执行复杂处理...")

        user_input = state.get("user_input", "")
        messages = state.get("messages", []).copy()

        # 复杂处理逻辑
        complex_response = f"已深入分析并处理您的复杂请求: {user_input}"
        messages.append(AIMessage(content=complex_response))

        return {
            "messages": messages,
            "task_status": "complex_processed"
        }


async def demo_simple_workflow():
    """演示简单工作流"""
    print("=== 简单工作流演示 ===\n")

    workflow = SimpleWorkflow()

    test_inputs = [
        "帮我解释一下Python的装饰器是什么？",
        "计算圆周率到小数点后10位",
        "写一个简单的问候语"
    ]

    for i, user_input in enumerate(test_inputs, 1):
        print(f"\n{'=' * 50}")
        print(f"测试 {i}: {user_input}")
        print('=' * 50)

        result = await workflow.run(user_input, f"test_{i}")

        print(f"\n📊 结果摘要:")
        print(f"   状态: {result['task_status']}")
        print(f"   消息数: {result['messages_count']}")
        print(f"   分析: {result['analysis_result'].get('request_type', 'N/A')}")
        print(f"\n📝 最终回复:")
        print(result['final_response'])


async def demo_multi_step_workflow():
    """演示多步骤工作流"""
    print("\n\n=== 多步骤工作流演示 ===\n")

    workflow = MultiStepWorkflow()

    test_inputs = [
        "hello",  # 简单请求
        "请详细分析量子计算的发展前景和技术挑战"  # 复杂请求
    ]

    for i, user_input in enumerate(test_inputs, 1):
        print(f"\n{'=' * 50}")
        print(f"测试 {i}: {user_input}")
        print('=' * 50)

        result = await workflow.run(user_input, f"multi_{i}")

        print(f"\n📊 结果:")
        print(f"   状态: {result['task_status']}")
        print(f"   最终回复: {result['final_response']}")


def run_demos():
    """运行所有演示"""

    async def main():
        await demo_simple_workflow()
        await demo_multi_step_workflow()

    asyncio.run(main())


if __name__ == "__main__":
    run_demos()
