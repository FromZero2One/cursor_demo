# MCP (Model Context Protocol) 集成指南

## 什么是 MCP？

Model Context Protocol (MCP) 是一个开放标准，用于标准化应用程序如何向 LLM 暴露工具和上下文。它就像是"AI 应用的 USB-C 端口"，让 AI 应用能够访问外部工具和数据源。

## 功能特性

- ✅ 支持 Stdio MCP 服务器（本地进程）
- ✅ 支持 HTTP/SSE MCP 服务器
- ✅ 自动工具发现和注册
- ✅ OpenAI 函数调用集成
- ✅ 多轮工具调用支持
- ✅ 异步处理，性能优化

## 快速开始

### 1. 安装依赖

确保已安装 MCP SDK：

```bash
pip install mcp
```

### 2. 配置 MCP

在 `.env` 文件中添加 MCP 配置：

#### 方式 1: Stdio MCP 服务器

适用于本地运行的 MCP 服务器进程：

```env
MCP_ENABLED=true
MCP_SERVER_COMMAND=python
MCP_SERVER_ARGS=["path/to/mcp_server.py", "--arg1", "value1"]
```

**参数说明：**
- `MCP_SERVER_COMMAND`: MCP 服务器启动命令（如 `python`, `node`, `mcp-server`）
- `MCP_SERVER_ARGS`: 服务器参数，JSON 数组格式或逗号分隔的字符串

**示例：**
```env
# JSON 格式（推荐）
MCP_SERVER_ARGS=["/path/to/server.py", "--port", "8080"]

# 或逗号分隔格式
MCP_SERVER_ARGS=/path/to/server.py,--port,8080
```

#### 方式 2: HTTP MCP 服务器

适用于通过 HTTP/SSE 提供服务的 MCP 服务器：

```env
MCP_ENABLED=true
MCP_HTTP_URL=http://localhost:8080/mcp
```

**参数说明：**
- `MCP_HTTP_URL`: MCP 服务器的 HTTP 基础 URL

### 3. 启动应用

启动 Web 服务或 CLI：

```bash
# Web 服务
uvicorn app:app --reload

# CLI
python main.py
```

## MCP 服务器示例

### Python MCP 服务器示例

创建一个简单的 MCP 服务器：

```python
# mcp_server_example.py
from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent

app = Server("example-server")

@app.list_tools()
async def list_tools() -> list[Tool]:
    return [
        Tool(
            name="get_weather",
            description="获取指定城市的天气信息",
            inputSchema={
                "type": "object",
                "properties": {
                    "city": {
                        "type": "string",
                        "description": "城市名称"
                    }
                },
                "required": ["city"]
            }
        )
    ]

@app.call_tool()
async def call_tool(name: str, arguments: dict) -> list[TextContent]:
    if name == "get_weather":
        city = arguments.get("city", "未知")
        return [TextContent(
            type="text",
            text=f"{city}的天气：晴天，25°C"
        )]
    raise ValueError(f"未知工具: {name}")

if __name__ == "__main__":
    stdio_server(app).run()
```

**配置：**
```env
MCP_ENABLED=true
MCP_SERVER_COMMAND=python
MCP_SERVER_ARGS=["mcp_server_example.py"]
```

### HTTP MCP 服务器示例

创建一个简单的 HTTP MCP 服务器：

```python
# http_mcp_server.py
from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()

@app.get("/tools")
async def list_tools():
    return [
        {
            "name": "calculate",
            "description": "执行数学计算",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "expression": {"type": "string", "description": "数学表达式"}
                },
                "required": ["expression"]
            }
        }
    ]

@app.post("/tools/calculate")
async def call_calculate(expression: str):
    try:
        result = eval(expression)
        return {"result": result}
    except Exception as e:
        return {"error": str(e)}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8080)
```

**配置：**
```env
MCP_ENABLED=true
MCP_HTTP_URL=http://localhost:8080
```

## 架构说明

### MCP 集成流程

```
用户消息
  ↓
AIAssistant.chat_async()
  ↓
确保 MCP 连接
  ↓
获取可用工具列表
  ↓
调用 LLM（包含工具定义）
  ↓
LLM 决定是否调用工具
  ↓
如果有工具调用：
  ├─ 调用 MCP 工具
  ├─ 将结果添加到消息历史
  └─ 再次调用 LLM（最多 5 轮）
  ↓
返回最终回复
```

### 代码结构

```
src/
├── mcp_client.py      # MCP 客户端实现
│   ├── MCPClient      # Stdio MCP 客户端
│   ├── HTTPMCPClient # HTTP MCP 客户端
│   └── MCPManager    # MCP 管理器（多服务器）
└── assistant.py       # AIAssistant（集成 MCP）
    └── chat_async()   # 支持工具调用的异步聊天方法
```

## API 使用

### Web API

MCP 功能自动集成到现有的 `/api/chat` 端点：

```bash
curl -X POST http://localhost:8000/api/chat \
  -H "Content-Type: application/json" \
  -d '{
    "message": "北京今天天气怎么样？",
    "session_id": "your-session-id"
  }'
```

如果配置了天气工具，AI 会自动调用 MCP 工具获取天气信息。

### Python API

```python
from src.assistant import AIAssistant

# 创建助手（自动加载 MCP 配置）
assistant = AIAssistant()

# 发送消息（支持工具调用）
reply = await assistant.chat_async("查询上海的天气")
print(reply)
```

## 工具调用示例

### 示例 1: 天气查询

**用户输入：**
```
北京今天天气怎么样？
```

**AI 处理流程：**
1. AI 识别需要调用 `get_weather` 工具
2. 调用 MCP 工具：`get_weather(city="北京")`
3. 获取工具结果
4. 基于结果生成回复

**AI 回复：**
```
北京的天气：晴天，25°C
```

### 示例 2: 数学计算

**用户输入：**
```
帮我计算 123 * 456
```

**AI 处理流程：**
1. AI 识别需要调用 `calculate` 工具
2. 调用 MCP 工具：`calculate(expression="123 * 456")`
3. 获取计算结果：56088
4. 生成回复

**AI 回复：**
```
123 * 456 = 56088
```

## 故障排查

### MCP 未启用

**症状：** 工具调用不工作

**检查：**
1. 确认 `.env` 中 `MCP_ENABLED=true`
2. 检查日志中是否有 MCP 相关错误

### MCP 服务器连接失败

**症状：** 日志显示连接错误

**检查：**
1. 确认 MCP 服务器正在运行
2. 检查 `MCP_SERVER_COMMAND` 和 `MCP_SERVER_ARGS` 配置
3. 对于 HTTP 服务器，检查 `MCP_HTTP_URL` 是否正确

### 工具未发现

**症状：** AI 不调用工具

**检查：**
1. 确认 MCP 服务器正确实现了工具接口
2. 检查工具名称和参数格式是否符合 OpenAI 函数调用规范
3. 查看日志中的工具列表

## 最佳实践

1. **工具命名**：使用清晰、描述性的工具名称
2. **工具描述**：提供详细的工具描述，帮助 LLM 理解何时使用
3. **参数验证**：在 MCP 服务器端验证参数
4. **错误处理**：妥善处理工具调用错误
5. **性能优化**：对于耗时操作，考虑异步处理

## 扩展阅读

- [MCP 官方文档](https://modelcontextprotocol.io/)
- [MCP Python SDK](https://github.com/modelcontextprotocol/python-sdk)
- [OpenAI 函数调用文档](https://platform.openai.com/docs/guides/function-calling)

## 常见问题

### Q: 支持多个 MCP 服务器吗？

A: 是的，使用 `MCPManager` 可以注册多个服务器。当前配置只支持一个服务器，但可以通过代码扩展。

### Q: 工具调用有次数限制吗？

A: 是的，默认最多 5 轮工具调用，防止无限循环。可以在代码中调整 `max_iterations` 参数。

### Q: 支持流式输出吗？

A: 当前版本不支持流式输出，但可以扩展 `chat_async` 方法支持流式响应。

### Q: MCP 工具调用是同步还是异步？

A: 所有 MCP 操作都是异步的，确保不会阻塞主线程。
