"""
阿里云 DashScope Embedding Provider 实现

本模块实现了与阿里云 DashScope Embedding API 的对接，使用 OpenAI 兼容格式调用。

API 文档：https://help.aliyun.com/zh/dashscope/developer-reference/text-embedding-api

支持的模型：
- text-embedding-v3: 最新一代，支持维度控制（1024/768/512）

使用前提：
1. 拥有阿里云账号
2. 开通 DashScope 服务
3. 获取 API Key
"""

from __future__ import annotations

from openai import AsyncOpenAI

from qqbot.llm.embedding_providers.base_embedding import BaseEmbeddingProvider
from ..register import register_provider


@register_provider(
    name="qwen_embedding",
    description="阿里云 DashScope Embedding (text-embedding-v3)",
    default_model="text-embedding-v3",
    base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
)
class QwenEmbeddingProvider(BaseEmbeddingProvider):
    """
    阿里云 DashScope Embedding Provider

    使用 OpenAI SDK 的兼容模式调用阿里云 DashScope Embedding API。
    继承自 BaseEmbeddingProvider，直接使用父类的 embed() 和 batch_embed() 方法。

    只需实现 _create_client() 方法创建客户端即可。

    Example:
        config = QwenEmbeddingConfig(api_key="your-dashscope-api-key")
        provider = QwenEmbeddingProvider(config)
        embedding = await provider.embed("你好世界")
        print(len(embedding))  # 1024

        # 批量处理
        response = await provider.batch_embed(["你好", "世界"])
        print(len(response.embeddings))  # 2
    """

    def _create_client(self) -> AsyncOpenAI:
        """
        创建 OpenAI 兼容的异步客户端

        DashScope 提供 OpenAI 兼容接口，可以直接使用 OpenAI SDK。

        Returns:
            AsyncOpenAI: 配置好的异步客户端
        """
        return AsyncOpenAI(
            api_key=self.config.api_key,
            base_url=self.config.base_url,
            timeout=self.config.timeout,
        )
