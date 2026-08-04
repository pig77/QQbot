# coding = utf8
"""
预处理阶段

对消息进行预处理，如提取文本、设置角色等。
"""

from collections.abc import AsyncGenerator
from typing import TYPE_CHECKING

from qqbot.handler.pipeline.stage import Stage

if TYPE_CHECKING:
    from qqbot.handler.pipeline.context import PipelineContext
    from qqbot.handler.event.message_event import QqMessageEvent


class PreprocessStage(Stage):
    """
    预处理阶段
    
    负责：
    1. 提取消息文本
    2. 设置发送者角色
    3. 解析命令
    """
    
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
        
        # 设置发送者角色
        event.role = self._get_role(event)
        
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
    
    def _get_role(self, event: "QqMessageEvent") -> str:
        """获取发送者角色"""
        raw_msg = event.raw_message
        sender = raw_msg.sender
        
        if hasattr(sender, "role"):
            return sender.role
        
        return "member"
