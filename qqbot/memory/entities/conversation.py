# coding = utf8
"""
会话数据结构

定义会话和对话的数据结构。
"""

from dataclasses import dataclass, field

from .message import Message, MessageRecord


@dataclass
class Conversation:
    """
    会话数据类

    Attributes:
        session_id: 会话唯一标识（格式：group_xxx 或 private_xxx）
        session_type: 会话类型 (group/private)
        group_id: 群ID（群聊时有效）
        user_id: 用户ID
        persona_id: 当前人设ID
        system_prompt: 系统提示词
        summary: 历史摘要（LLM压缩后）
        messages: 消息列表
        token_usage: 当前 Token 使用量
        message_count: 消息数量
        created_at: 创建时间戳
        updated_at: 最后更新时间戳
    """

    session_id: str
    session_type: str = "private"
    group_id: str = ""
    user_id: str = ""
    persona_id: int | None = None
    system_prompt: str = ""
    summary: str = ""
    messages: list[MessageRecord] = field(default_factory=list)
    token_usage: int = 0
    message_count: int = 0
    created_at: int = 0
    updated_at: int = 0
    model_alias: str | None = None  # 只存用户明确选择的聊天模型别名

    def to_llm_messages(self, keep_turns: int = 10) -> list[dict]:
        """
        转换为 LLM 调用格式的消息列表

        Args:
            keep_turns: 保留最新轮数

        Returns:
            LLM 消息列表：[系统提示] + [历史摘要] + [最新 N 轮对话]
        """
        result = []

        if self.system_prompt:
            result.append(Message.system(self.system_prompt).to_dict())

        if self.summary:
            result.append(Message.system(f"【之前的对话摘要】\n{self.summary}").to_dict())

        keep_count = keep_turns * 2
        recent_messages = self.messages[-keep_count:] if len(self.messages) > keep_count else self.messages

        for msg in recent_messages:
            if msg.role != "system":
                result.append({"role": msg.role, "content": msg.content})

        return result

    def get_token_count(self) -> int:
        """获取总 Token 数"""
        return sum(msg.token_count for msg in self.messages)


@dataclass
class ConversationInfo:
    """对话信息数据类"""

    id: str
    created_at: int = 0
    title: str | None = None

    def __post_init__(self):
        import time

        if self.created_at == 0:
            self.created_at = int(time.time())


@dataclass
class SessionState:
    """会话状态数据类"""

    conversations: list[dict] = field(default_factory=list)
    current: str = ""

    def to_dict(self) -> dict:
        return {
            "conversations": self.conversations,
            "current": self.current,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "SessionState":
        return cls(
            conversations=data.get("conversations", []),
            current=data.get("current", ""),
        )


@dataclass
class WorkingMemory:
    """
    工作记忆数据类

    代表当前请求的即时上下文，传给LLM的消息列表。
    整合了人设、长期记忆、对话历史等信息。

    Attributes:
        session_id: 会话ID
        conversation_id: 对话ID
        system_prompt: 系统提示词
        messages: 消息列表
        user_message: 用户消息
        long_term_context: 长期记忆上下文
        sender_id: 发送者ID（QQ号），用于记忆关联
        enable_user_distinction: 是否启用用户细分
    """

    session_id: str
    conversation_id: str = ""
    system_prompt: str = ""
    messages: list[dict] = field(default_factory=list)
    user_message: str = ""
    long_term_context: str = ""
    sender_id: str = ""
    enable_user_distinction: bool = True

    def to_llm_messages(self) -> list[dict]:
        """
        转换为 LLM 调用格式的消息列表

        Returns:
            LLM 消息列表
        """
        result = []

        if self.system_prompt:
            result.append({"role": "system", "content": self.system_prompt})

        result.extend(self.messages)

        if self.user_message:
            user_content = self.user_message
            if self.enable_user_distinction and self.sender_id:
                user_content = f"【用户ID: {self.sender_id}】{self.user_message}"
            result.append({"role": "user", "content": user_content})

        return result
