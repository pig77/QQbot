"""
记忆存储模块

提供按会话分表的记忆存储服务，支持向量相似度搜索。

主要组件:
- MemoryStoreConfig: 记忆存储配置
- MemoryRecord: 记忆记录实体
- MemoryType: 记忆类型枚举
- MemorySearchResult: 搜索结果实体
- MemoryStore: 记忆存储服务

架构设计:
- SQLite: 每个会话一张表 memories_{session_id}
- Faiss: 每个会话一个独立的向量索引文件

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

from .config import MemoryStoreConfig
from .entities import MemoryRecord, MemoryType, MemorySearchResult
from .store import MemoryStore

__all__ = [
    "MemoryStoreConfig",
    "MemoryRecord",
    "MemoryType",
    "MemorySearchResult",
    "MemoryStore",
]
