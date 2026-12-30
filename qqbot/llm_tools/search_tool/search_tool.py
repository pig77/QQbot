# coding = utf8
import asyncio

from tavily import TavilyClient

from qqbot.llm_tools.base import BaseTool, ToolDefinition, ToolParameter
from qqbot.llm_tools.entities import SearchResult, ToolResult


class SearchTool(BaseTool):
    """
    llm联网查询工具
    """

    def __init__(self, api_key: str):
        self._api_key = api_key

    @property
    def definition(self) -> ToolDefinition:

        return ToolDefinition(
            name="tavily_search",
            description=(
                "连接互联网搜索实时信息、新闻、百科或特定的技术文档。"
                "遇到天气、近期新闻、营业时间等依赖最新公开资料的问题，主动搜索，无需等用户明确说“搜一下”。"
                "普通闲聊、复述已知内容或用户要求不联网时不要搜索。"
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

    async def execute(self, query: str, search_depth: str = "basic", **kwargs) -> ToolResult:
        """只把已校验的搜索词和深度交给搜索服务。"""
        try:
            tavily = TavilyClient(api_key=self._api_key)

            loop = asyncio.get_running_loop()
            search_result = await loop.run_in_executor(
                None, lambda: tavily.search(query=query, search_depth=search_depth, max_results=5, include_answer=True)
            )

            results = []
            search_sources = []

            # 区分服务异常和正常的零命中。只有摘要、没有来源时也能回答。
            answer = (search_result.get("answer") or "").strip()
            items = search_result.get("results", [])
            if search_result.get("error") or not isinstance(items, list):
                return ToolResult("搜索服务返回异常，无法查证实时资料。", status="失败")
            if answer:
                results.append(f"【快速摘要】: {answer}")

            for item in items:
                title = item.get("title", "")
                url = item.get("url", "")
                content = item.get("content", "")
                if not url and not content:
                    continue

                results.append(f"标题: {title}\n链接: {url}\n摘要: {content}")

                if url:
                    search_sources.append(
                        SearchResult(
                            title=title,
                            url=url,
                            content=content,
                        )
                    )

            if not results:
                if items or "results" not in search_result:
                    return ToolResult("搜索服务返回的数据不完整。", status="失败")
                return ToolResult("未找到相关搜索结果。", status="无结果")
            return ToolResult(
                text="\n\n---\n\n".join(results),
                summary=f"返回 {len(search_sources)} 条来源" if search_sources else "返回搜索摘要",
                search_sources=search_sources,
            )

        except Exception:
            return ToolResult("搜索服务暂时不可用，无法查证实时资料。", status="失败")
