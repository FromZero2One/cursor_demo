"""项目配置，从环境变量加载 API 等设置。"""
import json
import os
from pathlib import Path

from dotenv import load_dotenv

# 从项目根目录加载 .env
_env_path = Path(__file__).resolve().parent.parent / ".env"
load_dotenv(_env_path)

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "").strip()
OPENAI_BASE_URL = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1").strip()
MODEL = os.getenv("OPENAI_MODEL", "gpt-3.5-turbo").strip()

# MCP 配置
MCP_ENABLED = os.getenv("MCP_ENABLED", "false").lower() == "true"
MCP_SERVER_COMMAND = os.getenv("MCP_SERVER_COMMAND", "").strip()
MCP_SERVER_ARGS = os.getenv("MCP_SERVER_ARGS", "").strip()
MCP_HTTP_URL = os.getenv("MCP_HTTP_URL", "").strip()

# 解析 MCP 服务器参数（JSON 格式或逗号分隔）
_mcp_args_str = MCP_SERVER_ARGS
if _mcp_args_str:
    try:
        MCP_SERVER_ARGS_LIST = json.loads(_mcp_args_str)
    except json.JSONDecodeError:
        # 如果不是 JSON，按逗号分隔
        MCP_SERVER_ARGS_LIST = [arg.strip() for arg in _mcp_args_str.split(",") if arg.strip()]
else:
    MCP_SERVER_ARGS_LIST = []
