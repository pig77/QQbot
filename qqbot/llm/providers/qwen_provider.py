"""
通义千问（Qwen）Provider 实现

本模块实现了与阿里云 DashScope API 的对接，使用 OpenAI 兼容格式调用通义千问模型。

API 文档：https://help.aliyun.com/zh/dashscope/developer-reference/api-details

支持的模型：
- qwen-turbo: 快速响应，适合简单任务
- qwen-plus: 平衡性能，适合大多数场景
- qwen-max: 最强能力，适合复杂任务
- qwen-long: 长文本处理

使用前提：
1. 拥有阿里云账号
2. 开通 DashScope 服务
3. 获取 API Key
"""

from __future__ import annotations

from openai import AsyncOpenAI

from qqbot.llm.providers.base import BaseLLMProvider
from ..register import register_provider


@register_provider(
    name="qwen3.5-plus",
    description="通义千问大模型 (阿里云DashScope API)",
    default_model="qwen3.5-plus",
    base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
)
class QwenProvider(BaseLLMProvider):
    """
    通义千问 Provider

    使用 OpenAI SDK 的兼容模式调用阿里云 DashScope API。
    继承自 BaseLLMProvider，直接使用父类的 chat() 和 chat_stream() 方法。

    只需实现 _create_client() 方法创建客户端即可。

    Example:
        config = QwenConfig(api_key="your-dashscope-api-key")
        provider = QwenProvider(config)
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
