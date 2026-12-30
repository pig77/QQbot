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

- **按会话选择模型** - 通过 LangChain 调用千问、DeepSeek 等聊天模型，私聊和群聊可以分别指定模型
- **工具系统** - OpenAI Function Calling 格式的工具调用
- **记忆系统** - 完整的会话管理、上下文压缩、长期记忆支持
- **技能系统** - 基于 Markdown 的技能定义，支持动态加载
- **Pipeline 架构** - 可扩展的消息处理管道
- **异步架构** - 基于 asyncio 的高性能异步实现

### Pipeline 处理阶段

消息处理采用 Pipeline 模式，按顺序经过以下阶段：

| 阶段 | 功能 |
|------|------|
| **WakingCheckStage** | 唤醒检测，群聊 @ 唤醒，私聊全部唤醒 |
| **WhitelistCheckStage** | 私聊检查用户白名单，群聊检查群白名单 |
| **RateLimitStage** | 频率限制，支持 stall（等待）和 discard（丢弃）策略 |
| **ContentSafetyStage** | 内容安全检查，检测敏感词并拦截 |
| **PreprocessStage** | 提取并保留消息原文，角色沿用 QQ 入口核验结果 |
| **ProcessStage** | 检查管理命令权限，生成回复，按本轮权限调用工具并保存聊天记录 |
| **ResultDecorateStage** | 转义普通文本，按配置添加 @ 回复 |
| **RespondStage** | 响应处理，支持分段输出模式 |

### 工具系统

普通聊天模式根据服务配置、当前角色和本轮剩余额度向模型展示工具。分段输出模式只生成文本。

| 工具名称 | 需要的服务 | 默认允许范围 |
| --- | --- | --- |
| `tavily_search` | `TAVILY_API_KEY` | 私聊和群聊 |
| `share_qq_music` | QQ 音乐搜索接口 | 私聊和群聊 |
| `analyze_image` | 视觉模型、独立密钥和本条消息中可用的图片 | 私聊和群聊，按附件编号选图 |
| `query_memory` | 已启用向量服务且记忆库初始化成功 | 仅当前私聊 |

聊天模型暂时不能读取项目文件、写人设、保存向量记忆或付费生图。SQLite 聊天记录仍正常保存。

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
| `/模型列表` | 查看配置有效的模型别名、默认值和本会话选择 |
| `/切换模型 ds` | 只为当前会话指定聊天模型。群聊限群主或管理员操作 |
| `/切换模型 默认` | 清除当前会话的选择，恢复跟随全局默认模型 |

### LLM 提供者

| 提供者 | 支持模型 | 说明 |
|--------|----------|------|
| **OpenAI 兼容接口** | 由 `MODELS__QWEN__MODEL` 指定 | 示例别名 `qwen` |
| **DeepSeek** | 由 `MODELS__DS__MODEL` 指定 | 示例别名 `ds` |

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
│   │   ├── factory.py             # 按别名创建和复用 LangChain 聊天模型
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

首次使用时复制 [.env.example](.env.example) 为项目根目录的 `.env`，已有配置请只补缺少的字段。系统环境变量优先。保留示例里的服务类型和密钥变量名，填好所用模型的地址、模型 ID 和密钥。

```bash
# 只使用 DeepSeek 时，在示例配置里设置以下字段。真实密钥只填在 DEEPSEEK_API_KEY。
DEFAULT_MODEL=ds
DEEPSEEK_API_KEY=
MODELS__DS__API_KEY_ENV=DEEPSEEK_API_KEY
```

### 安装依赖

```bash
pip install -r requirements.txt
```

### NapCat 对接配置

启用 QQ 前需要配置反向 WebSocket 连接。缺少令牌时，QQbot 会在启动监听前停止。单独检查模型配置无需令牌。

1. 在本机运行 `python -c "import secrets; print(secrets.token_urlsafe(32))"` 生成独立令牌。把它填入项目根目录 `.env` 的 `ONEBOT_ACCESS_TOKEN`，不要复用模型密钥。
2. 在 NapCat 的网络配置中添加并启用 WebSocket 客户端，地址填 `ws://127.0.0.1:6199/ws`，消息格式选 `array`，`token` 填同一个值，无需添加 `Bearer` 前缀。保存后重启服务。
3. 手工编辑时，可参照 [NapCat 模板](deploy/napcat/napcat.json) 将 `network.websocketClients` 中的客户端加入当前账号的 `config/onebot11_<QQ号>.json`。保留原有其他配置，真实令牌只填在本机配置里。

默认监听 `ONEBOT_HOST=127.0.0.1` 和 `ONEBOT_PORT=6199`，`ONEBOT_ALLOWED_IPS` 默认仅允许本机回环地址。跨主机部署时，通过安全通道连接，调整监听地址及客户端目标地址，并把服务端实际看到的来源 IP 逐个填入允许名单，用英文逗号分隔。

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

---

## 配置说明

### LLM 模型配置

启动前可运行 `python -m qqbot.config.settings` 检查配置。该命令只做本地校验，不验证账号额度、模型权限或网络连通性。

每次聊天优先使用会话保存的模型别名。没有指定时读取 `DEFAULT_MODEL`，省略该项时默认用 `qwen`。显式选择 `qwen` 和选择“默认”有区别。例如私聊指定 `ds`，群聊跟随默认值。把默认值从 `qwen` 改为 `ds` 再改回，每次重启后群聊跟着变化，私聊一直用 `ds`。

| 配置项 | 用途 |
| --- | --- |
| `SUMMARY_MODEL` | 单独指定摘要别名，留空使用启动时的默认模型。显式指定的别名失效时停用模型摘要 |
| `EMBEDDING_PROVIDER` | 默认 `off`，聊天历史仍保存在 SQLite。选 `ollama` 使用本地向量，选 `qwen` 会使用 `DASHSCOPE_API_KEY` 将记忆原文发往云端 |
| `EMBEDDING_MODEL`、`EMBEDDING_DIMENSIONS` | 切换后首次存取该会话的向量记忆时按 SQLite 原文重建索引，旧版本保留供切回时核对 |
| `VISION_MODEL`、`VISION_API_KEY` | 识图模型和专用密钥，缺密钥时关闭 |
| `IMAGE_GEN_MODEL`、`IMAGE_GEN_API_KEY` | 保留给生图服务。当前聊天入口不会调用付费生图 |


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

### 白名单和管理命令

[HandlerConfig](qqbot/handler/config/handler_config.py) 中的 `enable_whitelist` 默认关闭。开启后，私聊仅检查 `user_whitelist` 中的 QQ 号，群聊仅检查 `group_whitelist` 中的群号。编号填写字符串，某个名单为空就拒绝该类会话。

群内切换模型、切换人设等管理命令只允许群主和管理员执行。角色取自通过连接认证的群事件，缺失、未知或匿名角色按普通成员处理。私聊只能修改自己的会话。

### 工具配置

普通聊天使用 `tool_choice="auto"`。模型根据问题选择工具，服务端逐次核验权限。填好 `TAVILY_API_KEY` 并重启后，默认所有角色都可以搜索。例如群员问“明天去杭州西湖需要带伞吗”，模型可以主动查天气。分段输出模式暂时只生成正文。

在 `.env` 中按工具设置允许的角色，重启后生效。下面保留全员搜索与点歌。如果只允许群主和管理员使用某项已开放的工具，可将对应值改为 `admin,owner`。填 `off` 可关闭该工具。

```dotenv
TOOL_ROLES__TAVILY_SEARCH=private,member,admin,owner
TOOL_ROLES__SHARE_QQ_MUSIC=private,member,admin,owner
```

角色按名单逐个匹配，`member` 代表普通群成员。记忆查询目前仅接受 `private` 或 `off`。完整默认值见 [.env.example](.env.example)。

每条唤醒消息最多执行 8 次工具，其中搜索最多 2 次。实际发起的调用即使失败也计入额度，新消息重新计数。关闭向量服务不影响搜索和点歌。未配置搜索密钥时，模型仍可聊天，并会收到提示，要求它说明无法核实实时资料。

---

## 核心模块详解

### 工具系统

以联网搜索为例，启动时 [bootstrap.py](qqbot/handler/pipeline/bootstrap.py) 检查搜索密钥和角色配置。收到消息后，[create_runtime](qqbot/llm_tools/runtime.py) 保存本轮会话、发起人、角色、任务编号和附件。[ToolManager](qqbot/llm_tools/manager.py) 先根据权限筛选工具，再逐次检查模型返回的工具名、参数和额度。

搜索只接收 `query` 和可选的 `search_depth`。如果模型额外传入 `role` 或 `session_id`，整次调用会被拒绝。聊天正文和搜索结果中的文字不会改变权限。

每条助手回复在 SQLite 中有独立的 `tool_history` 字段。它记录当轮的工具名、执行状态和必要的数量或图片序号，供后续追问和生成摘要使用。这里不复制网页正文、记忆原文、图片地址或调用参数。历史里出现过某个工具，不会让当前发言人获得该工具的权限。

启动时自动为已有私聊和群聊消息表补列，旧回复的记录留空。已经写入的聊天正文保持原样。新工具应返回 `ToolResult`，将本轮要读的内容放在 `text`，用 `status` 区分成功、无结果、失败和未执行。`summary` 只填写由程序确定的简短说明。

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
| `aiocqhttp`、`quart` | QQ 协议适配和反向 WebSocket 入口校验 |
| `openai` | 向量与识图服务使用的客户端 |
| `langchain`、`langchain-openai`、`langchain-deepseek` | 聊天、工具调用和摘要 |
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

### 添加聊天模型

1. 对于已支持的接口，复制 [.env.example](.env.example) 中一组 `MODELS__别名__字段` 配置到本机 `.env`，统一替换别名。例如将 `MODELS__DS__` 换为 `MODELS__PRO__`。
2. 填写账号可用的模型 ID 和地址。`API_KEY_ENV` 填已有密钥的变量名，同一服务的不同模型可以共用密钥。
3. 重启后用 `/模型列表` 检查别名，再用 `/切换模型 pro` 测试当前会话。[模型工厂](qqbot/llm/factory.py) 按别名复用客户端，聊天和摘要各自选择模型。

### 添加新的工具

1. 在 `qqbot/llm_tools/` 下继承 `BaseTool`，用 `definition` 声明业务参数和范围，用 `execute` 执行。需要身份时从 `runtime.context` 读取。
2. 在 [ToolRoles](qqbot/config/settings.py) 中声明同名工具允许的角色，更新 `.env.example`。
3. 在 [bootstrap.py](qqbot/handler/pipeline/bootstrap.py) 检查服务依赖，再调用 `ctx.tool_manager.register(...)`。有额外限制时，在 `ToolManager.allowed` 中统一判断。
4. 分别验证有权限、无权限、参数错误及服务未配置的情况，检查拒绝时没有调用外部服务。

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

- 检查 NapCat 是否已登录 QQ，客户端令牌与 `ONEBOT_ACCESS_TOKEN` 是否一致，来源地址是否已获允许
- 检查 NapCat 配置中 `messagePostFormat` 是否为 `array`
- 检查反向 WebSocket 地址是否正确（`ws://127.0.0.1:6199/ws`）
- 查看日志：`docker compose logs -f qqbot`

### 2. API Key 错误

- 确认环境变量是否正确设置
- Docker 部署检查 `.env` 文件
- 裸机部署检查环境变量或 `.env` 文件

### 3. 模型切换无效

- 用 `/模型列表` 确认别名可用，群内切换需要群主或管理员身份。修改配置后需要重启。
- 会话指定的别名失效时，重新选择或使用 `/切换模型 默认`。机器人不会自动把请求转发给其他服务。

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
└── vector_store/          # 启用向量记忆后创建
    ├── memory_store.db    # 可用于重建索引的记忆原文
    └── memory_vectors/
        ├── {session_id}.v1-{服务}-{模型}-{维度}.index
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
