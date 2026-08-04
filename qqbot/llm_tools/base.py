from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Optional


@dataclass
class ToolParameter:
    """工具参数定义"""
    name: str
    type: str
    description: str
    enum: Optional[list] = None
    default: Any = None
    required: bool = True


@dataclass
class ToolDefinition:
    """工具定义（OpenAI Function Calling 格式）"""
    name: str
    description: str
    parameters: list[ToolParameter] = field(default_factory=list)
    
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
    async def execute(self, **kwargs) -> str:
        """
        执行工具
        
        Args:
            **kwargs: 工具参数
            
        Returns:
            str: 执行结果（返回给 LLM）
        """
        pass
    
    def get_openai_schema(self) -> dict:
        """获取 OpenAI 工具格式"""
        return self.definition.to_openai_schema()
