# coding = utf8
from __future__ import annotations

from openai import AsyncOpenAI

from qqbot.llm.providers.base import BaseLLMProvider
from ..register import register_provider


@register_provider(
    name="ollama",
    description="ollama本地模型",
    default_model="gemma4:e4b",
    base_url="http://localhost:11434/v1",
)
class OllamaProvider(BaseLLMProvider):
    """
    ollama Provider

    继承自 BaseLLMProvider，直接使用父类的 chat() 和 chat_stream() 方法。

    只需实现 _create_client() 方法创建客户端即可。

    Example:
        config = OllamaConfig()
        provider = OllamaProvider(config)
        response = await provider.chat("你好")
        print(response.content)

        # 流式输出
        async for chunk in provider.chat_stream("讲个故事"):
            print(chunk.content, end="", flush=True)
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
