# coding = utf8
"""
消息处理模块

包含：
- chat_agnet: 主消息处理入口
- persona_commands: 人设命令处理
- queue/: 消息队列
"""

from .chat_agnet import handle_message
from .persona_commands import process_command, CommandResult

__all__ = ["handle_message", "process_command", "CommandResult"]
