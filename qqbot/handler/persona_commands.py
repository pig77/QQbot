# coding = utf8
"""
人设命令处理模块

处理 /人设列表 和 /切换人设 命令
处理 /新对话、/对话列表、/切换对话 命令
"""

from dataclasses import dataclass
from typing import TYPE_CHECKING

from qqbot.memory import SessionManager, PersonaManager, PersonaScope

if TYPE_CHECKING:
    from qqbot.memory import ConversationManager


@dataclass
class CommandResult:
    """命令执行结果"""

    is_command: bool  # 是否为命令
    success: bool  # 执行是否成功
    message: str  # 返回给用户的消息


async def process_command(
    content: str,
    session_type: str,
    session_id: str,
    persona_manager: PersonaManager,
    session_manager: "SessionManager" = None,
    conversation_manager: "ConversationManager" = None,
    llm_manager = None,
) -> CommandResult:
    """
    检测并处理命令

    [修改] 改为异步函数，支持切换人设时的压缩操作
    [新增] 支持对话管理命令
    [新增] 支持模型切换命令

    Args:
        content: 消息内容
        session_type: 会话类型（"group" 或 "private"）
        session_id: 会话ID
        persona_manager: 人设管理器实例
        session_manager: 会话管理器实例（可选，切换人设时需要）
        conversation_manager: 对话管理器实例（可选，对话管理时需要）
        llm_manager: LLM管理器实例（可选，模型切换时需要）

    Returns:
        CommandResult 对象，包含执行结果
    """
    if session_type == "group":
        if "/" in content:
            content = f"/{content.split('/')[1]}"
    content = content.strip()

    if not content.startswith("/"):
        return CommandResult(
            is_command=False,
            success=False,
            message="",
        )

    parts = content.split(maxsplit=2)
    command = parts[0]
    print(content, command)
    # 处理 /人设列表 命令
    if command == "/人设列表":
        return _handle_list(session_type, session_id, persona_manager)

    # 处理 /切换人设 命令
    if command == "/切换人设":
        if len(parts) < 2:
            return CommandResult(
                is_command=True,
                success=False,
                message="❌ 请指定人设名称\n\n用法：/切换人设 人设名称\n💡 使用 /人设列表 查看可用人设",
            )
        persona_name = parts[1]
        return await _handle_switch(session_type, session_id, persona_name, persona_manager, session_manager)

    # === 新增：对话管理命令 ===
    if command == "/新对话":
        return _handle_new_conversation(session_id, conversation_manager)

    if command == "/对话列表":
        return _handle_list_conversations(session_id, conversation_manager)

    if command == "/切换对话":
        if len(parts) < 2:
            return CommandResult(
                is_command=True,
                success=False,
                message="❌ 请指定对话ID\n\n用法：/切换对话 对话ID\n💡 使用 /对话列表 查看所有对话",
            )
        conv_id = parts[1]
        return _handle_switch_conversation(session_id, conv_id, conversation_manager)

    if command == "/模型列表":
        return _handle_list_models(llm_manager)

    if command == "/切换模型":
        if len(parts) < 2:
            return CommandResult(
                is_command=True,
                success=False,
                message="❌ 请指定模型名称\n\n用法：/切换模型 模型名称\n💡 使用 /模型列表 查看可用模型",
            )
        model_name = parts[1]
        return _handle_switch_model(model_name, llm_manager)

    return CommandResult(
        is_command=True,
        success=False,
        message=f"❌ 未知命令：{command}\n\n可用命令：\n/人设列表 - 查看可用人设\n/切换人设 人设名称 - 切换人设\n/新对话 - 创建新对话\n/对话列表 - 查看对话列表\n/切换对话 对话ID - 切换对话\n/模型列表 - 查看可用模型\n/切换模型 模型名称 - 切换模型",
    )


def _handle_list(
    session_type: str,
    session_id: str,
    persona_manager: PersonaManager,
) -> CommandResult:
    """
    处理 /人设列表 命令

    Args:
        session_type: 会话类型（"group" 或 "private"）
        session_id: 会话ID
        persona_manager: 人设管理器实例

    Returns:
        CommandResult 对象
    """
    # 根据会话类型确定作用域
    if session_type == "group":
        scope = PersonaScope.GROUP  # 群聊作用域
        current_persona = persona_manager.get_group_persona(session_id)
    else:
        scope = PersonaScope.PRIVATE  # 私聊作用域
        current_persona = persona_manager.get_private_persona(session_id)

    # 获取当前使用的人设ID
    current_persona_id = current_persona.id if current_persona else None

    # 获取人设列表
    personas = persona_manager.list_personas(scope=scope)

    if not personas:
        return CommandResult(
            is_command=True,
            success=True,
            message="📋 当前没有可用人设",
        )

    # 构建人设列表消息
    lines = ["📋 可用人设列表：", ""]

    for i, persona in enumerate(personas, 1):
        # 加载人设内容以获取角色名称
        persona_manager._load_persona_content(persona)
        character_name = persona.get_character_name()

        # 作用域显示文本
        scope_text = _get_scope_text(persona.scope)

        # 标记：默认 + 当前使用
        marks = []
        if "default" in persona.file_path:
            marks.append("默认")
        if persona.id == current_persona_id:
            marks.append("当前使用")
        mark_str = f" [{'+'.join(marks)}]" if marks else ""

        # 添加人设信息
        lines.append(f"{i}. {persona.name}（{character_name}）")
        lines.append(f"   描述：{persona.description}")
        lines.append(f"   作用域：{scope_text}{mark_str}")
        lines.append("")

    lines.append("💡 使用 /切换人设 人设名称 切换人设")

    return CommandResult(
        is_command=True,
        success=True,
        message="\n".join(lines),
    )


async def _handle_switch(
    session_type: str,
    session_id: str,
    persona_name: str,
    persona_manager: PersonaManager,
    session_manager: "SessionManager" = None,  # [新增] 会话管理器
) -> CommandResult:
    """
    处理 /切换人设 命令

    [修改] 改为异步函数，支持压缩操作

    Args:
        session_type: 会话类型（"group" 或 "private"）
        session_id: 会话ID
        persona_name: 人设名称
        persona_manager: 人设管理器实例
        session_manager: 会话管理器实例

    Returns:
        CommandResult 对象
    """
    # 检查人设是否存在
    persona = persona_manager.get_persona(persona_name, load_content=False)

    if not persona:
        return CommandResult(
            is_command=True,
            success=False,
            message=f"❌ 未找到人设「{persona_name}」\n\n💡 使用 /人设列表 查看可用人设",
        )

    # 检查作用域是否匹配
    if session_type == "group":
        # 群聊只能使用 GROUP 或 BOTH 作用域的人设
        if persona.scope not in [PersonaScope.GROUP, PersonaScope.BOTH]:
            return CommandResult(
                is_command=True,
                success=False,
                message=f"❌ 人设「{persona_name}」不能在群聊中使用\n\n💡 使用 /人设列表 查看可用人设",
            )
        # [修改] 如果有 session_manager，使用异步切换方法
        if session_manager:
            success = await session_manager.switch_persona(session_id, persona_name)
        else:
            success = persona_manager.set_persona(session_id, persona_name)
    else:
        # 私聊只能使用 PRIVATE 或 BOTH 作用域的人设
        if persona.scope not in [PersonaScope.PRIVATE, PersonaScope.BOTH]:
            return CommandResult(
                is_command=True,
                success=False,
                message=f"❌ 人设「{persona_name}」不能在私聊中使用\n\n💡 使用 /人设列表 查看可用人设",
            )
        # [修改] 如果有 session_manager，使用异步切换方法
        if session_manager:
            success = await session_manager.switch_persona(session_id, persona_name)
        else:
            success = persona_manager.set_persona(session_id, persona_name)

    if success:
        # 加载人设内容以获取角色名称
        persona_manager._load_persona_content(persona)
        character_name = persona.get_character_name()
        return CommandResult(
            is_command=True,
            success=True,
            message=f"✅ 已切换为人设：{persona.name}（{character_name}）",
        )
    else:
        return CommandResult(
            is_command=True,
            success=False,
            message=f"❌ 切换人设失败，请稍后重试",
        )


def _get_scope_text(scope: PersonaScope) -> str:
    """
    获取作用域的显示文本

    Args:
        scope: 作用域枚举值

    Returns:
        作用域的中文显示文本
    """
    scope_map = {
        PersonaScope.GROUP: "群聊",
        PersonaScope.PRIVATE: "私聊",
        PersonaScope.BOTH: "群聊/私聊",
    }
    return scope_map.get(scope, "未知")


def _handle_new_conversation(
    session_id: str,
    conversation_manager: "ConversationManager",
) -> CommandResult:
    """
    处理 /新对话 命令

    Args:
        session_id: 会话ID
        conversation_manager: 对话管理器实例

    Returns:
        CommandResult 对象
    """
    if not conversation_manager:
        return CommandResult(
            is_command=True,
            success=False,
            message="❌ 对话管理功能未启用",
        )

    conv_id = conversation_manager.new_conversation(session_id)
    return CommandResult(
        is_command=True,
        success=True,
        message=f"✅ 已创建新对话：{conv_id[:8]}...\n💡 当前对话历史已清空，开始新的对话吧！",
    )


def _handle_list_conversations(
    session_id: str,
    conversation_manager: "ConversationManager",
) -> CommandResult:
    """
    处理 /对话列表 命令

    Args:
        session_id: 会话ID
        conversation_manager: 对话管理器实例

    Returns:
        CommandResult 对象
    """
    if not conversation_manager:
        return CommandResult(
            is_command=True,
            success=False,
            message="❌ 对话管理功能未启用",
        )

    conv_list = conversation_manager.list_conversations(session_id)
    current_conv = conversation_manager.get_current_conversation_id(session_id)

    if not conv_list:
        return CommandResult(
            is_command=True,
            success=True,
            message="📋 暂无对话记录",
        )

    import time

    lines = ["📋 对话列表：", ""]
    for i, conv in enumerate(conv_list, 1):
        conv_id = conv["id"]
        is_current = " [当前]" if conv_id == current_conv else ""
        title = conv.get("title") or "无标题"
        created_at = conv.get("created_at", 0)
        time_str = time.strftime("%m-%d %H:%M", time.localtime(created_at)) if created_at else ""
        lines.append(f"{i}. {conv_id[:8]}... {title} ({time_str}){is_current}")

    lines.append("")
    lines.append("💡 使用 /切换对话 对话ID 切换对话")

    return CommandResult(
        is_command=True,
        success=True,
        message="\n".join(lines),
    )


def _handle_switch_conversation(
    session_id: str,
    conv_id: str,
    conversation_manager: "ConversationManager",
) -> CommandResult:
    """
    处理 /切换对话 命令

    Args:
        session_id: 会话ID
        conv_id: 对话ID
        conversation_manager: 对话管理器实例

    Returns:
        CommandResult 对象
    """
    if not conversation_manager:
        return CommandResult(
            is_command=True,
            success=False,
            message="❌ 对话管理功能未启用",
        )

    conversation_manager.switch_conversation(session_id, conv_id)
    return CommandResult(
        is_command=True,
        success=True,
        message=f"✅ 已切换到对话：{conv_id[:8]}...",
    )


PROVIDER_MODELS = {
    "qwen": ["qwen-turbo", "qwen-plus", "qwen-max", "qwen-long"],
    "ds": ["deepseek-chat", "deepseek-coder"],
}


def _handle_list_models(llm_manager) -> CommandResult:
    """
    处理 /模型列表 命令

    Args:
        llm_manager: LLM管理器实例

    Returns:
        CommandResult 对象
    """
    if not llm_manager:
        return CommandResult(
            is_command=True,
            success=False,
            message="❌ LLM管理器未启用",
        )

    lines = ["📋 可用模型列表：", ""]

    current_provider = llm_manager.get_provider()
    current_model = current_provider.get_model()

    for provider_name, models in PROVIDER_MODELS.items():
        lines.append(f"【{provider_name}】")
        for model in models:
            mark = " [当前]" if model == current_model else ""
            lines.append(f"  • {model}{mark}")
        lines.append("")

    lines.append(f"当前模型：{current_model}")
    lines.append("")
    lines.append("💡 使用 /切换模型 模型名称 切换模型")

    return CommandResult(
        is_command=True,
        success=True,
        message="\n".join(lines),
    )


def _handle_switch_model(model_name: str, llm_manager) -> CommandResult:
    """
    处理 /切换模型 命令

    Args:
        model_name: 模型名称
        llm_manager: LLM管理器实例

    Returns:
        CommandResult 对象
    """
    if not llm_manager:
        return CommandResult(
            is_command=True,
            success=False,
            message="❌ LLM管理器未启用",
        )

    all_models = []
    for models in PROVIDER_MODELS.values():
        all_models.extend(models)

    if model_name not in all_models:
        return CommandResult(
            is_command=True,
            success=False,
            message=f"❌ 未知模型：{model_name}\n\n💡 使用 /模型列表 查看可用模型",
        )

    provider = llm_manager.get_provider()
    provider.set_model(model_name)

    return CommandResult(
        is_command=True,
        success=True,
        message=f"✅ 已切换到模型：{model_name}",
    )
