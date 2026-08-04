"""
图片识别工具

让 LLM 能够识别用户发送的图片内容。
"""

from typing import Optional

from qqbot.llm_tools.base import BaseTool, ToolDefinition, ToolParameter
from qqbot.llm.vision_providers import BaseVisionProvider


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
                    name="image_url",
                    type="string",
                    description="图片的 URL 地址",
                    required=True,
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
        image_url: str,
        prompt: str = "请详细描述这张图片的内容",
        **kwargs,
    ) -> str:
        """执行图片分析"""
        debug_mode = kwargs.get("_debug_mode", False)

        if debug_mode:
            print(f"[AnalyzeImageTool] 开始分析图片: {image_url[:50]}...")

        try:
            response = await self.vision_provider.analyze(image_url, prompt)

            if debug_mode:
                print(f"[AnalyzeImageTool] 分析完成: {response.content[:100]}...")

            return response.content
        except Exception as e:
            error_msg = f"图片分析失败: {str(e)}"
            if debug_mode:
                print(f"[AnalyzeImageTool] {error_msg}")
            return error_msg
