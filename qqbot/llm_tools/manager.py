"""模型可以提议调用工具，服务端决定本轮能否实际执行。"""

from langchain.tools import ToolRuntime

from qqbot.config.settings import ToolRoles
from .base import BaseTool
from .entities import ToolResult
from .runtime import ToolContext


class ToolManager:
    """注册表只装已配置的服务，所有会话共用。每轮的身份和计数只放在 runtime。"""

    MAX_CALLS = 8
    MAX_SEARCHES = 2

    def __init__(self, roles: ToolRoles):
        self._roles = roles.model_dump()
        self._tools: dict[str, BaseTool] = {}

    def register(self, tool: BaseTool) -> None:
        """必须先声明允许的角色。未开放的工具不能仅靠注册就获得执行权限。"""
        name = tool.definition.name
        if name not in self._roles:
            raise ValueError(f"工具 {name} 尚未声明权限")
        if self._roles[name]:
            self._tools[name] = tool

    def allowed(self, name: str, runtime: ToolRuntime[ToolContext]) -> bool:
        """展示与执行共用一个判断。搜索额度耗尽时，点歌等工具仍然可用。"""
        if name not in self._tools or runtime.context.role not in self._roles[name]:
            return False
        if runtime.state["calls"] >= self.MAX_CALLS:
            return False
        if name == "tavily_search":
            return runtime.state["searches"] < self.MAX_SEARCHES
        if name == "analyze_image":
            return any(runtime.context.images)
        return True

    def get_openai_tools(self, runtime: ToolRuntime[ToolContext]) -> list[dict]:
        """只向模型展示本轮允许调用的工具及其业务参数。"""
        return [
            tool.get_openai_schema()
            for name, tool in self._tools.items()
            if self.allowed(name, runtime)
        ]

    async def execute_tool(
        self, name: str, arguments: dict, *, runtime: ToolRuntime[ToolContext],
    ) -> ToolResult:
        """即使模型直接构造隐藏工具名或同一轮请求多次，逐次核验后才能执行。"""
        if not self.allowed(name, runtime):
            return ToolResult("本轮无法使用该工具，请依据已有信息回答，并说明无法核实的内容。", status="未执行")

        tool = self._tools[name]
        if not tool.definition.accepts(arguments):
            return ToolResult("工具参数无效，请仅按工具定义提供业务参数。", status="未执行", summary="参数无效")
        # 点歌的三个字段分别可选，但歌名、歌手、随机推荐至少要提供一个。
        if name == "share_qq_music" and not any(arguments.values()):
            return ToolResult("请提供歌名或歌手，或选择随机推荐。", status="未执行", summary="缺少关键词")
        if name == "analyze_image":
            index = arguments.get("image_index", 1) - 1
            if index >= len(runtime.context.images) or not runtime.context.images[index]:
                return ToolResult("当前消息的这张图片不可用。", status="未执行", summary="附件不可用")

        # 在第一次 await 前扣减，防止一批指令共用最后一次额度。外部服务失败也可能产生费用。
        runtime.state["calls"] += 1
        if name == "tavily_search":
            runtime.state["searches"] += 1
        try:
            return await tool.execute(runtime=runtime, **arguments)
        except Exception:
            # 服务异常可能包含请求头或用户数据，不能把异常原文交给模型。
            return ToolResult("工具暂时不可用，请稍后再试。", status="失败")

    def history_entry(self, name: str, result: ToolResult) -> str:
        """只记录配置中声明的工具名，防止模型虚构的工具名成为历史指令。"""
        trusted_name = name if name in self._roles else "未知工具"
        detail = f"（{result.summary}）" if result.summary else ""
        return f"{trusted_name} {result.status}{detail}"
