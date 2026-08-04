# coding = utf8
"""
阿里云 DashScope Embedding 配置类

自动从环境变量 DASHSCOPE_API_KEY 获取 API Key
"""

from __future__ import annotations

import os

from qqbot.llm.entities import EmbeddingConfig


class QwenEmbeddingConfig(EmbeddingConfig):
    """
    阿里云 DashScope Embedding 配置类

    自动从环境变量 DASHSCOPE_API_KEY 获取 API Key

    支持的模型：
    - text-embedding-v3: 最新一代，支持维度控制

    Example:
         # 设置环境变量
         os.environ.get["DASHSCOPE_API_KEY"] = "your-key"
         config = QwenEmbeddingConfig()
         # 或者直接传入
         config = QwenEmbeddingConfig(api_key="your-key", dimensions=1024)
    """

    def __init__(
        self,
        api_key: str | None = None,
        model: str = "text-embedding-v3",
        base_url: str = "https://dashscope.aliyuncs.com/compatible-mode/v1",
        dimensions: int | None = 1024,
        timeout: int = 60,
    ):
        # 如果未提供 api_key，从环境变量获取
        if api_key is None:
            api_key = os.environ.get("DASHSCOPE_API_KEY", "")

        super().__init__(
            api_key=api_key,
            model=model,
            base_url=base_url,
            dimensions=dimensions,
            timeout=timeout,
        )
