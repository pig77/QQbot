# 文件位置: qqbot/handler/queue/message_bus.py

import asyncio

from aiocqhttp import CQHttp

from qqbot.handler.chat_agnet import handle_message
from qqbot.handler.queue.message_consumer import MessageConsumer
from qqbot.handler.queue.message_queue import MessageQueue


class MessageBus:
    """
    消息总线 - 协调生产者和消费者

    职责：
    1. 创建和管理消息队列
    2. 创建和管理消费者
    3. 提供队列引用给生产者（AiocqhttpAdapter）
    4. 协调生命周期
    """

    def __init__(self, max_queue_size: int = 100):
        self.queue = MessageQueue(maxsize=max_queue_size)       # 消息队列
        self.consumer: MessageConsumer | None = None            # 消息消费者
        self._consumer_task: asyncio.Task | None = None         # 消费者任务
        self.bot: CQHttp | None = None                          # bot实例

    def setup_consumer(self, bot) -> None:
        """
        设置消费者

        Args:
            bot: aiocqhttp 的 CQHttp 实例
        """
        self.consumer = MessageConsumer(self.queue, bot)

    def set_message_handler(self, handler=None) -> None:
        """
        设置消息处理器

        Args:
            handler: 消息处理函数
        """
        if self.consumer:
            if not handler:
                handler = handle_message
            self.consumer.set_handler(handler)

    async def start_consumer(self) -> None:
        """
        启动消费者（后台任务）
        """
        self.setup_consumer(self.bot)
        self.set_message_handler()

        self._consumer_task = asyncio.create_task(self.consumer.start())
        print("🚌 [消息总线] 消费者已启动")

    async def stop(self) -> None:
        """
        停止消息总线
        """
        if self.consumer:
            self.consumer.stop()
        if self._consumer_task:
            self._consumer_task.cancel()
            try:
                await self._consumer_task
            except asyncio.CancelledError:
                pass

    def get_stats(self) -> dict:
        """
        获取运行状态
        """
        return {
            "queue_size": self.queue.size(),
            "queue_max": self.queue._maxsize,
            "is_full": self.queue.is_full(),
            "active_tasks": len(self.consumer._active_tasks) if self.consumer else 0,
        }
