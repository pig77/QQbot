# 文件位置: qqbot/handler/queue/message_consumer.py

import asyncio
import traceback
from collections import defaultdict
from collections.abc import AsyncGenerator
from typing import Callable, Awaitable, Union

from aiocqhttp import CQHttp

from qqbot.handler.config.handler_config import HandlerConfig
from qqbot.handler.queue.message_queue import MessageQueue
from qqbot.platform.schemas.qqbot_message import QqBotMessage

MessageHandler = Callable[[QqBotMessage, CQHttp], Awaitable[Union[AsyncGenerator[str, None], str, None]]]


class MessageConsumer:
    """
    消息消费者 - 从队列获取消息并处理

    职责：
    1. 从队列获取消息
    2. 调用处理器处理消息
    3. 通过 bot 实例发送回复
    4. 支持分段发送模式
    5. 同一会话的消息顺序处理，避免复读问题
    """

    def __init__(self, queue: MessageQueue, bot: CQHttp):
        """
        初始化消费者

        Args:
            queue: 消息队列实例
            bot: aiocqhttp 的 CQHttp 实例，用于发送回复
        """
        self.queue = queue
        self.bot = bot
        self._running = False
        self._handler: MessageHandler | None = None
        self._active_tasks: set[asyncio.Task] = set()
        self._session_locks: dict[str, asyncio.Lock] = defaultdict(asyncio.Lock)
        self._config = HandlerConfig()

    def set_handler(self, handler: MessageHandler) -> None:
        """
        设置消息处理器

        Args:
            handler: 异步处理函数，接收 QqBotMessage，返回回复内容
        """
        self._handler = handler

    async def start(self) -> None:
        """
        启动消费者，开始处理消息

        这个方法会阻塞，直到调用 stop()
        """
        self._running = True
        print("🔄 [消费者] 开始处理消息...")

        while self._running:
            try:
                qbm = await self.queue.get()

                if self._handler:
                    task = asyncio.create_task(self._process_message(qbm))
                    self._active_tasks.add(task)
                    task.add_done_callback(self._active_tasks.discard)
                else:
                    print("⚠️ [消费者] 未设置消息处理器")

            except asyncio.CancelledError:
                break
            except Exception as e:
                print(f"⚠️ [消费者] 发生异常: {e}")

        if self._active_tasks:
            print(f"⏳ [消费者] 等待 {len(self._active_tasks)} 个任务完成...")
            await asyncio.gather(*self._active_tasks, return_exceptions=True)

        print("🛑 [消费者] 已停止")

    def stop(self) -> None:
        """停止消费者"""
        self._running = False

    async def _process_message(self, qbm: QqBotMessage) -> None:
        """
        处理单条消息（会话级顺序处理）

        使用会话级锁确保同一会话的消息顺序处理，避免并发导致的复读问题。

        Args:
            qbm: QQ消息对象
        """
        session_id = qbm.session_id
        if not session_id:
            session_id = f"group_{qbm.group_id}" if qbm.group_id else f"private_{qbm.sender.user_id}"
        lock = self._session_locks[session_id]

        async with lock:
            try:
                print(f"📤 [消费者] 开始处理: {qbm.sender.nickname}: {qbm.message_str[:30]}...")

                content = await self._handler(qbm, self.bot)

                if content:
                    if isinstance(content, AsyncGenerator):
                        await self._send_segmented_reply(qbm, content)
                        print(f"✅ [消费者] 分段处理完成")
                    else:
                        await self._send_reply(qbm, content)
                        print(f"✅ [消费者] 处理完成")
                else:
                    print(f"⏭️ [消费者] 消息被过滤，跳过回复")

            except Exception as e:
                print(f"❌ [消费者] 处理失败: {e}")
                traceback.print_exc()

    async def _send_segmented_reply(self, qbm: QqBotMessage, segments: AsyncGenerator[str, None]) -> None:
        """
        分段发送回复消息

        Args:
            qbm: 原始消息对象
            segments: 分段生成器
        """
        delay = self._config.segment_delay
        first = True

        async for segment in segments:
            if segment.strip():
                if not first:
                    await asyncio.sleep(delay)
                await self._send_reply(qbm, segment)
                first = False

    async def _send_reply(self, qbm: QqBotMessage, content: str, max_retries: int = 3) -> None:
        """
        发送回复消息（带重试机制）

        Args:
            qbm: 原始消息对象
            content: 回复内容
            max_retries: 最大重试次数
        """
        retry_delay = 2.0
        
        for attempt in range(max_retries):
            try:
                if qbm.type.value == "GroupMessage":
                    message = content
                    await self.bot.send_group_msg(
                        group_id=int(qbm.group_id),
                        message=message,
                    )
                else:
                    await self.bot.send_private_msg(
                        user_id=int(qbm.sender.user_id),
                        message=content,
                    )
                return
            except Exception as e:
                error_str = str(e)
                is_timeout = "Timeout" in error_str or "retcode=1200" in error_str
                
                if is_timeout and attempt < max_retries - 1:
                    print(f"⚠️ [消费者] 发送超时，{retry_delay}秒后重试 ({attempt + 1}/{max_retries})")
                    await asyncio.sleep(retry_delay)
                    retry_delay *= 1.5
                else:
                    print(f"⚠️ [消费者] 发送回复失败: {e}")
