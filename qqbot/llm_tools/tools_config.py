# coding = utf8
import os
from dataclasses import dataclass


@dataclass
class ToolsConfig:
    """工具配置"""

    tavily_base_url = "https://api.tavily.com"
    show_search_sources: bool = True

    @property
    def tavily_api_key(self) -> str:
        """使用搜索工具时再取密钥，避免导入模块时 .env 尚未加载。"""
        return os.getenv("TAVILY_API_KEY", "").strip()
