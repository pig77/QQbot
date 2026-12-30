from dataclasses import dataclass, field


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

    api_key: str | None = field(default=None, repr=False)
    model: str = "wan2.7-image"
    base_url: str = "https://dashscope.aliyuncs.com/api/v1/services/aigc/multimodal-generation/generation"
    size: str = "1024*1024"
    timeout: int = 120

    def to_dict(self) -> dict:
        return {
            "model": self.model,
            "base_url": self.base_url,
            "size": self.size,
            "timeout": self.timeout,
        }
