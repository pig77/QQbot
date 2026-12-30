# coding = utf8
"""
Pipeline 上下文

包含 Pipeline 运行时需要的所有资源和配置。
"""

from contextlib import AsyncExitStack
from dataclasses import dataclass, field
from typing import Any, TYPE_CHECKING

from qqbot.handler.config.handler_config import HandlerConfig

if TYPE_CHECKING:
    from qqbot.memory import (
        SessionManager,
        ContextManager,
        MessageStore,
        PersonaManager,
        LongTermMemory,
    )
    from qqbot.memory_store import MemoryStore
    from qqbot.llm_tools.manager import ToolManager
    from qqbot.skills import SkillManager


@dataclass
class PipelineContext:
    """
    Pipeline 上下文

    包含：
    - 配置：HandlerConfig
    - 记忆系统组件：SessionManager, ContextManager, MessageStore, PersonaManager
    - 共享数据：跨阶段传递的数据
    """

    config: "HandlerConfig" = None

    session_manager: "SessionManager" = None
    context_manager: "ContextManager" = None
    message_store: "MessageStore" = None
    persona_manager: "PersonaManager" = None
    long_term_memory: "LongTermMemory" = None

    memory_store: "MemoryStore" = None
    tool_manager: "ToolManager" = None
    skill_manager: "SkillManager" = None

    shared_data: dict[str, Any] = field(default_factory=dict)

    bot: Any = None
    resources: AsyncExitStack = field(default_factory=AsyncExitStack, repr=False)

    def get_shared(self, key: str, default: Any = None) -> Any:
        """获取共享数据"""
        return self.shared_data.get(key, default)

    def set_shared(self, key: str, value: Any) -> None:
        """设置共享数据"""
        self.shared_data[key] = value
