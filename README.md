# QQbot

一个基于 LLM 的智能 QQ 机器人框架，支持多平台 LLM 提供者、工具调用、记忆系统和技能系统。

！！！本项目是聊天机器人服务端，请结合NapCat客户端使用(本地客户端放在napcatQQ文件夹,个人练习项目感兴趣的可以拉取看看)！！！

## 目录

- [功能特性](#功能特性)
- [快速开始](#快速开始)
- [配置说明](#配置说明)
- [核心模块详解](#核心模块详解)
- [项目结构](#项目结构)
- [部署指南](#部署指南)
- [开发](#开发)
- [优化计划](plan/OPTIMIZATION_PLAN.md)
- [常见问题](#常见问题)
- [数据存储](#数据存储)
- [依赖](#依赖)
- [License](#license)

## 功能特性

### 核心功能

- **多 LLM 提供者支持** - 支持 Qwen、Ollama、DeepSeek 等多种 LLM 提供者
- **工具系统** - OpenAI Function Calling 格式的工具调用
- **记忆系统** - 完整的会话管理、上下文压缩、长期记忆支持
- **技能系统** - 基于 Markdown 的技能定义，支持动态加载
- **Pipeline 架构** - 可扩展的消息处理管道
- **异步架构** - 基于 asyncio 的高性能异步实现

### Pipeline 处理阶段

消息处理采用 Pipeline 模式，按顺序经过以下阶段：

| 阶段 | 功能 |
|------|------|
| **WhitelistCheckStage** | 白名单检查，支持用户白名单和群白名单 |
| **ContentSafetyStage** | 内容安全检查，检测敏感词并拦截 |
| **WakingCheckStage** | 唤醒检测，群聊 @ 唤醒，私聊全部唤醒 |
| **RateLimitStage** | 频率限制，支持 stall（等待）和 discard（丢弃）策略 |
| **PreprocessStage** | 预处理，提取消息文本、设置发送者角色 |
| **ProcessStage** | LLM 核心处理，工具调用、消息保存 |
| **RespondStage** | 响应处理，支持分段输出模式 |
| **ResultDecorateStage** | 结果装饰，添加引用回复等 |

### 工具系统

内置多种工具，支持 LLM 自主调用：

| 工具名称 | 功能描述 |
|----------|----------|
| **tavily_search** | 联网搜索工具，支持 basic/advanced 两种搜索深度，返回结构化搜索结果 |
| **share_qq_music** | QQ 音乐分享工具，支持歌名/歌手搜索，随机推荐模式，返回音乐卡片格式 |
| **save_memory** | 记忆保存工具，保存用户信息、情感事件、互动偏好、知识兴趣等 |
| **query_memory** | 记忆查询工具，从长期记忆库中查询相关记忆 |
| **read_project_file** | 项目文件读取工具，支持列出目录结构、分页读取文件内容 |
| **write_persona_file** | 人设文件写入工具，创建新的人设配置文件 |
| **generate_image** | 图片生成工具，调用通义千问图片生成 API |
| **vision_analyze** | 图片识别工具，识别图片内容并返回描述 |

### 记忆系统

完整的记忆管理架构：

| 组件 | 功能 |
|------|------|
| **SessionManager** | 会话管理，管理每个会话的状态和配置 |
| **ContextManager** | 上下文管理，维护对话上下文 |
| **ConversationManager** | 对话管理，支持多对话切换 |
| **PersonaManager** | 人设管理，加载和切换机器人人格 |
| **LongTermMemory** | 长期记忆，记录群聊背景知识 |
| **MessageStore** | 消息存储，持久化对话记录 |

#### 记忆压缩策略

| 压缩器 | 策略 |
|--------|------|
| **TruncateCompressor** | 轮次截断，保留最近的对话 |
| **LLMSummaryCompressor** | LLM 摘要，智能压缩历史对话 |
| **HybridCompressor** | 混合压缩，先尝试摘要，失败则回退截断 |

### 记忆存储服务

基于 SQLite + Faiss 的记忆存储系统：

- **按会话分表** - 每个会话独立的记忆表 `memories_{session_id}`
- **向量索引** - 每个会话独立的 Faiss 向量索引文件
- **异步保存** - 不阻塞主流程的异步保存队列
- **多类型支持** - user_info、emotional、interaction、knowledge 四种记忆类型
- **重要性评分** - 支持 0-100 的重要性评分
- **用户关联** - 支持跨会话的用户记忆关联

### 向量数据库

基于 Faiss 的向量检索系统：

- **多种索引类型** - flat（暴力搜索）、ivf（倒排索引）、hnsw（层次导航小世界图）
- **自动选择** - 根据数据规模自动选择最优索引类型
- **向量归一化** - 支持 L2 归一化
- **自动保存** - 支持自动保存和手动保存

### 技能系统

基于 Markdown 的技能定义：

```markdown
---
name: skill-name
description: 技能描述
---

# 技能内容

技能的具体提示词内容...
```

### 命令系统

支持多种管理命令：

| 命令 | 功能 |
|------|------|
| `/人设列表` | 查看可用人设列表 |
| `/切换人设 人设名称` | 切换机器人人设 |
| `/新对话` | 创建新对话 |
| `/对话列表` | 查看对话列表 |
| `/切换对话 对话ID` | 切换到指定对话 |
| `/模型列表` | 查看可用模型列表 |
| `/切换模型 模型名称` | 切换 LLM 模型 |

### LLM 提供者

| 提供者 | 支持模型 | 说明 |
|--------|----------|------|
| **Qwen** | qwen-turbo、qwen-plus、qwen-max、qwen-long | 通义千问，推荐使用 |
| **DeepSeek** | deepseek-chat、deepseek-coder | DeepSeek 模型 |
| **Ollama** | 本地部署模型 | 需要本地运行 Ollama 服务 |

### Embedding 提供者

| 提供者 | 说明 |
|--------|------|
| **Qwen Embedding** | 通义千问向量模型，推荐使用 |
| **Ollama Embedding** | 本地部署向量模型 |

### 图片生成提供者

| 提供者 | 说明 |
|--------|------|
| **Qwen Image Gen** | 通义千问图片生成 API |

### 图片识别提供者

| 提供者 | 说明 |
|--------|------|
| **Qwen Vision** | 通义千问视觉模型，支持图片理解 |

## 项目结构

```
QQbot/
├── qqbot/                      # 核心代码
│   ├── config/                 # 配置文件
│   │   └── persona/           # 人设配置
│   │       ├── group/         # 群聊人设
│   │       ├── private/       # 私聊人设
│   │       └── both/          # 通用人设
│   ├── handler/                # 消息处理器
│   │   ├── event/             # 事件定义
│   │   ├── hooks/             # 钩子系统
│   │   ├── pipeline/          # Pipeline 核心
│   │   ├── queue/             # 消息队列
│   │   └── stages/            # 处理阶段
│   ├── llm/                    # LLM 模块
│   │   ├── embedding_providers/   # 嵌入提供者
│   │   ├── image_gen_providers/   # 图片生成提供者
│   │   ├── providers/             # LLM 提供者
│   │   └── vision_providers/      # 图片识别提供者
│   ├── llm_tools/              # 工具系统
│   │   ├── image_gen_tool/     # 图片生成工具
│   │   ├── memory_tool/        # 记忆工具
│   │   ├── qqmusic_tool/       # QQ 音乐工具
│   │   ├── read_file_tool/     # 文件读取工具
│   │   ├── search_tool/        # 搜索工具
│   │   ├── vision_tool/        # 图片识别工具
│   │   └── write_tool/         # 文件写入工具
│   ├── memory/                 # 记忆系统
│   │   ├── compressor/         # 压缩器
│   │   ├── manager/            # 管理器
│   │   └── storage/            # 存储
│   ├── memory_store/           # 记忆存储服务
│   ├── platform/               # 平台适配
│   │   └── aiocqhttp_adapter/  # aiocqhttp 适配器
│   ├── skills/                 # 技能系统
│   │   └── skills/             # 技能文件目录
│   └── vector_db/              # 向量数据库
├── deploy/                     # 部署脚本
│   ├── napcat/                 # NapCat 配置模板
│   │   └── napcat.json
│   └── supervisor/             # Supervisor 部署方案
│       ├── install.sh
│       ├── manage.sh
│       └── qqbot.conf
├── docs/                       # 文档
│   ├── SKILL_SYSTEM_GUIDE.md   # 技能系统指南
│   └── superpowers/            # 设计文档
│       └── specs/
│           └── 2026-06-22-deployment-design.md
├── data/                       # 数据目录（运行时生成）
│   ├── memory.db               # 记忆数据库
│   ├── memory_store.db         # 记忆存储数据库
│   └── vector_store/           # 向量索引
├── main.py                     # Python 入口文件
├── launcher.go                 # Go 启动器源码
├── 启动机器人.exe               # Go 启动器（Windows）
├── requirements.txt            # Python 依赖
├── pytest.ini                  # 测试配置
└── README.md                   # 项目文档
```

## 快速开始

### 环境要求

- Python 3.10+
- NapCat 或 LLOneBot 等 QQ 协议实现

### 配置环境变量

项目通过环境变量读取 API Key，创建 `.env` 文件或设置环境变量：

```bash
# 必填：通义千问 API Key（用于 LLM、Embedding、图片生成、Vision）
DASHSCOPE_API_KEY=your_dashscope_api_key

# 可选：DeepSeek API Key（使用 DeepSeek 模型时需要）
DEEPSEEK_API_KEY=your_deepseek_api_key

# 可选：Tavily API Key（使用联网搜索工具时需要）
TAVILY_API_KEY=your_tavily_api_key
```

### 安装依赖

```bash
pip install -r requirements.txt
```

### 运行

**方式一：Go 启动器（推荐 Windows 用户）**

项目包含一个 Go 语言编写的启动器，双击 `启动机器人.exe` 即可运行：
- 自动检测并使用 `.venv` 虚拟环境
- 实时显示带时间戳的日志输出
- 解决中文编码和 Emoji 显示问题
- 进程异常退出时不会闪退，方便查看错误信息

**方式二：命令行启动**

```bash
# 直接运行
python main.py

# 或使用虚拟环境
.venv/Scripts/python.exe main.py
```

### NapCat 对接配置

QQbot 使用反向 WebSocket 模式，NapCat 主动连接 QQbot 的 6199 端口。在 NapCat 配置中设置：

```json
{
  "reverseWs": {
    "enable": true,
    "urls": ["ws://127.0.0.1:6199/ws"]
  },
  "messagePostFormat": "array"
}
```

> ⚠️ **注意**：`messagePostFormat` 必须设为 `array`，QQbot 要求消息格式为数组。

---

## 配置说明

### LLM 模型配置

在 `qqbot/llm/providers/config/` 目录下修改各提供者的配置：

| 文件 | 配置项 |
|------|--------|
| `qwen_config.py` | 通义千问模型、温度、max_tokens 等 |
| `ds_config.py` | DeepSeek 模型配置 |
| `ollama_config.py` | 本地 Ollama 模型配置 |

**切换模型示例**（修改 `qwen_config.py`）：

```python
class QwenConfig(LLMConfig):
    def __init__(
        self,
        model: str = "qwen-max",  # 修改为 qwen-max
        temperature: float = 0.7,  # 调整温度
        ...
    ):
```

### 人设配置

人设文件位于 `qqbot/config/persona/` 目录，按使用场景分类：

```
persona/
├── both/          # 群聊和私聊通用
│   └── default.txt
├── group/         # 群聊专用
│   └── xxx.txt
└── private/       # 私聊专用
    └── xxx.txt
```

**人设文件格式**：

```
[第一行：人设名称]
[空行]
[人设提示词内容...]
```

**切换人设命令**：
- `/人设列表` - 查看可用人设
- `/切换人设 人设名称` - 切换人设

### 记忆配置

在 `qqbot/memory/config/memory_config.py` 中配置：

- `max_context_tokens` - 最大上下文 Token 数
- `compression_strategy` - 压缩策略（truncate/llm_summary/hybrid）
- `enable_long_term_memory` - 是否启用长期记忆

### 白名单配置

在 `qqbot/handler/config/handler_config.py` 中配置：

- `user_whitelist` - 用户白名单
- `group_whitelist` - 群白名单
- `enable_whitelist` - 是否启用白名单

### 工具配置

在 `qqbot/llm_tools/tools_config.py` 中配置 Tavily 搜索：

```python
@dataclass
class ToolsConfig:
    tavily_api_key = os.environ.get("TAVILY_API_KEY", "")
    show_search_sources: bool = True  # 是否显示搜索来源
```

---

## 核心模块详解

### 工具系统

工具继承 `BaseTool` 基类，实现 `definition` 和 `execute` 方法：

```python
from qqbot.llm_tools.base import BaseTool, ToolDefinition, ToolParameter

class MyTool(BaseTool):
    @property
    def definition(self) -> ToolDefinition:
        return ToolDefinition(
            name="my_tool",
            description="工具描述",
            parameters=[
                ToolParameter(
                    name="param1",
                    type="string",
                    description="参数描述",
                    required=True,
                ),
            ],
        )
    
    async def execute(self, **kwargs) -> str:
        return "执行结果"
```

### 记忆系统

记忆系统支持四种记忆类型：

- `user_info` - 用户个人信息（名字、生日、喜好等）
- `emotional` - 情感事件（重要经历、情感故事）
- `interaction` - 互动偏好（聊天风格、亲密程度）
- `knowledge` - 知识兴趣（专业技能、兴趣爱好）

### 技能系统

技能通过 Markdown 文件定义，放置在 `skills/` 目录下：

```markdown
---
name: skill-name
description: 技能描述
---

# 技能内容

技能的具体提示词内容...
```

## 依赖

主要依赖：

| 依赖 | 用途 |
|------|------|
| `aiocqhttp` | QQ 协议适配 |
| `openai` | OpenAI API 客户端 |
| `langchain` | LangChain 框架 |
| `faiss-cpu` | 向量检索 |
| `sqlmodel` | 数据库 ORM |
| `tiktoken` | Token 计数 |
| `httpx` | HTTP 客户端 |
| `aiofiles` | 异步文件操作 |
| `jieba` | 中文分词 |
| `rank_bm25` | BM25 检索 |

## 开发

### 添加新的处理阶段

1. 继承 `Stage` 基类
2. 实现 `initialize` 和 `process` 方法
3. 在 `qqbot/handler/pipeline/bootstrap.py` 中注册

```python
from qqbot.handler.pipeline.stage import Stage

class MyStage(Stage):
    async def initialize(self, ctx):
        self.ctx = ctx

    async def process(self, event):
        # 处理逻辑
        yield  # 继续传播
```

### 添加新的 LLM 提供者

1. 继承 `BaseProvider` 基类
2. 实现必要的方法
3. 在 `qqbot/llm/register.py` 中注册

### 添加新的工具

1. 在 `qqbot/llm_tools/` 下创建新目录
2. 继承 `BaseTool` 基类
3. 实现工具定义和执行逻辑
4. 在 `qqbot/llm_tools/manager.py` 中注册

### 添加新的技能

1. 在 `qqbot/skills/skills/` 目录下创建新文件夹
2. 添加 `SKILL.md` 文件，格式如下：

```markdown
---
name: skill-name
description: 技能描述
---

# 技能内容

具体的提示词内容...
```

---

## 常见问题

### 1. 机器人无响应

- 检查 NapCat 是否已登录 QQ
- 检查 NapCat 配置中 `messagePostFormat` 是否为 `array`
- 检查反向 WebSocket 地址是否正确（`ws://127.0.0.1:6199/ws`）
- 查看日志：`docker compose logs -f qqbot`

### 2. API Key 错误

- 确认环境变量是否正确设置
- Docker 部署检查 `.env` 文件
- 裸机部署检查环境变量或 `.env` 文件

### 3. 模型切换无效

- 确认模型名称正确（使用 `/模型列表` 查看）
- 检查对应的 API Key 是否配置

### 4. 记忆不保存

- 检查 `data/` 目录权限
- 查看 `qqbot/memory/config/memory_config.py` 中 `enable_long_term_memory` 配置

### 5. 搜索工具报错

- 确认 `TAVILY_API_KEY` 已配置
- 检查网络连接

## 数据存储

```
data/
├── memory.db              # 记忆数据库
├── memory_store.db        # 记忆存储数据库
└── vector_store/          # 向量索引
    └── memory_vectors/
        ├── {session_id}.index
        └── ...
```

## 部署指南

项目提供两种部署方案，详见 [部署文档](docs/superpowers/specs/2026-06-22-deployment-design.md)：

### Docker 部署（推荐）

```bash
cd deploy/docker
cp .env.example .env
# 编辑 .env 填入 API Key
vim .env
./start.sh
```

### 裸机部署

```bash
cd deploy/bare
./install.sh
# 编辑 .env 填入 API Key
vim .env
./start.sh
```

### 常用操作

```bash
# Docker 查看日志
docker compose logs -f qqbot

# Docker 重启服务
docker compose restart qqbot

# 裸机停止服务
./stop.sh

# systemd 管理服务
sudo systemctl restart qqbot
```

---

### 为了防止api key暴露和保持仓库干净所以删除重建了仓库

<img width="1382" height="432" alt="image" src="https://github.com/user-attachments/assets/191fc5f7-279c-46e2-84d1-4ca570b8b642" />


## License

MIT
