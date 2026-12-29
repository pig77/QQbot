# 文件位置: main.py

import asyncio
from contextlib import AsyncExitStack

from qqbot.llm.factory import close_llms
from qqbot.platform.aiocqhttp_adapter.aiocqhttp_socket import AiocqhttpAdapter


async def main():
    adapter = AiocqhttpAdapter()

    # 退出时按注册的逆序清理。先等正在处理的消息完成，再关闭模型连接。
    async with AsyncExitStack() as cleanup:
        cleanup.push_async_callback(close_llms)
        cleanup.push_async_callback(adapter.message_bus.stop)
        await adapter.run()


if __name__ == "__main__":
    asyncio.run(main())
