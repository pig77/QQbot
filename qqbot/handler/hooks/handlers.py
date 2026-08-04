# coding = utf8
"""
内置钩子处理器

提供一些常用的钩子处理器。
"""

from qqbot.handler.event.event_type import EventType
from .registry import get_hook_registry


def register_default_hooks() -> None:
    """
    注册默认钩子
    
    包括：
    - 消息日志钩子
    - 错误处理钩子
    """
    registry = get_hook_registry()
    
    @registry.on(EventType.MESSAGE_RECEIVED)
    async def log_message_received(event) -> None:
        """记录收到的消息"""
        print(f"[消息] {event.sender_name}: {event.message_str[:50]}...")
    
    @registry.on(EventType.ERROR)
    async def log_error(event) -> None:
        """记录错误"""
        print(f"[错误] {event}")


def register_llm_hooks() -> None:
    """
    注册 LLM 相关钩子
    
    包括：
    - 请求日志
    - 响应日志
    """
    registry = get_hook_registry()
    
    @registry.on(EventType.LLM_REQUEST)
    async def log_llm_request(event) -> None:
        """记录 LLM 请求"""
        print(f"[LLM] 请求: {len(event.get('messages', []))} 条消息")
    
    @registry.on(EventType.LLM_RESPONSE)
    async def log_llm_response(event) -> None:
        """记录 LLM 响应"""
        usage = event.get("usage", {})
        print(f"[LLM] 响应: {usage.get('total', 0)} tokens")
