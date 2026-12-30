# coding = utf8
from enum import Enum

from aiocqhttp.message import escape
from pydantic import BaseModel


class ComponentType(str, Enum):
    """基本类型"""

    Plain = "Plain"  # plain text message 文本组件
    Image = "Image"  # image
    Record = "Record"  # audio
    Video = "Video"  # video
    File = "File"  # file attachment

    # IM特定细分组件类型
    Face = "Face"  # Emoji segment for Tencent QQ platform
    At = "At"  # mention a user in IM apps @组件
    Node = "Node"  # a node in a forwarded message
    Nodes = "Nodes"  # a forwarded message consisting of multiple nodes
    Poke = "Poke"  # a poke message for Tencent QQ platform
    Reply = "Reply"  # a reply message segment
    Forward = "Forward"  # a forwarded message segment
    RPS = "RPS"  # TODO
    Dice = "Dice"  # TODO
    Shake = "Shake"  # TODO
    Share = "Share"
    Contact = "Contact"  # TODO
    Location = "Location"  # TODO
    Music = "Music"
    Json = "Json"
    Unknown = "Unknown"
    WechatEmoji = "WechatEmoji"  # Wechat 下的 emoji 表情包


class BaseMessageComponent(BaseModel):
    """基础消息件:只负责判断是不是ComponentType中的类型"""

    type: ComponentType

    def toDict(self):
        data = {}
        for k, v in self.model_dump().items():
            if k == "type" or v is None:
                continue
            if k == "_type":
                k = "type"
            data[k] = v
        return {"type": self.type.value.lower(), "data": data}

    async def to_dict(self) -> dict:
        return self.toDict()


class Plain(BaseMessageComponent):
    text: str
    type: ComponentType = ComponentType.Plain
    convert: bool = True


class At(BaseMessageComponent):
    qq: int | str
    nickname: str | None = ""
    type: ComponentType = ComponentType.At


class Image(BaseMessageComponent):
    url: str
    file: str | None = None
    type: ComponentType = ComponentType.Image


class Face(BaseMessageComponent):
    id: str
    type: ComponentType = ComponentType.Face


class Json(BaseMessageComponent):
    """
    JSON 消息组件

    用于发送 JSON 格式的卡片消息（如 QQ 音乐卡片）。
    OneBot 11 协议格式: [CQ:json,data=...]
    """

    data: str
    type: ComponentType = ComponentType.Json

    def to_cq_code(self) -> str:
        """
        转换为 CQ 码格式

        需要对 JSON 数据进行转义：
        - & -> &amp;
        - [ -> &#91;
        - ] -> &#93;
        - , -> &#44;

        Returns:
            CQ 码字符串
        """
        escaped_data = self.data.replace('&', '&amp;').replace('[', '&#91;').replace(']', '&#93;').replace(',', '&#44;')
        return f"[CQ:json,data={escaped_data}]"


class Music(BaseMessageComponent):
    """
    音乐分享组件（QQ音乐）

    用于发送音乐分享卡片。
    OneBot 11 协议格式:
    [CQ:music,type=custom,url={jump_url},audio={jump_url},title={song_title},content={singer},image={img_url}]
    """

    type: ComponentType = ComponentType.Music
    jump_url: str = None
    song_title: str = None
    singer: str = None
    img_url: str | None = None

    def to_cq_code(self) -> str:
        """
        转换为 CQ 码格式

        Returns:
            CQ 码字符串
        """
        # 歌名、歌手等来自外部搜索。转义参数分隔符，避免它们被当成额外的 QQ 指令。
        url = escape(self.jump_url)
        return (
            f"[CQ:music,type=custom,url={url},audio={url},title={escape(self.song_title)},"
            f"content={escape(self.singer)},image={escape(self.img_url or '')}]"
        )


class Share(BaseMessageComponent):
    """
    链接分享组件

    使用纯文本格式展示链接（因为 NapCatQQ 不支持 share 和 JSON 卡片）。
    """

    type: ComponentType = ComponentType.Share
    url: str
    title: str
    content: str | None = None
    image: str | None = None

    def to_cq_code(self) -> str:
        """
        转换为纯文本格式

        Returns:
            纯文本字符串
        """
        return f"{self.title}\n{self.url}"


ComponentTypes = {
    "text": Plain,
    "at": At,
    "image": Image,
    "face": Face,
    "json": Json,
    "music": Music,
    "share": Share,
}
