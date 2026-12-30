# coding = utf8
import time
from dataclasses import dataclass, field

from qqbot.platform.schemas.components import BaseMessageComponent
from qqbot.platform.schemas.message_type import MessageType


@dataclass
class MessageMember:
    """消息成员对象"""

    user_id: str  # 发送者id
    nickname: str | None = None
    role: str = "member"  # 群角色缺失时只能使用普通成员权限


@dataclass
class Group:
    """群组消息对象"""

    group_id: str = ""
    """群号"""
    group_name: str | None = None
    """群名称"""
    group_avatar: str | None = None
    """群头像"""
    group_owner: str | None = None
    """群主 id"""
    group_admins: list[str] | None = None
    """群管理员 id"""
    members: list[MessageMember] | None = None
    """所有群成员"""


@dataclass
class QqBotMessage:
    """QQBot的消息对象"""

    type: MessageType = MessageType.OTHER_MESSAGE  # 消息类型
    self_id: str = ""  # 机器人的识别id
    session_id: str = ""  # 会话id。取决于 unique_session 的设置。
    message_id: str = ""  # 消息id
    group: Group = field(default_factory=Group)  # 群组
    group_id: str | None = None  # 群组id
    sender: MessageMember = field(
        default_factory=lambda: MessageMember(user_id="")
    )  # 发送者
    message: list[BaseMessageComponent] = field(
        default_factory=list
    )  # 消息链使用 Nakuru 的消息链格式
    message_str: str = ""  # 最直观的纯文本消息字符串
    raw_message: object = None
    err_msg: str | None = None  # 错误信息
    timestamp: int = field(default_factory=lambda: int(time.time()))  # 消息时间戳
    is_at_me: bool = False  # 是否有人@机器人（群聊专用）
    images: list[str] = field(default_factory=list)  # 图片 URL 列表
