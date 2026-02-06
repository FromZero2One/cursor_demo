"""
简单的 MCP 服务器示例

运行方式：
1. 安装依赖：pip install mcp
2. 运行服务器：python examples/simple_mcp_server.py
3. 在 .env 中配置：
   MCP_ENABLED=true
   MCP_SERVER_COMMAND=python
   MCP_SERVER_ARGS=["examples/simple_mcp_server.py"]
"""
import asyncio
from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent

# 创建 MCP 服务器
app = Server("simple-example-server")


@app.list_tools()
async def list_tools() -> list[Tool]:
    """列出所有可用工具"""
    return [
        Tool(
            name="get_weather",
            description="获取指定城市的天气信息",
            inputSchema={
                "type": "object",
                "properties": {
                    "city": {
                        "type": "string",
                        "description": "城市名称，例如：北京、上海、广州"
                    }
                },
                "required": ["city"]
            }
        ),
        Tool(
            name="calculate",
            description="执行数学计算，支持基本运算（+、-、*、/）",
            inputSchema={
                "type": "object",
                "properties": {
                    "expression": {
                        "type": "string",
                        "description": "数学表达式，例如：'2 + 2'、'10 * 5'"
                    }
                },
                "required": ["expression"]
            }
        ),
        Tool(
            name="get_time",
            description="获取当前时间",
            inputSchema={
                "type": "object",
                "properties": {},
                "required": []
            }
        )
    ]


@app.call_tool()
async def call_tool(name: str, arguments: dict) -> list[TextContent]:
    """处理工具调用"""
    if name == "get_weather":
        city = arguments.get("city", "未知")
        # 模拟天气数据
        weather_data = {
            "北京": "晴天，25°C，微风",
            "上海": "多云，22°C，东南风",
            "广州": "小雨，28°C，无风",
        }
        weather = weather_data.get(city, f"{city}：天气数据暂不可用")
        return [TextContent(
            type="text",
            text=f"{city}的天气：{weather}"
        )]
    
    elif name == "calculate":
        expression = arguments.get("expression", "")
        try:
            # 安全计算（仅支持基本运算）
            allowed_chars = set("0123456789+-*/.() ")
            if all(c in allowed_chars for c in expression):
                result = eval(expression)
                return [TextContent(
                    type="text",
                    text=f"计算结果：{expression} = {result}"
                )]
            else:
                return [TextContent(
                    type="text",
                    text=f"错误：表达式包含不允许的字符"
                )]
        except Exception as e:
            return [TextContent(
                type="text",
                text=f"计算错误：{str(e)}"
            )]
    
    elif name == "get_time":
        from datetime import datetime
        current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        return [TextContent(
            type="text",
            text=f"当前时间：{current_time}"
        )]
    
    else:
        raise ValueError(f"未知工具: {name}")


async def main():
    """运行 MCP 服务器"""
    async with stdio_server() as (read_stream, write_stream):
        await app.run(
            read_stream,
            write_stream,
            app.create_initialization_options()
        )


if __name__ == "__main__":
    asyncio.run(main())
