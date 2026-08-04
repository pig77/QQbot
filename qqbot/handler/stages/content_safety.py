# coding = utf8
"""
内容安全检查阶段

检查消息内容是否包含敏感词。
"""

from collections.abc import AsyncGenerator
from typing import TYPE_CHECKING

from qqbot.handler.pipeline.stage import Stage
from qqbot.handler.event.event_result import MessageEventResult

if TYPE_CHECKING:
    from qqbot.handler.pipeline.context import PipelineContext
    from qqbot.handler.event.message_event import QqMessageEvent


class ContentSafetyStage(Stage):
    """
    内容安全检查阶段
    
    检查消息内容是否包含敏感词。
    如果包含敏感词，终止处理并返回提示。
    """
    
    async def initialize(self, ctx: "PipelineContext") -> None:
        """初始化"""
        self.ctx = ctx
        self.enable = ctx.config.enable_content_safety
        self.keywords = ctx.config.content_safety_keywords
    
    async def process(
        self,
        event: "QqMessageEvent",
    ) -> None | AsyncGenerator[None, None]:
        """处理事件"""
        # 未启用，直接通过
        if not self.enable:
            yield
            return
        
        # 检查敏感词
        message = event.message_str.lower()
        for keyword in self.keywords:
            if keyword.lower() in message:
                if self.ctx.config.debug_mode:
                    print(f"[ContentSafety] 检测到敏感词: {keyword}")
                
                # 设置结果并终止
                event.set_result(
                    MessageEventResult()
                    .message("⚠️ 您的消息包含敏感内容，无法处理。")
                    .stop_event()
                )
                event.stop_event()
                return
        
        # 通过检查
        yield
