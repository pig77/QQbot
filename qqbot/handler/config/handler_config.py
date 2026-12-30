# coding = utf8
"""
Handler 配置

消息处理器的配置项。
"""

from dataclasses import dataclass, field


@dataclass
class HandlerConfig:
    """
    Handler 配置

    包含消息处理相关的所有配置项。
    """

    # ==================== 白名单配置 ====================
    # 是否启用白名单
    enable_whitelist: bool = False
    # 开启后，私聊只看用户 ID，群聊只看群号。某一项为空时拒绝该类会话。
    user_whitelist: list[str] = field(default_factory=list)
    group_whitelist: list[str] = field(default_factory=list)

    # ==================== 限流配置 ====================
    # 限流次数（在限流时间窗口内最大请求数）
    rate_limit_count: int = 10
    # 限流时间窗口（秒）
    rate_limit_time: int = 60
    # 限流策略：stall（等待）或 discard（丢弃）
    rate_limit_strategy: str = "stall"

    # ==================== 回复配置 ====================
    # 是否 @ 回复
    reply_with_mention: bool = False
    # 回复前缀
    reply_prefix: str = ""

    # ==================== 内容安全配置 ====================
    # 是否启用内容安全检查
    enable_content_safety: bool = False
    # 敏感词列表
    content_safety_keywords: list[str] = field(default_factory=list)

    # ==================== 调试配置 ====================
    # 调试模式
    debug_mode: bool = False

    # ==================== 命令配置 ====================
    # 命令前缀
    command_prefixes: list[str] = field(default_factory=lambda: ["/"])

    # ==================== 分段输出配置 ====================
    # 是否启用分段输出（模拟真人打字效果）
    # True: 按句子分段发送消息
    # False: 一次性发送完整消息（默认）
    segmented_output: bool = False

    # 分段延迟时间（秒）
    # 每段消息之间的等待时间，建议 1-3 秒
    segment_delay: float = 1

    # 分段分隔符
    # 按这些符号分割句子，例如 "。？！~…" 表示按句号、问号等分段
    segment_separators: str = "。？！~…\n"
