"""
图片生成 Provider 基础抽象类

本模块定义了所有图片生成 Provider 的基类，规定了统一的接口规范。
"""

from __future__ import annotations

import abc
from dataclasses import dataclass
from typing import Any


@dataclass
class ImageGenResponse:
    """
    图片生成响应类

    Attributes:
        image_url: 生成的图片 URL
        model: 使用的模型名称
        raw_response: 原始响应对象
    """

    image_url: str = ""
    model: str = ""
    raw_response: Any = None
    finish_reason: str = ""
    finished: bool = False


class BaseImageGenProvider(abc.ABC):
    """
    图片生成 Provider 抽象基类

    所有图片生成 Provider 都需要继承此类并实现 generate() 方法。

    Attributes:
        config: 图片生成配置对象
        model: 当前使用的模型名称

    Example:
        class MyImageGenProvider(BaseImageGenProvider):
            async def generate(self, prompt: str) -> ImageGenResponse:
                # 实现图片生成逻辑
                return ImageGenResponse(image_url="https://...")

        provider = MyImageGenProvider(config)
        response = await provider.generate("一只可爱的猫咪")
        print(response.image_url)
    """

    def __init__(self, config) -> None:
        self.config = config
        self.model = config.model

    def set_model(self, model: str) -> None:
        self.model = model

    def get_model(self) -> str:
        return self.model

    @abc.abstractmethod
    async def generate(self, prompt: str, **kwargs) -> ImageGenResponse:
        """
        生成图片（抽象方法，子类必须实现）

        Args:
            prompt: 图片描述提示词
            **kwargs: 其他参数

        Returns:
            ImageGenResponse: 包含图片 URL 的响应对象
        """
        pass

    async def test(self) -> bool:
        """
        测试 Provider 是否可用

        Returns:
            bool: 测试是否成功
        """
        try:
            response = await self.generate("一只小猫")
            return len(response.image_url) > 0
        except Exception as e:
            raise Exception(f"图片生成测试失败: {e}")
