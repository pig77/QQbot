from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, Any, Optional


@dataclass
class SearchResult:
    """
    向量搜索结果
    
    Attributes:
        id: 向量 ID
        score: 相似度分数（越大越相似）
        text: 原始文本（可选，由调用方管理）
        metadata: 元数据（可选，由调用方管理）
        created_at: 创建时间（可选）
    """
    
    id: int
    score: float
    text: str = ""
    metadata: Dict[str, Any] = field(default_factory=dict)
    created_at: Optional[datetime] = None
    
    def __repr__(self) -> str:
        if self.text:
            return (
                f"SearchResult("
                f"id={self.id}, "
                f"text='{self.text[:20]}...', "
                f"score={self.score:.4f})"
            )
        return f"SearchResult(id={self.id}, score={self.score:.4f})"
