"""最终 MCP 功能测试"""
import asyncio
import sys
from src.assistant import AIAssistant

async def test_final():
    print("=" * 70)
    print("llama3.2 + MCP 完整功能测试")
    print("=" * 70)
    
    assistant = AIAssistant()
    
    print(f"\n📋 配置信息:")
    print(f"   模型: {assistant.model}")
    print(f"   MCP 启用: {assistant.enable_mcp}")
    
    # 连接 MCP
    await assistant._ensure_mcp_connected()
    tools = await assistant._get_tools()
    
    print(f"\n🔧 MCP 状态:")
    print(f"   连接状态: {'✅ 已连接' if assistant._mcp_connected else '❌ 未连接'}")
    print(f"   可用工具: {len(tools)} 个")
    
    # 测试用例
    test_cases = [
        ("查询北京的天气", "天气查询工具"),
        ("帮我计算 123 * 456", "数学计算工具"),
        ("现在几点了？", "时间查询工具"),
    ]
    
    print(f"\n🧪 测试用例:")
    print("=" * 70)
    
    for i, (query, description) in enumerate(test_cases, 1):
        print(f"\n测试 {i}: {description}")
        print(f"  用户: {query}")
        
        try:
            reply = await assistant.chat_async(query)
            print(f"  ✅ AI: {reply}")
        except Exception as e:
            print(f"  ❌ 错误: {e}")
    
    print("\n" + "=" * 70)
    print("✅ 所有测试完成！")
    print("=" * 70)
    
    # 清理
    try:
        if assistant._mcp_client:
            await assistant._mcp_client.disconnect()
        elif assistant._mcp_manager:
            await assistant._mcp_manager.disconnect_all()
    except:
        pass

if __name__ == "__main__":
    asyncio.run(test_final())
