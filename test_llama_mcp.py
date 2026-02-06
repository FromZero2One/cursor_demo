"""测试 llama3.2 模型是否支持 MCP 工具调用"""
import asyncio
import sys
from src.assistant import AIAssistant

async def test_llama_mcp():
    print("=" * 60)
    print("测试 llama3.2 模型 + MCP 工具调用")
    print("=" * 60)
    
    try:
        # 创建助手
        print("\n1. 创建 AIAssistant...")
        assistant = AIAssistant()
        print(f"   模型: {assistant.model}")
        print(f"   MCP 启用: {assistant.enable_mcp}")
        
        # 连接 MCP
        print("\n2. 连接 MCP 服务器...")
        await assistant._ensure_mcp_connected()
        print(f"   ✅ MCP 连接状态: {assistant._mcp_connected}")
        
        # 获取工具列表
        print("\n3. 获取工具列表...")
        tools = await assistant._get_tools()
        print(f"   ✅ 发现 {len(tools)} 个工具:")
        for tool in tools:
            name = tool["function"]["name"]
            desc = tool["function"]["description"]
            print(f"      - {name}: {desc}")
        
        # 测试完整对话（LLM 自动调用工具）
        print("\n4. 测试 LLM 自动调用工具...")
        print("   用户: 查询北京的天气")
        
        try:
            reply = await assistant.chat_async("查询北京的天气")
            print(f"   ✅ AI 回复: {reply}")
            print("\n   🎉 成功！模型支持工具调用！")
        except Exception as e:
            error_msg = str(e)
            if "does not support tools" in error_msg or "tool" in error_msg.lower():
                print(f"   ❌ 模型不支持工具调用: {error_msg}")
            else:
                print(f"   ⚠️  错误: {error_msg}")
        
        # 测试计算工具
        print("\n5. 测试计算工具调用...")
        print("   用户: 帮我计算 123 * 456")
        
        try:
            reply = await assistant.chat_async("帮我计算 123 * 456")
            print(f"   ✅ AI 回复: {reply}")
        except Exception as e:
            print(f"   ⚠️  错误: {e}")
        
        print("\n" + "=" * 60)
        print("测试总结:")
        print("=" * 60)
        print(f"✅ 模型: {assistant.model}")
        print(f"✅ MCP 连接: {'成功' if assistant._mcp_connected else '失败'}")
        print(f"✅ 工具发现: {len(tools)} 个工具")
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
    asyncio.run(test_llama_mcp())
