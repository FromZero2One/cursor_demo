"""AI 对话助手，基于 OpenAI 兼容 API，支持云端与本地模型和 MCP 工具调用。"""
import asyncio
import json
import logging
from typing import Any, Dict, List, Optional

from openai import OpenAI

from .config import (
    MCP_ENABLED,
    MCP_HTTP_URL,
    MCP_SERVER_ARGS_LIST,
    MCP_SERVER_COMMAND,
    OPENAI_API_KEY,
    OPENAI_BASE_URL,
    MODEL,
)

logger = logging.getLogger(__name__)

try:
    from .mcp_client import HTTPMCPClient, MCPClient, MCPManager
    MCP_AVAILABLE = True
except ImportError:
    MCP_AVAILABLE = False
    logger.warning("MCP 模块不可用")


def _is_local_endpoint(base_url: str) -> bool:
    """判断是否为本地模型地址（Ollama、LM Studio 等通常无需 API Key）。"""
    url = base_url.lower()
    return "localhost" in url or "127.0.0.1" in url


class AIAssistant:
    """封装与 LLM 的对话逻辑，支持 OpenAI 及兼容接口（含本地模型）和 MCP 工具调用。"""

    def __init__(
        self,
        api_key: str | None = None,
        base_url: str | None = None,
        model: str | None = None,
        enable_mcp: bool | None = None,
    ):
        self.api_key = (api_key or OPENAI_API_KEY or "").strip()
        self.base_url = (base_url or OPENAI_BASE_URL or "https://api.openai.com/v1").strip().rstrip("/")
        self.model = (model or MODEL or "gpt-3.5-turbo").strip()
        self._client: OpenAI | None = None
        self._messages: list[dict[str, str]] = []
        self._tool_system_prompt_added = False
        
        # MCP 支持
        self.enable_mcp = enable_mcp if enable_mcp is not None else MCP_ENABLED
        self._mcp_manager: Optional[MCPManager] = None
        self._mcp_connected = False
        
        if self.enable_mcp and MCP_AVAILABLE:
            self._init_mcp()

    @property
    def client(self) -> OpenAI:
        if self._client is None:
            # 本地模型（Ollama、LM Studio）通常不需要 API Key
            api_key = self.api_key or ("ollama" if _is_local_endpoint(self.base_url) else None)
            if not api_key and not _is_local_endpoint(self.base_url):
                raise ValueError("未设置 OPENAI_API_KEY，请在 .env 中配置")
            self._client = OpenAI(api_key=api_key or "not-needed", base_url=self.base_url)
        return self._client

    def _init_mcp(self) -> None:
        """初始化 MCP 客户端。"""
        if not MCP_AVAILABLE:
            logger.warning("MCP SDK 不可用，跳过 MCP 初始化")
            return
        
        try:
            self._mcp_manager = MCPManager()

            if MCP_HTTP_URL:
                # HTTP MCP
                self._mcp_manager.register_http_server("default", MCP_HTTP_URL)
                logger.info(f"初始化 HTTP MCP 客户端: {MCP_HTTP_URL}")
            elif MCP_SERVER_COMMAND:
                # Stdio MCP
                self._mcp_manager.register_server(
                    "default",
                    MCP_SERVER_COMMAND,
                    MCP_SERVER_ARGS_LIST if MCP_SERVER_ARGS_LIST else None,
                )
                logger.info(f"初始化 Stdio MCP 客户端: {MCP_SERVER_COMMAND}")
        except Exception as e:
            logger.error(f"MCP 初始化失败: {e}")
            self.enable_mcp = False

    def _ensure_mcp_manager(self) -> None:
        """确保 MCPManager 已初始化（用于运行时从 Web 添加服务）。"""
        if not MCP_AVAILABLE:
            raise RuntimeError("MCP SDK 未安装，无法使用 MCP 功能")
        if self._mcp_manager is None:
            self._mcp_manager = MCPManager()
        self.enable_mcp = True

    async def add_mcp_stdio_server(self, name: str, command: str, args: Optional[List[str]] = None) -> None:
        """运行时添加 Stdio MCP 服务并连接。"""
        self._ensure_mcp_manager()
        self._mcp_manager.register_server(name, command, args)
        await self._mcp_manager.connect_server(name)
        self._mcp_connected = True

    async def add_mcp_http_server(self, name: str, url: str) -> None:
        """运行时添加 HTTP MCP 服务并连接。"""
        self._ensure_mcp_manager()
        self._mcp_manager.register_http_server(name, url)
        await self._mcp_manager.connect_server(name)
        self._mcp_connected = True

    def list_mcp_servers(self) -> List[Dict[str, Any]]:
        """列出已注册的 MCP 服务（仅配置，不含运行态细节）。"""
        if not self._mcp_manager:
            return []
        return self._mcp_manager.list_servers()

    def remove_mcp_server(self, name: str) -> None:
        """移除 MCP 服务（不强制断开连接）。"""
        if not self._mcp_manager:
            return
        self._mcp_manager.remove_server(name)

    async def _ensure_mcp_connected(self) -> None:
        """确保 MCP 客户端已连接。"""
        if not self.enable_mcp or not MCP_AVAILABLE:
            return
        
        if self._mcp_connected:
            return
        
        try:
            if self._mcp_manager:
                await self._mcp_manager.connect_all()
                self._mcp_connected = True
        except Exception as e:
            logger.error(f"MCP 连接失败: {e}")
            self.enable_mcp = False

    async def _get_tools(self) -> List[Dict[str, Any]]:
        """获取 MCP 工具列表（OpenAI 格式）。"""
        if not self.enable_mcp or not MCP_AVAILABLE:
            return []
        
        # 确保已连接
        await self._ensure_mcp_connected()
        
        if not self._mcp_connected:
            return []
        
        try:
            if self._mcp_manager:
                return self._mcp_manager.get_all_tools()
        except Exception as e:
            logger.error(f"获取 MCP 工具列表失败: {e}")
        
        return []

    async def _call_mcp_tool(self, tool_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """调用 MCP 工具。"""
        if not self.enable_mcp or not MCP_AVAILABLE:
            raise RuntimeError("MCP 未启用")
        
        try:
            if self._mcp_manager:
                return await self._mcp_manager.call_tool(tool_name, arguments)
            else:
                raise RuntimeError("MCP 客户端未初始化")
        except Exception as e:
            logger.error(f"调用 MCP 工具 '{tool_name}' 失败: {e}")
            return {
                "success": False,
                "error": str(e),
                "isError": True
            }

    def chat(self, user_message: str) -> str:
        """发送用户消息并返回助手回复（支持 MCP 工具调用）。"""
        return asyncio.run(self.chat_async(user_message))

    async def chat_async(self, user_message: str) -> str:
        """异步发送用户消息并返回助手回复（支持 MCP 工具调用）。"""
        # 确保 MCP 已连接
        await self._ensure_mcp_connected()
        
        # 添加用户消息
        self._messages.append({"role": "user", "content": user_message})
        
        # 获取可用工具
        tools = await self._get_tools()

        # 给本地模型更明确的工具使用提示（只注入一次）
        if tools and not self._tool_system_prompt_added:
            self._messages.insert(
                0,
                {
                    "role": "system",
                    "content": (
                        "你是一个可以调用工具的助手。"
                        "当用户问题需要外部信息、精确计算或当前时间/天气等可由工具提供的内容时，必须使用工具调用获得结果，"
                        "不要猜测或编造工具返回值，也不要输出看起来像工具调用的 JSON。"
                        "工具调用完成后，基于工具返回的内容给出最终回答。"
                    ),
                },
            )
            self._tool_system_prompt_added = True
        
        # 最大工具调用轮次
        max_iterations = 5
        iteration = 0
        
        while iteration < max_iterations:
            # 准备请求参数
            request_params = {
                "model": self.model,
                "messages": self._messages,
            }
            
            # 如果有工具，添加到请求中
            if tools:
                request_params["tools"] = tools
                request_params["tool_choice"] = "auto"
            
            # 调用模型
            resp = self.client.chat.completions.create(**request_params)
            message = resp.choices[0].message
            
            # 添加助手消息到历史
            self._messages.append({
                "role": "assistant",
                "content": message.content or "",
                "tool_calls": message.tool_calls if hasattr(message, 'tool_calls') and message.tool_calls else None
            })
            
            # 如果没有工具调用，返回最终回复
            if not message.tool_calls:
                return (message.content or "").strip()
            
            # 处理工具调用
            for tool_call in message.tool_calls:
                tool_name = tool_call.function.name
                try:
                    tool_args = json.loads(tool_call.function.arguments)
                except json.JSONDecodeError:
                    tool_args = {}
                
                # 调用 MCP 工具
                tool_result = await self._call_mcp_tool(tool_name, tool_args)
                
                # 提取工具调用结果内容
                if isinstance(tool_result, dict):
                    # 如果成功，提取 content；如果失败，提取 error
                    if tool_result.get("success"):
                        tool_content = tool_result.get("content", "")
                    else:
                        tool_content = f"工具调用失败: {tool_result.get('error', '未知错误')}"
                else:
                    tool_content = str(tool_result)
                
                # 添加工具调用结果到消息历史
                self._messages.append({
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "name": tool_name,
                    "content": tool_content
                })
            
            iteration += 1
        
        # 如果达到最大迭代次数，返回最后的消息
        return (self._messages[-1].get("content", "")).strip()

    def clear_history(self) -> None:
        """清空对话历史。"""
        self._messages.clear()
