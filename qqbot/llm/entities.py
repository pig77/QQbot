"""
LLM 模块实体定义

本模块定义了 LLM 调用所需的核心数据结构：
- Message: 消息类，用于构建对话消息
- LLMConfig: LLM 配置类，包含 API 调用所需的所有配置项
- TokenUsage: Token 使用统计类
- LLMResponse: LLM 响应类，封装模型返回的结果
- ProviderMeta: Provider 元数据类
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class MessageRole(Enum):
    """消息角色枚举"""

    SYSTEM = "system"  # 系统消息
    USER = "user"  # 用户消息
    ASSISTANT = "assistant"  # 助手消息


@dataclass
class Message:
    """
    消息类

    用于构建对话消息，支持三种角色：system、user、assistant

    Attributes:
        role: 消息角色 (system/user/assistant)
        content: 消息内容

    Example:
         msg = Message.user("你好")
         msg.to_dict()
        {'role': 'user', 'content': '你好'}
    """

    role: str  # 消息角色
    content: str  # 消息内容

    def to_dict(self) -> dict:
        """转换为字典格式，用于 API 调用"""
        return {"role": self.role, "content": self.content}

    @classmethod
    def system(cls, content: str) -> "Message":
        """创建系统消息"""
        return cls(role=MessageRole.SYSTEM.value, content=content)

    @classmethod
    def user(cls, content: str) -> "Message":
        """创建用户消息"""
        return cls(role=MessageRole.USER.value, content=content)

    @classmethod
    def assistant(cls, content: str) -> "Message":
        """创建助手消息"""
        return cls(role=MessageRole.ASSISTANT.value, content=content)


@dataclass
class LLMConfig:
    """
    LLM 配置类

    包含调用大模型 API 所需的所有配置项

    Attributes:
        api_key: API 密钥（必填）
        model: 模型名称，默认 qwen-turbo
        base_url: API 基础地址，默认为阿里云 DashScope 地址
        max_tokens: 最大输出 token 数，默认 2000
        temperature: 温度参数，控制输出随机性，默认 0.7
        timeout: 请求超时时间（秒），默认 60

    Example:
         config = LLMConfig(
             api_key="your-api-key",
             model="qwen-plus",
             temperature=0.8
         )
    """

    api_key: str | None = None  # API密钥
    model: str | None = None  # 模型名称
    base_url: str | None = None  # API基础地址
    max_tokens: int = 2000  # 最大输出token数
    temperature: float = 0.7  # 温度参数 随机性弱->强：低->高
    presence_penalty: float = 0.6  # 存在惩罚 惩罚弱->强：低->高
    frequency_penalty: float = 0.5  # 频率惩罚 惩罚重复词弱->强：低->高
    timeout: int = 60  # 请求超时时间（秒）

    def to_dict(self) -> dict:
        """转换为字典格式"""
        return {
            "api_key": self.api_key,
            "model": self.model,
            "base_url": self.base_url,
            "max_tokens": self.max_tokens,
            "temperature": self.temperature,
            "timeout": self.timeout,
        }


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

    api_key: str | None = None
    model: str = "text-embedding-v3"
    base_url: str | None = None
    dimensions: int | None = None
    timeout: int = 60

    def to_dict(self) -> dict:
        """转换为字典格式"""
        return {
            "api_key": self.api_key,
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


@dataclass
class LLMResponse:
    """
    LLM 响应类

    封装大模型返回的响应结果

    Attributes:
        content: 响应文本内容
        role: 响应角色，通常是 'assistant'
        model: 使用的模型名称
        usage: Token 使用统计
        finish_reason: 结束原因（stop、length 等）
        raw_response: 原始响应对象，用于调试
        is_chunk: 是否为流式响应的片段
        tool_calls: 工具调用列表

    Example:
         response = await provider.chat("你好")
         print(response.content)
        '你好！有什么可以帮助你的吗？'
    """

    content: str = ""  # 响应文本内容
    role: str = "assistant"  # 响应角色
    model: str = ""  # 使用的模型名称
    usage: TokenUsage | None = None  # Token使用统计
    finish_reason: str = ""  # 结束原因
    raw_response: Any = None  # 原始响应对象
    is_chunk: bool = False  # 是否为流式响应片段
    tool_calls: list | None = None  # 工具调用列表

    def __str__(self) -> str:
        """字符串表示，直接返回内容"""
        return self.content
    
    def has_tool_calls(self) -> bool:
        """是否有工具调用"""
        return self.tool_calls is not None and len(self.tool_calls) > 0


@dataclass
class ProviderMeta:
    """
    Provider 元数据类

    用于注册和描述一个 Provider

    Attributes:
        name: Provider 名称（唯一标识）
        description: Provider 描述
        default_model: 默认模型
        base_url: 默认 API 地址
    """

    name: str  # Provider名称
    description: str  # Provider描述
    default_model: str  # 默认模型
    base_url: str = ""  # 默认API地址
