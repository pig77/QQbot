"""一条聊天请求的工具上下文。身份来自事件，额度在本轮各次调用之间共享。"""

from dataclasses import dataclass
from typing import TYPE_CHECKING
from uuid import uuid4

from langchain.tools import ToolRuntime

if TYPE_CHECKING:
    from qqbot.handler.event.message_event import QqMessageEvent


@dataclass(frozen=True)
class ToolContext:
    """只读身份和本条消息的附件，不能由模型或上一轮工具结果填写。"""

    session_id: str
    sender_id: str
    role: str
    task_id: str
    images: tuple[str, ...]


def create_runtime(event: "QqMessageEvent") -> ToolRuntime[ToolContext]:
    """每轮只创建一次。普通聊天没有持久化任务，使用服务端生成的唯一编号。"""
    expected = f"group_{event.group_id}" if event.is_group else f"private_{event.sender_id}"
    if not event.sender_id or event.session_id != expected:
        raise ValueError("消息身份和会话不一致")

    context = ToolContext(
        session_id=event.session_id,
        sender_id=event.sender_id,
        role=event.role if event.is_group else "private",
        task_id=uuid4().hex,
        # 本地文件名不能交给视觉服务。保留空位，让图片编号与用户发送的顺序一致。
        images=tuple(url if url.startswith(("https://", "http://")) else "" for url in event.images),
    )
    # 当前工具循环由 ProcessStage 驱动，调用 ID 在实际执行时补上。
    return ToolRuntime(
        context=context,
        state={"calls": 0, "searches": 0},
        tool_call_id=None,
        config={},
        store=None,
        stream_writer=lambda _: None,
    )
