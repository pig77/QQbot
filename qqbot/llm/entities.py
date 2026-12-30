"""向量服务的配置与返回结果，以及向量和识图共用的用量统计。"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class TokenUsage:
    """
    Token 使用统计类

    记录 API 调用的 token 使用情况

    Attributes:
        prompt_tokens: 输入 token 数
        completion_tokens: 输出 token 数
        total_tokens: 总 token 数（通常由 API 返回）
    """

    prompt_tokens: int = 0  # 输入token数
    completion_tokens: int = 0  # 输出token数
    total_tokens: int = 0  # 总token数

    @property
    def total(self) -> int:
        """计算总 token 数（输入 + 输出）"""
        return self.prompt_tokens + self.completion_tokens


@dataclass
class EmbeddingConfig:
    """
    Embedding 配置类

    包含调用 Embedding API 所需的所有配置项

    Attributes:
        api_key: API 密钥
        model: 模型名称
        base_url: API 基础地址
        dimensions: 输出向量维度（text-embedding-v3 支持 1024/768/512）
        timeout: 请求超时时间（秒）

    Example:
         config = EmbeddingConfig(
             api_key="your-api-key",
             model="text-embedding-v3",
             dimensions=1024
         )
    """

    api_key: str | None = field(default=None, repr=False)
    model: str = "text-embedding-v3"
    base_url: str | None = None
    dimensions: int | None = None
    timeout: int = 60

    def to_dict(self) -> dict:
        """转换为字典格式"""
        return {
            "model": self.model,
            "base_url": self.base_url,
            "dimensions": self.dimensions,
            "timeout": self.timeout,
        }


@dataclass
class EmbeddingResponse:
    """
    Embedding 响应类

    封装 Embedding API 返回的响应结果

    Attributes:
        embeddings: 向量列表，每个向量是一个 float 列表
        model: 使用的模型名称
        usage: Token 使用统计
        raw_response: 原始响应对象，用于调试

    Example:
         response = await provider.embed("你好")
         print(len(response.embeddings[0]))  # 1024
    """

    embeddings: list[list[float]] = field(default_factory=list)
    model: str = ""
    usage: TokenUsage | None = None
    raw_response: Any = None

    @property
    def embedding(self) -> list[float] | None:
        """获取单个 embedding（便捷属性）"""
        return self.embeddings[0] if self.embeddings else None
