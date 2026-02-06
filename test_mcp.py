"""测试 MCP 功能"""
import asyncio
import sys
from src.assistant import AIAssistant

async def test_mcp():
    print("=" * 50)
    print("测试 MCP 功能")
    print("=" * 50)
    
    try:
        # 创建助手
        print("\n1. 创建 AIAssistant...")
        assistant = AIAssistant()
        print(f"   MCP 启用: {assistant.enable_mcp}")
        
        # 连接 MCP
        print("\n2. 连接 MCP 服务器...")
        await assistant._ensure_mcp_connected()
        print(f"   MCP 已连接: {assistant._mcp_connected}")
        
        # 获取工具列表
        print("\n3. 获取 MCP 工具列表...")
        tools = await assistant._get_tools()
        print(f"   工具数量: {len(tools)}")
        
        if tools:
            print("\n   可用工具:")
            for tool in tools:
                name = tool["function"]["name"]
                desc = tool["function"]["description"]
                print(f"     - {name}: {desc}")
        else:
            print("   未发现工具")
        
        # 测试工具调用
        if tools:
            print("\n4. 测试工具调用...")
            test_tool = tools[0]["function"]["name"]
            print(f"   测试工具: {test_tool}")
            
            if test_tool == "get_weather":
                result = await assistant._call_mcp_tool("get_weather", {"city": "北京"})
                print(f"   结果: {result}")
            elif test_tool == "calculate":
                result = await assistant._call_mcp_tool("calculate", {"expression": "2 + 2"})
                print(f"   结果: {result}")
            elif test_tool == "get_time":
                result = await assistant._call_mcp_tool("get_time", {})
                print(f"   结果: {result}")
        
        # 测试完整对话（如果模型支持工具调用）
        print("\n5. 测试完整对话（带工具调用）...")
        try:
            reply = await assistant.chat_async("帮我查询北京的天气")
            print(f"   AI 回复: {reply}")
        except Exception as e:
            error_msg = str(e)
            if "does not support tools" in error_msg or "tool" in error_msg.lower():
                print(f"   ⚠️  当前模型不支持工具调用: {assistant.model}")
                print(f"   建议使用支持工具调用的模型（如 OpenAI GPT-4、GPT-3.5-turbo 或支持工具的本地模型）")
            else:
                print(f"   错误: {error_msg}")
        
        print("\n" + "=" * 50)
        print("MCP 功能测试总结:")
        print("=" * 50)
        print(f"✅ MCP 连接: {'成功' if assistant._mcp_connected else '失败'}")
        print(f"✅ 工具发现: {len(tools)} 个工具")
        print(f"✅ 工具调用: {'成功' if tools and 'result' in str(result) else '未测试'}")
        if "does not support tools" in str(e) if 'e' in locals() else False:
            print(f"⚠️  LLM 工具调用: 当前模型不支持")
        else:
            print(f"{'✅' if 'reply' in locals() else '⚠️'}  LLM 工具调用: {'成功' if 'reply' in locals() else '未测试'}")
        print("=" * 50)
        
    except Exception as e:
        print(f"\n错误: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == "__main__":
    asyncio.run(test_mcp())
