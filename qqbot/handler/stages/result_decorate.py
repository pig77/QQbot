# coding = utf8
"""
结果装饰阶段

对结果进行装饰，如添加前缀、@ 回复等。
"""

from collections.abc import AsyncGenerator
from typing import TYPE_CHECKING

from aiocqhttp.message import escape

from qqbot.handler.pipeline.stage import Stage

if TYPE_CHECKING:
    from qqbot.handler.pipeline.context import PipelineContext
    from qqbot.handler.event.message_event import QqMessageEvent


class ResultDecorateStage(Stage):
    """
    结果装饰阶段

    负责：
    1. 添加回复前缀
    2. @ 回复（群聊）
    3. 添加 token 使用量信息（调试模式）
    """

    async def initialize(self, ctx: "PipelineContext") -> None:
        """初始化"""
        self.ctx = ctx
        self.reply_with_mention = ctx.config.reply_with_mention
        self.debug_mode = ctx.config.debug_mode

    async def process(
        self,
        event: "QqMessageEvent",
    ) -> None | AsyncGenerator[None, None]:
        """处理事件"""
        result = event.get_result()
        if result is None or result.is_empty():
            return

        # 获取文本
        text = result.get_text()
        if not text:
            return

        # 外部资料、模型正文和命令回复都只能作为文本发送。受信的 @ 组件在转义之后追加。
        text = escape(text, escape_comma=False)
        if event.is_group and self.reply_with_mention and event.is_wake:
            text = f"[CQ:at,qq={event.sender_id}]\n{text}"

        # 调试模式：添加 token 使用量
        if self.debug_mode:
            token_usage = event.get_extra("token_usage", 0)
            if token_usage:
                text += f"\n(token使用量：{token_usage})"

        # 更新结果（保留 is_streaming 标志和 extra_messages）
        from qqbot.handler.event.event_result import MessageEventResult

        new_result = MessageEventResult().message(text)
        new_result.is_streaming = result.is_streaming
        new_result.extra_messages = result.extra_messages.copy()
        event.set_result(new_result)

        yield
