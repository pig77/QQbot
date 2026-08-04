# coding = utf8
"""
消息事件结果

封装消息处理的结果。
"""

from dataclasses import dataclass, field
from typing import Any

from qqbot.platform.schemas.components import BaseMessageComponent, Plain


@dataclass
class MessageEventResult:
    """
    消息事件结果
    
    包含要发送的消息链和处理状态。
    
    示例：
        result = MessageEventResult()
        result.message("Hello").message("World")
        result.stop_event()
    """
    
    # 消息链
    chain: list[BaseMessageComponent] = field(default_factory=list)

    # 结果类型：continue 或 stop
    result_type: str = "continue"

    # 额外数据
    extras: dict[str, Any] = field(default_factory=dict)

    # 是否为流式输出（用于分段发送标记）
    is_streaming: bool = False

    # 分段列表（分段发送模式时存储切好的段落）
    segments: list[str] | None = None

    # 额外消息列表（用于发送卡片等特殊消息）
    extra_messages: list[str] = field(default_factory=list)
    
    def message(self, text: str) -> "MessageEventResult":
        """
        添加文本消息
        
        Args:
            text: 文本内容
            
        Returns:
            self，支持链式调用
        """
        self.chain.append(Plain(text=text))
        return self
    
    def component(self, comp: BaseMessageComponent) -> "MessageEventResult":
        """
        添加消息组件
        
        Args:
            comp: 消息组件
            
        Returns:
            self，支持链式调用
        """
        self.chain.append(comp)
        return self
    
    def stop_event(self) -> "MessageEventResult":
        """
        终止事件传播
        
        Returns:
            self，支持链式调用
        """
        self.result_type = "stop"
        return self
    
    def continue_event(self) -> "MessageEventResult":
        """
        继续事件传播
        
        Returns:
            self，支持链式调用
        """
        self.result_type = "continue"
        return self
    
    def is_stopped(self) -> bool:
        """检查是否终止"""
        return self.result_type == "stop"
    
    def is_empty(self) -> bool:
        """检查消息链是否为空"""
        return len(self.chain) == 0
    
    def get_text(self) -> str:
        """获取所有文本内容"""
        return "\n".join(
            comp.text for comp in self.chain if hasattr(comp, "text")
        )
    
    def set_extra(self, key: str, value: Any) -> "MessageEventResult":
        """设置额外数据"""
        self.extras[key] = value
        return self
    
    def get_extra(self, key: str, default: Any = None) -> Any:
        """获取额外数据"""
        return self.extras.get(key, default)

    def extra_message(self, content: str) -> "MessageEventResult":
        """
        添加额外消息

        Args:
            content: 消息内容

        Returns:
            self，支持链式调用
        """
        self.extra_messages.append(content)
        return self
