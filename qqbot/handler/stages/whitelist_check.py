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
        self.enable_whitelist = ctx.config.enable_whitelist
        self.user_whitelist = set(ctx.config.user_whitelist)
        self.group_whitelist = set(ctx.config.group_whitelist)
    
    async def process(
        self,
        event: "QqMessageEvent",
    ) -> None | AsyncGenerator[None, None]:
        """处理事件"""
        # 未启用白名单，直接通过
        if not self.enable_whitelist:
            yield
            return
        
        # 用户号和群号可以相同。即使某人获准私聊，也不能借此在未授权的群中使用机器人。
        if event.is_group:
            allowed = event.group_id in self.group_whitelist
        else:
            allowed = event.sender_id in self.user_whitelist

        if not allowed:
            event.stop_event()
            return
        yield
