# coding = utf8
"""
工具模块实体定义
"""

from dataclasses import dataclass, field
from typing import Literal


@dataclass
class SearchResult:
    """
    搜索结果条目
    
    Attributes:
        title: 网页标题
        url: 链接地址
        content: 摘要内容
    """
    title: str
    url: str
    content: str = ""


@dataclass
class ToolResult:
    """text 只给本轮模型阅读，保存历史时只取服务端确定的状态和简短说明。

    summary 只写数量、图片序号等事实，禁止拼入搜索原文、用户记忆或附件地址。
    """
    text: str
    status: Literal["成功", "无结果", "失败", "未执行"] = "成功"
    summary: str = ""
    search_sources: list[SearchResult] = field(default_factory=list)
