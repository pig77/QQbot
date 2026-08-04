# coding = utf8
"""
Ollama Embedding 配置类

用于本地 Ollama 服务的 Embedding 配置
"""

from __future__ import annotations

from qqbot.llm.entities import EmbeddingConfig


class OllamaEmbeddingConfig(EmbeddingConfig):
    """
    Ollama Embedding 配置类

    用于本地 Ollama 服务的 Embedding 配置

    Example:
         config = OllamaEmbeddingConfig(model="bge-m3")
    """

    def __init__(
        self,
        api_key: str | None = "ollama",
        model: str = "bge-m3",
        base_url: str = "http://localhost:11434/v1",
        dimensions: int | None = 1024,
        timeout: int = 60,
    ):
        super().__init__(
            api_key=api_key,
            model=model,
            base_url=base_url,
            dimensions=dimensions,
            timeout=timeout,
        )
