# coding = utf8
from __future__ import annotations

import os

from qqbot.llm import LLMConfig


class QwenConfig(LLMConfig):
    """
    通义千问配置类

    自动从环境变量 DASHSCOPE_API_KEY 获取 API Key

    Example:
         # 设置环境变量
         os.environ["DASHSCOPE_API_KEY"] = "your-key"
         config = QwenConfig()
         # 或者直接传入
         config = QwenConfig(api_key="your-key")
    """

    def __init__(
        self,
        api_key: str | None = None,
        model: str = "qwen3.5-plus",
        base_url: str = "https://dashscope.aliyuncs.com/compatible-mode/v1",
        max_tokens: int = 4000,
        temperature: float = 0.9,
        frequency_penalty: float = 0.8,
        presence_penalty: float = 0.5,
        timeout: int = 60,
    ):
        # 如果未提供 api_key，从环境变量获取
        if api_key is None:
            api_key = os.environ.get("DASHSCOPE_API_KEY", "")

        super().__init__(
            api_key=api_key,
            model=model,
            base_url=base_url,
            max_tokens=max_tokens,
            temperature=temperature,
            frequency_penalty=frequency_penalty,
            presence_penalty=presence_penalty,
            timeout=timeout,
        )
