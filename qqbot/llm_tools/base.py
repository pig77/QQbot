from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Optional

from .entities import ToolResult


@dataclass
class ToolParameter:
    """工具参数定义"""
    name: str
    type: str
    description: str
    enum: Optional[list] = None
    default: Any = None
    required: bool = True
    max_length: int = 500
    minimum: int | None = None
    maximum: int | None = None

    def accepts(self, value: Any) -> bool:
        """只接受已声明的业务类型。布尔值在 Python 中也是整数，必须单独区分。"""
        if self.enum is not None and value not in self.enum:
            return False
        if self.type == "string":
            return isinstance(value, str) and bool(value.strip()) and len(value) <= self.max_length
        if self.type == "boolean":
            return type(value) is bool
        if self.type == "integer":
            return (
                type(value) is int
                and (self.minimum is None or value >= self.minimum)
                and (self.maximum is None or value <= self.maximum)
            )
        return False


@dataclass
class ToolDefinition:
    """工具定义（OpenAI Function Calling 格式）"""
    name: str
    description: str
    parameters: list[ToolParameter] = field(default_factory=list)

    def accepts(self, arguments: dict) -> bool:
        """模型只能提交参数表里的字段，额外的角色、会话或运行时参数一律拒绝。"""
        params = {p.name: p for p in self.parameters}
        if not isinstance(arguments, dict) or not arguments.keys() <= params.keys():
            return False
        return all(
            p.accepts(arguments[p.name]) if p.name in arguments else not p.required
            for p in self.parameters
        )
    
    def to_openai_schema(self) -> dict:
        """转换为 OpenAI 工具格式"""
        properties = {}
        required = []
        
        for param in self.parameters:
            prop = {
                "type": param.type,
                "description": param.description,
            }
            if param.enum:
                prop["enum"] = param.enum
            if param.type == "string":
                prop["maxLength"] = param.max_length
            if param.minimum is not None:
                prop["minimum"] = param.minimum
            if param.maximum is not None:
                prop["maximum"] = param.maximum
            properties[param.name] = prop
            
            if param.required:
                required.append(param.name)
        
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": {
                    "type": "object",
                    "properties": properties,
                    "required": required,
                    "additionalProperties": False,
                },
            },
        }


class BaseTool(ABC):
    """工具基类"""
    
    @property
    @abstractmethod
    def definition(self) -> ToolDefinition:
        """获取工具定义"""
        pass
    
    @abstractmethod
    async def execute(self, **kwargs) -> ToolResult | str:
        """聊天入口注册的工具返回 ToolResult，其他独立工具可返回文本。"""
        pass
    
    def get_openai_schema(self) -> dict:
        """获取 OpenAI 工具格式"""
        return self.definition.to_openai_schema()
