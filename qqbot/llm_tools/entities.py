# coding = utf8
"""
工具模块实体定义
"""

from dataclasses import dataclass, field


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
    """
    工具执行结果
    
    工具可以返回此结构化对象，包含返回给 LLM 的文本和可选的搜索来源。
    
    Attributes:
        text: 返回给 LLM 的文本
        search_sources: 搜索来源列表（可选）
    """
    text: str
    search_sources: list[SearchResult] = field(default_factory=list)
