# coding = utf8
"""
上下文管理器

统一协调 TokenCounter、Truncator、Compressor。
核心组件，负责消息的处理和压缩。
"""

from typing import List, Optional

from qqbot.memory.entities import Message, MessageRecord
from qqbot.memory.config import MemoryConfig
from qqbot.memory.counter import TokenCounter
from qqbot.memory.truncator import ContextTruncator
from qqbot.memory.compressor import HybridCompressor


class ContextManager:
    """
    上下文管理器
    
    统一协调 TokenCounter、Truncator、Compressor。
    
    处理流程：
    1. 检查轮次限制，执行轮次截断
    2. 计算 Token 使用量
    3. 检查是否需要压缩（使用率 > 阈值）
    4. 执行压缩策略
    5. 压缩后二次检查，必要时对半截断
    """
    
    def __init__(
        self,
        config: MemoryConfig = None,
        llm_provider=None,
    ):
        """
        Args:
            config: 记忆配置
            llm_provider: LLM Provider 实例
        """
        self.config = config or MemoryConfig()
        self.token_counter = TokenCounter()
        self.truncator = ContextTruncator(self.token_counter)
        self.compressor = HybridCompressor(
            llm_provider=llm_provider,
            enable_summary=self.config.enable_summary,
            config=self.config,
        )
    
    async def process(
        self,
        messages: List[Message | dict],
        trusted_token_usage: int = 0,
    ) -> List[Message | dict]:
        """
        处理消息列表
        
        Args:
            messages: 消息列表
            trusted_token_usage: LLM API 返回的准确 Token 使用量
            
        Returns:
            处理后的消息列表
        """
        if not messages:
            return messages
        
        # 1. 检查轮次限制
        if self.config.max_context_turns > 0:
            messages = self.truncator.truncate_by_turns(
                messages, self.config.max_context_turns
            )
        
        # 2. 计算 Token 使用量
        current_tokens = self._count_tokens(messages, trusted_token_usage)
        max_tokens = self.config.get_max_tokens()
        
        # 3. 检查是否需要压缩
        if not self.config.should_compress(current_tokens, max_tokens):
            return messages
        
        # 4. 执行压缩策略
        messages = await self._compress(messages, current_tokens, max_tokens)
        
        # 5. 压缩后二次检查
        messages = self._post_compress_check(messages, max_tokens)
        
        return messages
    
    def process_records(
        self,
        records: List[MessageRecord],
        keep_turns: int = None,
    ) -> List[MessageRecord]:
        """
        处理消息记录列表
        
        Args:
            records: 消息记录列表
            keep_turns: 保留轮数（可选，默认使用配置）
            
        Returns:
            处理后的消息记录列表
        """
        if not records:
            return records
        
        keep_turns = keep_turns or self.config.keep_turns
        
        # 按轮次截断
        return self.truncator.truncate_records_by_turns(records, keep_turns)
    
    def count_tokens(
        self,
        messages: List[Message | dict],
        trusted_token_usage: int = 0,
    ) -> int:
        """
        计算 Token 数量
        
        Args:
            messages: 消息列表
            trusted_token_usage: LLM API 返回的准确值
            
        Returns:
            Token 数量
        """
        return self._count_tokens(messages, trusted_token_usage)
    
    def _count_tokens(
        self,
        messages: List[Message | dict],
        trusted_token_usage: int = 0,
    ) -> int:
        """计算 Token 数量（内部方法）"""
        if trusted_token_usage > 0:
            return trusted_token_usage
        return self.token_counter.count_messages(messages)
    
    async def _compress(
        self,
        messages: List[Message | dict],
        current_tokens: int,
        max_tokens: int,
    ) -> List[Message | dict]:
        """执行压缩"""
        # 转换为 MessageRecord 格式
        records = self._to_records(messages)
        
        result = await self.compressor.compress(
            records,
            target_tokens=max_tokens,
        )
        
        if result.summary:
            print(f"[压缩] 生成摘要，节省 {result.tokens_saved} tokens")
            # 如果有摘要，返回空列表（摘要由调用方处理）
            return []
        
        if result.removed_messages:
            # 如果有删除的消息，返回剩余消息
            remaining = [m for m in messages if m not in result.removed_messages]
            return remaining
        
        return messages
    
    def _post_compress_check(
        self,
        messages: List[Message | dict],
        max_tokens: int,
    ) -> List[Message | dict]:
        """压缩后二次检查"""
        current_tokens = self.token_counter.count_messages(messages)
        
        if self.config.should_compress(current_tokens, max_tokens):
            print("[压缩] 压缩后仍超限，执行对半截断")
            return self.truncator.truncate_by_half(messages)
        
        return messages
    
    def _to_records(self, messages: List[Message | dict]) -> List[MessageRecord]:
        """将消息列表转换为消息记录列表"""
        records = []
        for i, msg in enumerate(messages):
            if isinstance(msg, dict):
                content = msg.get("content", "")
                role = msg.get("role", "user")
            else:
                content = msg.content or ""
                role = msg.role
            
            records.append(MessageRecord(
                id=i,
                role=role,
                content=str(content) if content else "",
                token_count=self.token_counter.count_text(str(content) if content else ""),
            ))
        return records
