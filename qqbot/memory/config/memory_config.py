# coding = utf8
"""
记忆系统配置

统一管理记忆系统的所有配置项。
"""

from dataclasses import dataclass


@dataclass
class MemoryConfig:
    """记忆系统配置"""

    # ==================== Token 限制 ====================
    max_context_tokens: int = 0  # 最大 Token 数，0 表示自动获取
    max_tokens: int = 4000  # 兼容旧配置

    # ==================== 轮次限制 ====================
    max_context_turns: int = -1  # 最大轮数，-1 表示不限制
    keep_turns: int = 10  # 保留最新轮数
    compress_turns: int = 10  # 压缩对话轮次(每10轮对话就压缩老10轮对话)

    # ==================== 压缩策略 ====================
    compression_threshold: float = 0.82  # 压缩触发阈值（Token 使用率）
    compression_strategy: str = "hybrid"  # 压缩策略：truncate / summary / hybrid
    enable_summary: bool = True  # 是否启用摘要压缩

    # ==================== LLM 摘要配置 ====================
    # llm_summary_keep_recent: int = 6  # 保留最近 N 条消息
    # llm_summary_instruction: str = ""  # 摘要提示词

    compress_prompt: str = """
        【核心原则】
        1. 编年体叙事：仅记录发生的"新事件"或"新决策"，严禁原地踏步。
        2. 逻辑去重：如果历史摘要中已提到某信息，除非有变化，否则禁止再次提及。
        3. 破除循环：识别对话中的复读倾向，简述为"双方僵持于[某话题]"，不要记录重复的对话内容。
        4. 去除重复表达：不要保留重复的开场白、口头禅、语气词等。
        5. 保留关键事件推进：只记录有进展的内容，忽略重复的情绪表达。
        6. 使用第一人称描述。
        7. 使用文言文压缩
        8. 控制在 500 字以内。
        
        【特别注意】
        - 如果对话中多次出现相同的开场白，和结束语（如"哼！"），不要在摘要中重复记录
        - 如果对话中多次表达相同的情绪（如"守护"、"对不起"），只记录一次
        - 摘要应该体现对话的进展，而不是重复的内容
        
        请用简洁的话总结以下对话内容：{conversation}, 请生成更新后的完整摘要，确保剧情有推进感。"""

    compress_system_prompt: str = "你是一个精练的剧情史官。你的任务是将一段对话压缩为摘要"

    # ==================== 人设切换配置 ====================
    change_persona_prompt: str = (
        "【系统通知】当前人设已由 {old_persona} 切换为 {new_persona}。"
        "请立即停止 {old_persona} 的口癖、习惯和立场，完全代入 {new_persona} 的背景。"
        "如果接下来的对话中涉及之前的历史，请站在 {new_persona} 的视角重新审视。"
        "请站在 {new_persona} 的视角重新压缩上下文"
    )
    clean_persona_switch: bool = False  # 切换人设时是否清空摘要

    # ==================== 长期记忆配置 ====================
    long_term_memory_enabled: bool = True
    long_term_memory_max_count: int = 20

    # ==================== 多对话配置 ====================
    multi_conversation_enabled: bool = True
    conversation_state_path: str = "data/conversation_state.json"

    def get_max_tokens(self) -> int:
        """获取最大 Token 数"""
        if self.max_context_tokens > 0:
            return self.max_context_tokens
        return self.max_tokens

    def should_compress(self, current_tokens: int, max_tokens: int = None) -> bool:
        """判断是否需要压缩"""
        max_tokens = max_tokens or self.get_max_tokens()
        if max_tokens <= 0:
            return False
        usage_rate = current_tokens / max_tokens
        return usage_rate > self.compression_threshold
