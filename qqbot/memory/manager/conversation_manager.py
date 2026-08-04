# coding = utf8
"""
多对话管理器

支持一个会话（群/私聊）拥有多个对话，可以切换对话。
"""

import json
import time
import uuid
from dataclasses import asdict
from pathlib import Path
from typing import Optional, List

from qqbot.memory.entities import ConversationInfo, SessionState


class ConversationManager:
    """
    多对话管理器
    
    管理会话与对话的关系：
    - 一个会话可以有多个对话
    - 每个会话有一个当前激活的对话
    - 支持创建、切换、删除对话
    """
    
    def __init__(self, storage_path: str = "data/conversation_state.json"):
        """
        Args:
            storage_path: 状态存储路径
        """
        self.storage_path = Path(storage_path)
        self.storage_path.parent.mkdir(parents=True, exist_ok=True)
        
        self.session_states: dict[str, SessionState] = {}
        
        self._load_state()
    
    def _load_state(self):
        """加载状态"""
        if self.storage_path.exists():
            try:
                with open(self.storage_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    for session_id, state_data in data.items():
                        self.session_states[session_id] = SessionState.from_dict(state_data)
                print(f"[对话管理] 已加载 {len(self.session_states)} 个会话状态")
            except Exception as e:
                print(f"[对话管理] 加载状态失败: {e}")
    
    def _save_state(self):
        """保存状态"""
        try:
            data = {}
            for session_id, state in self.session_states.items():
                data[session_id] = state.to_dict()
            with open(self.storage_path, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"[对话管理] 保存状态失败: {e}")
    
    def get_current_conversation_id(self, session_id: str) -> Optional[str]:
        """获取会话当前的对话ID"""
        state = self.session_states.get(session_id)
        if state:
            return state.current
        return None
    
    def new_conversation(self, session_id: str, title: str = None) -> str:
        """创建新对话并切换"""
        conv_info = ConversationInfo(
            id=str(uuid.uuid4()),
            title=title,
        )
        
        if session_id not in self.session_states:
            self.session_states[session_id] = SessionState()
        
        state = self.session_states[session_id]
        state.conversations.append(asdict(conv_info))
        state.current = conv_info.id
        
        self._save_state()
        print(f"[对话管理] 创建新对话: {conv_info.id[:8]}... (会话: {session_id})")
        return conv_info.id
    
    def switch_conversation(self, session_id: str, conversation_id: str) -> bool:
        """切换会话的对话"""
        state = self.session_states.get(session_id)
        if not state:
            print(f"[对话管理] 会话不存在: {session_id}")
            return False
        
        for conv in state.conversations:
            if conv["id"] == conversation_id:
                state.current = conversation_id
                self._save_state()
                print(f"[对话管理] 切换到对话: {conversation_id[:8]}...")
                return True
        
        print(f"[对话管理] 对话不存在: {conversation_id[:8]}...")
        return False
    
    def delete_conversation(self, session_id: str, conversation_id: str = None) -> bool:
        """删除对话"""
        state = self.session_states.get(session_id)
        if not state:
            return False
        
        target_id = conversation_id or state.current
        if not target_id:
            return False
        
        original_count = len(state.conversations)
        state.conversations = [c for c in state.conversations if c["id"] != target_id]
        
        if len(state.conversations) == original_count:
            return False
        
        if state.current == target_id:
            if state.conversations:
                state.current = state.conversations[0]["id"]
            else:
                state.current = ""
        
        self._save_state()
        print(f"[对话管理] 删除对话: {target_id[:8]}...")
        return True
    
    def list_conversations(self, session_id: str) -> List[dict]:
        """列出会话的所有对话"""
        state = self.session_states.get(session_id)
        if not state:
            return []
        return state.conversations.copy()
    
    def get_conversation_info(self, session_id: str, conversation_id: str) -> Optional[dict]:
        """获取对话信息"""
        state = self.session_states.get(session_id)
        if not state:
            return None
        
        for conv in state.conversations:
            if conv["id"] == conversation_id:
                return conv.copy()
        return None
    
    def update_conversation_title(self, session_id: str, conversation_id: str, title: str) -> bool:
        """更新对话标题"""
        state = self.session_states.get(session_id)
        if not state:
            return False
        
        for conv in state.conversations:
            if conv["id"] == conversation_id:
                conv["title"] = title
                self._save_state()
                return True
        return False
    
    def get_stats(self, session_id: str = None) -> dict:
        """获取统计信息"""
        if session_id:
            state = self.session_states.get(session_id)
            if state:
                return {
                    "session_id": session_id,
                    "conversation_count": len(state.conversations),
                    "current_conversation": state.current[:8] + "..." if state.current else None,
                }
            return {"session_id": session_id, "conversation_count": 0, "current_conversation": None}
        
        total_conversations = sum(len(s.conversations) for s in self.session_states.values())
        return {
            "session_count": len(self.session_states),
            "total_conversations": total_conversations,
        }
