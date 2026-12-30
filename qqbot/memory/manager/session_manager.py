# coding = utf8
"""
会话管理器

统一管理群聊和私聊会话的生命周期。
"""

import time
from typing import Optional

from qqbot.memory.compressor import HybridCompressor
from qqbot.memory.config import MemoryConfig
from qqbot.memory.counter import TokenCounter
from qqbot.memory.entities import Conversation


class SessionManager:
    """
    会话管理器

    统一管理群聊和私聊会话的生命周期。

    负责：
    1. 创建/获取会话
    2. 加载历史消息
    3. 切换人设
    4. 更新摘要
    5. 清空会话
    """

    def __init__(
        self,
        table_manager,
        persona_manager,
        message_store,
        config: MemoryConfig = None,
        llm_provider=None,
    ):
        self.table_manager = table_manager
        self.persona_manager = persona_manager
        self.message_store = message_store

        self.config = config or MemoryConfig()
        self.token_counter = TokenCounter()
        self.compressor = HybridCompressor(
            llm_provider=llm_provider,
            enable_summary=self.config.enable_summary,
            config=self.config,
        )

    def get_or_create_group_session(
        self,
        group_id: str,
        user_id: str = None,
    ) -> Conversation:
        """获取或创建群聊会话"""
        session_id = f"group_{group_id}"

        conv = self._get_conversation(session_id)
        if conv:
            return conv

        persona = self.persona_manager.get_group_persona(session_id)
        system_prompt = persona.get_system_prompt() if persona else ""

        now = int(time.time())

        self.table_manager.execute(
            """INSERT INTO conversations 
               (session_id, session_type, group_id, user_id, persona_id, created_at, updated_at)
               VALUES (?, 'group', ?, ?, ?, ?, ?)""",
            (session_id, group_id, user_id, persona.id if persona else None, now, now),
        )

        return Conversation(
            session_id=session_id,
            session_type="group",
            group_id=group_id,
            user_id=user_id or "",
            persona_id=persona.id if persona else None,
            system_prompt=system_prompt,
            created_at=now,
            updated_at=now,
        )

    def get_or_create_private_session(
        self,
        user_id: str,
    ) -> Conversation:
        """获取或创建私聊会话"""
        session_id = f"private_{user_id}"

        conv = self._get_conversation(session_id)
        if conv:
            return conv

        persona = self.persona_manager.get_private_persona(session_id)
        system_prompt = persona.get_system_prompt() if persona else ""

        now = int(time.time())

        self.table_manager.execute(
            """INSERT INTO conversations 
               (session_id, session_type, group_id, user_id, persona_id, created_at, updated_at)
               VALUES (?, 'private', NULL, ?, ?, ?, ?)""",
            (session_id, user_id, persona.id if persona else None, now, now),
        )

        return Conversation(
            session_id=session_id,
            session_type="private",
            user_id=user_id,
            persona_id=persona.id if persona else None,
            system_prompt=system_prompt,
            created_at=now,
            updated_at=now,
        )

    def _get_conversation(self, session_id: str) -> Optional[Conversation]:
        """从数据库获取会话"""
        row = self.table_manager.execute(
            "SELECT * FROM conversations WHERE session_id = ?",
            (session_id,),
            fetch_one=True,
        )

        if not row:
            return None

        persona_id = row["persona_id"]

        if persona_id:
            persona = self.persona_manager.get_persona_by_id(persona_id)
        else:
            if row["session_type"] == "group":
                persona = self.persona_manager.get_group_persona(row["group_id"])
            else:
                persona = self.persona_manager.get_private_persona(row["user_id"])

        system_prompt = persona.get_system_prompt() if persona else ""
        summary = row["summary"]

        conv = Conversation(
            session_id=row["session_id"],
            session_type=row["session_type"],
            group_id=row["group_id"] or "",
            user_id=row["user_id"] or "",
            model_alias=row["model_alias"],
            persona_id=persona_id,
            system_prompt=system_prompt,
            summary=(
                f"先将历史消息翻译为白话再结合新的消息回答，这是历史消息：{summary}\n回答请使用现代白话"
                if summary
                else "没有历史消息"
            ),
            message_count=row["message_count"],
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )

        return conv

    def set_model_alias(self, session_id: str, alias: str | None) -> None:
        """只更新已创建的当前会话。传入 None 恢复跟随启动配置，不影响人设和历史。"""
        self.table_manager.execute(
            "UPDATE conversations SET model_alias = ?, updated_at = ? WHERE session_id = ?",
            (alias, int(time.time()), session_id),
        )

    def load_messages(
        self,
        conv: Conversation,
        limit: int = None,
        is_compress: bool = False,
    ) -> Conversation:
        """加载会话的历史消息"""
        limit = limit or self.config.keep_turns * 2

        if is_compress:
            limit = self.config.compress_turns * 2 * 2

        persona_id = conv.persona_id

        if conv.session_type == "group":
            conv.messages = self.message_store.get_group_messages(
                group_id=conv.group_id,
                session_id=conv.session_id,
                limit=limit,
                persona_id=persona_id,
            )
        else:
            conv.messages = self.message_store.get_private_messages(
                session_id=conv.session_id,
                limit=limit,
                persona_id=persona_id,
            )

        return conv

    async def switch_persona(
        self,
        session_id: str,
        persona_name: str,
    ) -> bool:
        """切换会话的人设"""
        new_persona = self.persona_manager.get_persona(persona_name)
        if not new_persona:
            return False

        conv = self._get_conversation(session_id)
        if not conv:
            return False

        old_persona_name = "默认人设"
        if conv.persona_id:
            old_persona = self.persona_manager.get_persona_by_id(conv.persona_id)
            if old_persona:
                old_persona_name = old_persona.name

        success = self.persona_manager.set_persona(session_id, persona_name)
        if not success:
            return False

        now = int(time.time())

        if self.config.clean_persona_switch:
            self.table_manager.execute(
                "UPDATE conversations SET summary = '', message_count = 0, updated_at = ? WHERE session_id = ?",
                (now, session_id),
            )
        else:
            has_summary = bool(conv.summary and conv.summary != "没有历史消息")

            if has_summary and self.config.enable_summary:
                conv = self.load_messages(conv, limit=self.config.keep_turns * 2)
                if conv.messages:
                    switch_prompt = self.config.change_persona_prompt.format(
                        old_persona=old_persona_name,
                        new_persona=new_persona.name,
                    )
                    result = await self.compressor.compress(
                        conv.messages,
                        target_tokens=1000,
                        summary=conv.summary,
                        switch_prompt=switch_prompt,
                    )
                    if result.summary:
                        self.update_summary(session_id, result.summary)

            self.table_manager.execute(
                "UPDATE conversations SET message_count = 0, updated_at = ? WHERE session_id = ?",
                (now, session_id),
            )

        return True

    def update_summary(self, session_id: str, summary: str):
        """更新对话摘要"""
        now = int(time.time())
        self.table_manager.execute(
            "UPDATE conversations SET summary = ?, updated_at = ? WHERE session_id = ?",
            (summary, now, session_id),
        )

    def clear_session(self, session_id: str) -> bool:
        """清空会话"""
        conv = self._get_conversation(session_id)
        if not conv:
            return False

        if conv.session_type == "group":
            self.message_store.delete_messages([], group_id=conv.group_id)
        else:
            self.message_store.delete_messages([])

        now = int(time.time())
        self.table_manager.execute(
            "UPDATE conversations SET summary = '', message_count = 0, updated_at = ? WHERE session_id = ?",
            (now, session_id),
        )

        return True

    def get_session_id(self, session_type: str, target_id: str) -> str:
        """生成会话ID"""
        if session_type == "group":
            return f"group_{target_id}"
        else:
            return f"private_{target_id}"

    async def check_and_compress(self, conv: Conversation) -> Conversation:
        """检查并压缩消息"""
        keep_turns = self.config.compress_turns
        message_count = conv.message_count
        trigger_point = keep_turns * 2 * 2

        if message_count < trigger_point:
            return conv

        messages_since_trigger = message_count - trigger_point
        if messages_since_trigger % (keep_turns * 2) != 0:
            return conv

        compress_count = keep_turns * 2
        messages_to_compress = conv.messages[:compress_count]

        if not messages_to_compress:
            return conv

        target_tokens = self.token_counter.count_messages([{"content": m.content} for m in messages_to_compress])

        conv_result = await self.compressor.compress(
            messages_to_compress,
            target_tokens,
            summary=conv.summary,
        )

        if conv_result.summary:
            self.update_summary(conv.session_id, conv_result.summary)
            print(f"[压缩] 生成摘要，当前消息数: {message_count}")

        return conv
