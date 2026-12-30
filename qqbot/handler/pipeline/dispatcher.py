# coding = utf8
"""
Pipeline 调度器

负责将事件依次调度通过所有 Stage。
"""

from typing import TYPE_CHECKING

from .stage import Stage

if TYPE_CHECKING:
    from .context import PipelineContext
    from ..event.message_event import QqMessageEvent


class PipelineDispatcher:
    """
    Pipeline 调度器
    
    将事件依次通过所有注册的 Stage 处理。
    如果某个 Stage 终止事件传播，后续 Stage 将不再执行。
    
    示例：
        dispatcher = PipelineDispatcher(stages)
        await dispatcher.dispatch(event)
    """
    
    def __init__(self, stages: list[Stage], context: "PipelineContext | None" = None):
        """
        Args:
            stages: Stage 列表，按顺序执行
            context: 创建这些节点时使用的上下文，退出时用于释放共享资源
        """
        self.stages = stages
        self.context = context
    
    async def dispatch(self, event: "QqMessageEvent") -> None:
        """
        调度事件通过所有 Stage
        
        Args:
            event: 消息事件对象
        """
        import inspect
        
        for stage in self.stages:
            # 检查事件是否已被终止
            if event.is_stopped():
                break
            
            # 执行 Stage 处理
            result = stage.process(event)
            
            # 如果是协程，先 await
            if inspect.iscoroutine(result):
                result = await result
            
            # 如果返回 AsyncGenerator，执行它
            if result is not None and inspect.isasyncgen(result):
                async for _ in result:
                    # 检查是否在 yield 后被终止
                    if event.is_stopped():
                        break
