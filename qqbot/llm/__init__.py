"""
LLM 模块

本模块提供大语言模型（LLM）和 Embedding 的统一调用接口，支持多种模型提供商。

主要组件：
- LLMConfig: LLM 配置类
- EmbeddingConfig: Embedding 配置类
- LLMManager: LLM 管理器
- BaseLLMProvider: LLM Provider 抽象基类
- BaseEmbeddingProvider: Embedding Provider 抽象基类
- QwenProvider: 通义千问实现
- QwenEmbeddingProvider: 阿里云 Embedding 实现

快速开始：
     from qqbot.llm import LLMConfig, LLMManager

     config = LLMConfig(api_key="your-api-key")
     manager = LLMManager()
     provider = manager.create_provider("qwen", config)

     response = await provider.chat("你好")
     print(response.content)
"""

import os
from typing import Optional

from qqbot.llm.embedding_providers.base_embedding import BaseEmbeddingProvider
from qqbot.llm.providers.base import BaseLLMProvider
from .entities import (
    EmbeddingConfig,
    EmbeddingResponse,
    LLMConfig,
    LLMResponse,
    Message,
    MessageRole,
    ProviderMeta,
    TokenUsage,
)
from .manager import LLMManager, get_manager
from .providers import QwenProvider
from .providers.ds_provider import DeepSeekProvider
from .providers.ollama_provider import OllamaProvider
from .register import list_providers, register_provider, get_provider_class


def get_embedding_provider() -> Optional[BaseEmbeddingProvider]:
    """
    获取默认 Embedding Provider（便捷函数）

    Returns:
        BaseEmbeddingProvider 实例，如果未初始化则返回 None
    """
    manager = get_manager()
    try:
        return manager.get_embedding_provider()
    except ValueError:
        return None


def init_embedding_provider(
    provider_name: str = "qwen_embedding",
    api_key: Optional[str] = None,
    **kwargs,
) -> Optional[BaseEmbeddingProvider]:
    """
    初始化 Embedding Provider（便捷函数）

    Args:
        provider_name: Provider 名称
        api_key: API Key，如果不提供则从环境变量读取
        **kwargs: 其他配置参数

    Returns:
        初始化的 Embedding Provider 实例
    """
    if api_key is None:
        api_key = os.getenv("DASHSCOPE_API_KEY") or os.getenv("QWEN_API_KEY")

    if not api_key:
        print("[LLM] 未配置 Embedding API Key")
        return None

    try:
        from .embedding_providers.config.qwen_embedding_config import QwenEmbeddingConfig

        manager = get_manager()
        config = QwenEmbeddingConfig(api_key=api_key, **kwargs)
        provider = manager.create_provider(provider_name, config)
        print(f"[LLM] Embedding Provider 初始化成功: {provider_name}")
        return provider
    except Exception as e:
        print(f"[LLM] Embedding Provider 初始化失败: {e}")
        return None


__all__ = [
    "BaseLLMProvider",
    "BaseEmbeddingProvider",
    "LLMConfig",
    "EmbeddingConfig",
    "EmbeddingResponse",
    "LLMResponse",
    "LLMManager",
    "Message",
    "MessageRole",
    "ProviderMeta",
    "TokenUsage",
    "QwenProvider",
    "DeepSeekProvider",
    "get_manager",
    "get_embedding_provider",
    "init_embedding_provider",
    "list_providers",
    "register_provider",
    "OllamaProvider",
]
