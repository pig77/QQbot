"""
图片生成工具

让 LLM 能够根据文本描述生成图片。
"""

from qqbot.llm_tools.base import BaseTool, ToolDefinition, ToolParameter
from qqbot.llm.image_gen_providers import BaseImageGenProvider


class GenerateImageTool(BaseTool):
    """
    图片生成工具

    调用通义万相模型生成图片，返回图片 URL。
    """

    def __init__(self, image_gen_provider: BaseImageGenProvider):
        self.image_gen_provider = image_gen_provider

    @property
    def definition(self) -> ToolDefinition:
        return ToolDefinition(
            name="generate_image",
            description=(
                "根据文本描述生成图片。"
                "当用户要求生成图片、画图、创作图像时调用此工具。"
                "返回生成图片的 URL 链接。"
            ),
            parameters=[
                ToolParameter(
                    name="prompt",
                    type="string",
                    description="图片描述提示词，描述想要生成的图片内容、风格、细节等。支持中英文。",
                    required=True,
                ),
            ],
        )

    async def execute(self, prompt: str, **kwargs) -> str:
        """执行图片生成"""
        debug_mode = kwargs.get("_debug_mode", False)

        if debug_mode:
            print(f"[GenerateImageTool] 开始生成图片，提示词: {prompt[:50]}...")

        try:
            response = await self.image_gen_provider.generate(prompt)

            if debug_mode:
                print(f"[GenerateImageTool] 图片生成完成: {response.image_url}")

            return f"图片已生成，请查看：{response.image_url}"
        except Exception as e:
            error_msg = f"图片生成失败: {str(e)}"
            if debug_mode:
                print(f"[GenerateImageTool] {error_msg}")
            return error_msg
