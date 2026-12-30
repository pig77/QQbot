# coding = utf8
"""
Aiocqhttp 适配器

适用于 OneBot V11 标准的消息平台适配器，支持反向 WebSockets。
"""

import itertools
import time

from aiocqhttp import Event, CQHttp

from qqbot.handler.queue.message_bus import MessageBus
from qqbot.handler.queue.message_queue import MessageQueue
from qqbot.platform.registry import register_platform_adapter
from qqbot.platform.schemas.components import ComponentTypes, At, Image
from qqbot.platform.schemas.message_type import MessageType
from qqbot.platform.schemas.qqbot_message import (
    QqBotMessage,
    MessageMember,
)


@register_platform_adapter(
    "AiocqhttpAdapter",
    "适用于 OneBot V11 标准的消息平台适配器，支持反向 WebSockets。",
)
class AiocqhttpAdapter(MessageQueue):
    """
    websocket服务
    """

    def __init__(self) -> None:
        super().__init__()
        self.host = "0.0.0.0"  # 服务监听地址
        self.port = 6199  # 服务监听端口
        self.bot = CQHttp(
            import_name="my_bot",
            api_timeout_sec=60,
            use_ws_reverse=True,
        )
        self.message_bus = MessageBus()  # 消息总线
        self.message_bus.bot = self.bot

        @self.bot.on_message("private")
        async def private(event: Event):
            """
            接收私聊消息
            Args:
                event:
            """
            try:
                qbm = await self._receive_message(event)
                if qbm:
                    await self._handle_message(qbm)
            except Exception as e:
                raise ValueError(e)

        @self.bot.on_message("group")
        async def group(event: Event):
            """
            接收群聊消息
            """
            try:
                qbm = await self._receive_message(event)
                if qbm:
                    await self._handle_message(qbm)
            except Exception as e:
                raise ValueError(e)

    async def _receive_message(self, event: Event):
        """
        接收机器人消息并传给agent处理
        Returns:
            qbm: QqBotMessage结构
            content: llm返回的回答

        """
        # 过滤心跳
        if event.post_type == "meta_event":
            return None

        # 消息
        if event.post_type == "message":
            print("\n")
            print(event)
            print("\n")
            # 组装qqbot消息对象
            qbm = await self._from_json_to_qqbot_message(event)

            if qbm.sender.user_id == "2854196310":
                # 屏蔽qq管家消息
                return None

            # 群聊消息检测：只有@机器人才响应
            if qbm.type == MessageType.GROUP_MESSAGE and not qbm.is_at_me:
                return None

            return qbm

        else:
            return None

    async def _from_json_to_qqbot_message(
        self,
        event: Event,
        get_reply=True,
    ) -> QqBotMessage:
        """
        组装qqbot消息对象
        Args:
            event: onebot 传输参数
            get_reply: 是否获取回复消息。这个参数是为了防止多个回复嵌套。

        Returns:

        """
        assert event.sender is not None
        qbm = QqBotMessage()

        qbm.self_id = str(event.self_id)  # 机器人uid
        qbm.sender = MessageMember(
            user_id=str(event.sender.get("user_id")),
            nickname=str(event.sender.get("nickname", "N/A")),
            # 仅取 OneBot 发送者字段，正文和昵称中的自称不参与授权。
            role=event.sender.get("role") or "member",
        )
        # 群组消息
        if event.message_type == "group":
            qbm.type = MessageType.GROUP_MESSAGE
            qbm.group_id = str(event.group_id)
            qbm.group.group_id = str(event.group_id)
            qbm.group.group_name = str(event.group_name)
        if event.message_type == "private":
            # 私聊消息
            qbm.type = MessageType.FRIEND_MESSAGE

        # 会话id
        qbm.session_id = str(
            f"group_{event.group_id}" if not qbm.type == MessageType.FRIEND_MESSAGE else f"private_{qbm.sender.user_id}"
        )

        # 消息id
        qbm.message_id = event.message_id
        # 消息列表
        qbm.message = []
        qbm.message_str = ""

        message_str = ""
        if not isinstance(event.message, list):
            err = f"无法识别的消息类型: {event.message!s}，此条消息将被忽略，请将其配置文件中的 消息格式 更改为 array。"
            qbm.err_msg = err
            raise ValueError(err)

        # 按消息段类型类型适配
        for msg_type, msg_data in itertools.groupby(event.message, key=lambda x: x["type"]):
            if msg_type == "text":
                current_text = "".join(msg["data"]["text"] for msg in msg_data).strip()
                if not current_text:
                    # 如果文本段为空，则跳过
                    continue
                message_str += current_text
                qbm.message.append(ComponentTypes[msg_type](text=current_text))
            elif msg_type == "at":
                # 解析@消息，检测是否@了机器人
                for msg in msg_data:
                    at_qq = str(msg["data"].get("qq", ""))
                    # 检查是否@了机器人（self_id 是机器人的ID）
                    if at_qq == str(qbm.self_id):
                        qbm.is_at_me = True
                        print(f"🔔 [@提醒] {qbm.sender.nickname}(@{qbm.sender.user_id}) 在群里@了机器人")
                    # 将@消息添加到消息链
                    at = At(
                        qq=qbm.sender.user_id,
                        nickname=qbm.sender.nickname,
                    )
                    qbm.message.append(at)

            elif msg_type == "image":
                # 解析图片消息
                for msg in msg_data:
                    image_url = msg["data"].get("url") or msg["data"].get("file", "")
                    if image_url:
                        qbm.images.append(image_url)
                        print(f"📷 [图片消息] 收到图片: {image_url[:50]}...")
                        # 将图片信息添加到消息链
                        qbm.message.append(Image(url=image_url))

            else:
                # todo 暂时只做纯文本
                pass

        qbm.timestamp = int(time.time())
        qbm.message_str = message_str
        qbm.raw_message = event
        # print(qbm)
        return qbm

    async def _handle_message(self, qbm):
        """将消息放入队列"""
        self.message_bus.queue.put_nowait(qbm)

    async def run(self):
        """
        运行服务
        """
        # 启动消费者
        await self.message_bus.start_consumer()

        # 启动 aiocqhttp 服务（阻塞）
        await self.bot.run_task(host=self.host, port=self.port)
