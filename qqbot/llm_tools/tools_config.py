# coding = utf8
from dataclasses import dataclass


@dataclass
class ToolsConfig:
    """工具配置"""

    show_search_sources: bool = True
