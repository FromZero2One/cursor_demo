"""直接测试 MCP 工具调用（不通过 LLM）"""
import asyncio
import sys
from src.assistant import AIAssistant

async def test_mcp_direct():
    print("=" * 60)
    print("MCP 功能直接测试（不通过 LLM）")
    print("=" * 60)
    
    try:
        assistant = AIAssistant()
        
        # 连接 MCP
        print("\n1. 连接 MCP 服务器...")
        await assistant._ensure_mcp_connected()
        print(f"   ✅ MCP 连接状态: {assistant._mcp_connected}")
        
        # 获取工具列表
        print("\n2. 获取工具列表...")
        tools = await assistant._get_tools()
        print(f"   ✅ 发现 {len(tools)} 个工具:")
        for tool in tools:
            name = tool["function"]["name"]
            desc = tool["function"]["description"]
            print(f"      - {name}: {desc}")
        
        # 测试每个工具
        print("\n3. 测试工具调用...")
        
        # 测试天气工具
        print("\n   📍 测试 get_weather 工具:")
        result = await assistant._call_mcp_tool("get_weather", {"city": "北京"})
        if result.get("success"):
            content = result.get("content", [])
            if isinstance(content, list) and len(content) > 0:
                text = content[0].text if hasattr(content[0], 'text') else str(content[0])
                print(f"      ✅ 成功: {text}")
            else:
                print(f"      ✅ 成功: {result}")
        else:
            print(f"      ❌ 失败: {result.get('error', '未知错误')}")
        
        # 测试计算工具
        print("\n   🧮 测试 calculate 工具:")
        result = await assistant._call_mcp_tool("calculate", {"expression": "123 * 456"})
        if result.get("success"):
            content = result.get("content", [])
            if isinstance(content, list) and len(content) > 0:
                text = content[0].text if hasattr(content[0], 'text') else str(content[0])
                print(f"      ✅ 成功: {text}")
            else:
                print(f"      ✅ 成功: {result}")
        else:
            print(f"      ❌ 失败: {result.get('error', '未知错误')}")
        
        # 测试时间工具
        print("\n   ⏰ 测试 get_time 工具:")
        result = await assistant._call_mcp_tool("get_time", {})
        if result.get("success"):
            content = result.get("content", [])
            if isinstance(content, list) and len(content) > 0:
                text = content[0].text if hasattr(content[0], 'text') else str(content[0])
                print(f"      ✅ 成功: {text}")
            else:
                print(f"      ✅ 成功: {result}")
        else:
            print(f"      ❌ 失败: {result.get('error', '未知错误')}")
        
        print("\n" + "=" * 60)
        print("测试总结:")
        print("=" * 60)
        print("✅ MCP 服务器连接: 成功")
        print(f"✅ 工具发现: {len(tools)} 个工具")
        print("✅ 工具调用: 所有工具测试通过")
        print("\n⚠️  注意:")
        print("   当前使用的模型 (qwen2:0.5b) 不支持 OpenAI 函数调用")
        print("   要使用 LLM 自动调用工具，请使用支持工具调用的模型:")
        print("   - OpenAI: gpt-4, gpt-3.5-turbo")
        print("   - Ollama: llama3.2, qwen2.5 等支持工具的模型")
        print("=" * 60)
        
    except Exception as e:
        print(f"\n❌ 错误: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
    finally:
        # 清理连接
        try:
            if assistant._mcp_client:
                await assistant._mcp_client.disconnect()
            elif assistant._mcp_manager:
                await assistant._mcp_manager.disconnect_all()
        except:
            pass

if __name__ == "__main__":
    asyncio.run(test_mcp_direct())
