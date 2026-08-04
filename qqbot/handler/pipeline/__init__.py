# coding = utf8
"""
Pipeline 模块

提供消息处理的管道架构。
"""

from .bootstrap import (
    create_pipeline,
    create_pipeline_context,
    get_pipeline,
    load_stages,
)
from .context import PipelineContext
from .dispatcher import PipelineDispatcher
from .stage import Stage

__all__ = [
    "Stage",
    "PipelineContext",
    "PipelineDispatcher",
    "create_pipeline",
    "create_pipeline_context",
    "get_pipeline",
    "load_stages",
]
