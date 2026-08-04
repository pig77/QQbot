# coding = utf8
import os
from dataclasses import dataclass


@dataclass
class ToolsConfig:
    """工具配置"""

    tavily_api_key = os.environ.get("TAVILY_API_KEY", "")
    tavily_base_url = "https://api.tavily.com"
    show_search_sources: bool = True
