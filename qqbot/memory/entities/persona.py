# coding = utf8
"""
人设数据结构

定义人设相关的数据结构。
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional


class PersonaScope(Enum):
    """人设作用域枚举"""

    GROUP = "group"
    PRIVATE = "private"
    BOTH = "both"


@dataclass
class Persona:
    """人设配置数据类"""

    id: int = 0
    name: str = ""
    description: str = ""
    file_path: str = ""
    scope: PersonaScope = PersonaScope.BOTH
    skills: Optional[list[str]] = None

    _content: str = field(default="", repr=False)
    _loaded: bool = field(default=False, repr=False)

    def get_character_name(self) -> str:
        """返回人设名称"""
        return self.name

    def get_system_prompt(self) -> str:
        """直接返回文本内容作为 system_prompt"""
        if not self._loaded or not self._content:
            return "你是一个友好的助手。"
        return self._content
    
    def get_skills(self) -> list[str]:
        """获取关联的 Skills，返回空列表表示使用所有可用 Skills"""
        return self.skills if self.skills is not None else []
