# coding = utf8
"""
Pipeline 阶段基类

定义 Stage 的标准接口，所有消息处理阶段都继承此类。
"""

from abc import ABC, abstractmethod
from collections.abc import AsyncGenerator
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .context import PipelineContext
    from ..event.message_event import QqMessageEvent


class Stage(ABC):
    """
    Pipeline 阶段基类
    
    每个 Stage 负责消息处理的一个环节，可以：
    - 继续传播到下一阶段（yield）
    - 终止事件传播（return None 或不 yield）
    
    示例：
        class MyStage(Stage):
            async def initialize(self, ctx):
                self.ctx = ctx
            
            async def process(self, event):
                # 处理逻辑
                if should_stop:
                    return  # 终止传播
                yield  # 继续传播
    """
    
    @abstractmethod
    async def initialize(self, ctx: "PipelineContext") -> None:
        """
        初始化阶段
        
        Args:
            ctx: Pipeline 上下文，包含配置和共享资源
        """
        raise NotImplementedError
    
    @abstractmethod
    async def process(
        self,
        event: "QqMessageEvent",
    ) -> None | AsyncGenerator[None, None]:
        """
        处理事件
        
        Args:
            event: 消息事件对象
            
        Returns:
            - None: 终止事件传播
            - AsyncGenerator: 继续传播到下一阶段（需要 yield）
        """
        raise NotImplementedError
