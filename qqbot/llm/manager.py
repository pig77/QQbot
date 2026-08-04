"""
LLM 管理器

本模块提供 LLM Provider 的管理功能，包括创建、获取、切换和销毁 Provider 实例。

主要职责：
1. 管理 Provider 实例的生命周期
2. 维护默认 Provider
3. 提供全局单例访问

设计模式：工厂模式 + 单例模式
- LLMManager 是工厂，负责创建 Provider
- get_manager() 提供全局单例访问
"""

from __future__ import annotations

from typing import Any

from qqbot.llm.embedding_providers.base_embedding import BaseEmbeddingProvider
from qqbot.llm.providers.base import BaseLLMProvider
from .entities import EmbeddingConfig
from .entities import LLMConfig
from .register import get_provider_class, list_providers


class LLMManager:
    """
    LLM 管理器类

    负责管理所有 Provider 实例，提供统一的创建和访问接口。

    Attributes:
        _providers: Provider 实例字典，key 为实例 ID，value 为 Provider 对象
        _default_provider: 默认 Provider 的实例 ID

    Example:
         manager = LLMManager()

         # 创建 Provider
         config = LLMConfig(api_key="your-key")
         provider = manager.create_provider("qwen", config)

         # 使用 Provider
         response = await provider.chat("你好")

         # 关闭所有连接
         await manager.close_all()
    """

    def __init__(self) -> None:
        """初始化管理器"""
        self._providers: dict[str, BaseLLMProvider | BaseEmbeddingProvider] = {}
        self._default_provider: str | None = None
        self._default_embedding_provider: str | None = None

    def create_provider(
        self,
        name: str,
        config: LLMConfig | EmbeddingConfig | dict[str, Any],
        set_default: bool = True,
    ) -> BaseLLMProvider | BaseEmbeddingProvider:
        """
        创建 Provider 实例

        自动判断是 LLM Provider 还是 Embedding Provider：
        - LLM Provider: name 不包含 "embedding"
        - Embedding Provider: name 包含 "embedding"

        Args:
            name: Provider 名称（如 "qwen"、"qwen_embedding"）
            config: 配置对象或配置字典
            set_default: 是否设为默认 Provider，默认 True

        Returns:
            创建的 Provider 实例

        Raises:
            ValueError: Provider 名称不存在
        """
        if isinstance(config, dict):
            if "embedding" in name.lower():
                config = EmbeddingConfig(**config)
            else:
                config = LLMConfig(**config)

        provider_cls = get_provider_class(name)
        if provider_cls is None:
            available = list_providers()
            raise ValueError(f"未找到 Provider '{name}'。可用的 Provider: {available}")

        provider = provider_cls(config)
        provider_id = f"{name}_{len(self._providers)}"
        self._providers[provider_id] = provider

        is_embedding = isinstance(provider, BaseEmbeddingProvider)

        if set_default:
            if is_embedding:
                if self._default_embedding_provider is None:
                    self._default_embedding_provider = provider_id
            else:
                if self._default_provider is None:
                    self._default_provider = provider_id

        return provider

    def get_provider(self, provider_id: str | None = None) -> BaseLLMProvider:
        """
        获取 Provider 实例

        Args:
            provider_id: Provider 实例 ID，为 None 时返回默认 Provider

        Returns:
            Provider 实例

        Raises:
            ValueError: 没有可用的 Provider 或 ID 不存在

        Example:
             # 获取默认 Provider
             provider = manager.get_provider()

             # 获取指定 Provider
             provider = manager.get_provider("qwen_0")
        """
        if provider_id is None:
            provider_id = self._default_provider

        if provider_id is None:
            raise ValueError("没有可用的 Provider，请先创建一个")

        if provider_id not in self._providers:
            raise ValueError(f"Provider '{provider_id}' 不存在")

        return self._providers[provider_id]

    def get_embedding_provider(self, provider_id: str | None = None) -> BaseEmbeddingProvider:
        """
        获取 Embedding Provider 实例

        Args:
            provider_id: Provider 实例 ID，为 None 时返回默认 Embedding Provider

        Returns:
            BaseEmbeddingProvider 实例

        Raises:
            ValueError: 没有可用的 Embedding Provider 或 ID 不存在
        """
        if provider_id is None:
            provider_id = self._default_embedding_provider

        if provider_id is None:
            raise ValueError("没有可用的 Embedding Provider，请先创建一个")

        if provider_id not in self._providers:
            raise ValueError(f"Embedding Provider '{provider_id}' 不存在")

        provider = self._providers[provider_id]
        if not isinstance(provider, BaseEmbeddingProvider):
            raise ValueError(f"Provider '{provider_id}' 不是 Embedding Provider")

        return provider

    def set_default(self, provider_id: str) -> None:
        """
        设置默认 Provider

        Args:
            provider_id: Provider 实例 ID

        Raises:
            ValueError: Provider ID 不存在
        """
        if provider_id not in self._providers:
            raise ValueError(f"Provider '{provider_id}' 不存在")
        self._default_provider = provider_id

    def list_providers(self) -> list[str]:
        """
        列出所有已注册的 Provider 类型

        Returns:
            Provider 类型名称列表（如 ['qwen']）
        """
        return list_providers()

    def list_instances(self) -> list[str]:
        """
        列出所有 Provider 实例 ID

        Returns:
            Provider 实例 ID 列表（如 ['qwen_0', 'qwen_1']）
        """
        return list(self._providers.keys())

    async def close_all(self) -> None:
        """
        关闭所有 Provider 并清空实例列表

        在程序退出前调用，确保资源正确释放。
        """
        for provider in self._providers.values():
            await provider.close()
        self._providers.clear()
        self._default_provider = None
        self._default_embedding_provider = None

    async def close(self, provider_id: str) -> None:
        """
        关闭指定的 Provider

        Args:
            provider_id: Provider 实例 ID

        Raises:
            ValueError: Provider ID 不存在
        """
        if provider_id not in self._providers:
            raise ValueError(f"Provider '{provider_id}' 不存在")

        await self._providers[provider_id].close()
        del self._providers[provider_id]

        if self._default_provider == provider_id:
            self._default_provider = next(
                (k for k, v in self._providers.items() if isinstance(v, BaseLLMProvider)), None
            )

        if self._default_embedding_provider == provider_id:
            self._default_embedding_provider = next(
                (k for k, v in self._providers.items() if isinstance(v, BaseEmbeddingProvider)), None
            )


# 全局单例
_manager: LLMManager | None = None  # 全局管理器单例


def get_manager() -> LLMManager:
    """
    获取全局 LLMManager 单例

    推荐使用此函数获取 Manager，确保全局只有一个管理器实例。

    Returns:
        LLMManager 实例

    Example:
         manager = get_manager()
         provider = manager.create_provider("qwen", config)
    """
    global _manager
    if _manager is None:
        _manager = LLMManager()
    return _manager
