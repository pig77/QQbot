# 文件位置: main.py

import asyncio

from qqbot.platform.aiocqhttp_adapter.aiocqhttp_socket import AiocqhttpAdapter


async def main():
    # # 创建消息总线
    # message_bus = MessageBus(max_queue_size=100)
    #
    # # 设置消息处理器
    # message_bus.set_message_handler(message_handler)

    # 创建适配器（生产者）
    adapter = AiocqhttpAdapter()

    # 运行服务
    await adapter.run()


if __name__ == "__main__":
    asyncio.run(main())
