from dataclasses import dataclass, field


@dataclass
class QwenVisionConfig:
    """
    Qwen-VL 视觉模型配置
    
    Attributes:
        api_key: DashScope API Key
        model: 模型名称，默认 qwen-vl-plus
        base_url: API 基础地址
        max_tokens: 最大输出 token 数
        timeout: 请求超时时间（秒）
    """
    
    api_key: str | None = field(default=None, repr=False)
    model: str = "qwen-vl-plus"
    base_url: str = "https://dashscope.aliyuncs.com/compatible-mode/v1"
    max_tokens: int = 2000
    timeout: int = 60
    
    def to_dict(self) -> dict:
        return {
            "model": self.model,
            "base_url": self.base_url,
            "max_tokens": self.max_tokens,
            "timeout": self.timeout,
        }
