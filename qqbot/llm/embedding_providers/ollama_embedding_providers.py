# coding = utf8
"""
Ollama Embedding Provider 实现

本模块实现了与本地 Ollama 服务的 Embedding API 对接。

支持的模型：
- bge-m3: BGE 多语言模型
- nomic-embed-text: Nomic 文本嵌入模型
"""

from __future__ import annotations

from openai import AsyncOpenAI

from qqbot.llm.embedding_providers.base_embedding import BaseEmbeddingProvider
from ..register import register_provider


@register_provider(
    name="ollama_embedding",
    description="本地 Ollama Embedding 模块",
    default_model="bge-m3",
    base_url="http://localhost:11434/v1",
)
class OllamaEmbeddingProvider(BaseEmbeddingProvider):
    """
    Ollama Embedding Provider

    使用 OpenAI SDK 的兼容模式调用本地 Ollama Embedding API。
    继承自 BaseEmbeddingProvider，直接使用父类的 embed() 和 batch_embed() 方法。

    Example:
        config = OllamaEmbeddingConfig(model="bge-m3")
        provider = OllamaEmbeddingProvider(config)
        embedding = await provider.embed("你好世界")
    """

    def _create_client(self) -> AsyncOpenAI:
        """
        创建 OpenAI 兼容的异步客户端

        Returns:
            AsyncOpenAI: 配置好的异步客户端
        """
        return AsyncOpenAI(
            api_key=self.config.api_key or "ollama",
            base_url=self.config.base_url,
            timeout=self.config.timeout,
        )
