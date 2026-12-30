# coding = utf8
"""
动态表管理器

负责创建和管理群聊消息的动态表。
每个群聊对应一个独立的表：group_messages_{group_id}
"""

import re
import sqlite3
from contextlib import contextmanager
from pathlib import Path

from .database import BaseDatabase


class DynamicTableManager(BaseDatabase):
    """
    动态表管理器

    负责创建和管理群聊消息的动态表。
    每个群聊对应一个独立的表：group_messages_{group_id}
    """

    GROUP_TABLE_TEMPLATE = """
        CREATE TABLE IF NOT EXISTS {table_name} (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id TEXT NOT NULL,
            group_id TEXT NOT NULL,
            user_id TEXT,
            sender_name TEXT,
            role TEXT NOT NULL,
            content TEXT NOT NULL,
            token_count INTEGER DEFAULT 0,
            persona_id INTEGER,
            is_important BOOLEAN DEFAULT 0,
            emotion_tag TEXT,
            created_at INTEGER,
            tool_history TEXT NOT NULL DEFAULT '',

            FOREIGN KEY (session_id) REFERENCES conversations(session_id) ON DELETE CASCADE
        );
    """
    GROUP_INDEX_TEMPLATE = """
        CREATE INDEX IF NOT EXISTS {index_name} ON {table_name}({column});
    """
    GROUP_ID_PATTERN = re.compile(r'^\d+$')

    def __init__(self, db_path: str = "data/memory.db"):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._existing_tables: set[str] = set()
        self._init_base_tables()

    @contextmanager
    def _get_connection(self):
        """获取数据库连接"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def _init_base_tables(self):
        """初始化基础表"""
        with self._get_connection() as conn:
            # 建表和补列使用同一事务，避免启动中断时只升级了部分群。
            conn.executescript("""
                BEGIN IMMEDIATE;
                CREATE TABLE IF NOT EXISTS personas (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL UNIQUE,
                    description TEXT,
                    file_path TEXT NOT NULL,
                    scope TEXT NOT NULL DEFAULT 'both',
                    created_at INTEGER,
                    updated_at INTEGER
                );
                
                CREATE TABLE IF NOT EXISTS conversations (
                    session_id TEXT PRIMARY KEY,
                    session_type TEXT NOT NULL,
                    group_id TEXT,
                    user_id TEXT,
                    persona_id INTEGER,
                    model_alias TEXT,
                    summary TEXT,
                    message_count INTEGER DEFAULT 0,
                    created_at INTEGER,
                    updated_at INTEGER,
                    
                    FOREIGN KEY (persona_id) REFERENCES personas(id) ON DELETE SET NULL
                );
                
                CREATE TABLE IF NOT EXISTS private_messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT NOT NULL,
                    user_id TEXT NOT NULL,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL,
                    token_count INTEGER DEFAULT 0,
                    persona_id INTEGER,
                    is_important BOOLEAN DEFAULT 0,
                    emotion_tag TEXT,
                    created_at INTEGER,
                    tool_history TEXT NOT NULL DEFAULT '',

                    FOREIGN KEY (session_id) REFERENCES conversations(session_id) ON DELETE CASCADE
                );
                
                CREATE INDEX IF NOT EXISTS idx_personas_name ON personas(name);
                CREATE INDEX IF NOT EXISTS idx_personas_scope ON personas(scope);
                CREATE INDEX IF NOT EXISTS idx_conversations_type ON conversations(session_type);
                CREATE INDEX IF NOT EXISTS idx_private_messages_session ON private_messages(session_id);
                CREATE INDEX IF NOT EXISTS idx_private_messages_user ON private_messages(user_id);
                CREATE INDEX IF NOT EXISTS idx_private_messages_created ON private_messages(created_at);
            """)

            self._load_existing_group_tables(conn)
            self._migrate_message_tables(conn)
            # 旧会话保留 NULL，重启后仍跟随默认模型，不把当时的默认值固化到库里。
            columns = {row["name"] for row in conn.execute("PRAGMA table_info(conversations)")}
            if "model_alias" not in columns:
                conn.execute("ALTER TABLE conversations ADD COLUMN model_alias TEXT")

    def _migrate_message_tables(self, conn: sqlite3.Connection) -> None:
        """启动时一次性补齐私聊和所有已有群表的列，旧消息没有工具记录，保持空字符串。"""
        for table_name in ("private_messages", *self._existing_tables):
            columns = {row["name"] for row in conn.execute(f"PRAGMA table_info({table_name})")}
            if "persona_id" not in columns:
                conn.execute(f"ALTER TABLE {table_name} ADD COLUMN persona_id INTEGER")
            if "tool_history" not in columns:
                conn.execute(f"ALTER TABLE {table_name} ADD COLUMN tool_history TEXT NOT NULL DEFAULT ''")

    def _load_existing_group_tables(self, conn):
        """加载已有群消息表到缓存"""
        cursor = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name GLOB 'group_messages_*'"
        )
        for row in cursor:
            # 迁移会直接引用表名，只处理实际的数字群号，跳过同前缀的备份等无关表。
            if self._validate_group_id(row["name"].removeprefix("group_messages_")):
                self._existing_tables.add(row["name"])

    def _validate_group_id(self, group_id: str) -> bool:
        """验证群ID格式"""
        return bool(self.GROUP_ID_PATTERN.fullmatch(group_id))

    def get_group_table_name(self, group_id: str) -> str:
        """生成群消息表名"""
        return f"group_messages_{group_id}"

    def ensure_group_table(self, group_id: str) -> str:
        """确保群消息表存在"""
        if not self._validate_group_id(group_id):
            raise ValueError(f"Invalid group_id: {group_id}")

        table_name = self.get_group_table_name(group_id)

        if table_name in self._existing_tables:
            return table_name

        with self._get_connection() as conn:
            conn.execute(self.GROUP_TABLE_TEMPLATE.format(table_name=table_name))

            conn.execute(
                self.GROUP_INDEX_TEMPLATE.format(
                    index_name=f"idx_{table_name}_session",
                    table_name=table_name,
                    column="session_id",
                )
            )
            conn.execute(
                self.GROUP_INDEX_TEMPLATE.format(
                    index_name=f"idx_{table_name}_created",
                    table_name=table_name,
                    column="created_at",
                )
            )
            conn.execute(
                self.GROUP_INDEX_TEMPLATE.format(
                    index_name=f"idx_{table_name}_user",
                    table_name=table_name,
                    column="user_id",
                )
            )
            conn.execute(
                self.GROUP_INDEX_TEMPLATE.format(
                    index_name=f"idx_{table_name}_persona",
                    table_name=table_name,
                    column="persona_id",
                )
            )

        self._existing_tables.add(table_name)
        print(f"[动态表] 创建群消息表: {table_name}")

        return table_name

    def table_exists(self, group_id: str) -> bool:
        """检查群消息表是否存在"""
        return self.get_group_table_name(group_id) in self._existing_tables

    def drop_group_table(self, group_id: str) -> bool:
        """删除群消息表"""
        if not self._validate_group_id(group_id):
            return False

        table_name = self.get_group_table_name(group_id)

        with self._get_connection() as conn:
            conn.execute(f"DROP TABLE IF EXISTS {table_name}")

        self._existing_tables.discard(table_name)
        return True

    def list_group_tables(self) -> list[str]:
        """列出所有群消息表名"""
        return list(self._existing_tables)

    def execute(
        self,
        sql: str,
        params: tuple = (),
        fetch_one: bool = False,
        fetch_all: bool = False,
    ):
        """执行SQL语句"""
        with self._get_connection() as conn:
            if fetch_one:
                return conn.execute(sql, params).fetchone()
            elif fetch_all:
                return conn.execute(sql, params).fetchall()
            else:
                conn.execute(sql, params)
                return None

    def close(self) -> None:
        """关闭数据库连接"""
        pass
