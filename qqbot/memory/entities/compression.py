# coding = utf8
"""
压缩结果数据结构

定义压缩相关的数据结构。
"""

from dataclasses import dataclass, field
from typing import Optional

from .message import MessageRecord


@dataclass
class CompressionResult:
    """压缩结果数据类"""

    removed_messages: list[MessageRecord] = field(default_factory=list)
    summary: str = ""
    tokens_saved: int = 0
    success: bool = True
    error: str = ""


@dataclass
class TruncationResult:
    """截断结果数据类"""
    
    removed_messages: list[MessageRecord] = field(default_factory=list)
    remaining_messages: list[MessageRecord] = field(default_factory=list)
    tokens_saved: int = 0
