# coding = utf8
"""
消息事件

封装 QQ 消息事件，提供便捷的属性和方法。
"""

from dataclasses import dataclass, field
from typing import Any, TYPE_CHECKING

from .event_result import MessageEventResult

if TYPE_CHECKING:
    from qqbot.platform.schemas.qqbot_message import QqBotMessage


@dataclass
class QqMessageEvent:
    """
    QQ 消息事件
    
    封装原始消息，提供：
    - 便捷的属性访问
    - 事件状态控制（停止/继续）
    - 结果设置
    
    示例：
        event = QqMessageEvent(raw_message=msg)
        if event.is_at_me:
            event.set_result("Hello!")
            event.stop_event()
    """
    
    # 原始消息
    raw_message: "QqBotMessage"
    
    # 解析后的消息文本
    message_str: str = ""
    
    # 事件状态
    is_wake: bool = False       # 是否唤醒
    is_at_me: bool = False      # 是否 @ 机器人
    
    # 结果（内部使用）
    _result: MessageEventResult | None = field(default=None, repr=False)
    _stopped: bool = field(default=False, repr=False)
    
    # 额外数据（跨阶段传递）
    _extras: dict[str, Any] = field(default_factory=dict, repr=False)
    
    # ==================== 便捷属性 ====================
    
    @property
    def session_id(self) -> str:
        """会话ID"""
        return self.raw_message.session_id
    
    @property
    def sender_id(self) -> str:
        """发送者ID"""
        return self.raw_message.sender.user_id
    
    @property
    def sender_name(self) -> str:
        """发送者昵称"""
        return self.raw_message.sender.nickname or ""
    
    @property
    def group_id(self) -> str | None:
        """群ID（私聊时为 None）"""
        return self.raw_message.group_id
    
    @property
    def is_group(self) -> bool:
        """是否群聊"""
        return self.group_id is not None
    
    @property
    def is_private(self) -> bool:
        """是否私聊"""
        return self.group_id is None
    
    @property
    def role(self) -> str:
        """只信任适配器从已认证群事件中取得的角色。私聊、缺失或未知角色均无群管理权限。"""
        role = getattr(self.raw_message.sender, "role", None)
        return role if self.is_group and role in ("admin", "owner") else "member"

    @property
    def is_admin(self) -> bool:
        """是否管理员"""
        return self.role in ("admin", "owner")
    
    @property
    def images(self) -> list[str]:
        """图片 URL 列表"""
        return self.raw_message.images
    
    @property
    def has_images(self) -> bool:
        """是否有图片"""
        return len(self.raw_message.images) > 0
    
    # ==================== 结果管理 ====================
    
    def set_result(self, result: MessageEventResult | str) -> None:
        """
        设置处理结果
        
        Args:
            result: MessageEventResult 对象或文本字符串
        """
        if isinstance(result, str):
            result = MessageEventResult().message(result)
        self._result = result
    
    def get_result(self) -> MessageEventResult | None:
        """获取处理结果"""
        return self._result
    
    def has_result(self) -> bool:
        """检查是否有结果"""
        return self._result is not None and not self._result.is_empty()
    
    # ==================== 事件控制 ====================
    
    def stop_event(self) -> None:
        """终止事件传播"""
        self._stopped = True
    
    def continue_event(self) -> None:
        """继续事件传播"""
        self._stopped = False
    
    def is_stopped(self) -> bool:
        """检查事件是否被终止"""
        return self._stopped
    
    # ==================== 额外数据 ====================
    
    def set_extra(self, key: str, value: Any) -> None:
        """设置额外数据"""
        self._extras[key] = value
    
    def get_extra(self, key: str, default: Any = None) -> Any:
        """获取额外数据"""
        return self._extras.get(key, default)
    
    def has_extra(self, key: str) -> bool:
        """检查是否有额外数据"""
        return key in self._extras
