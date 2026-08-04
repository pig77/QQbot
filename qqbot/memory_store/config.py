from dataclasses import dataclass


@dataclass
class MemoryStoreConfig:
    """
    记忆存储配置

    Attributes:
        enabled: 是否启用长程记忆
        db_path: SQLite 数据库路径
        vector_db_path: 向量数据库路径（不含扩展名）
        search_top_k: 默认检索数量
        auto_save: 是否自动保存
        enable_group_user_distinction: 是否开启群聊细分用户（开启后记忆会关联具体发送者ID）
    """

    enabled: bool = True
    db_path: str = "data/vector_store/memory_store.db"
    vector_db_path: str = "data/vector_store/memory_vectors"
    search_top_k: int = 5
    auto_save: bool = True
    enable_group_user_distinction: bool = True
