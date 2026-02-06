# AI 助手项目架构文档

## 1. 项目概述

本项目是一个基于 OpenAI 兼容 API 的 AI 对话助手，支持多种部署方式和使用场景：

- **多接口支持**：Web 界面（FastAPI）和 CLI 终端
- **多模型支持**：云端模型（OpenAI）和本地模型（Ollama、LM Studio 等）
- **会话管理**：Web 端支持多会话隔离，CLI 端单会话
- **统一抽象**：通过 OpenAI SDK 统一访问不同模型提供商

## 2. 架构设计

### 2.1 整体架构图

```
┌─────────────────────────────────────────────────────────┐
│                     用户层                              │
├──────────────────┬──────────────────────────────────────┤
│  Web 浏览器      │         CLI 终端                     │
└────────┬─────────┴──────────┬──────────────────────────┘
         │                    │
         ▼                    ▼
┌─────────────────┐  ┌──────────────────┐
│   app.py        │  │    main.py       │
│  (FastAPI)      │  │   (CLI入口)      │
└────────┬────────┘  └────────┬─────────┘
         │                    │
         └──────────┬─────────┘
                    │
                    ▼
         ┌──────────────────┐
         │  src/assistant.py│
         │   AIAssistant    │
         └────────┬─────────┘
                  │
         ┌─────────┴─────────┐
         │                    │
         ▼                    ▼
┌──────────────┐    ┌─────────────────┐
│ src/config.py│    │  OpenAI SDK     │
│  (配置管理)   │    │  (统一接口)     │
└──────────────┘    └────────┬────────┘
                             │
                    ┌────────┴────────┐
                    │                 │
                    ▼                 ▼
            ┌──────────────┐  ┌──────────────┐
            │  云端模型     │  │  本地模型     │
            │ (OpenAI API) │  │ (Ollama等)   │
            └──────────────┘  └──────────────┘
```

### 2.2 分层架构

项目采用**分层架构**设计，各层职责清晰：

1. **配置层** (`src/config.py`)
   - 职责：从环境变量加载配置
   - 输入：`.env` 文件
   - 输出：配置常量（API Key、Base URL、Model）

2. **业务逻辑层** (`src/assistant.py`)
   - 职责：封装 AI 对话逻辑
   - 核心类：`AIAssistant`
   - 功能：消息历史管理、模型调用、会话清理

3. **接口层**
   - **Web 接口** (`app.py`)：FastAPI 应用，提供 REST API 和 Web 界面
   - **CLI 接口** (`main.py`)：命令行交互式对话

4. **前端层** (`static/index.html`)
   - 单页应用（SPA）
   - 使用原生 JavaScript，无框架依赖
   - 深色主题 UI

## 3. 核心模块详解

### 3.1 配置模块 (`src/config.py`)

**职责**：统一管理项目配置

**实现要点**：
- 使用 `python-dotenv` 从 `.env` 文件加载环境变量
- 提供默认值，确保配置缺失时也能运行
- 配置项：
  - `OPENAI_API_KEY`：API 密钥（本地模型可为空）
  - `OPENAI_BASE_URL`：API 基础地址
  - `OPENAI_MODEL`：模型名称

**设计模式**：配置单例模式（模块级常量）

### 3.2 AI 助手核心类 (`src/assistant.py`)

**职责**：封装与 LLM 的交互逻辑

**核心类：`AIAssistant`**

#### 3.2.1 类结构

```python
class AIAssistant:
    - api_key: str          # API 密钥
    - base_url: str         # API 基础地址
    - model: str            # 模型名称
    - _client: OpenAI       # OpenAI 客户端（延迟初始化）
    - _messages: List[Dict] # 对话历史
```

#### 3.2.2 关键方法

1. **`__init__()`**：初始化配置
   - 支持参数注入，便于测试和自定义
   - 优先使用传入参数，其次使用环境变量

2. **`client` (property)**：延迟初始化客户端
   - 使用单例模式，避免重复创建
   - 自动判断本地/云端，处理 API Key 逻辑

3. **`chat()`**：发送消息并获取回复
   - 维护对话历史（追加用户消息和 AI 回复）
   - 返回 AI 回复内容

4. **`clear_history()`**：清空对话历史

#### 3.2.3 设计模式

- **延迟初始化**：`client` 属性在首次访问时创建
- **策略模式**：通过 `base_url` 切换不同的模型提供商
- **模板方法**：统一的 `chat()` 接口，内部适配不同模型

### 3.3 Web 接口 (`app.py`)

**职责**：提供 HTTP API 和 Web 界面

**技术栈**：FastAPI + Pydantic

#### 3.3.1 会话管理

```python
_sessions: dict[str, AIAssistant] = {}
```

- 使用内存字典存储会话
- Key：`session_id` (UUID)
- Value：`AIAssistant` 实例
- 每个会话独立维护对话历史

#### 3.3.2 API 端点

1. **`POST /api/chat`**
   - 请求体：`ChatRequest` (message, session_id)
   - 响应：`ChatResponse` (reply, session_id)
   - 功能：发送消息并获取 AI 回复

2. **`POST /api/clear`**
   - 请求体：`ClearRequest` (session_id)
   - 响应：`{"ok": True}`
   - 功能：清空指定会话的历史

3. **`GET /`**
   - 响应：HTML 页面
   - 功能：返回前端界面

#### 3.3.3 静态文件服务

```python
app.mount("/static", StaticFiles(directory="static"))
```

- 挂载 `static` 目录为静态文件服务
- 前端资源通过 `/static/` 路径访问

### 3.4 CLI 接口 (`main.py`)

**职责**：提供命令行交互式对话

**特点**：
- 单会话模式（一个进程一个会话）
- 简单的命令处理：
  - `quit`/`exit`/`q`：退出程序
  - `clear`：清空对话历史
- 异常处理：配置错误和请求失败都有友好提示

### 3.5 前端界面 (`static/index.html`)

**技术栈**：原生 HTML + CSS + JavaScript（无框架）

**功能特性**：
- 实时聊天界面
- 会话持久化（localStorage）
- 自动滚动到最新消息
- 加载状态指示
- 错误提示
- 清空对话功能

**UI 设计**：
- 深色主题
- 响应式布局
- 现代化设计风格

## 4. 数据流

### 4.1 Web 端数据流

```
用户输入
  ↓
前端 JavaScript (fetch)
  ↓
POST /api/chat
  ↓
FastAPI 路由处理
  ↓
_get_or_create_assistant() → 获取或创建 AIAssistant
  ↓
assistant.chat(message)
  ↓
OpenAI SDK → 模型 API
  ↓
返回回复
  ↓
前端更新 UI
```

### 4.2 CLI 端数据流

```
用户输入 (stdin)
  ↓
main.py 主循环
  ↓
AIAssistant.chat()
  ↓
OpenAI SDK → 模型 API
  ↓
输出到终端 (stdout)
```

### 4.3 配置加载流程

```
.env 文件
  ↓
python-dotenv 加载
  ↓
src/config.py 读取环境变量
  ↓
AIAssistant 初始化时使用配置
```

## 5. 技术栈

### 5.1 后端技术

| 技术 | 版本 | 用途 |
|------|------|------|
| Python | 3.10+ | 编程语言 |
| FastAPI | >=0.109.0 | Web 框架 |
| Uvicorn | >=0.27.0 | ASGI 服务器 |
| OpenAI SDK | >=1.12.0 | 统一模型接口 |
| python-dotenv | >=1.0.0 | 环境变量管理 |
| Pydantic | (FastAPI 依赖) | 数据验证 |

### 5.2 前端技术

| 技术 | 用途 |
|------|------|
| HTML5 | 页面结构 |
| CSS3 | 样式设计（深色主题） |
| JavaScript (ES6+) | 交互逻辑 |
| Fetch API | HTTP 请求 |

### 5.3 模型支持

| 类型 | 工具 | Base URL | 说明 |
|------|------|----------|------|
| 云端 | OpenAI | `https://api.openai.com/v1` | 需要 API Key |
| 本地 | Ollama | `http://localhost:11434/v1` | 无需 API Key |
| 本地 | LM Studio | `http://localhost:1234/v1` | 无需 API Key |
| 本地 | vLLM | 自定义 | 按实际部署 |

## 6. 设计模式与最佳实践

### 6.1 设计模式

1. **单例模式**
   - `AIAssistant.client`：延迟初始化，确保只创建一个客户端实例

2. **策略模式**
   - 通过 `base_url` 切换不同的模型提供商
   - 统一的接口，不同的实现

3. **工厂模式**
   - `_get_or_create_assistant()`：根据 session_id 创建或获取助手实例

4. **依赖注入**
   - `AIAssistant.__init__()` 支持参数注入，便于测试和自定义

### 6.2 最佳实践

1. **配置管理**
   - 使用环境变量，避免硬编码
   - 提供默认值，提高容错性
   - `.env` 文件不提交到版本控制

2. **错误处理**
   - 分层错误处理：配置错误、API 错误、业务错误
   - 友好的错误提示

3. **代码组织**
   - 模块化设计，职责清晰
   - 统一的代码风格和命名规范

4. **安全性**
   - API Key 不暴露在前端代码
   - 输入验证（Pydantic）
   - 本地模型自动跳过 API Key 校验

## 7. 扩展建议

### 7.1 功能扩展

1. **流式输出**
   - 使用 OpenAI SDK 的 `stream=True` 参数
   - Web 端使用 Server-Sent Events (SSE) 或 WebSocket
   - 实时显示 AI 回复，提升用户体验

2. **多模态支持**
   - 支持图片输入（vision 模型）
   - 支持文件上传和解析

3. **会话持久化**
   - 将会话存储到数据库（SQLite/PostgreSQL）
   - 支持会话历史查询和恢复

4. **用户认证**
   - 添加用户登录系统
   - 会话与用户绑定
   - 权限管理

5. **模型切换**
   - Web 界面提供模型选择器
   - 支持运行时切换模型

### 7.2 性能优化

1. **缓存机制**
   - 缓存常见问题的回复
   - 使用 Redis 存储会话数据

2. **异步处理**
   - FastAPI 已支持异步，可进一步优化
   - 批量请求处理

3. **连接池**
   - HTTP 客户端连接池
   - 数据库连接池（如添加数据库）

### 7.3 架构优化

1. **微服务化**
   - 将 AI 服务独立为微服务
   - API 网关统一管理

2. **消息队列**
   - 使用消息队列处理高并发请求
   - 异步任务处理

3. **监控与日志**
   - 添加日志系统（如 loguru）
   - 性能监控（如 Prometheus）
   - 错误追踪（如 Sentry）

## 8. 项目结构

```
demo0/
├── app.py                 # Web 入口（FastAPI 应用）
├── main.py               # CLI 入口
├── requirements.txt      # Python 依赖
├── .env.example          # 环境变量示例
├── .gitignore           # Git 忽略文件
├── README.md            # 项目说明
├── ARCHITECTURE.md      # 架构文档（本文档）
├── static/              # 静态文件目录
│   └── index.html       # 前端界面
└── src/                 # 源代码目录
    ├── __init__.py      # 包初始化
    ├── config.py        # 配置管理
    └── assistant.py     # AI 助手核心类
```

## 9. 依赖关系图

```
app.py
  ├── FastAPI
  ├── src.assistant.AIAssistant
  │     ├── src.config (配置)
  │     └── OpenAI SDK
  └── static/index.html

main.py
  └── src.assistant.AIAssistant
        ├── src.config (配置)
        └── OpenAI SDK
```

## 10. 总结

本项目采用**清晰的分层架构**，通过**统一的 OpenAI SDK 接口**实现了对多种模型提供商的支持。设计上注重：

- **可扩展性**：易于添加新的模型提供商
- **可维护性**：模块化设计，职责清晰
- **用户体验**：提供 Web 和 CLI 两种使用方式
- **灵活性**：支持云端和本地模型切换

整体架构简洁高效，适合快速开发和迭代。
