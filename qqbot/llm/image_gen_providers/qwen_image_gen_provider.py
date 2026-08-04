"""
通义万相图片生成 Provider 实现

本模块实现了与阿里云 DashScope API 的对接，调用通义万相模型生成图片。

API 文档：https://help.aliyun.com/zh/model-studio/developer-reference/text-to-image-v2-api-reference

支持的模型：
- wan2.7-image: 生成速度更快
- wan2.7-image-pro: 专业版，支持 4K 高清输出
- wan2.6-t2i: 万相2.6
- wan2.5-t2i-preview: 万相2.5 preview

使用前提：
1. 拥有阿里云账号
2. 开通 DashScope 服务
3. 获取 API Key
"""

from __future__ import annotations

import aiohttp

from .base_image_gen import BaseImageGenProvider, ImageGenResponse
from .config.qwen_image_gen_config import QwenImageGenConfig
from .. import register_provider


@register_provider(
    name="wan2.7-i2v",
    description="阿里云 wan2.7-image",
    default_model="wan2.7-image",
    base_url="https://dashscope.aliyuncs.com/api/v1/services/aigc/multimodal-generation/generation",
)
class QwenImageGenProvider(BaseImageGenProvider):
    """
    通义万相图片生成 Provider

    使用 DashScope 原生 HTTP API 调用通义万相模型。

    Example:
        config = QwenImageGenConfig(api_key="your-dashscope-api-key")
        provider = QwenImageGenProvider(config)
        response = await provider.generate("一只可爱的猫咪")
        print(response.image_url)
    """

    def __init__(self, config: QwenImageGenConfig) -> None:
        super().__init__(config)

    async def generate(self, prompt: str, **kwargs) -> ImageGenResponse:
        """
        生成图片

        使用 DashScope multimodal-generation API 生成图片。

        Args:
            prompt: 图片描述提示词
            **kwargs: 其他参数（如 size）

        Returns:
            ImageGenResponse: 包含图片 URL 的响应对象
        """
        size = kwargs.get("size", self.config.size)

        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.config.api_key}",
        }

        payload = {
            "model": self.model,
            "input": {"messages": [{"role": "user", "content": [{"text": prompt}]}]},
            "parameters": {
                "negative_prompt": "",
                "size": size,
                "n": 1,
                "watermark": False,
            },
        }

        timeout = aiohttp.ClientTimeout(total=self.config.timeout)

        async with aiohttp.ClientSession(timeout=timeout) as session:
            async with session.post(
                self.config.base_url,
                headers=headers,
                json=payload,
            ) as response:
                if response.status != 200:
                    error_text = await response.text()
                    raise Exception(f"图片生成 API 调用失败: {response.status} - {error_text}")

                result = await response.json()

        output = result.get("output", {})
        finished = output.get("finished", "")
        finish_reason = output.get("choices", [])[0].get("finish_reason", "")
        if finished:
            message = output.get("choices", [])[0].get("message", "")
            results = message.get("content", [])
        else:
            results = []

        if not results:
            raise Exception("图片生成失败：未返回图片")

        image_url = results[0].get("image", "")

        return ImageGenResponse(
            image_url=image_url,
            model=self.model,
            raw_response=result,
            finish_reason=finish_reason,
            finished=finished,
        )
