"""
Faiss 向量数据库模块

本模块提供基于 Faiss 的向量索引存储和检索功能。
只负责向量操作，不存储元数据，元数据由调用方（如 MemoryStore）自行管理。

主要组件:
- FaissVectorDB: Faiss 向量数据库类

使用示例:
    from qqbot.vector_db import FaissVectorDB
    from qqbot.vector_db.config import VectorDBConfig

    config = VectorDBConfig(db_path="data/vectors", dimension=1024)
    vector_db = FaissVectorDB(config, embedding_provider)

    # 插入向量
    vector_id = await vector_db.insert("用户喜欢猫")

    # 搜索相似向量
    results = await vector_db.search("用户喜欢什么", top_k=5)
"""

from pathlib import Path
from typing import List, Optional, Dict, Any, Union

import faiss
import numpy as np

from qqbot.llm.embedding_providers.base_embedding import BaseEmbeddingProvider
from .config.vectordb_config import VectorDBConfig
from .entities import SearchResult


class FaissVectorDB:
    """
    Faiss 向量数据库

    只负责向量索引的存储和检索，不存储元数据。
    元数据由调用方（如 MemoryStore）自行管理。

    特性:
    - 支持多种索引类型（flat/ivf/hnsw）
    - 支持向量归一化
    - 支持自动保存和手动保存
    - 支持从磁盘加载已有索引

    Attributes:
        config: 向量数据库配置
        embedding_provider: Embedding 提供者
        index: Faiss 索引对象
    """

    def __init__(
        self,
        config: VectorDBConfig,
        embedding_provider: BaseEmbeddingProvider,
    ):
        """
        初始化 Faiss 向量数据库

        创建向量索引，如果已有索引文件则自动加载。

        Args:
            config: 向量数据库配置对象，包含路径、维度等配置
            embedding_provider: Embedding 提供者，用于将文本转换为向量

        Raises:
            ValueError: 如果维度未指定且无法从 embedding_provider 获取

        Example:
            config = VectorDBConfig(
                db_path="data/vectors/session_123",
                dimension=1024,
                auto_save=True,
            )
            vector_db = FaissVectorDB(config, embedding_provider)
        """
        self.config = config
        self.embedding_provider = embedding_provider

        # 确保目录存在
        self._db_path = Path(config.db_path)
        self._db_path.parent.mkdir(parents=True, exist_ok=True)

        # 如果维度未指定，从 embedding provider 获取
        if self.config.dimension is None:
            if hasattr(embedding_provider.config, 'dimensions') and embedding_provider.config.dimensions:
                self.config.dimension = embedding_provider.config.dimensions
            else:
                raise ValueError(
                    "dimension must be specified in VectorDBConfig or embedding_provider.config.dimensions"
                )

        # 创建索引
        self.index = self._create_initial_index()

        # 向量 ID 计数器
        self._next_id = 0

        # 如果索引文件存在，自动加载
        if Path(f"{self.config.db_path}.index").exists():
            self.load()

    def _create_initial_index(self) -> faiss.Index:
        """
        创建初始索引

        默认使用 flat 索引类型，适合小规模数据。

        Returns:
            faiss.Index: Faiss 索引对象
        """
        return self._create_index_by_type("flat", 0)

    def _create_index_by_type(
        self,
        index_type: str,
        n_vectors: int,
    ) -> faiss.Index:
        """
        根据类型创建索引

        支持多种索引类型，根据数据规模选择合适的类型。

        Args:
            index_type: 索引类型
                - flat: 暴力搜索，精度最高，适合小规模数据（<10万）
                - ivf: 倒排索引，适合中等规模数据（10万-100万）
                - hnsw: 层次导航小世界图，适合大规模数据（>100万）
                - auto: 根据向量数量自动选择
            n_vectors: 当前向量数量（用于 auto 类型自动选择）

        Returns:
            faiss.Index: Faiss 索引对象（包装在 IndexIDMap 中）

        Raises:
            ValueError: 未知的索引类型
        """
        dimension = self.config.dimension

        if index_type == "flat":
            # 暴力搜索，精度最高
            index = faiss.IndexFlatIP(dimension)
        elif index_type == "ivf":
            # 倒排索引，需要训练
            quantizer = faiss.IndexFlatIP(dimension)
            nlist = max(1, int(np.sqrt(max(n_vectors, 100))))
            index = faiss.IndexIVFFlat(quantizer, dimension, nlist)
        elif index_type == "hnsw":
            # 层次导航小世界图，搜索速度快
            index = faiss.IndexHNSW(dimension)
        elif index_type == "auto":
            # 根据向量数量自动选择
            if n_vectors < 10000:
                index = faiss.IndexFlatIP(dimension)
            elif n_vectors < 100000:
                quantizer = faiss.IndexFlatIP(dimension)
                nlist = max(1, int(np.sqrt(max(n_vectors, 100))))
                index = faiss.IndexIVFFlat(quantizer, dimension, nlist)
            else:
                index = faiss.IndexHNSW(dimension)
        else:
            raise ValueError(f"Unknown index type: {index_type}")

        # 包装为支持自定义 ID 的索引
        index_with_ids = faiss.IndexIDMap(index)

        return index_with_ids

    def get_stats(self) -> Dict[str, Any]:
        """
        获取数据库统计信息

        返回向量数量、维度、索引类型等信息。

        Returns:
            dict: 统计信息字典
                - total_vectors: 向量总数
                - dimension: 向量维度
                - index_type: 索引类型
                - db_path: 数据库路径
        """
        total_vectors = self.index.ntotal

        # 检测索引类型
        index_type = "flat"
        try:
            if hasattr(self.index, "index"):
                inner_index = self.index.index
                if isinstance(inner_index, faiss.IndexFlatIP):
                    index_type = "flat"
                elif isinstance(inner_index, faiss.IndexIVFFlat):
                    index_type = "ivf"
                elif isinstance(inner_index, faiss.IndexHNSW):
                    index_type = "hnsw"
        except Exception:
            pass

        return {
            "total_vectors": total_vectors,
            "dimension": self.config.dimension,
            "index_type": index_type,
            "db_path": str(self.config.db_path),
        }

    async def insert(self, text: str) -> int:
        """
        插入文本向量

        将文本转换为向量并插入到 Faiss 索引中。
        返回的向量 ID 可用于在 SQLite 中关联元数据。

        Args:
            text: 文本内容，将被 embedding_provider 转换为向量

        Returns:
            int: 向量 ID，用于后续关联元数据

        Example:
            vector_id = await vector_db.insert("用户喜欢猫")
            # 使用 vector_id 在 SQLite 中存储元数据
            cursor.execute(
                "INSERT INTO memories (content, vector_id) VALUES (?, ?)",
                ("用户喜欢猫", vector_id)
            )
        """
        embedding = await self.embedding_provider.embed(text)
        return self._insert_vector(embedding)

    async def insert_vector(self, embedding: List[float]) -> int:
        """
        直接插入向量（跳过 embedding 步骤）

        如果已有向量，可以直接插入，跳过文本转换步骤。
        适合批量导入或向量已预先计算的场景。

        Args:
            embedding: 向量列表，长度必须等于配置的维度

        Returns:
            int: 向量 ID
        """
        return self._insert_vector(embedding)

    async def batch_insert(self, texts: List[str]) -> List[int]:
        """
        批量插入文本向量

        将多个文本转换为向量并批量插入到索引中。
        比逐个插入更高效，适合初始化或批量导入场景。

        Args:
            texts: 文本列表，每个文本将被转换为向量

        Returns:
            List[int]: 向量 ID 列表，与输入文本一一对应

        Example:
            texts = ["用户喜欢猫", "用户住在上海"]
            vector_ids = await vector_db.batch_insert(texts)
            # vector_ids[0] 对应 texts[0] 的向量 ID
        """
        response = await self.embedding_provider.batch_embed(texts)
        embeddings = response.embeddings

        return self._batch_insert_vectors(embeddings)

    def _insert_vector(self, embedding: List[float], vector_id: int | None = None) -> int:
        """
        插入单个向量到索引（内部方法）

        Args:
            embedding: 向量数据
            vector_id: 记忆库传入 SQLite 主键，普通向量调用省略时自动编号

        Returns:
            int: 分配的向量 ID
        """
        if vector_id is None:
            vector_id = self._next_id

        # 转换为 numpy 数组
        vector = np.array([embedding], dtype=np.float32)
        if vector.shape != (1, self.config.dimension) or not np.isfinite(vector).all():
            raise ValueError("向量维度或数值异常，请检查向量模型配置")

        # 归一化（如果配置要求）
        if self.config.normalize:
            faiss.normalize_L2(vector)

        # 添加到索引
        self.index.add_with_ids(vector, np.array([vector_id], dtype=np.int64))
        self._next_id = max(self._next_id, vector_id + 1)

        # 自动保存（如果配置要求）
        if self.config.auto_save:
            self.save()

        return vector_id

    def _batch_insert_vectors(self, embeddings: List[List[float]]) -> List[int]:
        """
        批量插入向量到索引（内部方法）

        Args:
            embeddings: 向量列表

        Returns:
            List[int]: 分配的向量 ID 列表
        """
        n = len(embeddings)
        vector_ids = list(range(self._next_id, self._next_id + n))
        self._next_id += n

        # 转换为 numpy 数组
        vectors = np.array(embeddings, dtype=np.float32)

        # 归一化（如果配置要求）
        if self.config.normalize:
            faiss.normalize_L2(vectors)

        # 批量添加到索引
        self.index.add_with_ids(vectors, np.array(vector_ids, dtype=np.int64))

        # 自动保存（如果配置要求）
        if self.config.auto_save:
            self.save()

        return vector_ids

    async def search(
        self,
        query_text: str,
        top_k: Optional[int] = None,
    ) -> List[SearchResult]:
        """
        根据查询文本搜索相似向量

        将查询文本转换为向量，在索引中搜索最相似的向量。
        返回的结果只包含向量 ID 和相似度分数，
        元数据需要调用方根据 ID 从 SQLite 中查询。

        Args:
            query_text: 查询文本，将被转换为向量进行搜索
            top_k: 返回结果数量，默认使用配置值

        Returns:
            List[SearchResult]: 搜索结果列表
                - id: 向量 ID，用于在 SQLite 中查找关联的元数据
                - score: 相似度分数（越大越相似）
                - text: 空字符串（元数据由调用方管理）
                - metadata: 空字典（元数据由调用方管理）

        Example:
            results = await vector_db.search("用户喜欢什么", top_k=5)
            for result in results:
                # 使用 result.id 在 SQLite 中查找元数据
                cursor.execute(
                    "SELECT * FROM memories WHERE vector_id = ?",
                    (result.id,)
                )
        """
        if top_k is None:
            top_k = self.config.default_top_k

        query_embedding = await self.embedding_provider.embed(query_text)

        return self.search_by_vector(query_embedding, top_k)

    def search_by_vector(
        self,
        vector: Union[List[float], np.ndarray],
        top_k: Optional[int] = None,
    ) -> List[SearchResult]:
        """
        根据向量搜索相似向量（跳过 embedding 步骤）

        如果已有查询向量，可以直接搜索，跳过文本转换步骤。

        Args:
            vector: 查询向量，长度必须等于配置的维度
            top_k: 返回结果数量

        Returns:
            List[SearchResult]: 搜索结果列表
        """
        if top_k is None:
            top_k = self.config.default_top_k

        # 索引为空，返回空列表
        if self.index.ntotal == 0:
            return []

        # 转换为 numpy 数组
        query_vector = np.array([vector], dtype=np.float32)

        # 归一化（如果配置要求）
        if self.config.normalize:
            faiss.normalize_L2(query_vector)

        # 搜索
        scores, ids = self.index.search(query_vector, top_k)

        # 构建结果列表
        results = []
        for score, vector_id in zip(scores[0], ids[0]):
            # Faiss 返回 -1 表示无效结果
            if vector_id < 0:
                continue

            result = SearchResult(
                id=int(vector_id),
                text="",  # 元数据由调用方管理
                score=float(score),
                metadata={},  # 元数据由调用方管理
            )
            results.append(result)

        return results

    def record_ids(self) -> set[int]:
        """读取索引的实际 ID。只比较条数会漏掉删一条、又新增一条的情况。"""
        return set(faiss.vector_to_array(self.index.id_map).tolist())

    async def add_record(self, record_id: int, text: str) -> None:
        """记忆索引沿用 SQLite 主键，重建或切换向量模型后仍能找到同一条原文。"""
        vector = await self.embedding_provider.embed(text)
        self._insert_vector(vector, record_id)

    def remove_records(self, ids: set[int]) -> None:
        """只删除指定主键的向量，不重新编号其他记录。"""
        self.index.remove_ids(np.array(list(ids), dtype=np.int64))

    def save(self) -> None:
        """
        保存索引到磁盘

        保存为 {db_path}.index 文件。
        建议在大量插入后手动调用，或启用 auto_save 配置。
        """
        # 临时文件和目标文件在同一目录，写入中断时保留上一次可用的索引。
        index_path = Path(f"{self.config.db_path}.index")
        temp = index_path.with_suffix(".index.tmp")
        try:
            faiss.write_index(self.index, str(temp))
            temp.replace(index_path)
        finally:
            temp.unlink(missing_ok=True)

    def load(self) -> bool:
        """
        从磁盘加载索引

        加载 {db_path}.index 文件，并恢复向量 ID 计数器。

        Returns:
            bool: 是否加载成功
        """
        index_path = f"{self.config.db_path}.index"

        if not Path(index_path).exists():
            return False

        try:
            index = faiss.read_index(index_path)
            if index.d != self.config.dimension or not hasattr(index, "id_map"):
                return False
            ids = faiss.vector_to_array(index.id_map)
            if len(set(ids.tolist())) != index.ntotal:
                return False
            self.index = index
            # 删除会留下 ID 空洞，按总数分配可能覆盖已有的 ID。
            self._next_id = int(ids.max()) + 1 if len(ids) else 0
            return True
        except Exception:
            return False

    def clear(self) -> int:
        """
        清空所有向量

        重置索引和向量 ID 计数器。

        Returns:
            int: 清空前向量数量
        """
        count = self.index.ntotal

        # 重置索引
        self.index = self._create_initial_index()
        self._next_id = 0

        # 自动保存（如果配置要求）
        if self.config.auto_save:
            self.save()

        return count
