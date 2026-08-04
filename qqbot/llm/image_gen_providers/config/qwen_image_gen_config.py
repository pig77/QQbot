import os
from dataclasses import dataclass


@dataclass
class QwenImageGenConfig:
    """
    通义万相图片生成配置

    Attributes:
        api_key: DashScope API Key
        model: 模型名称，默认 wan2.7-image
        base_url: API 基础地址
        size: 图片尺寸，默认 1024*1024
        timeout: 请求超时时间（秒）
    """

    api_key: str | None = None
    model: str = "wan2.7-image"
    base_url: str = "https://dashscope.aliyuncs.com/api/v1/services/aigc/multimodal-generation/generation"
    size: str = "1024*1024"
    timeout: int = 120

    # 如果未提供 api_key，从环境变量获取
    if api_key is None:
        api_key = os.environ.get("DASHSCOPE_API_KEY", "")

    def to_dict(self) -> dict:
        return {
            "api_key": self.api_key,
            "model": self.model,
            "base_url": self.base_url,
            "size": self.size,
            "timeout": self.timeout,
        }
