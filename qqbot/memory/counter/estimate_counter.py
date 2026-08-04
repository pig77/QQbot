# coding = utf8
"""
估算 Token 计数器

使用字符统计方法估算 Token 数量。
"""

from typing import List

from qqbot.memory.entities import Message, MessageRecord

from .base import BaseTokenCounter


class EstimateTokenCounter(BaseTokenCounter):
    """
    估算 Token 计数器

    使用字符统计方法估算 Token 数量：
    - 中文：约 0.6 token/字
    - 英文/数字：约 0.3 token/字
    - 每条消息额外 +4 tokens（格式开销）
    """

    def count_text(self, text: str) -> int:
        """估算文本的 Token 数量"""
        if not text:
            return 0

        chinese_count = len([c for c in text if "\u4e00" <= c <= "\u9fff"])
        other_count = len(text) - chinese_count

        return int(chinese_count * 0.6 + other_count * 0.3)

    def count_message(self, message: Message | dict) -> int:
        """估算单条消息的 Token 数量"""
        if isinstance(message, dict):
            content = message.get("content", "")
        else:
            content = message.content or ""
        
        if isinstance(content, str):
            return self.count_text(content) + 4
        elif isinstance(content, list):
            total = 0
            for part in content:
                if isinstance(part, dict):
                    total += self.count_text(part.get("text", ""))
                else:
                    total += self.count_text(part.text or "")
            return total + 4
        return 4

    def count_messages(self, messages: List[Message] | List[dict]) -> int:
        """估算消息列表的 Token 数量"""
        return sum(self.count_message(msg) for msg in messages)

    def count_records(self, records: List[MessageRecord]) -> int:
        """计算消息记录列表的 Token 数"""
        return sum(record.token_count for record in records)


# 保持向后兼容
TokenCounter = EstimateTokenCounter
