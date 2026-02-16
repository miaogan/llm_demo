# my_mcp_server.py
import logging
from typing import Any, Dict, List

from fastmcp import Client


class MyMCPServer:
    """
    封装 FastMCP 客户端的高层接口，提供健康检查、工具调用等常用功能。
    支持作为异步上下文管理器使用。
    """

    def __init__(self, server_url: str):
        """
        初始化 MCP 服务器客户端。

        :param server_url: MCP服务器URL地址
            - HTTP URL 字符串（如 "https://example.com/mcp"）
            - WebSocket URL 字符串（如 "ws://localhost:3000/mcp"）
        """
        self._client = Client(server_url)
        self._connected = False
        self._logger = logging.getLogger(__name__)

    async def __aenter__(self):
        try:
            await self._client.__aenter__()
            self._connected = True
        except Exception as e:
            self._logger.error(f"Failed to connect to MCP server: {e}")
            raise
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        try:
            await self._client.__aexit__(exc_type, exc_val, exc_tb)
        finally:
            self._connected = False

    def _ensure_connected(self):
        """确保客户端已连接，否则抛出运行时错误。"""
        if not self._connected:
            raise RuntimeError("Not connected. Use 'async with MyMCPServer(...)' to connect.")

    async def health_check(self) -> bool:
        """
        执行健康检查（ping）。
        :return: True 表示服务器可达，否则抛出异常或返回 False。
        """
        self._ensure_connected()
        try:
            await self._client.ping()
            return True
        except TimeoutError:
            self._logger.warning("Health check failed due to timeout.")
            return False
        except Exception as e:
            self._logger.error(f"Health check failed: {e}")
            return False

    async def list_tools(self) -> List[Dict[str, Any]]:
        """
        获取服务器支持的所有工具列表。
        :return: 工具元数据列表，每个工具包含 name, description, input_schema 等。
        """
        self._ensure_connected()
        tools_response = await self._client.list_tools()
        # tools -> list[mcp.types.Tool]
        data = []
        for tool in tools_response:
            # print(f"工具: {tool.name}")
            # print(f"描述: {tool.description}")
            # if tool.inputSchema:
            #     print(f"参数: {tool.inputSchema}")
            # 访问标签和其他元数据
            if hasattr(tool, 'meta') and tool.meta:
                fastmcp_meta = tool.meta.get('_fastmcp', {})
                # print(f"标签: {fastmcp_meta.get('tags', [])}")
            info = {
                "name": tool.name,
                "description": tool.description,
                "input_schema": tool.inputSchema,
                "tags": fastmcp_meta.get('tags', []),
                "meta": fastmcp_meta
            }
            data.append(info)
        return data

    async def call_tool(self, tool_name: str, arguments: Dict[str, Any]) -> Any:
        """
        调用指定工具。

        :param tool_name: 工具名称（如 "get_weather"）
        :param arguments: 工具参数字典
        :return: 工具执行结果（通常是 result.data）
        """
        self._ensure_connected()
        result = await self._client.call_tool(tool_name, arguments)
        return result.data

    async def list_resources(self) -> List[Dict[str, Any]]:
        """可选：列出资源"""
        self._ensure_connected()
        resources = await self._client.list_resources()
        return [r.model_dump() for r in resources]

    async def read_resource(self, uri: str) -> str:
        """可选：读取资源内容"""
        self._ensure_connected()
        contents = await self._client.read_resource(uri)
        return contents[0].text if contents else ""

    async def list_prompts(self) -> List[Dict[str, Any]]:
        """可选：列出提示模板"""
        self._ensure_connected()
        prompts = await self._client.list_prompts()
        data = []
        for prompt in prompts:
            # print(f"提示: {prompt.name}")
            # print(f"描述: {prompt.description}")
            # if prompt.arguments:
            #     print(f"参数: {[arg.name for arg in prompt.arguments]}")
            # 访问标签和其他元数据
            if hasattr(prompt, '_meta') and prompt._meta:
                fastmcp_meta = prompt._meta.get('_fastmcp', {})
                # print(f"标签: {fastmcp_meta.get('tags', [])}")
            info = {
                "name": prompt.name,
                "description": prompt.description,
                "arguments": [arg.name for arg in prompt.arguments],
                "tags": fastmcp_meta.get('tags', []),
                "meta": fastmcp_meta
            }
            data.append(info)
        return data
