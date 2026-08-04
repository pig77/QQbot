# coding = utf8
"""
钩子注册表

管理事件钩子的注册和触发。
"""

from collections import defaultdict
from typing import Callable, Awaitable, Any

from qqbot.handler.event.event_type import EventType


HookHandler = Callable[[Any], Awaitable[None]]


class HookRegistry:
    """
    钩子注册表
    
    管理事件钩子的注册和触发。
    
    示例：
        registry = HookRegistry()
        
        @registry.on(EventType.MESSAGE_RECEIVED)
        async def on_message(event):
            print(f"收到消息: {event.message_str}")
    """
    
    def __init__(self) -> None:
        self._hooks: defaultdict[EventType, list[HookHandler]] = defaultdict(list)
    
    def on(self, event_type: EventType) -> Callable[[HookHandler], HookHandler]:
        """
        注册钩子装饰器
        
        Args:
            event_type: 事件类型
            
        Returns:
            装饰器函数
        """
        def decorator(func: HookHandler) -> HookHandler:
            self._hooks[event_type].append(func)
            return func
        return decorator
    
    def register(self, event_type: EventType, handler: HookHandler) -> None:
        """
        注册钩子
        
        Args:
            event_type: 事件类型
            handler: 处理函数
        """
        self._hooks[event_type].append(handler)
    
    def unregister(self, event_type: EventType, handler: HookHandler) -> bool:
        """
        取消注册钩子
        
        Args:
            event_type: 事件类型
            handler: 处理函数
            
        Returns:
            是否成功取消
        """
        if handler in self._hooks[event_type]:
            self._hooks[event_type].remove(handler)
            return True
        return False
    
    async def trigger(self, event_type: EventType, event: Any) -> None:
        """
        触发钩子
        
        Args:
            event_type: 事件类型
            event: 事件对象
        """
        for handler in self._hooks[event_type]:
            try:
                await handler(event)
            except Exception as e:
                print(f"[Hook] 钩子执行失败: {handler.__name__}, 错误: {e}")
    
    def get_hooks(self, event_type: EventType) -> list[HookHandler]:
        """获取指定事件类型的所有钩子"""
        return self._hooks[event_type].copy()
    
    def clear(self, event_type: EventType | None = None) -> None:
        """
        清除钩子
        
        Args:
            event_type: 事件类型，None 表示清除所有
        """
        if event_type is None:
            self._hooks.clear()
        else:
            self._hooks[event_type].clear()


# 全局钩子注册表
_global_registry: HookRegistry | None = None


def get_hook_registry() -> HookRegistry:
    """获取全局钩子注册表"""
    global _global_registry
    if _global_registry is None:
        _global_registry = HookRegistry()
    return _global_registry
