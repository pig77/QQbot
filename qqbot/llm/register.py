"""
Provider 注册机制

本模块实现了 Provider 的注册机制，使用装饰器模式让 Provider 可以自动注册到系统中。

工作原理：
1. 使用 @register_provider 装饰器标记 Provider 类
2. 装饰器会将 Provider 信息保存到全局注册表
3. LLMManager 通过注册表查找和创建 Provider 实例

这种设计的好处：
- 解耦：Provider 的定义和注册分离
- 可扩展：新增 Provider 只需添加装饰器
- 简洁：无需手动注册，导入即注册
"""

from __future__ import annotations

from typing import Callable, Optional, List

from .entities import ProviderMeta

# 全局注册表：存储 Provider 元数据
provider_registry: dict[str, ProviderMeta] = {}

# 全局映射表：存储 Provider 类型名称到类的映射
provider_cls_map: dict[str, type] = {}


def register_provider(
    name: str,
    description: str = "",
    default_model: str = "",
    base_url: str = "",
) -> Callable[[type], type]:
    """
    注册 Provider 的装饰器工厂函数

    使用此装饰器将 Provider 类注册到系统中。

    Args:
        name: Provider 的唯一标识名称（如 "qwen"、"openai"）
        description: Provider 的描述信息
        default_model: 默认使用的模型
        base_url: 默认的 API 地址

    Returns:
        装饰器函数

    Raises:
        ValueError: 如果 Provider 名称已被注册

    Example:
         @register_provider(
             name="qwen",
             description="通义千问大模型",
             default_model="qwen-turbo"
         )
         class QwenProvider(BaseLLMProvider):
             pass
    """

    def decorator(cls: type) -> type:
        # 检查是否已注册
        if name in provider_cls_map:
            raise ValueError(f"Provider '{name}' 已经注册过了")

        # 创建元数据对象
        meta = ProviderMeta(
            name=name,
            description=description,
            default_model=default_model,
            base_url=base_url,
        )

        # 注册到全局表
        provider_registry[name] = meta
        provider_cls_map[name] = cls

        return cls

    return decorator


def get_provider_class(name: str) -> Optional[type]:
    """
    根据名称获取 Provider 类

    Args:
        name: Provider 名称

    Returns:
        Provider 类，如果不存在则返回 None
    """
    return provider_cls_map.get(name)


def get_provider_meta(name: str) -> Optional[ProviderMeta]:
    """
    根据名称获取 Provider 元数据

    Args:
        name: Provider 名称

    Returns:
        ProviderMeta 对象，如果不存在则返回 None
    """
    return provider_registry.get(name)


def list_providers(base_class: Optional[type] = None) -> List[str]:
    """
    获取已注册的 Provider 名称列表

    Args:
        base_class: 可选，过滤继承自指定基类的 Provider
                    为 None 时返回所有 Provider

    Returns:
        Provider 名称列表

    Example:
         list_providers()  # 所有 providers
         list_providers(BaseLLMProvider)  # LLM providers
         list_providers(BaseEmbeddingProvider)  # Embedding providers
    """
    if base_class is None:
        return list(provider_cls_map.keys())

    return [
        name
        for name, cls in provider_cls_map.items()
        if issubclass(cls, base_class)
    ]
