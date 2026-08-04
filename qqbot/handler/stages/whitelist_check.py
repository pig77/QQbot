# coding = utf8
"""
白名单检查阶段

检查发送者是否在白名单中。
"""

from collections.abc import AsyncGenerator
from typing import TYPE_CHECKING

from qqbot.handler.pipeline.stage import Stage

if TYPE_CHECKING:
    from qqbot.handler.pipeline.context import PipelineContext
    from qqbot.handler.event.message_event import QqMessageEvent


class WhitelistCheckStage(Stage):
    """
    白名单检查阶段
    
    如果启用白名单，只有白名单中的用户/群才能触发机器人。
    """
    
    async def initialize(self, ctx: "PipelineContext") -> None:
        """初始化"""
        self.ctx = ctx
        self.enable_whitelist = ctx.config.enable_whitelist
        self.whitelist = set(ctx.config.whitelist)
    
    async def process(
        self,
        event: "QqMessageEvent",
    ) -> None | AsyncGenerator[None, None]:
        """处理事件"""
        # 未启用白名单，直接通过
        if not self.enable_whitelist:
            yield
            return
        
        # 检查发送者是否在白名单中
        sender_id = event.sender_id
        group_id = event.group_id
        
        # 检查用户白名单
        if sender_id in self.whitelist:
            yield
            return
        
        # 检查群白名单
        if group_id and group_id in self.whitelist:
            yield
            return
        
        # 不在白名单中，终止事件
        if self.ctx.config.debug_mode:
            print(f"[WhitelistCheck] {sender_id} 不在白名单中")
        event.stop_event()
