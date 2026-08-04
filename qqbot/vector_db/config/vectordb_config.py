# qqbot/vector_db/config/vectordb_config.py
from typing import Literal

from pydantic import BaseModel, field_validator


class VectorDBConfig(BaseModel):
    """
    向量数据库配置类

    Attributes:
        db_path: 数据库文件路径（不含扩展名）
        index_type: 索引类型 ("auto" | "flat" | "ivf" | "hnsw")
        dimension: 向量维度
        default_top_k: 默认返回结果数量
        auto_save: 是否在每次插入后自动保存
        normalize: 是否对向量进行 L2 归一化
    """

    db_path: str = "data/vector_store/memory_vectors"
    index_type: Literal["auto", "flat", "ivf", "hnsw"] = "auto"
    dimension: int = None
    default_top_k: int = 5
    auto_save: bool = False
    normalize: bool = True

    @field_validator("dimension")
    @classmethod
    def validate_dimension(cls, v: int) -> int:
        if v <= 0:
            raise ValueError("dimension must be positive")
        return v

    @field_validator("default_top_k")
    @classmethod
    def validate_top_k(cls, v: int) -> int:
        if v <= 0:
            raise ValueError("default_top_k must be positive")
        return v
