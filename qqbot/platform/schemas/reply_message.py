# coding = utf8
"""
回复消息类

本模块提供发送给 NapCat 客户端的回复消息构建功能，支持链式调用构建复杂消息。

设计模式：建造者模式
- 通过链式调用逐步构建消息内容
- 最终生成符合 OneBot 11 协议的 JSON 格式

使用流程：
1. 创建 ReplyMessage 实例
2. 调用 to_private() 或 to_group() 设置目标
3. 调用 text()、at()、image() 等方法添加消息内容
4. 调用 to_json() 或 to_action() 生成最终格式
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Self

from .message_segment import MessageSegment
from .qqbot_message import QqBotMessage
from .message_type import MessageType


@dataclass
class ReplyMessage:
    """
    发送给 NapCat 的回复消息类

    支持链式调用构建消息，最终生成符合 OneBot 11 协议的 JSON 格式。

    Attributes:
        message_type: 消息类型，"private" 或 "group"
        user_id: 私聊目标用户ID
        group_id: 群聊目标群号
        message: 消息段列表
        auto_escape: 是否不解析CQ码，默认False

    Example:
        # 简单文本回复私聊
        reply = ReplyMessage.text("你好！").to_private(123456)

        # 群聊回复 + @某人
        reply = ReplyMessage().to_group(123456).at(654321).text(" 你好！")

        # 从接收消息快速构建回复
        reply = ReplyMessage.from_qqbot_message(qbm).text("收到！")
    """

    message_type: str = "private"
    user_id: int | None = None
    group_id: int | None = None
    message: list[dict] = field(default_factory=list)
    auto_escape: bool = False

    def to_private(self, user_id: int) -> Self:
        """
        设置私聊目标

        Args:
            user_id: 目标用户ID

        Returns:
            self，支持链式调用

        Example:
            reply = ReplyMessage().to_private(123456).text("你好")
        """
        self.message_type = "private"
        self.user_id = user_id
        self.group_id = None
        return self

    def to_group(self, group_id: int) -> Self:
        """
        设置群聊目标

        Args:
            group_id: 目标群号

        Returns:
            self，支持链式调用

        Example:
            reply = ReplyMessage().to_group(123456).text("大家好")
        """
        self.message_type = "group"
        self.group_id = group_id
        self.user_id = None
        return self

    def text(self, content: str) -> Self:
        """
        添加文本消息段

        Args:
            content: 文本内容

        Returns:
            self，支持链式调用

        Example:
            reply = ReplyMessage().text("你好世界")
        """
        self.message.append(MessageSegment.text(content))
        return self

    def at(self, user_id: int | str) -> Self:
        """
        添加@消息段

        Args:
            user_id: 被@的用户ID

        Returns:
            self，支持链式调用

        Example:
            reply = ReplyMessage().at(123456).text(" 你好")
        """
        self.message.append(MessageSegment.at(user_id))
        return self

    def at_all(self) -> Self:
        """
        添加@全体成员消息段

        Returns:
            self，支持链式调用

        Example:
            reply = ReplyMessage().at_all().text(" 注意查收")
        """
        self.message.append(MessageSegment.at_all())
        return self

    def image(self, url: str, file: str | None = None) -> Self:
        """
        添加图片消息段

        Args:
            url: 图片URL或本地路径
            file: 可选，文件名

        Returns:
            self，支持链式调用

        Example:
            reply = ReplyMessage().image("http://example.com/image.jpg")
        """
        self.message.append(MessageSegment.image(url, file))
        return self

    def face(self, id: int) -> Self:
        """
        添加QQ表情消息段

        Args:
            id: 表情ID

        Returns:
            self，支持链式调用

        Example:
            reply = ReplyMessage().face(123)
        """
        self.message.append(MessageSegment.face(id))
        return self

    def reply(self, message_id: int | str) -> Self:
        """
        添加回复引用消息段

        Args:
            message_id: 要回复的消息ID

        Returns:
            self，支持链式调用

        Example:
            reply = ReplyMessage().reply("12345").text("这是回复内容")
        """
        self.message.append(MessageSegment.reply(message_id))
        return self

    def record(self, url: str) -> Self:
        """
        添加语音消息段

        Args:
            url: 语音文件URL或本地路径

        Returns:
            self，支持链式调用

        Example:
            reply = ReplyMessage().record("http://example.com/voice.mp3")
        """
        self.message.append(MessageSegment.record(url))
        return self

    def video(self, url: str) -> Self:
        """
        添加视频消息段

        Args:
            url: 视频文件URL或本地路径

        Returns:
            self，支持链式调用

        Example:
            reply = ReplyMessage().video("http://example.com/video.mp4")
        """
        self.message.append(MessageSegment.video(url))
        return self

    def add_segment(self, segment: dict) -> Self:
        """
        直接添加消息段字典

        Args:
            segment: 消息段字典，格式如 {"type": "text", "data": {"text": "你好"}}

        Returns:
            self，支持链式调用

        Example:
            reply = ReplyMessage().add_segment({"type": "text", "data": {"text": "你好"}})
        """
        self.message.append(segment)
        return self

    def clear(self) -> Self:
        """
        清空消息内容

        Returns:
            self，支持链式调用

        Example:
            reply = ReplyMessage().text("测试").clear().text("重新开始")
        """
        self.message.clear()
        return self

    def to_action(self, action: str = "send_msg") -> dict:
        """
        生成 API 调用格式的字典

        Args:
            action: API动作名称，默认 "send_msg"

        Returns:
            符合 OneBot 11 协议的 API 调用字典

        Example:
            reply = ReplyMessage().to_private(123456).text("你好")
            reply.to_action()
            返回: {
                "action": "send_msg",
                "params": {
                    "message_type": "private",
                    "user_id": 123456,
                    "message": [{"type": "text", "data": {"text": "你好"}}]
                }
            }
        """
        params = {
            "message_type": self.message_type,
            "message": self.message,
            "auto_escape": self.auto_escape,
        }

        if self.message_type == "private":
            params["user_id"] = self.user_id
        else:
            params["group_id"] = self.group_id

        return {
            "action": action,
            "params": params,
        }

    def to_json(self, action: str = "send_msg") -> str:
        """
        生成 JSON 字符串格式

        Args:
            action: API动作名称，默认 "send_msg"

        Returns:
            JSON 字符串，可直接发送给 NapCat

        Example:
            reply = ReplyMessage().to_private(123456).text("你好")
            json_str = reply.to_json()
            await websocket.send_text(json_str)
        """
        return json.dumps(self.to_action(action), ensure_ascii=False)

    def get_text_content(self) -> str:
        """
        获取消息中的纯文本内容

        Returns:
            所有文本消息段拼接后的字符串

        Example:
            reply = ReplyMessage().text("你好").at(123).text(" 世界")
            reply.get_text_content()  # 返回: "你好 世界"
        """
        texts = []
        for seg in self.message:
            if seg.get("type") == "text":
                texts.append(seg.get("data", {}).get("text", ""))
        return "".join(texts)

    @classmethod
    def from_qqbot_message(cls, qbm: QqBotMessage) -> Self:
        """
        从接收到的 QqBotMessage 创建回复消息

        自动识别消息类型（私聊/群聊）并设置正确的目标。

        Args:
            qbm: 接收到的消息对象

        Returns:
            配置好目标的 ReplyMessage 实例

        Example:
            # 收到群消息后快速回复
            reply = ReplyMessage.from_qqbot_message(qbm).text("收到！")

            # 收到私聊消息后快速回复
            reply = ReplyMessage.from_qqbot_message(qbm).text("你好！")
        """
        instance = cls()

        if qbm.type == MessageType.GROUP_MESSAGE:
            instance.to_group(int(qbm.group_id or qbm.group.group_id))
        elif qbm.type == MessageType.FRIEND_MESSAGE:
            instance.to_private(int(qbm.sender.user_id))

        return instance

    @classmethod
    def text_reply(cls, content: str) -> Self:
        """
        快速创建纯文本消息

        需要后续调用 to_private() 或 to_group() 设置目标。

        Args:
            content: 文本内容

        Returns:
            包含文本内容的 ReplyMessage 实例

        Example:
            reply = ReplyMessage.text_reply("你好！").to_private(123456)
        """
        return cls().text(content)

    def __str__(self) -> str:
        """字符串表示，返回消息的纯文本内容"""
        return self.get_text_content()

    def __len__(self) -> int:
        """返回消息段数量"""
        return len(self.message)
