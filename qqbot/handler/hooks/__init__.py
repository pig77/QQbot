# coding = utf8
"""
钩子模块

提供事件钩子功能。
"""

from .registry import HookRegistry, get_hook_registry
from .handlers import register_default_hooks, register_llm_hooks

__all__ = [
    "HookRegistry",
    "get_hook_registry",
    "register_default_hooks",
    "register_llm_hooks",
]
