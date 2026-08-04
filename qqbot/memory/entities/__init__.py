# coding = utf8
"""
数据结构模块

包含所有记忆系统相关的数据结构。
"""

from .message import Message, MessageRecord, ContentPart, ToolCall
from .conversation import Conversation, ConversationInfo, SessionState, WorkingMemory
from .compression import CompressionResult, TruncationResult
from .persona import Persona, PersonaScope

__all__ = [
    "Message",
    "MessageRecord",
    "ContentPart",
    "ToolCall",
    "Conversation",
    "ConversationInfo",
    "SessionState",
    "WorkingMemory",
    "CompressionResult",
    "TruncationResult",
    "Persona",
    "PersonaScope",
]
