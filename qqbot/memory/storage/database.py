# coding = utf8
"""
数据库基类

定义数据库操作的标准接口。
"""

import abc
from contextlib import contextmanager
from typing import Any, Optional, List


class BaseDatabase(abc.ABC):
    """数据库抽象基类"""
    
    @abc.abstractmethod
    def execute(
        self,
        sql: str,
        params: tuple = (),
        fetch_one: bool = False,
        fetch_all: bool = False,
    ) -> Any:
        """执行 SQL 语句"""
        ...
    
    @abc.abstractmethod
    def close(self) -> None:
        """关闭数据库连接"""
        ...
