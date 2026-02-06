"""Web 入口：提供聊天界面与 API。"""
import json
import uuid
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from src.assistant import AIAssistant

app = FastAPI(title="AI 助手")

# 会话存储：session_id -> AIAssistant
_sessions: dict[str, AIAssistant] = {}


def _get_or_create_assistant(session_id: str | None) -> tuple[str, AIAssistant]:
    sid = session_id or str(uuid.uuid4())
    if sid not in _sessions:
        try:
            _sessions[sid] = AIAssistant()
        except ValueError as e:
            raise HTTPException(status_code=500, detail=str(e))
    return sid, _sessions[sid]


class ChatRequest(BaseModel):
    message: str
    session_id: str | None = None


class ChatResponse(BaseModel):
    reply: str
    session_id: str


@app.post("/api/chat", response_model=ChatResponse)
async def api_chat(req: ChatRequest):
    if not req.message.strip():
        raise HTTPException(status_code=400, detail="消息不能为空")
    sid, assistant = _get_or_create_assistant(req.session_id)
    try:
        # 使用异步方法以支持 MCP 工具调用
        reply = await assistant.chat_async(req.message.strip())
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"模型请求失败: {e}")
    return ChatResponse(reply=reply, session_id=sid)


class ClearRequest(BaseModel):
    session_id: str | None = None


@app.post("/api/clear")
def api_clear(req: ClearRequest):
    if req.session_id and req.session_id in _sessions:
        _sessions[req.session_id].clear_history()
    return {"ok": True}


class McpServerAddRequest(BaseModel):
    session_id: str | None = None
    name: str
    kind: str  # "stdio" | "http"

    # stdio
    command: str | None = None
    args: list[str] | str | None = None

    # http
    url: str | None = None


def _parse_args(args: list[str] | str | None) -> list[str] | None:
    if args is None:
        return None
    if isinstance(args, list):
        return [str(x) for x in args]
    s = str(args).strip()
    if not s:
        return None
    # 支持 JSON 数组字符串
    try:
        parsed = json.loads(s)
        if isinstance(parsed, list):
            return [str(x) for x in parsed]
    except Exception:
        pass
    # 退化为逗号分隔
    return [p.strip() for p in s.split(",") if p.strip()]


@app.get("/api/mcp/servers")
async def api_mcp_list_servers(session_id: str | None = None):
    sid, assistant = _get_or_create_assistant(session_id)
    return {"session_id": sid, "servers": assistant.list_mcp_servers()}


@app.post("/api/mcp/servers")
async def api_mcp_add_server(req: McpServerAddRequest):
    sid, assistant = _get_or_create_assistant(req.session_id)

    name = (req.name or "").strip()
    kind = (req.kind or "").strip().lower()
    if not name:
        raise HTTPException(status_code=400, detail="name 不能为空")
    if kind not in ("stdio", "http"):
        raise HTTPException(status_code=400, detail="kind 必须是 stdio 或 http")

    try:
        if kind == "stdio":
            command = (req.command or "").strip()
            if not command:
                raise HTTPException(status_code=400, detail="stdio 类型需要 command")
            args_list = _parse_args(req.args)
            await assistant.add_mcp_stdio_server(name=name, command=command, args=args_list)
        else:
            url = (req.url or "").strip()
            if not url:
                raise HTTPException(status_code=400, detail="http 类型需要 url")
            await assistant.add_mcp_http_server(name=name, url=url)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"MCP 服务添加失败: {e}")

    return {"ok": True, "session_id": sid, "servers": assistant.list_mcp_servers()}


@app.delete("/api/mcp/servers/{name}")
async def api_mcp_remove_server(name: str, session_id: str | None = None):
    sid, assistant = _get_or_create_assistant(session_id)
    assistant.remove_mcp_server(name)
    return {"ok": True, "session_id": sid, "servers": assistant.list_mcp_servers()}


@app.get("/api/mcp/tools")
async def api_mcp_list_tools(session_id: str | None = None):
    sid, assistant = _get_or_create_assistant(session_id)
    try:
        tools = await assistant._get_tools()  # noqa: SLF001（简化 demo）
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"获取工具失败: {e}")
    # 返回更精简的结构给前端
    simple = []
    for t in tools:
        fn = t.get("function", {})
        simple.append(
            {
                "name": fn.get("name"),
                "description": fn.get("description"),
                "parameters": fn.get("parameters"),
            }
        )
    return {"session_id": sid, "tools": simple}


static_dir = Path(__file__).parent / "static"
if static_dir.exists():
    app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")


@app.get("/", response_class=HTMLResponse)
def index():
    html_path = Path(__file__).parent / "static" / "index.html"
    if not html_path.exists():
        return HTMLResponse("<h1>AI 助手</h1><p>请将 static/index.html 放在项目根目录。</p>", status_code=404)
    return HTMLResponse(html_path.read_text(encoding="utf-8"))

