from typing import Optional

from qqbot.llm_tools.base import BaseTool, ToolDefinition, ToolParameter
from qqbot.memory_store import MemoryStore, MemoryType


class SaveMemoryTool(BaseTool):
    """
    记忆归档工具

    让 LLM 自主决定保存哪些记忆。
    """

    def __init__(self, memory_store: MemoryStore):
        self.memory_store = memory_store

    @property
    def definition(self) -> ToolDefinition:
        return ToolDefinition(
            name="save_memory",
            description=(
                "保存一条记忆到长期记忆库。"
                "当你认为对话中出现了值得记住的信息时调用此工具。"
                "例如：用户的个人信息、情感事件、互动偏好、知识兴趣等。"
                "\n\n【重要】记忆内容必须包含用户ID，格式为：用户ID xxx 的具体信息。"
                "例如：用户ID 123456789 表示愿意花几百两为林翩翩赎身。"
                "这样在查询时才能知道是哪个用户的信息。"
            ),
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
                    description=(
                        "记忆内容，必须包含用户ID。"
                        "格式：用户ID xxx 的具体信息。"
                        "例如：用户ID 123456789 表示愿意花几百两为小红赎身"
                    ),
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
                ToolParameter(
                    name="user_id",
                    type="string",
                    description="关联的用户ID。默认使用当前发送者ID。如果记忆是关于其他用户的，可以在此指定该用户的ID。",
                    required=False,
                ),
            ],
        )

    async def execute(
        self,
        memory_type: str,
        content: str,
        key_value: Optional[dict] = None,
        importance: int = 0,
        user_id: str = "",
        **kwargs,
    ) -> str:
        """执行记忆保存（异步，不阻塞）"""
        session_id = kwargs.get("_session_id", "")

        default_user_id = kwargs.get("_user_id", "")
        if not user_id and default_user_id:
            user_id = default_user_id

        type_map = {
            "user_info": MemoryType.USER_INFO,
            "emotional": MemoryType.EMOTIONAL_EVENT,
            "interaction": MemoryType.INTERACTION_PREF,
            "knowledge": MemoryType.KNOWLEDGE,
        }

        try:
            await self.memory_store.save(
                session_id=session_id,
                memory_type=type_map.get(memory_type, MemoryType.USER_INFO),
                content=content,
                key_value=key_value,
                importance=min(100, max(0, importance)),
                user_id=user_id,
            )
        except Exception as e:
            print(e)
            return f"保存记忆失败{e}"

        debug_mode = kwargs.get("_debug_mode", False)
        if debug_mode:
            print(f"[SaveMemoryTool] 保存记忆: type={memory_type}, user_id={user_id}, content={content[:50]}...")

        return (
            f"记忆已加入保存队列，类型: {memory_type}，重要性: {importance}，用户ID: {user_id if user_id else '未指定'}"
        )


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
                "从长期记忆库中查询相关记忆。"
                "当你认为需要回忆用户的信息、过往经历或互动历史的时候调用此工具。"
                "\n\n【重要】查询结果会显示用户ID，格式为：用户ID xxx 的具体信息。"
            ),
            parameters=[
                ToolParameter(
                    name="query",
                    type="string",
                    description="查询内容，用自然语言描述你想查找的记忆，例如：用户ID 1765415518 喜欢什么",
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
                    description="返回结果数量，默认5条",
                    required=False,
                ),
            ],
        )

    async def execute(
        self,
        query: str,
        memory_type: Optional[str] = None,
        top_k: int = 5,
        **kwargs,
    ) -> str:
        """执行记忆查询"""
        session_id = kwargs.get("_session_id", "")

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
        except Exception as e:
            print(e)
            return f"查询记忆失败{e}"

        if not results:
            return "未找到相关记忆"

        lines = ["找到以下相关记忆："]
        for i, result in enumerate(results, 1):
            record = result.record
            user_id_str = f"用户ID: {record.user_id}" if record.user_id else ""
            lines.append(
                f"{i}. [{record.memory_type.value}] {record.content} "
                f"(重要性: {record.importance}, 相关度: {result.score:.2f}, {user_id_str})"
            )

        return "\n".join(lines)
