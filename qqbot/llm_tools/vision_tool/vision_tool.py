"""
图片识别工具

让 LLM 能够识别用户发送的图片内容。
"""

from langchain.tools import ToolRuntime

from qqbot.llm.vision_providers import BaseVisionProvider
from qqbot.llm_tools.base import BaseTool, ToolDefinition, ToolParameter
from qqbot.llm_tools.entities import ToolResult
from qqbot.llm_tools.runtime import ToolContext


class AnalyzeImageTool(BaseTool):
    """
    图片识别工具

    调用视觉模型分析图片内容，返回图片描述。
    """

    def __init__(self, vision_provider: BaseVisionProvider):
        self.vision_provider = vision_provider

    @property
    def definition(self) -> ToolDefinition:
        return ToolDefinition(
            name="analyze_image",
            description=(
                "分析图片内容并返回详细描述。"
                "当用户发送图片或询问图片内容时调用此工具。"
                "可以识别图片中的物体、场景、文字、人物等信息。"
            ),
            parameters=[
                ToolParameter(
                    name="image_index",
                    type="integer",
                    description="当前消息中的第几张图片，默认第一张",
                    required=False,
                    minimum=1,
                ),
                ToolParameter(
                    name="prompt",
                    type="string",
                    description="分析提示词，告诉模型你想了解图片的哪些方面。默认为'请详细描述这张图片的内容'",
                    required=False,
                ),
            ],
        )

    async def execute(
        self,
        *,
        runtime: ToolRuntime[ToolContext],
        image_index: int = 1,
        prompt: str = "请详细描述这张图片的内容",
    ) -> ToolResult:
        """模型只能选当前消息的附件编号，不能把网页或历史中的 URL 交给识图服务。"""
        image_url = runtime.context.images[image_index - 1]
        response = await self.vision_provider.analyze(image_url, prompt)
        if not response.content.strip():
            return ToolResult("没有识别出图片内容。", status="无结果")
        return ToolResult(response.content, summary=f"识别了第 {image_index} 张图片")
