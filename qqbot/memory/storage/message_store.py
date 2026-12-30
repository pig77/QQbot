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
from typing import List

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
        tool_history: str = "",
    ) -> MessageRecord:
        """添加私聊消息，工具记录随助手回复一起保存，不额外占用消息条数。"""
        now = int(time.time())

        with self._get_connection() as conn:
            cursor = conn.execute(
                """INSERT INTO private_messages
                   (session_id, user_id, role, content, token_count, persona_id,
                    is_important, emotion_tag, created_at, tool_history)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    session_id,
                    user_id,
                    role,
                    content,
                    token_count,
                    persona_id,
                    is_important,
                    emotion_tag,
                    now,
                    tool_history,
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
            user_id=user_id,
            persona_id=persona_id,
            is_important=is_important,
            emotion_tag=emotion_tag or "",
            created_at=now,
            tool_history=tool_history,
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
        tool_history: str = "",
    ) -> MessageRecord:
        """将群聊消息及本轮工具记录写入对应群的消息表。"""
        table_name = self.table_manager.ensure_group_table(group_id)
        now = int(time.time())

        with self._get_connection() as conn:
            cursor = conn.execute(
                f"""INSERT INTO {table_name}
                   (session_id, group_id, user_id, sender_name, role, content, token_count,
                    persona_id, is_important, emotion_tag, created_at, tool_history)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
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
                    tool_history,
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
            tool_history=tool_history,
        )

    def get_private_messages(
        self,
        session_id: str,
        limit: int,
        persona_id: int = None,
    ) -> List[MessageRecord]:
        """私聊只能读取指定会话的消息。"""
        if not session_id:
            return []
        return self._query_messages("private_messages", session_id, limit, persona_id)

    def get_group_messages(
        self,
        group_id: str,
        session_id: str = None,
        limit: int = None,
        persona_id: int = None,
    ) -> List[MessageRecord]:
        """读取指定群的消息，可按会话和人设进一步筛选。"""
        if not self.table_manager.table_exists(group_id):
            return []
        table_name = self.table_manager.get_group_table_name(group_id)
        return self._query_messages(table_name, session_id or None, limit, persona_id)

    def _query_messages(
        self,
        table_name: str,
        session_id: str | None,
        limit: int | None,
        persona_id: int | None,
    ) -> List[MessageRecord]:
        """表名来自固定私聊表或已验证的群表，筛选值一律通过参数传入。"""
        conditions = []
        params = []
        if session_id is not None:
            conditions.append("session_id = ?")
            params.append(session_id)
        if persona_id is not None:
            conditions.append("persona_id = ?")
            params.append(persona_id)

        # 先倒序取最近的消息，再按原始顺序回放。工具记录与助手回复始终在同一行。
        where = " WHERE " + " AND ".join(conditions) if conditions else ""
        params.append(limit or self.config.keep_turns * 2)
        with self._get_connection() as conn:
            rows = conn.execute(
                f"SELECT * FROM {table_name}{where} ORDER BY id DESC LIMIT ?", params
            ).fetchall()
        return [MessageRecord.from_row(row) for row in reversed(rows)]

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
