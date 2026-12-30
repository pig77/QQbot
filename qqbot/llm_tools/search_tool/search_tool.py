# coding = utf8
import asyncio

from tavily import TavilyClient

from qqbot.llm_tools.base import BaseTool, ToolDefinition, ToolParameter
from qqbot.llm_tools.entities import SearchResult, ToolResult
from qqbot.llm_tools.tools_config import ToolsConfig


class SearchTool(BaseTool):
    """
    llm联网查询工具
    """

    def __init__(self, api_key: str | None = None):
        # 管道传入启动时校验过的凭据，单独使用工具时兼容原有读取方式。
        self._api_key = ToolsConfig().tavily_api_key if api_key is None else api_key

    @property
    def definition(self) -> ToolDefinition:

        return ToolDefinition(
            name="tavily_search",
            description=(
                "连接互联网搜索实时信息、新闻、百科或特定的技术文档。"
                "当用户询问你不知道的实时事件、天气、最新技术进展或需要查证事实时使用。"
            ),
            parameters=[
                ToolParameter(
                    name="query",
                    type="string",
                    description="搜索关键词或具体的提问语句",
                    required=True,
                ),
                ToolParameter(
                    name="search_depth",
                    type="string",
                    description="搜索深度：basic (快速), advanced (深入，消耗更多点数)",
                    enum=["basic", "advanced"],
                    default="basic",
                    required=False,
                ),
            ],
        )

    async def execute(self, **kwargs) -> ToolResult:
        """执行联网搜索并返回结构化结果"""

        query = kwargs.get("query")
        search_depth = kwargs.get("search_depth", "basic")

        if not query:
            return ToolResult(text="错误：搜索关键词不能为空。")

        try:
            tavily = TavilyClient(api_key=self._api_key)

            loop = asyncio.get_running_loop()
            search_result = await loop.run_in_executor(
                None, lambda: tavily.search(query=query, search_depth=search_depth, max_results=5, include_answer=True)
            )

            results = []
            search_sources = []

            if search_result.get("answer"):
                results.append(f"【快速摘要】: {search_result['answer']}")

            for item in search_result.get("results", []):
                title = item.get("title", "")
                url = item.get("url", "")
                content = item.get("content", "")

                results.append(f"标题: {title}\n链接: {url}\n摘要: {content}")

                if url:
                    search_sources.append(
                        SearchResult(
                            title=title,
                            url=url,
                            content=content,
                        )
                    )

            text = "\n\n---\n\n".join(results) if results else "未找到相关搜索结果。"
            return ToolResult(text=text, search_sources=search_sources)

        except Exception as e:
            print(e)
            return ToolResult(text=f"搜索工具执行失败: {str(e)}")
