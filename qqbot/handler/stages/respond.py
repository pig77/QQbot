# coding = utf8
"""
响应处理阶段

负责处理响应结果，支持分段模式。
分段发送由 MessageConsumer 统一执行。
"""

import re
from collections.abc import AsyncGenerator
from typing import TYPE_CHECKING

from qqbot.handler.pipeline.stage import Stage

if TYPE_CHECKING:
    from qqbot.handler.pipeline.context import PipelineContext
    from qqbot.handler.event.message_event import QqMessageEvent


class RespondStage(Stage):
    """
    响应处理阶段

    负责：
    1. 分段模式：将文本切段并存储到 result.segments
    2. 不分段模式：保持原样

    消息发送统一由 MessageConsumer 执行。
    """

    async def initialize(self, ctx: "PipelineContext") -> None:
        """初始化"""
        self.ctx = ctx

    async def process(
        self,
        event: "QqMessageEvent",
    ) -> None | AsyncGenerator[None, None]:
        """处理事件"""
        result = event.get_result()
        if result is None or result.is_empty():
            return

        content = result.get_text()
        if not content:
            return

        if result.is_streaming and self.ctx.config.segmented_output:
            segments = self._split_segments(content)
            result.segments = segments
            if self.ctx.config.debug_mode:
                print(f"[Respond] 分段模式: {len(segments)} 段")

        yield

    def _split_segments(self, content: str) -> list[str]:
        """
        将文本分割为段落

        Args:
            content: 要分割的文本

        Returns:
            分段列表
        """
        separators = self.ctx.config.segment_separators

        pattern = re.compile(f"[^{re.escape(separators)}]+[{re.escape(separators)}]*")

        segments = pattern.findall(content)

        return [s.strip() for s in segments if self._is_valid_segment(s)]

    def _is_valid_segment(self, segment: str) -> bool:
        """
        检查段落是否有效

        过滤条件：
        1. 空字符串
        2. 全为特殊符号（无字母、数字、中文）
        """
        segment = segment.strip()
        if not segment:
            return False
        for char in segment:
            if char.isalnum() or '\u4e00' <= char <= '\u9fff':
                return True
        return False
