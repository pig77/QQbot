# coding = utf8
"""
消息段构建器

本模块提供 OneBot 11 协议的消息段构建方法，用于创建各种类型的消息段。

OneBot 11 消息段格式：
    {"type": "text", "data": {"text": "你好"}}

支持的消息段类型：
- text: 文本消息
- at: @某人
- image: 图片
- face: QQ表情
- reply: 回复引用
- record: 语音
- video: 视频
"""

from __future__ import annotations


class MessageSegment:
    """
    消息段构建器

    提供静态方法构建各种类型的消息段，符合 OneBot 11 协议格式。

    Example:
        # 构建文本消息段
        seg = MessageSegment.text("你好")

        # 构建@消息段
        seg = MessageSegment.at(123456)

        # 构建图片消息段
        seg = MessageSegment.image("http://example.com/image.jpg")
    """

    @staticmethod
    def text(content: str) -> dict:
        """
        构建文本消息段

        Args:
            content: 文本内容

        Returns:
            消息段字典

        Example:
            MessageSegment.text("你好")
            返回: {"type": "text", "data": {"text": "你好"}}
        """
        return {"type": "text", "data": {"text": content}}

    @staticmethod
    def at(user_id: int | str) -> dict:
        """
        构建@消息段

        Args:
            user_id: 被@的用户ID

        Returns:
            消息段字典

        Example:
            MessageSegment.at(123456)
            返回: {"type": "at", "data": {"qq": "123456"}}
        """
        return {"type": "at", "data": {"qq": str(user_id)}}

    @staticmethod
    def at_all() -> dict:
        """
        构建@全体成员消息段

        Returns:
            消息段字典

        Example:
            MessageSegment.at_all()
            返回: {"type": "at", "data": {"qq": "all"}}
        """
        return {"type": "at", "data": {"qq": "all"}}

    @staticmethod
    def image(url: str, file: str | None = None) -> dict:
        """
        构建图片消息段

        Args:
            url: 图片URL地址或本地路径
            file: 可选，文件名

        Returns:
            消息段字典

        Example:
            MessageSegment.image("http://example.com/image.jpg")
            返回: {"type": "image", "data": {"file": "http://example.com/image.jpg"}}
        """
        data = {"file": url}
        if file:
            data["url"] = url
        return {"type": "image", "data": data}

    @staticmethod
    def face(id: int) -> dict:
        """
        构建QQ表情消息段

        Args:
            id: 表情ID

        Returns:
            消息段字典

        Example:
            MessageSegment.face(123)
            返回: {"type": "face", "data": {"id": "123"}}
        """
        return {"type": "face", "data": {"id": str(id)}}

    @staticmethod
    def reply(message_id: int | str) -> dict:
        """
        构建回复引用消息段

        Args:
            message_id: 要回复的消息ID

        Returns:
            消息段字典

        Example:
            MessageSegment.reply("12345")
            返回: {"type": "reply", "data": {"id": "12345"}}
        """
        return {"type": "reply", "data": {"id": str(message_id)}}

    @staticmethod
    def record(url: str) -> dict:
        """
        构建语音消息段

        Args:
            url: 语音文件URL或本地路径

        Returns:
            消息段字典

        Example:
            MessageSegment.record("http://example.com/voice.mp3")
            返回: {"type": "record", "data": {"file": "http://example.com/voice.mp3"}}
        """
        return {"type": "record", "data": {"file": url}}

    @staticmethod
    def video(url: str) -> dict:
        """
        构建视频消息段

        Args:
            url: 视频文件URL或本地路径

        Returns:
            消息段字典

        Example:
            MessageSegment.video("http://example.com/video.mp4")
            返回: {"type": "video", "data": {"file": "http://example.com/video.mp4"}}
        """
        return {"type": "video", "data": {"file": url}}

    @staticmethod
    def json_content(data: str) -> dict:
        """
        构建JSON消息段（用于卡片消息等）

        Args:
            data: JSON字符串

        Returns:
            消息段字典

        Example:
            MessageSegment.json_content('{"app":"com.tencent.miniapp"}')
        """
        return {"type": "json", "data": {"data": data}}

    @staticmethod
    def poke(user_id: int | str) -> dict:
        """
        构建戳一戳消息段

        Args:
            user_id: 被戳的用户ID

        Returns:
            消息段字典

        Example:
            MessageSegment.poke(123456)
            返回: {"type": "poke", "data": {"qq": "123456"}}
        """
        return {"type": "poke", "data": {"qq": str(user_id)}}
