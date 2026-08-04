"""
记忆存储服务模块

实现按会话分表存储记忆元数据，每个会话独立的向量索引。
参考 DynamicTableManager 的设计模式。

架构设计:
- SQLite: 每个会话一张表 memories_{session_id}
- Faiss: 每个会话一个独立的向量索引文件 {session_id}.index

存储结构:
    data/vector_store/
    ├── memory_store.db           # SQLite 数据库
    │   ├── sessions              # 会话注册表
    │   ├── memories_{session_1}  # 会话1的记忆表
    │   ├── memories_{session_2}  # 会话2的记忆表
    │   └── ...
    └── memory_vectors/
        ├── {session_1}.index     # 会话1的向量索引
        ├── {session_2}.index     # 会话2的向量索引
        └── ...

使用示例:
    from qqbot.memory_store import MemoryStore, MemoryStoreConfig, MemoryType
    
    config = MemoryStoreConfig(enabled=True)
    store = MemoryStore(config, embedding_provider)
    await store.start()
    
    # 保存记忆
    await store.save(
        session_id="private_123456",
        memory_type=MemoryType.USER_INFO,
        content="用户喜欢猫",
        importance=70,
    )
    
    # 搜索记忆
    results = await store.search(
        session_id="private_123456",
        query="用户喜欢什么",
    )
"""

import asyncio
import json
import re
import sqlite3
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from typing import Optional, List, Dict

from .config import MemoryStoreConfig
from .entities import MemoryRecord, MemoryType, MemorySearchResult


class MemoryStore:
    """
    记忆存储服务
    
    按会话分表存储记忆元数据，每个会话独立的向量索引。
    支持异步保存，不阻塞正常交互。
    
    特性:
    - 每个会话独立的记忆表（memories_{session_id}）
    - 每个会话独立的向量索引文件
    - 异步保存，不阻塞主流程
    - 支持按类型、重要性过滤
    
    Attributes:
        config: 记忆存储配置
        embedding_provider: Embedding 提供者
    """
    
    # 记忆表模板：每个会话一张表
    MEMORY_TABLE_TEMPLATE = """
        CREATE TABLE IF NOT EXISTS {table_name} (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            memory_type TEXT NOT NULL,
            content TEXT NOT NULL,
            key_value TEXT,
            importance INTEGER DEFAULT 50,
            user_id TEXT,
            metadata TEXT,
            vector_id INTEGER,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """
    
    # 索引模板
    INDEX_TEMPLATES = [
        "CREATE INDEX IF NOT EXISTS {index_name} ON {table_name}(memory_type);",
        "CREATE INDEX IF NOT EXISTS {index_name} ON {table_name}(importance);",
        "CREATE INDEX IF NOT EXISTS {index_name} ON {table_name}(user_id);",
        "CREATE INDEX IF NOT EXISTS {index_name} ON {table_name}(created_at);",
    ]
    
    # 会话ID格式验证（只允许数字、字母、下划线、横线）
    SESSION_ID_PATTERN = re.compile(r'^[\w_-]+$')
    
    def __init__(
        self,
        config: MemoryStoreConfig,
        embedding_provider=None,
    ):
        """
        初始化记忆存储
        
        Args:
            config: 记忆存储配置
            embedding_provider: Embedding Provider 实例，用于创建向量索引
        """
        self.config = config
        self.embedding_provider = embedding_provider
        
        # 数据库路径
        self.db_path = Path(config.db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        
        # 向量索引目录
        self.vectors_dir = Path(config.vector_db_path)
        self.vectors_dir.mkdir(parents=True, exist_ok=True)
        
        # 已存在的表缓存
        self._existing_tables: set = set()
        
        # 会话向量索引缓存 {session_id: FaissVectorDB}
        self._vector_dbs: Dict = {}
        
        # 初始化基础表
        self._init_base_tables()
        
        # 异步保存队列
        self._save_queue: asyncio.Queue = asyncio.Queue()
        self._save_task: Optional[asyncio.Task] = None

    @contextmanager
    def _get_connection(self):
        """
        获取数据库连接的上下文管理器
        
        自动处理事务提交和回滚。
        
        Yields:
            sqlite3.Connection: 数据库连接对象
        """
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
        """
        初始化基础表
        
        创建会话注册表，用于记录所有会话的记忆表。
        """
        with self._get_connection() as conn:
            # 会话注册表：记录所有会话及其记忆表
            conn.execute("""
                CREATE TABLE IF NOT EXISTS sessions (
                    session_id TEXT PRIMARY KEY,
                    session_type TEXT NOT NULL DEFAULT 'unknown',
                    table_name TEXT NOT NULL,
                    vector_index_path TEXT NOT NULL,
                    memory_count INTEGER DEFAULT 0,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)
            
            # 加载已存在的表
            self._load_existing_tables(conn)

    def _load_existing_tables(self, conn):
        """
        从数据库加载已存在的记忆表到缓存
        
        Args:
            conn: 数据库连接
        """
        cursor = conn.execute("SELECT table_name FROM sessions")
        for row in cursor.fetchall():
            self._existing_tables.add(row[0])
        
        # 同时检查实际存在的表
        cursor = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name LIKE 'memories_%'"
        )
        for row in cursor.fetchall():
            self._existing_tables.add(row[0])

    def _validate_session_id(self, session_id: str) -> bool:
        """
        验证会话ID格式
        
        Args:
            session_id: 会话ID
            
        Returns:
            bool: 是否有效
        """
        return bool(self.SESSION_ID_PATTERN.match(session_id))

    def _get_table_name(self, session_id: str) -> str:
        """
        获取会话对应的表名
        
        Args:
            session_id: 会话ID
            
        Returns:
            str: 表名，格式为 memories_{session_id}
        """
        # 替换特殊字符为下划线
        safe_id = re.sub(r'[^\w]', '_', session_id)
        return f"memories_{safe_id}"

    def _get_vector_index_path(self, session_id: str) -> str:
        """
        获取会话对应的向量索引路径
        
        Args:
            session_id: 会话ID
            
        Returns:
            str: 向量索引文件路径（不含扩展名）
        """
        safe_id = re.sub(r'[^\w]', '_', session_id)
        return str(self.vectors_dir / safe_id)

    def ensure_session_table(self, session_id: str) -> str:
        """
        确保会话的记忆表存在
        
        如果表不存在则创建，同时创建索引。
        
        Args:
            session_id: 会话ID
            
        Returns:
            str: 表名
            
        Raises:
            ValueError: 会话ID格式无效
        """
        if not self._validate_session_id(session_id):
            raise ValueError(f"无效的会话ID格式: {session_id}")
        
        table_name = self._get_table_name(session_id)
        
        # 检查缓存
        if table_name in self._existing_tables:
            return table_name
        
        # 创建表
        with self._get_connection() as conn:
            conn.execute(self.MEMORY_TABLE_TEMPLATE.format(table_name=table_name))
            
            # 创建索引
            for i, template in enumerate(self.INDEX_TEMPLATES):
                index_name = f"idx_{table_name}_{i}"
                conn.execute(template.format(index_name=index_name, table_name=table_name))
            
            # 注册会话
            vector_path = self._get_vector_index_path(session_id)
            conn.execute("""
                INSERT OR REPLACE INTO sessions (session_id, table_name, vector_index_path, updated_at)
                VALUES (?, ?, ?, CURRENT_TIMESTAMP)
            """, (session_id, table_name, vector_path))
        
        self._existing_tables.add(table_name)
        print(f"[MemoryStore] 创建记忆表: {table_name}")
        
        return table_name

    async def _get_vector_db(self, session_id: str):
        """
        获取或创建会话的向量索引
        
        每个会话有独立的 Faiss 向量索引，首次访问时创建。
        
        Args:
            session_id: 会话ID
            
        Returns:
            FaissVectorDB: 向量数据库实例，如果 embedding_provider 未配置则返回 None
        """
        if not self.embedding_provider:
            return None
        
        if session_id in self._vector_dbs:
            return self._vector_dbs[session_id]
        
        # 创建新的向量索引
        from qqbot.vector_db import FaissVectorDB
        from qqbot.vector_db.config import VectorDBConfig
        
        vector_path = self._get_vector_index_path(session_id)
        
        vector_db = FaissVectorDB(
            config=VectorDBConfig(
                db_path=vector_path,
                dimension=self.embedding_provider.config.dimensions,
                auto_save=self.config.auto_save,
            ),
            embedding_provider=self.embedding_provider,
        )
        
        self._vector_dbs[session_id] = vector_db
        return vector_db

    async def start(self):
        """
        启动异步保存任务
        
        在后台运行保存工作协程，处理异步保存请求。
        """
        if self._save_task is None or self._save_task.done():
            self._save_task = asyncio.create_task(self._save_worker())

    async def stop(self):
        """
        停止异步保存任务
        
        等待所有待处理的保存请求完成。
        """
        if self._save_task and not self._save_task.done():
            await self._save_queue.put(None)
            await self._save_task

    async def _save_worker(self):
        """
        异步保存工作协程
        
        从队列中取出保存请求并执行，失败时打印错误日志。
        """
        while True:
            item = await self._save_queue.get()
            if item is None:
                break
            try:
                await self._do_save(**item)
            except Exception as e:
                print(f"[MemoryStore] 异步保存失败: {e}")

    async def _do_save(
        self,
        session_id: str,
        memory_type: MemoryType,
        content: str,
        key_value: Optional[dict],
        importance: int,
        user_id: str,
        metadata: Optional[dict],
    ) -> MemoryRecord:
        """
        执行实际的保存操作
        
        将记忆保存到会话对应的表中，同时插入向量索引。
        
        Args:
            session_id: 会话ID
            memory_type: 记忆类型
            content: 记忆内容
            key_value: 结构化键值对
            importance: 重要性分数（0-100）
            user_id: 关联用户ID
            metadata: 额外元数据
            
        Returns:
            MemoryRecord: 保存的记忆记录
        """
        now = datetime.now()
        
        # 确保表存在
        table_name = self.ensure_session_table(session_id)
        
        # 插入向量
        vector_id = None
        vector_db = await self._get_vector_db(session_id)
        if vector_db:
            vector_id = await vector_db.insert(text=content)
        
        # 序列化 JSON 字段
        key_value_json = json.dumps(key_value, ensure_ascii=False) if key_value else None
        metadata_json = json.dumps(metadata, ensure_ascii=False) if metadata else None
        
        # 插入数据库
        with self._get_connection() as conn:
            cursor = conn.execute(
                f"""
                INSERT INTO {table_name}
                (memory_type, content, key_value, importance, user_id, metadata, vector_id, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (memory_type.value, content, key_value_json, importance, user_id, metadata_json, vector_id, now, now),
            )
            record_id = cursor.lastrowid
            
            # 更新会话统计
            conn.execute("""
                UPDATE sessions SET memory_count = memory_count + 1, updated_at = CURRENT_TIMESTAMP
                WHERE session_id = ?
            """, (session_id,))
        
        return MemoryRecord(
            id=record_id,
            session_id=session_id,
            memory_type=memory_type,
            content=content,
            key_value=key_value,
            importance=importance,
            user_id=user_id,
            metadata=metadata or {},
            vector_id=vector_id,
            created_at=now,
            updated_at=now,
        )

    async def save(
        self,
        session_id: str,
        memory_type: MemoryType,
        content: str,
        key_value: Optional[dict] = None,
        importance: int = 50,
        user_id: str = "",
        metadata: Optional[dict] = None,
    ) -> None:
        """
        异步保存记忆（不阻塞调用方）
        
        将保存请求放入队列，由后台协程处理。
        适合在高频对话中使用，不会阻塞主流程。
        
        Args:
            session_id: 会话ID，用于隔离不同会话的记忆
            memory_type: 记忆类型（user_info/emotional/interaction/knowledge）
            content: 记忆内容，自然语言描述
            key_value: 结构化键值对，便于精确查询
            importance: 重要性分数（0-100），越高越重要
            user_id: 关联的用户ID，用于跨会话记忆用户
            metadata: 额外元数据
            
        Example:
            await memory_store.save(
                session_id="private_123456",
                memory_type=MemoryType.USER_INFO,
                content="用户小明喜欢猫，养了一只叫咪咪的橘猫",
                key_value={"name": "小明", "pet": "猫", "pet_name": "咪咪"},
                importance=70,
                user_id="123456",
            )
        """
        await self._save_queue.put({
            "session_id": session_id,
            "memory_type": memory_type,
            "content": content,
            "key_value": key_value,
            "importance": importance,
            "user_id": user_id,
            "metadata": metadata,
        })

    async def save_sync(
        self,
        session_id: str,
        memory_type: MemoryType,
        content: str,
        key_value: Optional[dict] = None,
        importance: int = 50,
        user_id: str = "",
        metadata: Optional[dict] = None,
    ) -> MemoryRecord:
        """
        同步保存记忆（等待保存完成）
        
        直接执行保存操作，返回保存的记录。
        适合需要立即获取记录 ID 的场景。
        
        Args:
            session_id: 会话ID
            memory_type: 记忆类型
            content: 记忆内容
            key_value: 结构化键值对
            importance: 重要性分数（0-100）
            user_id: 关联用户ID
            metadata: 额外元数据
            
        Returns:
            MemoryRecord: 保存的记忆记录，包含 ID 和时间戳
        """
        return await self._do_save(
            session_id=session_id,
            memory_type=memory_type,
            content=content,
            key_value=key_value,
            importance=importance,
            user_id=user_id,
            metadata=metadata,
        )

    async def search(
        self,
        session_id: str,
        query: str,
        top_k: int = 5,
        memory_type: Optional[MemoryType] = None,
        min_importance: int = 0,
    ) -> List[MemorySearchResult]:
        """
        搜索记忆
        
        在指定会话的记忆中进行向量相似度搜索。
        
        Args:
            session_id: 会话ID，只搜索该会话的记忆
            query: 查询文本，将进行向量相似度匹配
            top_k: 返回结果数量，默认5条
            memory_type: 过滤记忆类型（可选）
            min_importance: 最小重要性分数，默认不过滤
            
        Returns:
            List[MemorySearchResult]: 搜索结果列表，按相似度降序排列
            
        Example:
            results = await memory_store.search(
                session_id="private_123456",
                query="用户喜欢什么宠物",
                top_k=3,
            )
            for result in results:
                print(f"{result.record.content} (相似度: {result.score:.2f})")
        """
        vector_db = await self._get_vector_db(session_id)
        if not vector_db:
            return []
        
        # 向量搜索
        results = await vector_db.search(query, top_k=top_k * 2)
        
        table_name = self._get_table_name(session_id)
        search_results = []
        
        with self._get_connection() as conn:
            for result in results:
                # 根据 vector_id 查找元数据
                cursor = conn.execute(
                    f"SELECT * FROM {table_name} WHERE vector_id = ?",
                    (result.id,),
                )
                row = cursor.fetchone()
                if not row:
                    continue
                
                record = self._row_to_record(row, session_id)
                
                # 过滤条件
                if memory_type and record.memory_type != memory_type:
                    continue
                if record.importance < min_importance:
                    continue
                
                search_results.append(MemorySearchResult(record=record, score=result.score))
                
                if len(search_results) >= top_k:
                    break
        
        return search_results

    def get_by_session(
        self,
        session_id: str,
        memory_type: Optional[MemoryType] = None,
        limit: int = 20,
    ) -> List[MemoryRecord]:
        """
        获取会话的所有记忆
        
        按重要性和时间降序排列，返回指定数量的记忆。
        
        Args:
            session_id: 会话ID
            memory_type: 过滤记忆类型（可选）
            limit: 最大返回数量，默认20条
            
        Returns:
            List[MemoryRecord]: 记忆列表
            
        Example:
            # 获取会话的所有用户信息记忆
            memories = memory_store.get_by_session(
                session_id="private_123456",
                memory_type=MemoryType.USER_INFO,
                limit=10,
            )
        """
        table_name = self._get_table_name(session_id)
        
        if table_name not in self._existing_tables:
            return []
        
        with self._get_connection() as conn:
            if memory_type:
                cursor = conn.execute(
                    f"SELECT * FROM {table_name} WHERE memory_type = ? ORDER BY importance DESC, created_at DESC LIMIT ?",
                    (memory_type.value, limit),
                )
            else:
                cursor = conn.execute(
                    f"SELECT * FROM {table_name} ORDER BY importance DESC, created_at DESC LIMIT ?",
                    (limit,),
                )
            
            rows = cursor.fetchall()
        
        return [self._row_to_record(row, session_id) for row in rows]

    def get_by_user(
        self,
        user_id: str,
        limit: int = 20,
    ) -> List[MemoryRecord]:
        """
        获取用户的所有记忆（跨会话）
        
        搜索所有会话表中包含指定 user_id 的记忆。
        适合查找用户在不同会话中留下的信息。
        
        Args:
            user_id: 用户ID
            limit: 最大返回数量，默认20条
            
        Returns:
            List[MemoryRecord]: 记忆列表
            
        Note:
            此方法需要遍历所有会话表，性能较低，谨慎使用。
        """
        results = []
        
        with self._get_connection() as conn:
            for table_name in list(self._existing_tables):
                try:
                    cursor = conn.execute(
                        f"SELECT * FROM {table_name} WHERE user_id = ? ORDER BY importance DESC, created_at DESC LIMIT ?",
                        (user_id, limit),
                    )
                    rows = cursor.fetchall()
                    
                    # 从表名提取 session_id
                    session_id = table_name.replace("memories_", "")
                    for row in rows:
                        results.append(self._row_to_record(row, session_id))
                except Exception:
                    continue
                
                if len(results) >= limit:
                    break
        
        return results[:limit]

    def delete(self, session_id: str, memory_id: int) -> bool:
        """
        删除指定记忆
        
        Args:
            session_id: 会话ID
            memory_id: 记忆ID
            
        Returns:
            bool: 是否删除成功
        """
        table_name = self._get_table_name(session_id)
        
        if table_name not in self._existing_tables:
            return False
        
        with self._get_connection() as conn:
            cursor = conn.execute(f"DELETE FROM {table_name} WHERE id = ?", (memory_id,))
            deleted = cursor.rowcount > 0
            
            if deleted:
                conn.execute("""
                    UPDATE sessions SET memory_count = memory_count - 1, updated_at = CURRENT_TIMESTAMP
                    WHERE session_id = ?
                """, (session_id,))
        
        return deleted

    def clear_session(self, session_id: str) -> int:
        """
        清空会话的所有记忆
        
        删除会话表和向量索引文件。
        
        Args:
            session_id: 会话ID
            
        Returns:
            int: 删除的记忆数量
        """
        table_name = self._get_table_name(session_id)
        
        if table_name not in self._existing_tables:
            return 0
        
        with self._get_connection() as conn:
            # 获取记忆数量
            cursor = conn.execute(f"SELECT COUNT(*) FROM {table_name}")
            count = cursor.fetchone()[0]
            
            # 删除表
            conn.execute(f"DROP TABLE IF EXISTS {table_name}")
            
            # 删除会话记录
            conn.execute("DELETE FROM sessions WHERE session_id = ?", (session_id,))
        
        # 删除向量索引缓存
        if session_id in self._vector_dbs:
            del self._vector_dbs[session_id]
        
        # 删除向量索引文件
        vector_path = self._get_vector_index_path(session_id)
        index_file = Path(f"{vector_path}.index")
        if index_file.exists():
            index_file.unlink()
        
        self._existing_tables.discard(table_name)
        
        return count

    def _row_to_record(self, row, session_id: str) -> MemoryRecord:
        """
        将数据库行转换为 MemoryRecord 对象
        
        Args:
            row: 数据库行（sqlite3.Row 或 tuple）
            session_id: 会话ID
            
        Returns:
            MemoryRecord: 记忆记录对象
        """
        # 支持 Row 和 tuple 两种格式
        if hasattr(row, 'keys'):
            data = dict(row)
            return MemoryRecord(
                id=data.get('id', 0),
                session_id=session_id,
                memory_type=MemoryType(data.get('memory_type', 'user_info')),
                content=data.get('content', ''),
                key_value=json.loads(data['key_value']) if data.get('key_value') else None,
                importance=data.get('importance', 50),
                user_id=data.get('user_id', '') or "",
                metadata=json.loads(data['metadata']) if data.get('metadata') else {},
                vector_id=data.get('vector_id'),
                created_at=datetime.fromisoformat(data['created_at']) if data.get('created_at') else datetime.now(),
                updated_at=datetime.fromisoformat(data['updated_at']) if data.get('updated_at') else datetime.now(),
            )
        else:
            return MemoryRecord(
                id=row[0],
                session_id=session_id,
                memory_type=MemoryType(row[1]),
                content=row[2],
                key_value=json.loads(row[3]) if row[3] else None,
                importance=row[4],
                user_id=row[5] or "",
                metadata=json.loads(row[6]) if row[6] else {},
                vector_id=row[7],
                created_at=datetime.fromisoformat(row[8]) if row[8] else datetime.now(),
                updated_at=datetime.fromisoformat(row[9]) if row[9] else datetime.now(),
            )

    def get_stats(self, session_id: str) -> dict:
        """
        获取会话记忆统计信息
        
        Args:
            session_id: 会话ID
            
        Returns:
            dict: 统计信息，包含记忆数量、平均重要性等
        """
        table_name = self._get_table_name(session_id)
        
        if table_name not in self._existing_tables:
            return {
                "session_id": session_id,
                "total_count": 0,
                "avg_importance": 0,
            }
        
        with self._get_connection() as conn:
            cursor = conn.execute(
                f"SELECT COUNT(*), AVG(importance) FROM {table_name}"
            )
            row = cursor.fetchone()
        
        return {
            "session_id": session_id,
            "total_count": row[0] or 0,
            "avg_importance": row[1] or 0,
        }

    def list_sessions(self) -> List[str]:
        """
        列出所有有记忆的会话ID
        
        Returns:
            List[str]: 会话ID列表
        """
        with self._get_connection() as conn:
            cursor = conn.execute("SELECT session_id FROM sessions ORDER BY updated_at DESC")
            return [row[0] for row in cursor.fetchall()]
