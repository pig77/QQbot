# coding = utf8
"""
预处理阶段

提取正文并保存原始文本。权限判断始终使用事件中的群角色。
"""

from collections.abc import AsyncGenerator
from typing import TYPE_CHECKING

from qqbot.handler.pipeline.stage import Stage

if TYPE_CHECKING:
    from qqbot.handler.pipeline.context import PipelineContext
    from qqbot.handler.event.message_event import QqMessageEvent


class PreprocessStage(Stage):
    """保留原始消息，供后续处理使用。"""
    
    async def initialize(self, ctx: "PipelineContext") -> None:
        """初始化"""
        self.ctx = ctx
    
    async def process(
        self,
        event: "QqMessageEvent",
    ) -> None | AsyncGenerator[None, None]:
        """处理事件"""
        # 提取消息文本
        if not event.message_str:
            event.message_str = self._extract_text(event)
        
        # 存储到额外数据
        event.set_extra("original_message", event.message_str)
        
        if self.ctx.config.debug_mode:
            print(f"[Preprocess] 消息: {event.message_str[:50]}...")
            print(f"[Preprocess] 角色: {event.role}")
        
        yield
    
    def _extract_text(self, event: "QqMessageEvent") -> str:
        """提取消息文本"""
        text_parts = []
        raw_msg = event.raw_message
        
        if raw_msg.message:
            for comp in raw_msg.message:
                if hasattr(comp, "text"):
                    text_parts.append(comp.text)
                elif hasattr(comp, "qq"):
                    # @ 组件
                    nickname = getattr(comp, "nickname", comp.qq)
                    text_parts.append(f"@{nickname}")
        
        return "".join(text_parts)
