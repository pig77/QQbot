"""迁移期保留旧的聊天和摘要接口，内部只通过 LangChain 调用模型。"""

import json
from collections.abc import AsyncIterator

from langchain.chat_models import BaseChatModel
from langchain.messages import AIMessage, AIMessageChunk

from qqbot.llm.entities import LLMResponse, Message, TokenUsage
from qqbot.llm.providers.base import BaseLLMProvider
from qqbot.memory.entities import ToolCall


def _tool_calls(message: AIMessage) -> list[ToolCall] | None:
    """将工具名、调用 ID 和参数还原成旧工具循环使用的 OpenAI 格式。"""
    if message.invalid_tool_calls:
        raise ValueError("模型返回了无法解析的工具调用")

    # LangChain 可以从半段 JSON 推测参数。流结束时检查拼接后的原文，避免执行截断的指令。
    calls = message.tool_call_chunks if isinstance(message, AIMessageChunk) else message.tool_calls
    result = []
    for call in calls:
        args = call["args"]
        if isinstance(args, str):
            try:
                args = json.loads(args)
            except json.JSONDecodeError:
                raise ValueError("工具调用参数不是完整的 JSON") from None
        if not call["id"] or not call["name"] or not isinstance(args, dict):
            raise ValueError("工具调用缺少 ID、名称或有效参数")

        function = {"name": call["name"], "arguments": json.dumps(args, ensure_ascii=False)}
        result.append(ToolCall(id=call["id"], function=function))
    return result or None


def _token_usage(message: AIMessage) -> TokenUsage | None:
    """优先用 LangChain 统一的统计，兼容仅返回 OpenAI 格式用量的消息，不重复计数。"""
    if counts := message.usage_metadata:
        return TokenUsage(
            prompt_tokens=counts["input_tokens"],
            completion_tokens=counts["output_tokens"],
            total_tokens=counts["total_tokens"],
        )
    raw = message.response_metadata.get("token_usage") or {}
    prompt, completion = raw.get("prompt_tokens"), raw.get("completion_tokens")
    if prompt is None or completion is None:
        return None
    total = raw.get("total_tokens")
    return TokenUsage(prompt, completion, total if total is not None else prompt + completion)


class LangChainAdapter:
    """用 LangChainAdapter(get_llm(name)) 为一次聊天或摘要选择固定的模型。"""

    def __init__(self, llm: BaseChatModel):
        self.llm = llm

    def _request(self, tools: list[dict] | None, tool_choice: str, options: dict):
        """工具只绑定到本次请求。沿用旧接口的生成参数，禁止请求覆盖模型和连接配置。"""
        model = self.llm.bind_tools(tools, tool_choice=tool_choice) if tools else self.llm
        allowed = ("max_tokens", "temperature", "presence_penalty", "frequency_penalty")
        return model, {key: options[key] for key in allowed if key in options}

    def _response(self, message: AIMessage) -> LLMResponse:
        """转换整条回复或流末尾的统计信息，流式正文已经逐段返回。"""
        metadata = message.response_metadata
        is_chunk = isinstance(message, AIMessageChunk)
        return LLMResponse(
            content="" if is_chunk else message.text,
            model=metadata.get("model_name") or getattr(self.llm, "model_name", ""),
            usage=_token_usage(message),
            finish_reason=metadata.get("finish_reason") or "",
            raw_response=message,
            tool_calls=_tool_calls(message),
            is_chunk=is_chunk,
        )

    async def chat(
        self,
        prompt: str | None = None,
        messages: list[Message] | list[dict] | None = None,
        system_prompt: str | None = None,
        tools: list[dict] | None = None,
        tool_choice: str = "auto",
        **kwargs,
    ) -> LLMResponse:
        """按系统提示、历史、当前输入的顺序组装消息，返回一次完整回复。"""
        history = BaseLLMProvider.prepare_messages(prompt, messages, system_prompt)
        model, options = self._request(tools, tool_choice, kwargs)
        return self._response(await model.ainvoke(history, **options))

    async def chat_stream(
        self,
        prompt: str | None = None,
        messages: list[Message] | list[dict] | None = None,
        system_prompt: str | None = None,
        tools: list[dict] | None = None,
        tool_choice: str = "auto",
        **kwargs,
    ) -> AsyncIterator[LLMResponse]:
        """正文到达就返回。工具参数可能跨片段，结束原因和用量也可能分两次到达。"""
        history = BaseLLMProvider.prepare_messages(prompt, messages, system_prompt)
        model, options = self._request(tools, tool_choice, kwargs)
        tail: AIMessageChunk | None = None
        async for chunk in model.astream(history, **options):
            metadata = chunk.response_metadata
            if text := chunk.text:
                yield LLMResponse(
                    content=text,
                    model=metadata.get("model_name") or getattr(self.llm, "model_name", ""),
                    raw_response=chunk,
                    is_chunk=True,
                )
            # 只合并携带工具或统计信息的片段。LangChain 按索引拼接多个工具各自的参数。
            has_usage = chunk.usage_metadata or metadata.get("token_usage")
            if chunk.tool_call_chunks or has_usage or metadata.get("finish_reason"):
                tail = chunk if tail is None else tail + chunk

        if tail is not None:
            yield self._response(tail)
