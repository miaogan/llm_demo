"""
Agent工具调用核心模块
实现智能工具识别、路由和调用逻辑
"""

import logging
import re
from dataclasses import dataclass
from enum import Enum
from typing import Dict, List, Any

logger = logging.getLogger(__name__)


class ToolCategory(Enum):
    """工具分类枚举"""
    WEATHER = "weather"
    CALCULATION = "calculation" 
    SEARCH = "search"
    FILE_OPERATION = "file"
    SYSTEM_INFO = "system"
    GENERAL = "general"


@dataclass
class ToolMatchResult:
    """工具匹配结果"""
    tool_name: str
    confidence: float  # 匹配置信度 0-1
    category: ToolCategory
    required_params: Dict[str, Any]
    explanation: str


class ToolRouter:
    """工具路由器 - 根据用户输入智能识别和路由到合适的工具"""
    
    def __init__(self):
        # 工具关键词映射
        self.tool_keywords = {
            ToolCategory.WEATHER: {
                "keywords": ["天气", "气温", "降水", "风力", "湿度", "forecast", "weather", "temperature"],
                "tools": ["get_weather", "get_current_weather", "weather_forecast"],
                "params_template": {"location": "", "date": ""}
            },
            ToolCategory.CALCULATION: {
                "keywords": ["计算", "数学", "公式", "方程", "calculate", "math", "formula"],
                "tools": ["calculator", "math_solver", "compute_expression"],
                "params_template": {"expression": ""}
            },
            ToolCategory.SEARCH: {
                "keywords": ["搜索", "查找", "查询", "search", "find", "lookup"],
                "tools": ["web_search", "database_query", "knowledge_search"],
                "params_template": {"query": "", "limit": 10}
            },
            ToolCategory.FILE_OPERATION: {
                "keywords": ["文件", "读取", "写入", "删除", "file", "read", "write", "delete"],
                "tools": ["read_file", "write_file", "list_files", "delete_file"],
                "params_template": {"path": "", "content": ""}
            },
            ToolCategory.SYSTEM_INFO: {
                "keywords": ["系统", "时间", "日期", "内存", "cpu", "system", "time", "date"],
                "tools": ["get_system_info", "get_current_time", "check_resources"],
                "params_template": {}
            }
        }
    
    def analyze_user_intent(self, user_input: str) -> List[ToolMatchResult]:
        """
        分析用户意图并匹配可能的工具
        
        Args:
            user_input: 用户输入
            
        Returns:
            工具匹配结果列表，按置信度排序
        """
        results = []
        user_input_lower = user_input.lower()
        
        # 遍历所有工具类别
        for category, config in self.tool_keywords.items():
            # 计算关键词匹配度
            matched_keywords = []
            for keyword in config["keywords"]:
                if keyword.lower() in user_input_lower:
                    matched_keywords.append(keyword)
            
            if matched_keywords:
                # 计算基础置信度
                base_confidence = min(len(matched_keywords) / len(config["keywords"]), 1.0)
                
                # 根据上下文调整置信度
                adjusted_confidence = self._adjust_confidence_by_context(
                    user_input, category, base_confidence
                )
                
                # 提取参数
                params = self._extract_parameters(user_input, category)
                
                result = ToolMatchResult(
                    tool_name=config["tools"][0],  # 默认使用第一个工具
                    confidence=adjusted_confidence,
                    category=category,
                    required_params=params,
                    explanation=f"匹配到{category.value}相关关键词: {', '.join(matched_keywords)}"
                )
                results.append(result)
        
        # 按置信度降序排列
        results.sort(key=lambda x: x.confidence, reverse=True)
        return results
    
    def _adjust_confidence_by_context(self, user_input: str, category: ToolCategory, base_confidence: float) -> float:
        """根据上下文调整置信度"""
        adjustments = 0.0
        
        # 天气相关上下文增强
        if category == ToolCategory.WEATHER:
            weather_contexts = ["今天", "明天", "后天", "周末", "下周"]
            if any(ctx in user_input for ctx in weather_contexts):
                adjustments += 0.1
        
        # 计算相关上下文增强
        elif category == ToolCategory.CALCULATION:
            calc_indicators = ["等于", "结果", "答案", "solve", "equals"]
            if any(ind in user_input for ind in calc_indicators):
                adjustments += 0.15
                
        # 搜索相关上下文增强  
        elif category == ToolCategory.SEARCH:
            search_indicators = ["我想知道", "请查找", "搜索一下", "想知道"]
            if any(ind in user_input for ind in search_indicators):
                adjustments += 0.1
        
        return min(base_confidence + adjustments, 1.0)
    
    def _extract_parameters(self, user_input: str, category: ToolCategory) -> Dict[str, Any]:
        """从用户输入中提取工具参数"""
        params = {}
        
        if category == ToolCategory.WEATHER:
            # 提取地点
            locations = self._extract_locations(user_input)
            if locations:
                params["location"] = locations[0]
            
            # 提取日期
            dates = self._extract_dates(user_input)
            if dates:
                params["date"] = dates[0]
                
        elif category == ToolCategory.CALCULATION:
            # 提取数学表达式
            expressions = self._extract_math_expressions(user_input)
            if expressions:
                params["expression"] = expressions[0]
                
        elif category == ToolCategory.SEARCH:
            # 提取搜索关键词
            params["query"] = user_input.replace("搜索", "").replace("查找", "").strip()
            
        return params
    
    def _extract_locations(self, text: str) -> List[str]:
        """提取地点信息"""
        # 简单的地点提取规则
        locations = []
        city_patterns = [
            r'北京|上海|广州|深圳|杭州|南京|成都|武汉|西安|重庆',
            r'[A-Za-z]+\s*[A-Za-z]*'  # 英文城市名
        ]
        
        for pattern in city_patterns:
            matches = re.findall(pattern, text)
            locations.extend(matches)
            
        return list(set(locations))  # 去重
    
    def _extract_dates(self, text: str) -> List[str]:
        """提取日期信息"""
        dates = []
        date_patterns = [
            r'今天|明天|后天|昨天|前天',
            r'\d{4}年\d{1,2}月\d{1,2}日',
            r'\d{1,2}月\d{1,2}日',
            r'(?:周一|周二|周三|周四|周五|周六|周日)'
        ]
        
        for pattern in date_patterns:
            matches = re.findall(pattern, text)
            dates.extend(matches)
            
        return list(set(dates))
    
    def _extract_math_expressions(self, text: str) -> List[str]:
        """提取数学表达式"""
        # 简单的数学表达式提取
        expressions = []
        
        # 匹配基本的数学运算
        math_pattern = r'[\d\s\+\-\*\/\(\)\.]+[=\?]?'
        matches = re.findall(math_pattern, text)
        
        # 过滤掉太短或不合理的表达式
        for match in matches:
            expr = match.strip()
            if len(expr) > 2 and any(op in expr for op in ['+', '-', '*', '/', '=']):
                expressions.append(expr)
                
        return expressions


class ToolExecutor:
    """工具执行器 - 负责实际调用工具并处理结果"""
    
    def __init__(self, mcp_server, llm_provider="zhipu", model=None):
        self.mcp_server = mcp_server
        self.llm_provider = llm_provider
        self.model = model
        self.logger = logging.getLogger(__name__)
    
    async def execute_tool_chain(self, user_input: str, tools_to_use: List[str], 
                               max_iterations: int = 3) -> Dict[str, Any]:
        """
        执行工具链
        
        Args:
            user_input: 用户原始输入
            tools_to_use: 要使用的工具列表
            max_iterations: 最大迭代次数
            
        Returns:
            执行结果字典
        """
        results = {
            "original_input": user_input,
            "tools_used": [],
            "iterations": 0,
            "final_response": "",
            "intermediate_results": [],
            "success": False,
            "errors": []
        }
        
        current_input = user_input
        iteration = 0
        
        try:
            while iteration < max_iterations:
                iteration += 1
                results["iterations"] = iteration
                
                # 获取可用工具
                available_tools = await self._get_available_tools()
                
                # 识别需要使用的工具
                if tools_to_use:
                    # 使用指定的工具
                    tools_to_execute = [tool for tool in tools_to_use 
                                      if tool in [t["name"] for t in available_tools]]
                else:
                    # 自动识别工具
                    router = ToolRouter()
                    matches = router.analyze_user_intent(current_input)
                    tools_to_execute = [match.tool_name for match in matches 
                                      if match.confidence > 0.3][:2]  # 最多使用2个工具
                
                if not tools_to_execute:
                    # 没有找到合适的工具，直接返回
                    results["final_response"] = f"无法识别您想要执行的具体操作，请提供更多详细信息。"
                    break
                
                # 执行工具
                tool_results = []
                for tool_name in tools_to_execute:
                    try:
                        # 准备参数
                        params = self._prepare_tool_parameters(tool_name, current_input)
                        
                        # 调用工具
                        tool_result = await self.mcp_server.call_tool(tool_name, params)
                        
                        tool_results.append({
                            "tool_name": tool_name,
                            "parameters": params,
                            "result": tool_result,
                            "success": True
                        })
                        
                        results["tools_used"].append({
                            "name": tool_name,
                            "parameters": params,
                            "result": str(tool_result)[:200]  # 限制长度
                        })
                        
                    except Exception as e:
                        error_msg = f"调用工具 {tool_name} 失败: {str(e)}"
                        self.logger.error(error_msg)
                        results["errors"].append(error_msg)
                        
                        tool_results.append({
                            "tool_name": tool_name,
                            "parameters": {},
                            "result": None,
                            "success": False,
                            "error": str(e)
                        })
                
                results["intermediate_results"].append(tool_results)
                
                # 检查是否有成功的工具调用
                successful_tools = [tr for tr in tool_results if tr["success"]]
                if successful_tools:
                    # 收集工具执行结果，等待后续由大模型处理
                    results["collected_tool_results"] = tool_results
                    
                    # 如果这是最后一次迭代或没有更多工具需要执行
                    if iteration >= max_iterations or not self._need_more_tools(current_input):
                        results["success"] = True
                        break
                else:
                    # 所有工具调用都失败
                    results["final_response"] = "抱歉，无法执行您请求的操作。"
                    break
                    
        except Exception as e:
            self.logger.error(f"工具执行过程中发生错误: {e}")
            results["errors"].append(str(e))
            results["final_response"] = f"执行过程中发生错误: {str(e)}"
        
        return results
    
    async def _get_available_tools(self) -> List[Dict[str, Any]]:
        """获取可用工具列表"""
        try:
            if self.mcp_server:
                return await self.mcp_server.list_tools()
            return []
        except Exception as e:
            self.logger.error(f"获取工具列表失败: {e}")
            return []
    
    def _prepare_tool_parameters(self, tool_name: str, user_input: str) -> Dict[str, Any]:
        """准备工具参数"""
        # 这里可以根据具体工具需求进行参数提取和处理
        router = ToolRouter()
        matches = router.analyze_user_intent(user_input)
        
        for match in matches:
            if match.tool_name == tool_name:
                return match.required_params
        
        # 默认参数处理
        return {"input": user_input}
    
    def _need_more_tools(self, current_input: str) -> bool:
        """判断是否需要更多工具"""
        # 简单的判断逻辑
        need_more_indicators = ["继续", "然后", "接下来", "还", "再"]
        return any(indicator in current_input for indicator in need_more_indicators)
    
    def generate_llm_prompt(self, user_input: str, tool_results: List[Dict]) -> str:
        """生成发送给大模型的提示词，包含工具执行结果"""
        prompt_parts = [
            f"用户请求：{user_input}\n",
            "我已经为您执行了以下工具操作：\n"
        ]
        
        # 添加工具执行详情
        for i, result in enumerate(tool_results, 1):
            if result["success"]:
                prompt_parts.append(
                    f"{i}. 工具名称：{result['tool_name']}\n"
                    f"   参数：{result['parameters']}\n"
                    f"   执行结果：{result['result']}\n"
                )
            else:
                prompt_parts.append(
                    f"{i}. 工具名称：{result['tool_name']}\n"
                    f"   执行失败：{result.get('error', '未知错误')}\n"
                )
        
        prompt_parts.append(
            "\n请基于以上工具执行结果，用自然友好的语言回答用户的原始请求。"
            "如果工具执行失败，请诚恳地说明情况并提供可能的解决方案或建议。"
        )
        
        return "".join(prompt_parts)


# 工具执行结果格式化器
class ResultFormatter:
    """结果格式化器"""
    
    @staticmethod
    def format_tool_execution_result(execution_result: Dict[str, Any]) -> str:
        """格式化工具执行结果"""
        if not execution_result["success"]:
            return f"执行失败: {'; '.join(execution_result['errors'])}"
        
        response_parts = []
        
        # 添加工具使用信息
        if execution_result["tools_used"]:
            tools_info = "使用的工具: " + ", ".join([
                f"{tool['name']}" for tool in execution_result["tools_used"]
            ])
            response_parts.append(tools_info)
        
        # 添加最终响应
        response_parts.append(execution_result["final_response"])
        
        # 添加迭代信息
        if execution_result["iterations"] > 1:
            response_parts.append(f"(经过 {execution_result['iterations']} 轮处理)")
        
        return "\n".join(response_parts)
    
    @staticmethod
    def format_error_result(error_message: str) -> str:
        """格式化错误结果"""
        return f"抱歉，处理您的请求时遇到问题: {error_message}"