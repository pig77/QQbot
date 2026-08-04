"""
通义千问视觉模型（Qwen-VL）Provider 实现

本模块实现了与阿里云 DashScope API 的对接，使用 OpenAI 兼容格式调用 Qwen-VL 模型。

API 文档：https://help.aliyun.com/zh/dashscope/developer-reference/qwen-vl-api

支持的模型：
- qwen-vl-plus: 通用视觉理解模型
- qwen-vl-max: 最强视觉理解能力
- qwen-vl-ocr: OCR 文字识别专用

使用前提：
1. 拥有阿里云账号
2. 开通 DashScope 服务
3. 获取 API Key
"""

from __future__ import annotations

from openai import AsyncOpenAI

from .base_vision import BaseVisionProvider
from .config.qwen_vision_config import QwenVisionConfig


class QwenVisionProvider(BaseVisionProvider):
    """
    通义千问视觉模型 Provider
    
    使用 OpenAI SDK 的兼容模式调用阿里云 DashScope API。
    继承自 BaseVisionProvider，直接使用父类的 analyze() 方法。
    
    Example:
        config = QwenVisionConfig(api_key="your-dashscope-api-key")
        provider = QwenVisionProvider(config)
        response = await provider.analyze("http://example.com/image.jpg", "描述这张图片")
        print(response.content)
    """
    
    def __init__(self, config: QwenVisionConfig) -> None:
        super().__init__(config)
    
    def _create_client(self) -> AsyncOpenAI:
        """
        创建 OpenAI 兼容的异步客户端
        
        DashScope 提供 OpenAI 兼容接口，可以直接使用 OpenAI SDK。
        
        Returns:
            AsyncOpenAI: 配置好的异步客户端
        """
        return AsyncOpenAI(
            api_key=self.config.api_key,
            base_url=self.config.base_url,
            timeout=self.config.timeout,
        )
