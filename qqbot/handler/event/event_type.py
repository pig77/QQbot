# coding = utf8
"""
事件类型枚举

定义系统中所有的事件类型。
"""

from enum import Enum


class EventType(Enum):
    """事件类型枚举"""
    
    # 消息事件
    MESSAGE_RECEIVED = "message_received"       # 消息接收
    MESSAGE_PROCESSED = "message_processed"     # 消息处理完成
    MESSAGE_SENT = "message_sent"               # 消息发送完成
    
    # 唤醒事件
    WAKE_CHECK = "wake_check"                   # 唤醒检查
    WAKE_SUCCESS = "wake_success"               # 唤醒成功
    
    # LLM 事件
    LLM_REQUEST = "llm_request"                 # LLM 请求前
    LLM_RESPONSE = "llm_response"               # LLM 响应后
    
    # 错误事件
    ERROR = "error"                             # 错误发生
