# coding = utf8
"""
唤醒检查阶段

检查消息是否需要唤醒机器人。
"""

from collections.abc import AsyncGenerator
from typing import TYPE_CHECKING

from qqbot.handler.pipeline.stage import Stage

if TYPE_CHECKING:
    from qqbot.handler.pipeline.context import PipelineContext
    from qqbot.handler.event.message_event import QqMessageEvent


class WakingCheckStage(Stage):
    """
    唤醒检查阶段
    
    检查是否需要唤醒机器人：
    1. 被 @ 了（群聊/私聊）
    2. 私聊消息（所有消息都唤醒）
    
    群聊只有 @ 才唤醒。
    如果未唤醒，终止事件传播。
    """
    
    async def initialize(self, ctx: "PipelineContext") -> None:
        """初始化"""
        self.ctx = ctx
    
    async def process(
        self,
        event: "QqMessageEvent",
    ) -> None | AsyncGenerator[None, None]:
        """
        处理事件
        
        检查唤醒条件，如果满足则设置 is_wake=True 并继续传播。
        """
        # 1. 检查 @ 机器人
        if self._check_at_me(event):
            event.is_wake = True
            event.is_at_me = True
            if self.ctx.config.debug_mode:
                print(f"[WakingCheck] 被 @ 唤醒: {event.sender_name}")
            yield
            return
        
        # 2. 检查私聊 → 所有消息都唤醒
        if event.is_private:
            event.is_wake = True
            if self.ctx.config.debug_mode:
                print(f"[WakingCheck] 私聊唤醒")
            yield
            return
        
        # 3. 群聊未 @ → 不唤醒
        if self.ctx.config.debug_mode:
            print(f"[WakingCheck] 群聊未 @，终止传播")
        event.stop_event()
    
    def _check_at_me(self, event: "QqMessageEvent") -> bool:
        """检查是否 @ 了机器人"""
        raw_msg = event.raw_message
        if hasattr(raw_msg, "is_at_me") and raw_msg.is_at_me:
            return True
        
        # 检查消息组件中是否有 @ 机器人
        if raw_msg.message:
            for comp in raw_msg.message:
                if hasattr(comp, "qq") and hasattr(raw_msg, "self_id"):
                    if comp.qq == raw_msg.self_id:
                        return True
        
        return False
