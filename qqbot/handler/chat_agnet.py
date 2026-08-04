# coding = utf8
"""
消息处理入口

使用 Pipeline 架构处理消息，支持：
- 唤醒检查
- 白名单检查
- 限流检查
- 内容安全检查
- 预处理
- 核心处理（LLM）
- 结果装饰
- 响应处理（分段/完整）

消息发送统一由 MessageConsumer 执行。
"""

from collections.abc import AsyncGenerator

from qqbot.handler.config.handler_config import HandlerConfig
from qqbot.handler.event import QqMessageEvent
from qqbot.handler.pipeline import (
    PipelineDispatcher,
    PipelineContext,
    create_pipeline,
)
from qqbot.platform.schemas.qqbot_message import QqBotMessage

_pipeline: PipelineDispatcher | None = None
_pipeline_ctx: PipelineContext | None = None
_initialized: bool = False


async def _init_pipeline(bot=None) -> PipelineDispatcher:
    """
    初始化 Pipeline（单例模式）

    Args:
        bot: Bot 实例（用于发送消息）

    Returns:
        PipelineDispatcher 实例
    """
    global _pipeline, _pipeline_ctx, _initialized

    if _initialized and _pipeline is not None:
        return _pipeline

    config = HandlerConfig()
    _pipeline = await create_pipeline(config, bot)
    _initialized = True

    return _pipeline


async def handle_message(qq_bot_message: QqBotMessage, bot=None) -> AsyncGenerator[str, None] | str:
    """
    处理消息的主入口函数

    使用 Pipeline 架构处理消息：
    1. 初始化 Pipeline
    2. 创建消息事件
    3. 调度事件通过所有 Stage
    4. 返回处理结果

    Args:
        qq_bot_message: QQ消息对象
        bot: Bot 实例（可选，用于发送消息）

    Returns:
        - 分段模式: AsyncGenerator，逐段 yield
        - 不分段模式: str，完整文本
    """
    pipeline = await _init_pipeline(bot)

    event = QqMessageEvent(raw_message=qq_bot_message)

    message_str = ""
    if qq_bot_message.message:
        for comp in qq_bot_message.message:
            if hasattr(comp, "text"):
                message_str += comp.text
    event.message_str = message_str

    await pipeline.dispatch(event)

    result = event.get_result()
    if result and not result.is_empty():
        if result.segments:
            return _segment_generator(result.segments)

        main_text = result.get_text()
        print(result)
        if result.extra_messages and bot:
            import asyncio

            print(f"[DEBUG] extra_messages 数量: {len(result.extra_messages)}, bot 存在: {bot is not None}")
            for extra_msg in result.extra_messages:
                try:
                    print(f"[DEBUG] 发送额外消息: {extra_msg[:200]}...")
                    if qq_bot_message.group_id:
                        await bot.send_group_msg(
                            group_id=int(qq_bot_message.group_id),
                            message=extra_msg,
                        )
                    else:
                        await bot.send_private_msg(
                            user_id=int(qq_bot_message.sender.user_id),
                            message=extra_msg,
                        )
                    await asyncio.sleep(0.5)
                except Exception as e:
                    print(f"[handle_message] 发送额外消息失败: {e}")

        return main_text

    return ""


async def _segment_generator(segments: list[str]) -> AsyncGenerator[str, None]:
    """
    分段生成器

    Args:
        segments: 分段列表

    Yields:
        每个非空段落
    """
    for segment in segments:
        if segment.strip():
            if HandlerConfig.debug_mode:
                print(f"[segment] 第{segments.index(segment) + 1}段消息: {segment}")
            yield segment


def _get_session_type(qq_bot_message: QqBotMessage) -> str:
    """获取会话类型（向后兼容）"""
    if qq_bot_message.group_id:
        return "group"
    return "private"


def _get_target_id(qq_bot_message: QqBotMessage) -> str:
    """获取目标ID（向后兼容）"""
    if qq_bot_message.group_id:
        return qq_bot_message.group_id
    return qq_bot_message.sender.user_id
