"""MCP (Model Context Protocol) 客户端，用于连接 MCP 服务器并使用工具。"""
import json
import logging
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)

try:
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client
    MCP_AVAILABLE = True
except ImportError:
    MCP_AVAILABLE = False
    logger.warning("MCP SDK 未安装，MCP 功能将不可用。请运行: pip install mcp")


class MCPClient:
    """MCP 客户端，用于连接 MCP 服务器并执行工具调用。"""

    def __init__(self, server_command: str, server_args: Optional[List[str]] = None):
        """
        初始化 MCP 客户端。

        Args:
            server_command: MCP 服务器命令（如 "python", "node"）
            server_args: MCP 服务器参数（如脚本路径和参数）
        """
        if not MCP_AVAILABLE:
            raise RuntimeError("MCP SDK 未安装，无法使用 MCP 功能")
        
        self.server_command = server_command
        self.server_args = server_args or []
        self._session: Optional[ClientSession] = None
        self._stdio_context = None
        self._session_context = None
        self._tools: Dict[str, Dict[str, Any]] = {}

    async def connect(self) -> None:
        """连接到 MCP 服务器。"""
        if self._session is not None:
            return
        
        server_params = StdioServerParameters(
            command=self.server_command,
            args=self.server_args
        )
        
        try:
            # 创建 stdio 客户端（保持连接）
            self._stdio_context = stdio_client(server_params)
            read, write = await self._stdio_context.__aenter__()
            
            # 创建会话（保持连接）
            self._session_context = ClientSession(read, write)
            self._session = await self._session_context.__aenter__()
            
            # 初始化连接
            await self._session.initialize()
            
            # 列出可用工具，增加健壮性检查以防返回格式变化
            tools_result = await self._session.list_tools()
            tools_list = getattr(tools_result, "tools", None)
            if not isinstance(tools_list, list):
                logger.warning("MCP 列出工具返回格式异常，未初始化可用工具列表：%r", tools_result)
                self._tools = {}
            else:
                for tool in tools_list:
                    name = getattr(tool, "name", None)
                    if name is None:
                        continue
                    self._tools[str(name)] = {
                        "name": name,
                        "description": getattr(tool, "description", ""),
                        "inputSchema": getattr(tool, "inputSchema", {})
                    }
            logger.info(f"MCP 服务器连接成功，可用工具: {list(self._tools.keys())}")
        except Exception as e:
            logger.error(f"MCP 服务器连接失败: {e}")
            await self.disconnect()
            raise

    async def disconnect(self) -> None:
        """断开 MCP 服务器连接。"""
        try:
            if hasattr(self, '_session_context') and self._session_context:
                await self._session_context.__aexit__(None, None, None)
        except Exception as e:
            logger.error(f"关闭 MCP 会话失败: {e}")
        
        try:
            if hasattr(self, '_stdio_context') and self._stdio_context:
                await self._stdio_context.__aexit__(None, None, None)
        except Exception as e:
            logger.error(f"关闭 MCP stdio 连接失败: {e}")
        
        self._session = None
        self._tools.clear()

    def get_tools(self) -> List[Dict[str, Any]]:
        """获取可用工具列表。"""
        return list(self._tools.values())

    def has_tool(self, tool_name: str) -> bool:
        """检查是否有指定工具。"""
        return tool_name in self._tools

    async def call_tool(self, tool_name: str, arguments: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        调用 MCP 工具。

        Args:
            tool_name: 工具名称
            arguments: 工具参数

        Returns:
            工具执行结果
        """
        if not self._session:
            raise RuntimeError("MCP 客户端未连接，请先调用 connect()")
        
        if tool_name not in self._tools:
            raise ValueError(f"工具 '{tool_name}' 不存在。可用工具: {list(self._tools.keys())}")
        
        try:
            result = await self._session.call_tool(tool_name, arguments or {})
            
            # 处理 content，将 TextContent 对象转换为字符串
            content = result.content if hasattr(result, 'content') else str(result)
            if isinstance(content, list):
                # 如果是列表，提取每个 TextContent 的文本
                content_list = []
                for item in content:
                    if hasattr(item, 'text'):
                        content_list.append(item.text)
                    else:
                        content_list.append(str(item))
                content = "\n".join(content_list) if content_list else ""
            elif hasattr(content, 'text'):
                # 如果是单个 TextContent 对象
                content = content.text
            
            return {
                "success": True,
                "content": content,
                "isError": result.isError if hasattr(result, 'isError') else False
            }
        except Exception as e:
            logger.error(f"调用工具 '{tool_name}' 失败: {e}")
            return {
                "success": False,
                "error": str(e),
                "isError": True
            }

    def get_openai_tools_format(self) -> List[Dict[str, Any]]:
        """
        获取 OpenAI 格式的工具定义，用于函数调用。

        Returns:
            OpenAI 格式的工具列表
        """
        tools = []
        for tool_name, tool_info in self._tools.items():
            tools.append({
                "type": "function",
                "function": {
                    "name": tool_name,
                    "description": tool_info.get("description", ""),
                    "parameters": tool_info.get("inputSchema", {})
                }
            })
        return tools


class MCPManager:
    """MCP 管理器，支持多个 MCP 服务器连接（Stdio / HTTP）。"""

    def __init__(self):
        self._clients_stdio: Dict[str, MCPClient] = {}
        self._clients_http: Dict[str, HTTPMCPClient] = {}

    @staticmethod
    def _qualify_tool_name(server_name: str, tool_name: str) -> str:
        """
        生成“限定工具名”，避免多 MCP 服务工具名冲突。

        注意：OpenAI function name 通常不允许 '.'，因此使用 '__' 分隔。
        """
        safe_server = server_name.strip().replace(" ", "_")
        safe_tool = tool_name.strip().replace(" ", "_")
        return f"{safe_server}__{safe_tool}"

    def _try_parse_qualified(self, qualified_name: str) -> Optional[tuple[str, str]]:
        if "__" not in qualified_name:
            return None
        server, tool = qualified_name.split("__", 1)
        server = server.strip()
        tool = tool.strip()
        if not server or not tool:
            return None
        return server, tool

    def register_server(self, name: str, server_command: str, server_args: Optional[List[str]] = None) -> None:
        """
        注册 MCP 服务器。

        Args:
            name: 服务器名称
            server_command: 服务器命令
            server_args: 服务器参数
        """
        self._clients_stdio[name] = MCPClient(server_command, server_args)

    def register_http_server(self, name: str, base_url: str) -> None:
        """注册 HTTP MCP 服务器。"""
        self._clients_http[name] = HTTPMCPClient(base_url)

    def remove_server(self, name: str) -> None:
        """移除一个 MCP 服务器（不会自动断开连接）。"""
        if name in self._clients_stdio:
            del self._clients_stdio[name]
        if name in self._clients_http:
            del self._clients_http[name]

    def list_servers(self) -> List[Dict[str, Any]]:
        """列出已注册的 MCP 服务器配置（不包含敏感信息）。"""
        servers: List[Dict[str, Any]] = []
        for name, client in self._clients_stdio.items():
            servers.append(
                {
                    "name": name,
                    "kind": "stdio",
                    "command": client.server_command,
                    "args": client.server_args,
                }
            )
        for name, client in self._clients_http.items():
            servers.append(
                {
                    "name": name,
                    "kind": "http",
                    "url": client.base_url,
                }
            )
        return servers

    async def connect_all(self) -> None:
        """连接所有注册的 MCP 服务器。"""
        for name, client in self._clients_stdio.items():
            try:
                await client.connect()
                logger.info(f"MCP(stdio) 服务器 '{name}' 连接成功")
            except Exception as e:
                logger.error(f"MCP(stdio) 服务器 '{name}' 连接失败: {e}")

        for name, client in self._clients_http.items():
            try:
                await client.connect()
                logger.info(f"MCP(http) 服务器 '{name}' 连接成功")
            except Exception as e:
                logger.error(f"MCP(http) 服务器 '{name}' 连接失败: {e}")

    async def connect_server(self, name: str) -> None:
        """连接指定名称的 MCP 服务器。"""
        if name in self._clients_stdio:
            await self._clients_stdio[name].connect()
            return
        if name in self._clients_http:
            await self._clients_http[name].connect()
            return
        raise ValueError(f"未找到 MCP 服务器: {name}")

    async def disconnect_all(self) -> None:
        """断开所有 MCP 服务器连接。"""
        for client in self._clients_stdio.values():
            try:
                await client.disconnect()
            except Exception as e:
                logger.error(f"断开 MCP(stdio) 连接失败: {e}")

        # HTTPMCPClient 当前无显式 disconnect：保持注册信息不变

    def get_all_tools(self) -> List[Dict[str, Any]]:
        """获取所有服务器的工具列表（OpenAI 格式）。"""
        all_tools: List[Dict[str, Any]] = []

        for server_name, client in self._clients_stdio.items():
            for tool in client.get_openai_tools_format():
                fn = tool.get("function", {})
                raw_name = fn.get("name", "")
                qualified = self._qualify_tool_name(server_name, raw_name)
                fn["name"] = qualified
                # 让模型更容易理解工具来自哪个服务
                desc = fn.get("description", "") or ""
                fn["description"] = f"[mcp:{server_name}] {desc}".strip()
                all_tools.append(tool)

        for server_name, client in self._clients_http.items():
            for tool in client.get_openai_tools_format():
                fn = tool.get("function", {})
                raw_name = fn.get("name", "")
                qualified = self._qualify_tool_name(server_name, raw_name)
                fn["name"] = qualified
                desc = fn.get("description", "") or ""
                fn["description"] = f"[mcp:{server_name}] {desc}".strip()
                all_tools.append(tool)

        return all_tools

    async def call_tool(self, tool_name: str, arguments: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        在所有服务器中查找并调用工具。

        Args:
            tool_name: 工具名称
            arguments: 工具参数

        Returns:
            工具执行结果
        """
        parsed = self._try_parse_qualified(tool_name)
        if parsed:
            server_name, raw_tool_name = parsed
            if server_name in self._clients_stdio:
                logger.info(f"在 MCP(stdio) 服务器 '{server_name}' 中调用工具 '{raw_tool_name}'")
                return await self._clients_stdio[server_name].call_tool(raw_tool_name, arguments)
            if server_name in self._clients_http:
                logger.info(f"在 MCP(http) 服务器 '{server_name}' 中调用工具 '{raw_tool_name}'")
                return await self._clients_http[server_name].call_tool(raw_tool_name, arguments)

        # 兼容：如果没有限定名，就在所有服务里按原名搜索
        for name, client in self._clients_stdio.items():
            if client.has_tool(tool_name):
                logger.info(f"在 MCP(stdio) 服务器 '{name}' 中调用工具 '{tool_name}'")
                return await client.call_tool(tool_name, arguments)

        for name, client in self._clients_http.items():
            if client.has_tool(tool_name):
                logger.info(f"在 MCP(http) 服务器 '{name}' 中调用工具 '{tool_name}'")
                return await client.call_tool(tool_name, arguments)

        raise ValueError(f"工具 '{tool_name}' 在所有 MCP 服务器中都不存在")


# 简化的 HTTP MCP 客户端（用于连接到 HTTP MCP 服务器）
class HTTPMCPClient:
    """HTTP MCP 客户端，用于连接到 HTTP/SSE MCP 服务器。"""

    def __init__(self, base_url: str):
        """
        初始化 HTTP MCP 客户端。

        Args:
            base_url: MCP 服务器基础 URL
        """
        self.base_url = base_url.rstrip("/")
        self._tools: Dict[str, Dict[str, Any]] = {}

    async def connect(self) -> None:
        """连接到 HTTP MCP 服务器并获取工具列表。"""
        try:
            import httpx
            async with httpx.AsyncClient() as client:
                # 获取工具列表
                response = await client.get(f"{self.base_url}/tools")
                if response.status_code == 200:
                    tools_data = response.json()
                    if isinstance(tools_data, list):
                        for tool in tools_data:
                            name = tool.get("name") if isinstance(tool, dict) else None
                            if not name:
                                continue
                            self._tools[name] = tool
                    logger.info(f"HTTP MCP 服务器连接成功，可用工具: {list(self._tools.keys())}")
                else:
                    logger.error(f"HTTP MCP 连接失败，HTTP 状态: {response.status_code}，内容: {response.text}")
                    raise RuntimeError(f"HTTP MCP 获取工具失败: {response.status_code}")
        except ImportError:
            logger.error("httpx 未安装，无法使用 HTTP MCP 客户端")
            raise
        except Exception as e:
            logger.error(f"HTTP MCP 服务器连接失败: {e}")
            raise

    def get_tools(self) -> List[Dict[str, Any]]:
        """获取可用工具列表。"""
        return list(self._tools.values())

    def has_tool(self, tool_name: str) -> bool:
        """检查是否有指定工具。"""
        return tool_name in self._tools

    async def call_tool(self, tool_name: str, arguments: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        调用 HTTP MCP 工具。

        Args:
            tool_name: 工具名称
            arguments: 工具参数

        Returns:
            工具执行结果
        """
        if tool_name not in self._tools:
            raise ValueError(f"工具 '{tool_name}' 不存在")
        
        try:
            import httpx
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{self.base_url}/tools/{tool_name}",
                    json=arguments or {}
                )
                if response.status_code == 200:
                    return {
                        "success": True,
                        "content": response.json(),
                        "isError": False
                    }
                else:
                    return {
                        "success": False,
                        "error": f"HTTP {response.status_code}: {response.text}",
                        "isError": True
                    }
        except Exception as e:
            logger.error(f"调用工具 '{tool_name}' 失败: {e}")
            return {
                "success": False,
                "error": str(e),
                "isError": True
            }

    def get_openai_tools_format(self) -> List[Dict[str, Any]]:
        """获取 OpenAI 格式的工具定义。"""
        tools = []
        for tool_name, tool_info in self._tools.items():
            tools.append({
                "type": "function",
                "function": {
                    "name": tool_name,
                    "description": tool_info.get("description", ""),
                    "parameters": tool_info.get("inputSchema", {})
                }
            })
        return tools
