# coding = utf8
"""
LLM 摘要压缩器

使用 LLM 生成历史对话摘要，保留关键信息。
"""

from typing import List

from langchain.chat_models import BaseChatModel

from qqbot.memory.entities import MessageRecord, CompressionResult
from qqbot.memory.counter import TokenCounter
from qqbot.memory.config import MemoryConfig

from .base import BaseCompressor


class LLMSummaryCompressor(BaseCompressor):
    """
    LLM 摘要压缩器

    使用 LLM 生成历史对话摘要，保留关键信息。
    智能但消耗 LLM 资源。
    """

    def __init__(self, llm_provider: BaseChatModel, config: MemoryConfig = None):
        """
        Args:
            llm_provider: 启动时选定的摘要模型，不跟随单个会话切换
            config: 记忆配置
        """
        self.model = llm_provider
        self.token_counter = TokenCounter()
        self.config = config or MemoryConfig()

    async def compress(
        self,
        messages: List[MessageRecord],
        target_tokens: int,
        summary: str = None,
        switch_prompt: str = None,
    ) -> CompressionResult:
        """
        执行摘要压缩

        Args:
            messages: 待压缩的消息列表
            target_tokens: 目标 Token 数
            summary: 历史摘要
            switch_prompt: 切换人设时的额外提示
        """
        if not messages:
            return CompressionResult(
                removed_messages=[],
                summary="",
                tokens_saved=0,
            )

        conversation_text = self._format_conversation(messages, summary, switch_prompt)

        try:
            # 摘要只传系统提示和待压缩的对话，不绑定聊天工具。
            prompt = self.config.compress_prompt.format(conversation=conversation_text)
            response = await self.model.ainvoke([
                ("system", self.config.compress_system_prompt),
                ("human", prompt),
            ])
            new_summary = response.text
            tokens_saved = target_tokens - sum(m.token_count for m in messages)
            # 部分模型只返回摘要正文，缺少用量统计不影响本次压缩结果。
            if response.usage_metadata:
                print(f"[压缩] 摘要输出 token 数：{response.usage_metadata['output_tokens']}")
        except Exception as e:
            print(f"[压缩] LLM 摘要失败: {e}")
            return CompressionResult(
                removed_messages=[],
                summary="",
                tokens_saved=0,
                success=False,
                error=str(e),
            )

        return CompressionResult(
            removed_messages=[],
            summary=new_summary,
            tokens_saved=tokens_saved,
        )

    def _format_conversation(
        self,
        messages: List[MessageRecord],
        summary: str = None,
        switch_prompt: str = None,
    ) -> str:
        """格式化对话内容"""
        lines = []
        if switch_prompt:
            lines.append(f"【切换人设提示】{switch_prompt}")
        if summary:
            lines.append(f"历史压缩消息: {summary}")
        lines.append("最新轮次消息：")
        role_name = {"user": "用户", "assistant": "助手", "system": "系统"}
        for msg in messages:
            # 摘要与聊天使用同一份历史，避免压缩时把实际查询误写成模型猜测。
            lines.append(f"{role_name.get(msg.role, msg.role)}: {msg.to_message().content}")
        return "\n".join(lines)
