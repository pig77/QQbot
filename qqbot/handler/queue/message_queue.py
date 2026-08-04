# coding = utf 8
import asyncio

from qqbot.platform.schemas.qqbot_message import QqBotMessage


class MessageQueue:
    """
    消息队列
    """

    def __init__(self, maxsize: int = 100):
        self._queue: asyncio.Queue[QqBotMessage] = asyncio.Queue(maxsize=maxsize)
        self._maxsize = maxsize

    async def put(self, message: QqBotMessage) -> bool:
        """
        放入消息（异步，队列满时等待）

        Args:
            message: QQ消息对象

        Returns:
            bool: 是否成功放入
        """
        try:
            await self._queue.put(message)
            return True
        except asyncio.QueueFull:
            return False

    def put_nowait(self, message: QqBotMessage) -> bool:
        """
        放入消息（非阻塞，队列满时返回 False）

        Args:
            message: QQ消息对象

        Returns:
            bool: 是否成功放入
        """
        try:
            self._queue.put_nowait(message)
            return True
        except asyncio.QueueFull:
            print(f"⚠️ [队列] 队列已满，消息被丢弃: {message.message_str}")
            return False

    async def get(self) -> QqBotMessage:
        """
        获取消息（异步，队列空时等待）

        Returns:
            QqBotMessage: 队列中的消息
        """
        return await self._queue.get()

    def size(self) -> int:
        """返回当前队列大小"""
        return self._queue.qsize()

    def is_empty(self) -> bool:
        """队列是否为空"""
        return self._queue.empty()

    def is_full(self) -> bool:
        """队列是否已满"""
        return self._queue.full()
