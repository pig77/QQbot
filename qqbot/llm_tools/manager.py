from typing import Dict, List, Optional

from .base import BaseTool
from .entities import ToolResult


class ToolManager:
    """
    工具管理器

    管理所有注册的工具，提供工具调用接口。
    """

    def __init__(self):
        self._tools: Dict[str, BaseTool] = {}

    def register(self, tool: BaseTool) -> None:
        """注册工具"""
        self._tools[tool.definition.name] = tool

    def unregister(self, name: str) -> None:
        """注销工具"""
        if name in self._tools:
            del self._tools[name]

    def get_tool(self, name: str) -> Optional[BaseTool]:
        """获取工具"""
        return self._tools.get(name)

    def get_all_tools(self) -> List[BaseTool]:
        """获取所有工具"""
        return list(self._tools.values())

    def get_openai_tools(self) -> List[dict]:
        """获取 OpenAI 格式的工具列表"""
        return [tool.get_openai_schema() for tool in self._tools.values()]

    async def execute_tool(
        self,
        name: str,
        arguments: dict,
        context: Optional[dict] = None,
    ) -> tuple[str, list]:
        """
        执行工具

        Args:
            name: 工具名称
            arguments: 工具参数
            context: 执行上下文（如 session_id）

        Returns:
            tuple[str, list]: (执行结果文本, 搜索来源列表)
        """
        tool = self._tools.get(name)
        if not tool:
            return f"错误：未找到工具 '{name}'", []

        if context:
            arguments = {**arguments, **context}
            if arguments.get('_debug_mode', False):
                print(f"[执行工具 arguments]: {arguments}")

        try:
            result = await tool.execute(**arguments)

            if isinstance(result, ToolResult):
                return result.text, result.search_sources
            else:
                return result, []
        except Exception as e:
            return f"工具执行错误: {str(e)}", []

    def has_tools(self) -> bool:
        """是否有注册的工具"""
        return len(self._tools) > 0
