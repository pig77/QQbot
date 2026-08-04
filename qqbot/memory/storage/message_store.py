# coding = utf8
"""
消息存储器

负责：
1. 私聊消息存储到 private_messages 表
2. 群聊消息存储到动态表 group_messages_{group_id}
"""

import sqlite3
import time
from contextlib import contextmanager
from typing import List, Optional

from qqbot.memory.config import MemoryConfig
from qqbot.memory.entities import MessageRecord

from .dynamic_table import DynamicTableManager


class MessageStore:
    """
    消息存储器

    负责：
    1. 私聊消息存储到 private_messages 表
    2. 群聊消息存储到动态表 group_messages_{group_id}
    """

    def __init__(self, table_manager: DynamicTableManager):
        self.table_manager = table_manager
        self.config = MemoryConfig()

    @contextmanager
    def _get_connection(self):
        """获取数据库连接"""
        conn = sqlite3.connect(self.table_manager.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def add_private_message(
        self,
        session_id: str,
        user_id: str,
        role: str,
        content: str,
        token_count: int = 0,
        persona_id: int = None,
        is_important: bool = False,
        emotion_tag: str = None,
    ) -> MessageRecord:
        """添加私聊消息"""
        now = int(time.time())

        with self._get_connection() as conn:
            cursor = conn.execute(
                """INSERT INTO private_messages 
                   (session_id, user_id, role, content, token_count, persona_id, is_important, emotion_tag, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (session_id, user_id, role, content, token_count, persona_id, is_important, emotion_tag, now),
            )

            msg_id = cursor.lastrowid

            conn.execute(
                "UPDATE conversations SET message_count = message_count + 1, updated_at = ? WHERE session_id = ?",
                (now, session_id),
            )

        return MessageRecord(
            id=msg_id,
            session_id=session_id,
            role=role,
            content=content,
            token_count=token_count,
            user_id=user_id,
            persona_id=persona_id,
            is_important=is_important,
            emotion_tag=emotion_tag or "",
            created_at=now,
        )

    def add_group_message(
        self,
        session_id: str,
        group_id: str,
        role: str,
        content: str,
        user_id: str = None,
        sender_name: str = None,
        token_count: int = 0,
        persona_id: int = None,
        is_important: bool = False,
        emotion_tag: str = None,
    ) -> MessageRecord:
        """添加群聊消息"""
        table_name = self.table_manager.ensure_group_table(group_id)
        now = int(time.time())

        with self._get_connection() as conn:
            cursor = conn.execute(
                f"""INSERT INTO {table_name} 
                   (session_id, group_id, user_id, sender_name, role, content, token_count, persona_id, is_important, emotion_tag, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    session_id,
                    group_id,
                    user_id,
                    sender_name,
                    role,
                    content,
                    token_count,
                    persona_id,
                    is_important,
                    emotion_tag,
                    now,
                ),
            )

            msg_id = cursor.lastrowid

            conn.execute(
                "UPDATE conversations SET message_count = message_count + 1, updated_at = ? WHERE session_id = ?",
                (now, session_id),
            )

        return MessageRecord(
            id=msg_id,
            session_id=session_id,
            role=role,
            content=content,
            token_count=token_count,
            user_id=user_id or "",
            sender_name=sender_name or "",
            group_id=group_id,
            persona_id=persona_id,
            is_important=is_important,
            emotion_tag=emotion_tag or "",
            created_at=now,
        )

    def get_private_messages(
        self,
        session_id: str,
        limit: int,
        persona_id: int = None,
    ) -> List[MessageRecord]:
        """获取私聊消息列表"""
        limit = limit or self.config.keep_turns * 2
        with self._get_connection() as conn:
            if persona_id is not None:
                rows = conn.execute(
                    """SELECT id, session_id, role, content, token_count, user_id, 
                              persona_id, is_important, emotion_tag, created_at
                       FROM private_messages 
                       WHERE session_id = ? AND persona_id = ?
                       ORDER BY id DESC LIMIT ?""",
                    (session_id, persona_id, limit),
                ).fetchall()
            else:
                rows = conn.execute(
                    """SELECT id, session_id, role, content, token_count, user_id, 
                              persona_id, is_important, emotion_tag, created_at
                       FROM private_messages 
                       WHERE session_id = ?
                       ORDER BY id DESC LIMIT ?""",
                    (session_id, limit),
                ).fetchall()

            return [MessageRecord.from_row(tuple(r)) for r in reversed(rows)]

    def get_group_messages(
        self,
        group_id: str,
        session_id: str = None,
        limit: int = None,
        persona_id: int = None,
    ) -> List[MessageRecord]:
        """获取群聊消息列表"""
        if not self.table_manager.table_exists(group_id):
            return []

        limit = limit or self.config.keep_turns * 2
        table_name = self.table_manager.get_group_table_name(group_id)

        with self._get_connection() as conn:
            if session_id and persona_id is not None:
                rows = conn.execute(
                    f"""SELECT id, session_id, role, content, token_count, user_id, 
                              sender_name, persona_id, is_important, emotion_tag, created_at
                       FROM {table_name} 
                       WHERE session_id = ? AND persona_id = ?
                       ORDER BY id DESC LIMIT ?""",
                    (session_id, persona_id, limit),
                ).fetchall()
            elif session_id:
                rows = conn.execute(
                    f"""SELECT id, session_id, role, content, token_count, user_id, 
                              sender_name, persona_id, is_important, emotion_tag, created_at
                       FROM {table_name} 
                       WHERE session_id = ?
                       ORDER BY id DESC LIMIT ?""",
                    (session_id, limit),
                ).fetchall()
            elif persona_id is not None:
                rows = conn.execute(
                    f"""SELECT id, session_id, role, content, token_count, user_id, 
                              sender_name, persona_id, is_important, emotion_tag, created_at
                       FROM {table_name} 
                       WHERE persona_id = ?
                       ORDER BY id DESC LIMIT ?""",
                    (persona_id, limit),
                ).fetchall()
            else:
                rows = conn.execute(
                    f"""SELECT id, session_id, role, content, token_count, user_id, 
                              sender_name, persona_id, is_important, emotion_tag, created_at
                       FROM {table_name} 
                       ORDER BY id DESC LIMIT ?""",
                    (limit,),
                ).fetchall()

            return [MessageRecord.from_row(tuple(r), group_id) for r in reversed(rows)]

    def delete_messages(
        self,
        message_ids: List[int],
        group_id: str = None,
    ) -> int:
        """删除消息"""
        if not message_ids:
            return 0

        if group_id:
            table_name = self.table_manager.get_group_table_name(group_id)
            with self._get_connection() as conn:
                placeholders = ",".join("?" * len(message_ids))
                cursor = conn.execute(f"DELETE FROM {table_name} WHERE id IN ({placeholders})", message_ids)
                return cursor.rowcount
        else:
            with self._get_connection() as conn:
                placeholders = ",".join("?" * len(message_ids))
                cursor = conn.execute(f"DELETE FROM private_messages WHERE id IN ({placeholders})", message_ids)
                return cursor.rowcount

    def get_message_count(self, session_id: str, group_id: str = None) -> int:
        """获取消息数量"""
        if group_id:
            if not self.table_manager.table_exists(group_id):
                return 0
            table_name = self.table_manager.get_group_table_name(group_id)
            with self._get_connection() as conn:
                row = conn.execute(
                    f"SELECT COUNT(*) as count FROM {table_name} WHERE session_id = ?",
                    (session_id,),
                ).fetchone()
                return row["count"]
        else:
            with self._get_connection() as conn:
                row = conn.execute(
                    "SELECT COUNT(*) as count FROM private_messages WHERE session_id = ?",
                    (session_id,),
                ).fetchone()
                return row["count"]
