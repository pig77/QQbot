# coding = utf8
from dataclasses import dataclass


@dataclass
class RegisterData:
    """
    注册器 元数据类

    用于注册和描述一个 适配器/服务

    Attributes:
        id:
        name: 名称（唯一标识）
        description: 适配器/服务 描述
    """

    id: str
    name: str
    description: str
