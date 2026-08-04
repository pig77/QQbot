# coding = utf8
"""
记忆系统模块

包含：
- config: 配置模块
- entities: 数据结构模块
- counter: Token 计数模块
- truncator: 截断模块
- compressor: 压缩模块
- manager: 管理器模块
- storage: 存储模块
- long_term: 长期记忆模块
"""

from .config import MemoryConfig

from .entities import (
    Message,
    MessageRecord,
    ContentPart,
    ToolCall,
    Conversation,
    ConversationInfo,
    SessionState,
    WorkingMemory,
    CompressionResult,
    TruncationResult,
    Persona,
    PersonaScope,
)

from .counter import TokenCounter, EstimateTokenCounter, BaseTokenCounter

from .truncator import ContextTruncator

from .compressor import (
    BaseCompressor,
    TruncateCompressor,
    LLMSummaryCompressor,
    HybridCompressor,
)

from .manager import (
    ContextManager,
    SessionManager,
    ConversationManager,
    PersonaManager,
)

from .storage import DynamicTableManager, MessageStore, BaseDatabase

from .long_term import LongTermMemory

__all__ = [
    "MemoryConfig",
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
    "TokenCounter",
    "EstimateTokenCounter",
    "BaseTokenCounter",
    "ContextTruncator",
    "BaseCompressor",
    "TruncateCompressor",
    "LLMSummaryCompressor",
    "HybridCompressor",
    "ContextManager",
    "SessionManager",
    "ConversationManager",
    "PersonaManager",
    "DynamicTableManager",
    "MessageStore",
    "BaseDatabase",
    "LongTermMemory",
]
