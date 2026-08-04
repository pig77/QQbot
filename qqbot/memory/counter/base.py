# coding = utf8
"""
Token 计数器基类

定义 Token 计数器的标准接口。
"""

import abc
from typing import Protocol

from qqbot.memory.entities import Message, MessageRecord


class BaseTokenCounter(Protocol):
    """Token 计数器协议"""
    
    def count_text(self, text: str) -> int:
        """计算文本的 Token 数"""
        ...
    
    def count_message(self, message: Message | dict) -> int:
        """计算单条消息的 Token 数"""
        ...
    
    def count_messages(self, messages: list[Message] | list[dict]) -> int:
        """计算消息列表的 Token 数"""
        ...
    
    def count_records(self, records: list[MessageRecord]) -> int:
        """计算消息记录列表的 Token 数"""
        ...
