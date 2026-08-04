# coding = utf8
"""
上下文截断器

提供多种截断策略，确保消息格式正确。
"""

from typing import List

from qqbot.memory.entities import Message, MessageRecord
from qqbot.memory.counter import TokenCounter


class ContextTruncator:
    """
    上下文截断器
    
    提供多种截断策略：
    - 按轮次截断
    - 丢弃最旧 N 轮
    - 对半截断
    - 确保消息格式正确（以 user 消息开头）
    """
    
    def __init__(self, token_counter: TokenCounter = None):
        self.token_counter = token_counter or TokenCounter()
    
    def truncate_by_turns(
        self,
        messages: List[Message | dict],
        keep_turns: int,
    ) -> List[Message | dict]:
        """
        按轮次截断，保留最新 N 轮
        
        Args:
            messages: 消息列表
            keep_turns: 保留轮数
            
        Returns:
            截断后的消息列表
        """
        if not messages:
            return messages
        
        keep_count = keep_turns * 2
        if len(messages) <= keep_count:
            return messages
        
        truncated = messages[-keep_count:]
        return self._ensure_format(truncated)
    
    def truncate_by_tokens(
        self,
        messages: List[Message | dict],
        max_tokens: int,
    ) -> List[Message | dict]:
        """
        按 Token 数截断
        
        Args:
            messages: 消息列表
            max_tokens: 最大 Token 数
            
        Returns:
            截断后的消息列表
        """
        if not messages:
            return messages
        
        result = []
        current_tokens = 0
        
        for msg in reversed(messages):
            msg_tokens = self.token_counter.count_message(msg)
            if current_tokens + msg_tokens > max_tokens:
                break
            result.insert(0, msg)
            current_tokens += msg_tokens
        
        return self._ensure_format(result)
    
    def truncate_by_half(
        self,
        messages: List[Message | dict],
    ) -> List[Message | dict]:
        """
        对半截断
        
        Args:
            messages: 消息列表
            
        Returns:
            截断后的消息列表
        """
        if not messages:
            return messages
        
        half_count = len(messages) // 2
        truncated = messages[half_count:]
        return self._ensure_format(truncated)
    
    def drop_oldest_turns(
        self,
        messages: List[Message | dict],
        drop_turns: int,
    ) -> List[Message | dict]:
        """
        丢弃最旧 N 轮
        
        Args:
            messages: 消息列表
            drop_turns: 丢弃轮数
            
        Returns:
            截断后的消息列表
        """
        if not messages:
            return messages
        
        drop_count = drop_turns * 2
        if len(messages) <= drop_count:
            return messages
        
        truncated = messages[drop_count:]
        return self._ensure_format(truncated)
    
    def truncate_records_by_turns(
        self,
        records: List[MessageRecord],
        keep_turns: int,
    ) -> List[MessageRecord]:
        """
        按轮次截断消息记录
        
        Args:
            records: 消息记录列表
            keep_turns: 保留轮数
            
        Returns:
            截断后的消息记录列表
        """
        if not records:
            return records
        
        keep_count = keep_turns * 2
        if len(records) <= keep_count:
            return records
        
        return records[-keep_count:]
    
    def _ensure_format(
        self,
        messages: List[Message | dict],
    ) -> List[Message | dict]:
        """
        确保消息格式正确
        
        - 第一条消息必须是 user 或 system
        - 如果第一条是 assistant，则删除
        
        Args:
            messages: 消息列表
            
        Returns:
            格式正确的消息列表
        """
        if not messages:
            return messages
        
        while messages:
            first_msg = messages[0]
            if isinstance(first_msg, dict):
                role = first_msg.get("role", "")
            else:
                role = first_msg.role
            
            if role in ("user", "system"):
                break
            
            messages = messages[1:]
        
        return messages
