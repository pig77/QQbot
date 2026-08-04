"""
Embedding Provider 基础抽象类

本模块定义了所有 Embedding Provider 的基类，规定了统一的接口规范。
所有具体的 Embedding Provider 实现（如 QwenEmbeddingProvider）都需要继承此类并实现抽象方法。

设计模式：抽象工厂模式
- BaseEmbeddingProvider 定义产品接口
- 具体实现（QwenEmbeddingProvider 等）是具体产品
"""

from __future__ import annotations

import abc
from typing import Any

from qqbot.llm.entities import EmbeddingConfig, EmbeddingResponse, TokenUsage


class BaseEmbeddingProvider(abc.ABC):
    """
    Embedding Provider 抽象基类

    所有 Embedding Provider 都需要继承此类并实现 _create_client() 方法。
    embed() 和 batch_embed() 已提供默认实现，子类可直接使用。

    Attributes:
        config: Embedding 配置对象
        model: 当前使用的模型名称
        client: OpenAI 兼容的异步客户端

    Example:
         class MyEmbeddingProvider(BaseEmbeddingProvider):
             def _create_client(self):
                 return AsyncOpenAI(
                     api_key=self.config.api_key,
                     base_url=self.config.base_url,
                 )

         provider = MyEmbeddingProvider(config)
         response = await provider.embed("你好")
         print(len(response.embedding))  # 1024
    """

    def __init__(self, config: EmbeddingConfig) -> None:
        """
        初始化 Embedding Provider

        Args:
            config: Embedding 配置对象，包含 API Key、模型名称等信息
        """
        self.config = config
        self.model = config.model
        self.client = self._create_client()

    @abc.abstractmethod
    def _create_client(self) -> Any:
        """
        创建 OpenAI 兼容的异步客户端（抽象方法，子类必须实现）

        子类需要返回一个 OpenAI 兼容的异步客户端实例。
        大多数 Embedding 服务商都提供 OpenAI 兼容接口，可以直接使用 openai.AsyncOpenAI。

        Returns:
            AsyncOpenAI: OpenAI 兼容的异步客户端
        """
        pass

    def set_model(self, model: str) -> None:
        """
        设置要使用的模型

        Args:
            model: 模型名称
        """
        self.model = model

    def get_model(self) -> str:
        """
        获取当前使用的模型名称

        Returns:
            当前模型名称
        """
        return self.model

    async def embed(self, text: str, **kwargs) -> list[float]:
        """
        对单个文本进行 embedding

        Args:
            text: 要编码的文本
            **kwargs: 其他参数（如 dimensions）

        Returns:
            embedding 向量（float 列表）

        Example:
             embedding = await provider.embed("你好世界")
             print(len(embedding))  # 1024
        """
        response = await self.batch_embed([text], **kwargs)
        return response.embeddings[0]

    async def batch_embed(
        self,
        texts: list[str],
        **kwargs,
    ) -> EmbeddingResponse:
        """
        批量 embedding（默认实现，子类可直接使用）

        使用 OpenAI 兼容接口调用 Embedding API。

        Args:
            texts: 要编码的文本列表
            **kwargs: 其他参数（如 dimensions）

        Returns:
            EmbeddingResponse: 包含所有 embedding 向量的响应对象

        Example:
             response = await provider.batch_embed(["你好", "世界"])
             print(len(response.embeddings))  # 2
        """
        dimensions = kwargs.get("dimensions", self.config.dimensions)

        params: dict[str, Any] = {
            "model": self.model,
            "input": texts,
        }
        if dimensions:
            params["dimensions"] = dimensions

        response = await self.client.embeddings.create(**params)

        embeddings = [item.embedding for item in response.data]

        usage = None
        if response.usage:
            usage = TokenUsage(
                prompt_tokens=response.usage.prompt_tokens,
                completion_tokens=0,
                total_tokens=response.usage.total_tokens,
            )

        return EmbeddingResponse(
            embeddings=embeddings,
            model=response.model,
            usage=usage,
            raw_response=response,
        )

    async def test(self) -> bool:
        """
        测试 Provider 是否可用

        发送一个简单的测试请求，验证配置是否正确。

        Returns:
            bool: 测试是否成功

        Raises:
            Exception: 测试失败时抛出异常
        """
        try:
            embedding = await self.embed("测试")
            return len(embedding) > 0
        except Exception as e:
            raise Exception(f"Embedding 测试失败: {e}")

    async def close(self) -> None:
        """
        关闭连接，释放资源

        关闭 OpenAI 客户端连接。子类如有特殊资源需要释放，可重写此方法。
        """
        if hasattr(self.client, "close"):
            await self.client.close()
