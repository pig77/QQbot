from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Optional


class MemoryType(Enum):
    """记忆类型"""
    USER_INFO = "user_info"
    EMOTIONAL_EVENT = "emotional"
    INTERACTION_PREF = "interaction"
    KNOWLEDGE = "knowledge"


@dataclass
class MemoryRecord:
    """
    记忆记录
    
    Attributes:
        id: 记忆ID
        session_id: 会话ID（用于隔离私聊/群聊）
        memory_type: 记忆类型
        content: 记忆内容（自然语言描述）
        key_value: 结构化键值对（可选）
        importance: 重要性分数（0-100）
        user_id: 关联用户ID
        metadata: 额外元数据
        vector_id: 向量ID（Faiss）
        created_at: 创建时间
        updated_at: 更新时间
    """
    id: int = 0
    session_id: str = ""
    memory_type: MemoryType = MemoryType.USER_INFO
    content: str = ""
    key_value: Optional[dict] = None
    importance: int = 50
    user_id: str = ""
    metadata: dict = field(default_factory=dict)
    vector_id: Optional[int] = None
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)
    
    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "session_id": self.session_id,
            "memory_type": self.memory_type.value,
            "content": self.content,
            "key_value": self.key_value,
            "importance": self.importance,
            "user_id": self.user_id,
            "metadata": self.metadata,
            "vector_id": self.vector_id,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
        }
    
    @classmethod
    def from_dict(cls, data: dict) -> "MemoryRecord":
        return cls(
            id=data.get("id", 0),
            session_id=data.get("session_id", ""),
            memory_type=MemoryType(data.get("memory_type", "user_info")),
            content=data.get("content", ""),
            key_value=data.get("key_value"),
            importance=data.get("importance", 50),
            user_id=data.get("user_id", ""),
            metadata=data.get("metadata", {}),
            vector_id=data.get("vector_id"),
            created_at=datetime.fromisoformat(data["created_at"]) if data.get("created_at") else datetime.now(),
            updated_at=datetime.fromisoformat(data["updated_at"]) if data.get("updated_at") else datetime.now(),
        )


@dataclass
class MemorySearchResult:
    """记忆搜索结果"""
    record: MemoryRecord
    score: float
    
    def to_dict(self) -> dict:
        return {
            "record": self.record.to_dict(),
            "score": self.score,
        }
