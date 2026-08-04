# QQBot Skill 系统使用指南

## 概述

QQBot 的 Skill 系统参考 AstrBot 实现，提供了一种简洁的方式来为机器人添加特定能力。Skill 通过 `SKILL.md` 文件定义，包含指令和规则，会被自动注入到系统提示词中，让 Agent 能够自动发现和使用这些能力。

## 架构设计

```
qqbot/skills/
├── __init__.py          # 模块导出
├── entities.py          # Skill, SkillMetadata 实体类
├── manager.py           # SkillManager + build_skills_prompt
└── skills/              # Skill 定义目录
    └── brother/
        └── SKILL.md     # Skill 定义文件
```

### 核心组件

| 组件 | 文件 | 功能 |
|------|------|------|
| `Skill` | `entities.py` | Skill 实体，包含元数据和内容 |
| `SkillMetadata` | `entities.py` | Skill 元数据（name, description） |
| `SkillManager` | `manager.py` | Skill 管理器，负责加载、查询 |
| `build_skills_prompt()` | `manager.py` | 构建 Skills 提示词 |

## 如何创建 Skill

### 1. 创建 Skill 目录

在 `qqbot/skills/skills/` 下创建一个新目录：

```
qqbot/skills/skills/
└── my-skill/
    └── SKILL.md
```

### 2. 编写 SKILL.md

SKILL.md 文件包含 YAML frontmatter 和 Markdown 内容：

```markdown
---
name: my-skill
description: 这是一个示例 Skill，用于演示如何创建 Skill。
---

# My Skill

## 这个 Skill 做什么

详细描述这个 Skill 的功能和用途...

## 使用规则

1. 规则一：...
2. 规则二：...

## 示例

用户：...
Skill：...
```

### 3. YAML Frontmatter 字段

| 字段 | 必需 | 说明 |
|------|------|------|
| `name` | 是 | Skill 的唯一标识名称 |
| `description` | 是 | Skill 的简短描述（用于提示词中展示） |

## 如何关联 Skill 到 Persona

### 方法一：在 Persona 文件中配置

在 Persona 文件头部添加 `# skills:` 行：

```
# description: 默认人设
# skills: brother-skill, my-skill

你是一个友好的助手...
```

多个 Skill 用逗号分隔。

### 方法二：不配置（使用所有 Skill）

如果 Persona 文件中没有 `# skills:` 配置，系统会自动加载所有可用的 Skills。

### Persona 文件位置

```
qqbot/config/persona/
├── both/       # 群聊和私聊都可用的 Persona
│   └── default.txt
├── group/      # 仅群聊可用
└── private/    # 仅私聊可用
```

## 工作流程

```
┌─────────────────────────────────────────────────────────────┐
│                      消息处理流程                             │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│  1. Bootstrap 初始化                                         │
│     - SkillManager.load_skills() 加载所有 Skill              │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│  2. ProcessStage 处理消息                                    │
│     - 获取当前 Persona                                       │
│     - 获取 Persona 关联的 Skills                             │
│     - 构建 Skills 提示词                                     │
│     - 注入到系统提示词                                       │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│  3. LLM 调用                                                 │
│     - 系统提示词包含 Skills 信息                             │
│     - Agent 根据任务自动发现和使用 Skill                     │
└─────────────────────────────────────────────────────────────┘
```

## 代码示例

### 加载 Skill

```python
from qqbot.skills import SkillManager

# 创建管理器
manager = SkillManager("qqbot/skills/skills")

# 加载所有 Skill
skills = manager.load_skills()
print(f"已加载 {len(skills)} 个 Skills")

# 获取指定 Skill
skill = manager.get_skill("brother-skill")
print(skill.metadata.name)
print(skill.metadata.description)
print(skill.content)
```

### 构建提示词

```python
from qqbot.skills import SkillManager, build_skills_prompt

manager = SkillManager()
skills = manager.load_skills()

# 构建 Skills 提示词
prompt = build_skills_prompt(skills)
print(prompt)
```

### 在 Pipeline 中使用

ProcessStage 会自动处理 Skill 注入：

```python
# 在 ProcessStage.process() 中
if self.skill_manager:
    # 获取当前 Persona 关联的 Skills
    persona = self.persona_manager.get_group_persona(event.session_id)
    
    if persona:
        skill_names = persona.get_skills()
        if skill_names:
            # 使用 Persona 指定的 Skills
            skills = self.skill_manager.get_skills_by_names(skill_names)
        else:
            # 使用所有可用 Skills
            skills = self.skill_manager.list_skills()
    else:
        skills = self.skill_manager.list_skills()
    
    if skills:
        from qqbot.skills import build_skills_prompt
        skill_prompt = build_skills_prompt(skills)
        working_memory.system_prompt += skill_prompt
```

## Skills 提示词格式

当 Skills 被注入时，系统提示词会包含以下内容：

```
## Skills
You have many useful skills that can help you accomplish various tasks.

### Available skills
- **brother-skill**: Distill the bros in your life — real brothers, internet brothers...
- **my-skill**: 这是一个示例 Skill...

### Skill Rules
1. **Discovery**: 使用 Skill 前，必须先读取其 SKILL.md 文件了解完整内容
2. **Trigger**: 当用户请求或任务与 Skill 描述匹配时，自动使用该 Skill
3. **Usage**: 通过 read_file 工具读取 SKILL.md 文件，然后按照其中的指令执行

### Skill Files
- brother-skill: `qqbot/skills/skills/brother/SKILL.md`
- my-skill: `qqbot/skills/skills/my-skill/SKILL.md`
```

## 最佳实践

### 1. Skill 命名

- 使用小写字母和连字符：`brother-skill`、`code-review`
- 名称应简洁且描述性强
- 避免使用特殊字符

### 2. 描述编写

- 描述应简洁明了，不超过 100 字符
- 说明 Skill 的核心功能
- 让 Agent 能够快速判断是否需要使用

### 3. 内容组织

- 使用清晰的 Markdown 结构
- 包含示例和规则
- 避免过于冗长的内容

### 4. Persona 关联

- 只关联必要的 Skills
- 避免关联过多 Skill 导致提示词过长
- 根据使用场景选择合适的 Skill 组合

## 故障排除

### Skill 未加载

检查：
1. SKILL.md 文件是否存在
2. YAML frontmatter 格式是否正确
3. 目录结构是否正确

### Skill 未生效

检查：
1. Persona 是否正确配置了 `# skills:`
2. Skill 名称是否正确
3. 查看日志确认 Skill 是否被注入

### 调试模式

启用 `debug_mode` 可以看到 Skill 注入日志：

```
[ProcessStage] 注入 Skills: ['brother-skill']
```

## 与旧系统的区别

| 特性 | 旧系统 | 新系统 |
|------|--------|--------|
| 激活方式 | `/skill:xxx` 命令 | Persona 自动关联 |
| 状态管理 | 会话级别状态 | 无状态，直接注入 |
| 发现方式 | 用户手动激活 | Agent 自动发现 |
| 运行时 | 支持 local/sandbox | 无运行时概念 |
| 命令系统 | 有完整命令 | 无命令系统 |

## 示例：Brother Skill

查看 `qqbot/skills/skills/brother/SKILL.md` 获取完整的 Skill 示例。

该 Skill 用于：
- 从聊天记录中提取 "bro" 的人格特征
- 分析语言模式、幽默风格、能量节奏
- 支持模拟 bro 的对话风格
