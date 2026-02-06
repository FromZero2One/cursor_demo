"""AI 助手 CLI 入口：在终端与 AI 对话。"""
import sys

from src.assistant import AIAssistant


def main() -> None:
    print("AI 助手 | 输入内容对话，输入 quit/exit 退出，输入 clear 清空历史\n")
    try:
        assistant = AIAssistant()
    except ValueError as e:
        print(f"配置错误: {e}")
        sys.exit(1)

    while True:
        try:
            user_input = input("你: ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\n再见。")
            break
        if not user_input:
            continue
        if user_input.lower() in ("quit", "exit", "q"):
            print("再见。")
            break
        if user_input.lower() == "clear":
            assistant.clear_history()
            print("已清空对话历史。")
            continue
        try:
            reply = assistant.chat(user_input)
            print(f"AI: {reply}\n")
        except Exception as e:
            print(f"请求失败: {e}\n")


if __name__ == "__main__":
    main()
