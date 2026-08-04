# coding = utf8
"""
压缩器基类

定义压缩器的标准接口。
"""

import abc
from typing import List, Optional

from qqbot.memory.entities import MessageRecord, CompressionResult


class BaseCompressor(abc.ABC):
    """压缩器抽象基类"""
    
    @abc.abstractmethod
    async def compress(
        self,
        messages: List[MessageRecord],
        target_tokens: int,
        summary: str = None,
        switch_prompt: str = None,
    ) -> CompressionResult:
        """
        压缩消息
        
        Args:
            messages: 待压缩的消息列表
            target_tokens: 目标 Token 数
            summary: 历史摘要
            switch_prompt: 切换人设时的额外提示
            
        Returns:
            压缩结果
        """
        ...
    
    def should_compress(
        self,
        messages: List[MessageRecord],
        current_tokens: int,
        max_tokens: int,
        threshold: float = 0.82,
    ) -> bool:
        """
        判断是否需要压缩
        
        Args:
            messages: 消息列表
            current_tokens: 当前 Token 数
            max_tokens: 最大 Token 数
            threshold: 压缩阈值
            
        Returns:
            是否需要压缩
        """
        if max_tokens <= 0:
            return False
        usage_rate = current_tokens / max_tokens
        return usage_rate > threshold
