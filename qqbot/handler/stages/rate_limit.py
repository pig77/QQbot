# coding = utf8
"""
限流检查阶段

使用 Fixed Window 算法限制请求频率。
"""

import asyncio
from collections import defaultdict, deque
from collections.abc import AsyncGenerator
from datetime import datetime, timedelta
from typing import TYPE_CHECKING

from qqbot.handler.pipeline.stage import Stage

if TYPE_CHECKING:
    from qqbot.handler.pipeline.context import PipelineContext
    from qqbot.handler.event.message_event import QqMessageEvent


class RateLimitStage(Stage):
    """
    限流检查阶段
    
    使用 Fixed Window 算法限制请求频率。
    支持两种策略：
    - stall: 等待到下一个窗口
    - discard: 直接丢弃请求
    """
    
    def __init__(self) -> None:
        self.event_timestamps: defaultdict[str, deque] = defaultdict(deque)
        self.locks: defaultdict[str, asyncio.Lock] = defaultdict(asyncio.Lock)
    
    async def initialize(self, ctx: "PipelineContext") -> None:
        """初始化"""
        self.ctx = ctx
        self.rate_limit_count = ctx.config.rate_limit_count
        self.rate_limit_time = timedelta(seconds=ctx.config.rate_limit_time)
        self.strategy = ctx.config.rate_limit_strategy
    
    async def process(
        self,
        event: "QqMessageEvent",
    ) -> None | AsyncGenerator[None, None]:
        """处理事件"""
        session_id = event.session_id
        now = datetime.now()
        
        async with self.locks[session_id]:
            timestamps = self.event_timestamps[session_id]
            self._remove_expired(timestamps, now)
            
            # 未超过限制，通过
            if len(timestamps) < self.rate_limit_count:
                timestamps.append(now)
                yield
                return
            
            # 触发限流
            if self.strategy == "discard":
                if self.ctx.config.debug_mode:
                    print(f"[RateLimit] 丢弃请求: {session_id}")
                event.stop_event()
                return
            
            # stall 策略：等待到下一个窗口
            wait_time = (timestamps[0] + self.rate_limit_time - now).total_seconds() + 0.3
            if self.ctx.config.debug_mode:
                print(f"[RateLimit] 等待 {wait_time:.1f}s: {session_id}")
            await asyncio.sleep(wait_time)
            timestamps.append(datetime.now())
            yield
    
    def _remove_expired(self, timestamps: deque, now: datetime) -> None:
        """移除过期的记录"""
        threshold = now - self.rate_limit_time
        while timestamps and timestamps[0] < threshold:
            timestamps.popleft()
