# coding = utf8
# coding = utf8
from __future__ import annotations

from qqbot.llm import LLMConfig


class OllamaConfig(LLMConfig):
    """
    Ollama配置类

    自动从环境变量 DASHSCOPE_API_KEY 获取 API Key

    Example:
         # 设置环境变量
         os.environ.get("DEEPSEEK_API_KEY") = "your-key"
         config = DeepSeekConfig()
         # 或者直接传入
         config = DeepSeekConfig(api_key="your-key")
    """

    def __init__(
        self,
        api_key: str | None = None,
        model: str = "gemma4:e4b",
        base_url: str = "http://localhost:11434/v1",
        max_tokens: int = 4000,
        temperature: float = 0.9,
        frequency_penalty: float = 0.8,
        presence_penalty: float = 0.5,
        timeout: int = 120,
    ):
        # 如果未提供 api_key，从环境变量获取
        if api_key is None:
            api_key = "ollama"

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
