# coding = utf8
"""
长期记忆模块

记录群聊中所有成员的对话，让机器人了解群聊上下文。
"""

from collections import defaultdict
from datetime import datetime
from typing import Optional, Dict, List


class LongTermMemory:
    """
    长期记忆管理器
    
    记录群聊中所有成员的对话，作为机器人的"背景知识"。
    当机器人被@时，这些背景知识会注入到 system_prompt 中。
    """

    def __init__(self, max_count: int = 100):
        """
        Args:
            max_count: 每个群最大记录条数
        """
        self.session_chats: Dict[str, List[str]] = defaultdict(list)
        self.max_count = max_count
    
    def record_message(
        self,
        session_id: str,
        sender_name: str,
        content: str,
        is_bot: bool = False,
    ) -> None:
        """
        记录一条群聊消息
        
        Args:
            session_id: 会话ID（group_xxx）
            sender_name: 发送者昵称
            content: 消息内容
            is_bot: 是否是机器人自己的消息
        """
        time_str = datetime.now().strftime("%H:%M:%S")
        
        if is_bot:
            record = f"[机器人/{time_str}]: {content}"
        else:
            record = f"[{sender_name}/{time_str}]: {content}"
        
        self.session_chats[session_id].append(record)
        
        if len(self.session_chats[session_id]) > self.max_count:
            self.session_chats[session_id].pop(0)
    
    def get_context(self, session_id: str) -> str:
        """
        获取群聊上下文
        
        Args:
            session_id: 会话ID
            
        Returns:
            格式化的群聊记录字符串
        """
        if session_id not in self.session_chats:
            return ""
        
        return "\n".join(self.session_chats[session_id])
    
    def clear(self, session_id: str) -> int:
        """
        清空指定会话的长期记忆
        
        Args:
            session_id: 会话ID
            
        Returns:
            清空的记录数
        """
        count = len(self.session_chats.get(session_id, []))
        if session_id in self.session_chats:
            del self.session_chats[session_id]
        return count
    
    def get_stats(self, session_id: str) -> dict:
        """
        获取统计信息
        
        Args:
            session_id: 会话ID
            
        Returns:
            统计信息字典
        """
        return {
            "session_id": session_id,
            "record_count": len(self.session_chats.get(session_id, [])),
            "max_count": self.max_count,
        }
    
    def get_all_sessions(self) -> List[str]:
        """获取所有会话ID"""
        return list(self.session_chats.keys())
    
    def get_total_records(self) -> int:
        """获取总记录数"""
        return sum(len(chats) for chats in self.session_chats.values())
