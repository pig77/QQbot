# coding = utf8
"""
消息数据结构

支持多种消息类型，包括文本、工具调用等。
"""

from dataclasses import dataclass, field
from sqlite3 import Row
from typing import Literal, Any


# 这个前缀由历史回放时添加。模型自己复述的同名标签只按普通文字处理。
TOOL_HISTORY_PREFIX = "【该轮工具记录】"


@dataclass
class ContentPart:
    """消息内容部分（支持多模态）"""
    type: Literal["text", "image_url"]
    text: str = ""
    image_url: dict = field(default_factory=dict)
    
    def to_dict(self) -> dict:
        if self.type == "text":
            return {"type": "text", "text": self.text}
        else:
            return {"type": "image_url", "image_url": self.image_url}
    
    @classmethod
    def from_dict(cls, data: dict) -> "ContentPart":
        return cls(
            type=data.get("type", "text"),
            text=data.get("text", ""),
            image_url=data.get("image_url", {}),
        )


@dataclass
class ToolCall:
    """工具调用"""
    id: str
    type: str = "function"
    function: dict = field(default_factory=dict)
    
    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "type": self.type,
            "function": self.function,
        }
    
    @classmethod
    def from_dict(cls, data: dict) -> "ToolCall":
        return cls(
            id=data.get("id", ""),
            type=data.get("type", "function"),
            function=data.get("function", {}),
        )


@dataclass
class Message:
    """
    消息数据结构
    
    支持 OpenAI 格式的消息，包括文本、工具调用等。
    """
    role: Literal["system", "user", "assistant", "tool"]
    content: str | list[ContentPart] | None = None
    tool_calls: list[ToolCall] | None = None
    tool_call_id: str | None = None
    name: str | None = None
    
    def to_dict(self) -> dict:
        result = {"role": self.role}
        
        if self.content is not None:
            if isinstance(self.content, str):
                result["content"] = self.content
            else:
                result["content"] = [part.to_dict() for part in self.content]
        
        if self.tool_calls:
            result["tool_calls"] = [tc.to_dict() for tc in self.tool_calls]
        
        if self.tool_call_id:
            result["tool_call_id"] = self.tool_call_id
        
        if self.name:
            result["name"] = self.name
        
        return result
    
    @classmethod
    def from_dict(cls, data: dict) -> "Message":
        content = data.get("content")
        if isinstance(content, list):
            content = [ContentPart.from_dict(part) for part in content]
        
        tool_calls = data.get("tool_calls")
        if tool_calls:
            tool_calls = [ToolCall.from_dict(tc) for tc in tool_calls]
        
        return cls(
            role=data.get("role", "user"),
            content=content,
            tool_calls=tool_calls,
            tool_call_id=data.get("tool_call_id"),
            name=data.get("name"),
        )
    
    @classmethod
    def system(cls, content: str) -> "Message":
        """创建系统消息"""
        return cls(role="system", content=content)
    
    @classmethod
    def user(cls, content: str) -> "Message":
        """创建用户消息"""
        return cls(role="user", content=content)
    
    @classmethod
    def assistant(cls, content: str = None, tool_calls: list[ToolCall] = None) -> "Message":
        """创建助手消息"""
        return cls(role="assistant", content=content, tool_calls=tool_calls)
    
    @classmethod
    def tool_result(cls, tool_call_id: str, content: str) -> "Message":
        """创建工具结果消息"""
        return cls(role="tool", content=content, tool_call_id=tool_call_id)


@dataclass
class MessageRecord:
    """
    消息记录数据类
    
    用于数据库存储的消息记录。
    
    Attributes:
        id: 消息ID（数据库主键）
        session_id: 会话ID
        role: 角色 (user/assistant/system)
        content: 消息内容
        token_count: Token 数量
        user_id: 发送者ID
        sender_name: 发送者昵称
        group_id: 群ID（群聊时）
        persona_id: 人设ID（用于消息隔离）
        is_important: 是否重要
        emotion_tag: 情感标签
        created_at: 创建时间戳
        tool_history: 本轮助手调用工具留下的简短记录，未调用时为空
    """
    
    id: int = 0
    session_id: str = ""
    role: str = ""
    content: str = ""
    token_count: int = 0
    user_id: str = ""
    sender_name: str = ""
    group_id: str = ""
    persona_id: int | None = None
    is_important: bool = False
    emotion_tag: str = ""
    created_at: int = 0
    tool_history: str = ""

    @classmethod
    def from_row(cls, row: Row) -> "MessageRecord":
        """按列名读取，避免私聊缺少群号、昵称或旧表补列顺序不同时字段错位。"""
        data = dict(row)
        return cls(
            id=data["id"],
            session_id=data["session_id"],
            role=data["role"],
            content=data["content"],
            token_count=data["token_count"] or 0,
            user_id=data["user_id"] or "",
            sender_name=data.get("sender_name") or "",
            group_id=data.get("group_id") or "",
            persona_id=data["persona_id"],
            is_important=bool(data["is_important"]),
            emotion_tag=data["emotion_tag"] or "",
            created_at=data["created_at"] or 0,
            tool_history=data["tool_history"] or "",
        )
    
    def to_message(self) -> Message:
        """回放历史时才附上工具记录，保留当时发给用户的回复原文。"""
        content = self.content
        if self.role == "assistant" and self.tool_history:
            content = f"{TOOL_HISTORY_PREFIX}{self.tool_history}\n{content}"
        return Message(role=self.role, content=content)
