# coding = utf8
"""
轮次截断压缩器

简单粗暴，直接删除最旧的 N 轮对话。
"""

from typing import List

from qqbot.memory.entities import MessageRecord, CompressionResult
from qqbot.memory.counter import TokenCounter

from .base import BaseCompressor


class TruncateCompressor(BaseCompressor):
    """
    轮次截断压缩器

    简单粗暴，直接删除最旧的 N 轮对话。
    适合快速压缩，不消耗 LLM 资源。
    """

    def __init__(self, keep_recent_turns: int = 3):
        """
        Args:
            keep_recent_turns: 保留最近的轮数
        """
        self.keep_recent_turns = keep_recent_turns
        self.token_counter = TokenCounter()

    async def compress(
        self,
        messages: List[MessageRecord],
        target_tokens: int,
        summary: str = None,
        switch_prompt: str = None,
    ) -> CompressionResult:
        """执行截断压缩"""
        if len(messages) <= self.keep_recent_turns * 2:
            return CompressionResult(
                removed_messages=[],
                summary="",
                tokens_saved=0,
            )

        keep_count = self.keep_recent_turns * 2
        removed = messages[:-keep_count]
        remaining = messages[-keep_count:]

        tokens_saved = sum(m.token_count for m in removed)

        return CompressionResult(
            removed_messages=removed,
            summary="",
            tokens_saved=tokens_saved,
        )
