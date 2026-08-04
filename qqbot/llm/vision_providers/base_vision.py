"""
视觉模型 Provider 基础抽象类

本模块定义了所有视觉模型 Provider 的基类，规定了统一的接口规范。
支持图片 URL 和 base64 两种输入格式。
"""

from __future__ import annotations

import abc
from dataclasses import dataclass
from typing import Any

from ..entities import TokenUsage


@dataclass
class VisionResponse:
    """
    视觉模型响应类
    
    Attributes:
        content: 图片描述文本
        model: 使用的模型名称
        usage: Token 使用统计
        raw_response: 原始响应对象
    """
    
    content: str = ""
    model: str = ""
    usage: TokenUsage | None = None
    raw_response: Any = None


class BaseVisionProvider(abc.ABC):
    """
    视觉模型 Provider 抽象基类
    
    所有视觉模型 Provider 都需要继承此类并实现 _create_client() 方法。
    analyze() 已提供默认实现，子类可直接使用。
    
    Attributes:
        config: 视觉模型配置对象
        model: 当前使用的模型名称
        client: OpenAI 兼容的异步客户端
    
    Example:
        class MyVisionProvider(BaseVisionProvider):
            def _create_client(self):
                return AsyncOpenAI(
                    api_key=self.config.api_key,
                    base_url=self.config.base_url,
                )
        
        provider = MyVisionProvider(config)
        response = await provider.analyze("http://example.com/image.jpg", "描述这张图片")
        print(response.content)
    """
    
    def __init__(self, config) -> None:
        self.config = config
        self.model = config.model
        self.client = self._create_client()
    
    @abc.abstractmethod
    def _create_client(self) -> Any:
        """
        创建 OpenAI 兼容的异步客户端（抽象方法，子类必须实现）
        
        Returns:
            AsyncOpenAI: OpenAI 兼容的异步客户端
        """
        pass
    
    def set_model(self, model: str) -> None:
        self.model = model
    
    def get_model(self) -> str:
        return self.model
    
    async def analyze(
        self,
        image_url: str,
        prompt: str = "请详细描述这张图片的内容",
        **kwargs,
    ) -> VisionResponse:
        """
        分析图片内容（默认实现，子类可直接使用）
        
        使用 OpenAI 兼容的多模态接口分析图片。
        
        Args:
            image_url: 图片 URL 或 base64 数据 URI
            prompt: 分析提示词
            **kwargs: 其他参数（如 max_tokens）
        
        Returns:
            VisionResponse: 包含图片描述的响应对象
        
        Example:
            response = await provider.analyze(
                "http://example.com/image.jpg",
                "这张图片里有什么？"
            )
            print(response.content)
        """
        messages = [
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": prompt,
                    },
                    {
                        "type": "image_url",
                        "image_url": {"url": image_url},
                    },
                ],
            }
        ]
        
        completion = await self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            max_tokens=kwargs.get("max_tokens", self.config.max_tokens),
        )
        
        choice = completion.choices[0]
        
        usage = None
        if completion.usage:
            usage = TokenUsage(
                prompt_tokens=completion.usage.prompt_tokens,
                completion_tokens=completion.usage.completion_tokens,
                total_tokens=completion.usage.total_tokens,
            )
        
        return VisionResponse(
            content=choice.message.content or "",
            model=completion.model,
            usage=usage,
            raw_response=completion,
        )
    
    async def test(self) -> bool:
        """
        测试 Provider 是否可用
        
        Returns:
            bool: 测试是否成功
        """
        try:
            response = await self.analyze(
                "https://dashscope.oss-cn-beijing.aliyuncs.com/images/dog_and_girl.jpeg",
                "这是什么？"
            )
            return len(response.content) > 0
        except Exception as e:
            raise Exception(f"视觉模型测试失败: {e}")
    
    async def close(self) -> None:
        if hasattr(self.client, "close"):
            await self.client.close()
