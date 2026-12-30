from typing import Optional

from langchain.tools import ToolRuntime

from qqbot.llm_tools.base import BaseTool, ToolDefinition, ToolParameter
from qqbot.llm_tools.entities import ToolResult
from qqbot.llm_tools.runtime import ToolContext
from qqbot.memory_store import MemoryStore, MemoryType


class SaveMemoryTool(BaseTool):
    """记忆写入暂不注册，待确认机制接入后再开放。"""

    def __init__(self, memory_store: MemoryStore):
        self.memory_store = memory_store

    @property
    def definition(self) -> ToolDefinition:
        return ToolDefinition(
            name="save_memory",
            description="将经过确认的内容保存到当前用户的记忆库。",
            parameters=[
                ToolParameter(
                    name="memory_type",
                    type="string",
                    description=(
                        "记忆类型："
                        "user_info(用户个人信息，如名字、生日、喜好)、"
                        "emotional(情感事件，如重要经历、情感故事)、"
                        "interaction(互动偏好，如聊天风格、亲密程度)、"
                        "knowledge(知识兴趣，如专业技能、兴趣爱好)"
                    ),
                    enum=["user_info", "emotional", "interaction", "knowledge"],
                    required=True,
                ),
                ToolParameter(
                    name="content",
                    type="string",
                    description="需要保存的具体信息。",
                    required=True,
                ),
                ToolParameter(
                    name="key_value",
                    type="object",
                    description="结构化键值对（可选），例如：{\"name\": \"小明\", \"action\": \"赎身\"}",
                    required=False,
                ),
                ToolParameter(
                    name="importance",
                    type="integer",
                    description="重要性分数（0-100），越高越重要。一般信息<50，重要信息50~70，关键信息>70",
                    required=False,
                ),
            ],
        )

    async def execute(
        self,
        memory_type: str,
        content: str,
        *,
        runtime: ToolRuntime[ToolContext],
        key_value: Optional[dict] = None,
        importance: int = 0,
    ) -> str:
        """从事件取得会话和用户，不能由模型指定另一位用户。"""
        type_map = {
            "user_info": MemoryType.USER_INFO,
            "emotional": MemoryType.EMOTIONAL_EVENT,
            "interaction": MemoryType.INTERACTION_PREF,
            "knowledge": MemoryType.KNOWLEDGE,
        }

        await self.memory_store.save(
            session_id=runtime.context.session_id,
            memory_type=type_map[memory_type],
            content=content,
            key_value=key_value,
            importance=min(100, max(0, importance)),
            user_id=runtime.context.sender_id,
        )
        return "记忆已加入保存队列。"


class QueryMemoryTool(BaseTool):
    """
    记忆查询工具

    让 LLM 主动查询相关记忆。
    """

    def __init__(self, memory_store: MemoryStore):
        self.memory_store = memory_store

    @property
    def definition(self) -> ToolDefinition:
        return ToolDefinition(
            name="query_memory",
            description=(
                "用户问起自己的过往经历、偏好或约定，且当前对话没有答案时，主动查询当前私聊的记忆。"
                "不要查询其他用户的信息。简单问候、闲聊和已有答案的追问无需查记忆。"
            ),
            parameters=[
                ToolParameter(
                    name="query",
                    type="string",
                    description="用自然语言描述想查找的记忆，例如用户喜欢什么运动。",
                    required=True,
                ),
                ToolParameter(
                    name="memory_type",
                    type="string",
                    description="过滤记忆类型（可选）：user_info/emotional/interaction/knowledge",
                    enum=["user_info", "emotional", "interaction", "knowledge"],
                    required=False,
                ),
                ToolParameter(
                    name="top_k",
                    type="integer",
                    description="返回结果数量，默认 5 条，最多 20 条",
                    minimum=1,
                    maximum=20,
                    required=False,
                ),
            ],
        )

    async def execute(
        self,
        query: str,
        *,
        runtime: ToolRuntime[ToolContext],
        memory_type: Optional[str] = None,
        top_k: int = 5,
    ) -> ToolResult:
        """只检索服务端授权的当前会话。"""
        session_id = runtime.context.session_id

        type_map = {
            "user_info": MemoryType.USER_INFO,
            "emotional": MemoryType.EMOTIONAL_EVENT,
            "interaction": MemoryType.INTERACTION_PREF,
            "knowledge": MemoryType.KNOWLEDGE,
        }

        mem_type = type_map.get(memory_type) if memory_type else None

        try:
            results = await self.memory_store.search(
                session_id=session_id,
                query=query,
                top_k=top_k,
                memory_type=mem_type,
            )
        except Exception:
            return ToolResult("记忆查询暂时不可用。", status="失败")

        if not results:
            return ToolResult("未找到相关记忆", status="无结果")

        lines = ["找到以下相关记忆："]
        for i, result in enumerate(results, 1):
            record = result.record
            user_id_str = f"用户ID: {record.user_id}" if record.user_id else ""
            lines.append(
                f"{i}. [{record.memory_type.value}] {record.content} "
                f"(重要性: {record.importance}, 相关度: {result.score:.2f}, {user_id_str})"
            )

        return ToolResult("\n".join(lines), summary=f"找到 {len(results)} 条私聊记忆")
