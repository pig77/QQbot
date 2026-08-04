# coding = utf8
"""
混合压缩器

结合轮次截断和 LLM 摘要：
1. 先尝试 LLM 摘要
2. 如果摘要失败或效果不佳，回退到截断
"""

from typing import List, Optional

from qqbot.memory.entities import MessageRecord, CompressionResult
from qqbot.memory.config import MemoryConfig

from .base import BaseCompressor
from .truncate_compressor import TruncateCompressor
from .llm_summary_compressor import LLMSummaryCompressor


class HybridCompressor(BaseCompressor):
    """
    混合压缩器

    结合轮次截断和 LLM 摘要：
    1. 先尝试 LLM 摘要
    2. 如果摘要失败或效果不佳，回退到截断
    """

    def __init__(
        self,
        llm_provider=None,
        enable_summary: bool = True,
        config: MemoryConfig = None,
    ):
        """
        Args:
            llm_provider: LLM Provider 实例
            enable_summary: 是否启用摘要压缩
            config: 记忆配置
        """
        self.enable_summary = enable_summary
        self.config = config or MemoryConfig()

        self.truncate_compressor = TruncateCompressor(keep_recent_turns=0)
        if enable_summary and llm_provider:
            self.summary_compressor = LLMSummaryCompressor(llm_provider, self.config)
        else:
            self.summary_compressor = None

    async def compress(
        self,
        messages: List[MessageRecord],
        target_tokens: int,
        summary: str = None,
        switch_prompt: str = None,
    ) -> CompressionResult:
        """
        执行混合压缩

        Args:
            messages: 待压缩的消息列表
            target_tokens: 目标 Token 数
            summary: 历史摘要
            switch_prompt: 切换人设时的额外提示
        """
        if not messages:
            return CompressionResult(
                removed_messages=[],
                summary="",
                tokens_saved=0,
            )

        if self.summary_compressor:
            try:
                result = await self.summary_compressor.compress(
                    messages, target_tokens, summary, switch_prompt
                )
                if result.summary:
                    return result
            except Exception as e:
                print(f"[压缩] 摘要压缩失败，回退到截断: {e}")

        return await self.truncate_compressor.compress(messages, target_tokens)
