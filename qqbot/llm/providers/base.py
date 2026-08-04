"""
LLM Provider 基础抽象类

本模块定义了所有 LLM Provider 的基类，规定了统一的接口规范。
所有具体的 Provider 实现（如 QwenProvider）都需要继承此类并实现抽象方法。

设计模式：抽象工厂模式
- BaseLLMProvider 定义产品接口
- 具体实现（QwenProvider 等）是具体产品
- LLMManager 是工厂，负责创建 Provider 实例
"""

from __future__ import annotations

import abc
from collections.abc import AsyncGenerator

from qqbot.llm.entities import LLMConfig
from qqbot.llm.entities import LLMResponse, Message, TokenUsage


class BaseLLMProvider(abc.ABC):
    """
    LLM Provider 抽象基类

    所有 LLM Provider 都需要继承此类并实现 _create_client() 方法。
    chat() 和 chat_stream() 已提供默认实现，子类可直接使用。

    Attributes:
        config: LLM 配置对象
        model: 当前使用的模型名称
        client: OpenAI 兼容的异步客户端

    Example:
         class MyProvider(BaseLLMProvider):
             def _create_client(self):
                 return AsyncOpenAI(
                     api_key=self.config.api_key,
                     base_url=self.config.base_url,
                 )

         # 使用时直接继承 chat 方法即可
         provider = MyProvider(config)
         response = await provider.chat("你好")
    """

    def __init__(self, config: LLMConfig) -> None:
        """
        初始化 Provider

        Args:
            config: LLM 配置对象，包含 API Key、模型名称等信息
        """
        self.config = config  # LLM配置对象
        self.model = config.model  # 当前使用的模型名称
        self.client = self._create_client()  # OpenAI兼容的异步客户端

    @abc.abstractmethod
    def _create_client(self):
        """
        创建 OpenAI 兼容的异步客户端（抽象方法，子类必须实现）

        子类需要返回一个 OpenAI 兼容的异步客户端实例。
        大多数 LLM 服务商都提供 OpenAI 兼容接口，可以直接使用 openai.AsyncOpenAI。

        Returns:
            AsyncOpenAI: OpenAI 兼容的异步客户端

        Example:
             from openai import AsyncOpenAI

             def _create_client(self):
                 return AsyncOpenAI(
                     api_key=self.config.api_key,
                     base_url=self.config.base_url,
                     timeout=self.config.timeout,
                 )
        """
        pass

    def set_model(self, model: str) -> None:
        """
        设置要使用的模型

        Args:
            model: 模型名称（如 qwen-turbo、qwen-plus）
        """
        self.model = model

    def get_model(self) -> str:
        """
        获取当前使用的模型名称

        Returns:
            当前模型名称
        """
        return self.model

    async def chat(
        self,
        prompt: str | None = None,
        messages: list[Message] | list[dict] | None = None,
        system_prompt: str | None = None,
        tools: list[dict] | None = None,
        tool_choice: str = "auto",
        **kwargs,
    ) -> LLMResponse:
        """
        发送消息并获取响应（默认实现，子类可直接使用）

        本方法提供了完整的聊天功能实现，使用 OpenAI 兼容接口调用 LLM。
        子类无需重写此方法，除非有特殊需求。（本方法只支持文本输入不支持图片，如果有图片需求要重写方法）

        Args:
            prompt: 用户输入的提示词，与 messages 二选一
            messages: 对话历史，可以是 Message 对象列表或字典列表
            system_prompt: 系统提示词，用于设定 AI 角色
            tools: 工具列表（OpenAI Function Calling 格式）
            tool_choice: 工具选择策略（auto/none/required）
            **kwargs: 其他参数（如 max_tokens、temperature）

        Returns:
            LLMResponse: 模型响应对象

        Example:
             response = await provider.chat("你好")
             print(response.content)

             # 多轮对话
             messages = [
                 Message.user("我叫小明"),
                 Message.assistant("你好小明！"),
                 Message.user("我叫什么？")
             ]
             response = await provider.chat(messages=messages)
        """
        formatted_messages = self._prepare_messages(prompt, messages, system_prompt)
        # print(formatted_messages)

        api_kwargs = {
            "model": self.model,
            "messages": formatted_messages,
            "max_tokens": kwargs.get("max_tokens", self.config.max_tokens),
            "temperature": kwargs.get("temperature", self.config.temperature),
            "presence_penalty": kwargs.get("presence_penalty", self.config.presence_penalty),
            "frequency_penalty": kwargs.get("frequency_penalty", self.config.frequency_penalty),
        }

        if tools:
            api_kwargs["tools"] = tools
            api_kwargs["tool_choice"] = tool_choice

        completion = await self.client.chat.completions.create(**api_kwargs)

        choice = completion.choices[0]

        usage = None
        if completion.usage:
            usage = TokenUsage(
                prompt_tokens=completion.usage.prompt_tokens,
                completion_tokens=completion.usage.completion_tokens,
                total_tokens=completion.usage.total_tokens,
            )

        tool_calls = None
        if choice.message.tool_calls:
            from qqbot.memory.entities import ToolCall

            tool_calls = [
                ToolCall(
                    id=tc.id,
                    type=tc.type,
                    function={
                        "name": tc.function.name,
                        "arguments": tc.function.arguments,
                    },
                )
                for tc in choice.message.tool_calls
            ]

        return LLMResponse(
            content=choice.message.content or "",
            role=choice.message.role,
            model=completion.model,
            usage=usage,
            finish_reason=choice.finish_reason,
            raw_response=completion,
            tool_calls=tool_calls,
        )

    async def chat_stream(
        self,
        prompt: str | None = None,
        messages: list[Message] | list[dict] | None = None,
        system_prompt: str | None = None,
        **kwargs,
    ) -> AsyncGenerator[LLMResponse, None]:
        """
        流式输出（默认实现，子类可直接使用）

        逐步返回响应内容，适合长文本生成场景。
        使用 OpenAI 兼容接口的流式输出功能。

        Args:
            同 chat() 方法

        Yields:
            LLMResponse: 每个 chunk 的响应片段

        Example:
             async for chunk in provider.chat_stream("讲个故事"):
                 print(chunk.content, end="", flush=True)
        """
        formatted_messages = self._prepare_messages(prompt, messages, system_prompt)

        stream = await self.client.chat.completions.create(
            model=self.model,
            messages=formatted_messages,
            max_tokens=kwargs.get("max_tokens", self.config.max_tokens),
            temperature=kwargs.get("temperature", self.config.temperature),
            stream=True,
        )

        async for chunk in stream:
            if not chunk.choices:
                continue

            delta = chunk.choices[0].delta

            if delta.content:
                yield LLMResponse(
                    content=delta.content,
                    role="assistant",
                    model=chunk.model,
                    is_chunk=True,
                    raw_response=chunk,
                )

    def _prepare_messages(
        self,
        prompt: str | None = None,
        messages: list[Message] | list[dict] | None = None,
        system_prompt: str | None = None,
    ) -> list[dict]:
        """
        准备消息列表（内部方法）

        将各种输入格式统一转换为 OpenAI 兼容的消息列表格式。

        Args:
            prompt: 用户提示词
            messages: 消息历史
            system_prompt: 系统提示词

        Returns:
            格式化后的消息列表

        消息格式示例:
            [
                {"role": "system", "content": "你是一个助手"},
                {"role": "user", "content": "你好"},
                {"role": "assistant", "content": "你好！"},
                {"role": "user", "content": "今天天气？"}
            ]
        """
        result = []

        # 添加系统提示词（如果有）
        if system_prompt:
            result.append(Message.system(system_prompt).to_dict())

        # 添加历史消息（如果有）
        if messages:
            for msg in messages:
                if isinstance(msg, Message):
                    result.append(msg.to_dict())
                elif isinstance(msg, dict):
                    result.append(msg)

        # 添加当前用户输入（如果有）
        if prompt:
            result.append(Message.user(prompt).to_dict())

        return result

    async def test(self) -> bool:
        """
        测试 Provider 是否可用

        发送一个简单的测试请求，验证配置是否正确。

        Returns:
            bool: 测试是否成功

        Raises:
            Exception: 测试失败时抛出异常
        """
        try:
            response = await self.chat(prompt="请回复'测试成功'")
            return "成功" in response.content or "success" in response.content.lower()
        except Exception as e:
            raise Exception(f"LLM 测试失败: {e}")

    async def close(self) -> None:
        """
        关闭连接，释放资源

        关闭 OpenAI 客户端连接。子类如有特殊资源需要释放，可重写此方法。
        """
        if hasattr(self.client, "close"):
            await self.client.close()
