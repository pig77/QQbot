"""NapCat 的 OneBot v11 反向 WebSocket 入口。"""

import itertools
import re

from aiocqhttp import CQHttp, Event
from quart import abort, has_websocket_context, websocket

from qqbot.config.settings import load_settings
from qqbot.handler.queue.message_bus import MessageBus
from qqbot.platform.registry import register_platform_adapter
from qqbot.platform.schemas.components import At, Image, Plain
from qqbot.platform.schemas.message_type import MessageType
from qqbot.platform.schemas.qqbot_message import Group, MessageMember, QqBotMessage


def _valid_id(value: str) -> bool:
    """QQ 号和群号统一使用正整数字符串，避免同一编号因前导零等写法产生多个会话。"""
    return bool(re.fullmatch(r"[1-9][0-9]{0,19}", value))


@register_platform_adapter(
    "AiocqhttpAdapter",
    "适用于 OneBot V11 标准的消息平台适配器，支持反向 WebSockets。",
)
class AiocqhttpAdapter:
    """一个通用 WebSocket 同时接收消息和发送回复，由消息总线管理队列。"""

    def __init__(self) -> None:
        settings = load_settings()
        token = settings.onebot_access_token.get_secret_value()
        # aiocqhttp 收到空令牌会跳过校验，因此在启动监听前先拒绝空配置。
        if not token.strip():
            raise ValueError("请在 .env 和 NapCat 反向 WebSocket 客户端中配置相同的 ONEBOT_ACCESS_TOKEN")

        self.host = settings.onebot_host
        self.port = settings.onebot_port
        self.bot = CQHttp(
            import_name=__name__,
            api_timeout_sec=60,
            access_token=token,
            server_app_kwargs={"static_folder": None},
        )
        self.message_bus = MessageBus()
        self.message_bus.bot = self.bot

        @self.bot.server_app.before_request
        async def reject_http():
            # 库内置的 HTTP POST 上报入口不受 WebSocket 令牌保护，本项目不使用它。
            abort(404)

        @self.bot.server_app.before_websocket
        async def check_source():
            # 先限制连接来源和入口，再由 aiocqhttp 校验 Authorization，成功后才会分发事件。
            if websocket.path not in ("/ws", "/ws/"):
                abort(404)
            client = websocket.scope.get("client")
            if not client or client[0] not in settings.onebot_allowed_ips:
                abort(403)
            if websocket.headers.get("X-Client-Role", "").lower() != "universal":
                abort(403)
            if not _valid_id(websocket.headers.get("X-Self-ID", "")):
                abort(400)

        @self.bot.on_message("private", "group")
        async def receive(event: Event):
            # 事件必须来自已通过握手的连接，正文或外部传入的会话编号不参与授权。
            if not has_websocket_context() or event.post_type != "message":
                return
            if str(event.self_id) != websocket.headers["X-Self-ID"]:
                return
            message = await self._from_json_to_qqbot_message(event)
            if not message or message.sender.user_id == "2854196310":  # 忽略 QQ 管家
                return
            if message.type == MessageType.GROUP_MESSAGE and not message.is_at_me:
                return
            self.message_bus.queue.put_nowait(message)

    async def _from_json_to_qqbot_message(self, event: Event) -> QqBotMessage | None:
        """核对 OneBot 身份字段并构建会话。拒绝身份冲突或结构异常的事件，不打印原始消息。"""
        if event.message_type not in ("private", "group") or not isinstance(event.sender, dict):
            return None
        self_id = str(event.self_id)
        user_id = str(event.user_id)
        if not _valid_id(self_id) or not _valid_id(user_id) or user_id == self_id:
            return None
        if user_id != str(event.sender.get("user_id")) or not isinstance(event.message, list):
            return None

        # 只有已认证群事件的 sender.role 可以授予管理权限。私聊、缺失或未知角色均按普通成员处理。
        is_group = event.message_type == "group"
        group_id = str(event.group_id) if is_group else None
        if group_id is not None and not _valid_id(group_id):
            return None
        anonymous = getattr(event, "sub_type", None) == "anonymous" or getattr(event, "anonymous", None) is not None
        role = event.sender.get("role") if is_group and not anonymous else None
        sender = MessageMember(
            user_id=user_id,
            nickname=str(event.sender.get("nickname") or ""),
            role=role if role in ("owner", "admin") else "member",
        )
        message = QqBotMessage(
            self_id=self_id,
            sender=sender,
            type=MessageType.GROUP_MESSAGE if is_group else MessageType.FRIEND_MESSAGE,
            group_id=group_id,
            session_id=f"group_{group_id}" if is_group else f"private_{user_id}",
            message_id=str(event.message_id),
            raw_message=event,
        )
        if group_id:
            message.group = Group(group_id=group_id, group_name=event.group_name)

        # 只识别 OneBot 的结构化消息段，正文里手写的 @ 或角色声明不会改变身份或唤醒状态。
        if any(not isinstance(part, dict) or not isinstance(part.get("data"), dict) for part in event.message):
            return None
        for kind, parts in itertools.groupby(event.message, key=lambda part: part.get("type")):
            if kind == "text":
                text = "".join(str(part["data"].get("text", "")) for part in parts).strip()
                if text:
                    message.message_str += text
                    message.message.append(Plain(text=text))
            elif kind == "at":
                for part in parts:
                    target = str(part["data"].get("qq", ""))
                    if target == self_id:
                        message.is_at_me = True
                    message.message.append(At(qq=target))
            elif kind == "image":
                for part in parts:
                    data = part["data"]
                    url = data.get("url") or data.get("file")
                    if isinstance(url, str) and url:
                        message.images.append(url)
                        message.message.append(Image(url=url))
        return message

    async def run(self):
        """先启动队列消费者，再监听 NapCat 的反向 WebSocket 连接。"""
        await self.message_bus.start_consumer()
        await self.bot.run_task(host=self.host, port=self.port)
