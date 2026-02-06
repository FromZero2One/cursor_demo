# AI 助手项目

基于 OpenAI 兼容 API 的对话助手，支持 **Web 界面**、**CLI 终端**，可接入 **云端模型** 或 **本地模型**（Ollama、LM Studio 等）。

## 环境要求

- Python 3.10+
- 云端：OpenAI API Key 或兼容接口
- 本地：Ollama / LM Studio 等（无需 API Key）

## 快速开始

1. **创建虚拟环境并安装依赖**

   ```bash
   python -m venv .venv
   .venv\Scripts\activate   # Windows
   pip install -r requirements.txt
   ```

2. **配置 .env**

   - 复制 `.env.example` 为 `.env`
   - **云端**：填写 `OPENAI_API_KEY`，保持默认 `OPENAI_BASE_URL` 和 `OPENAI_MODEL`
   - **本地 Ollama**：设置
     ```
     OPENAI_BASE_URL=http://localhost:11434/v1
     OPENAI_MODEL=llama3
     ```
     （Ollama 无需 API Key）
   - **本地 LM Studio**：启动模型后设置
     ```
     OPENAI_BASE_URL=http://localhost:1234/v1
     OPENAI_MODEL=local-model
     ```

3. **运行**

   - **Web 界面**（推荐）：
     ```bash
     uvicorn app:app --reload
     ```
     浏览器访问 http://127.0.0.1:8000
   - **CLI 终端**：
     ```bash
     python main.py
     ```

## 本地模型接入说明

| 工具       | Base URL                    | 模型示例     |
|------------|-----------------------------|--------------|
| Ollama     | `http://localhost:11434/v1` | llama3, qwen2 |
| LM Studio  | `http://localhost:1234/v1`  | local-model  |
| vLLM / 其他 | 按实际部署填写              | 按实际模型名 |

本地地址（localhost / 127.0.0.1）下会自动跳过 API Key 校验。

## 项目结构

```
demo0/
├── app.py              # Web 入口（FastAPI）
├── main.py             # CLI 入口
├── requirements.txt
├── .env.example
├── README.md           # 项目说明
├── ARCHITECTURE.md     # 架构文档（详细设计说明）
├── MCP_GUIDE.md        # MCP 集成指南
├── static/
│   └── index.html      # 聊天 Web 界面
├── examples/
│   └── simple_mcp_server.py  # MCP 服务器示例
└── src/
    ├── config.py       # 配置加载
    ├── assistant.py    # AI 对话封装（支持云端/本地/MCP）
    └── mcp_client.py   # MCP 客户端实现
```

## MCP (Model Context Protocol) 支持

本项目支持 **MCP**，允许 AI 助手调用外部工具和访问上下文。

### 快速启用

1. **安装 MCP SDK**：
   ```bash
   pip install mcp
   ```

2. **配置 MCP**（在 `.env` 中）：
   ```env
   MCP_ENABLED=true
   MCP_SERVER_COMMAND=python
   MCP_SERVER_ARGS=["path/to/mcp_server.py"]
   ```

3. **使用**：AI 助手会自动发现并使用 MCP 工具

详细说明请查看 [MCP_GUIDE.md](./MCP_GUIDE.md)。

## 架构文档

详细的架构设计、模块说明、数据流和技术栈说明，请查看 [ARCHITECTURE.md](./ARCHITECTURE.md)。

## 扩展建议

- 在 `src/assistant.py` 中调整 system prompt 或默认消息
- 增加流式输出（stream）以实时显示回复
- 通过 `.env` 的 `OPENAI_BASE_URL` / `OPENAI_MODEL` 切换不同模型
