# coding = utf8
"""
Skill 实体定义

定义 Skill 的数据结构，参考 AstrBot 的实现。
"""

from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional
import re


@dataclass
class SkillMetadata:
    """Skill 元数据"""
    name: str = ""
    description: str = ""
    
    @classmethod
    def from_dict(cls, data: dict) -> "SkillMetadata":
        return cls(
            name=data.get("name", ""),
            description=data.get("description", ""),
        )


@dataclass
class Skill:
    """Skill 实体"""
    metadata: SkillMetadata
    skill_path: Path
    content: str = ""
    
    @classmethod
    def from_markdown(cls, skill_file: Path) -> "Skill":
        """
        从 SKILL.md 文件加载 Skill
        
        文件格式：
        ---
        name: skill-name
        description: Skill description
        ---
        
        # Skill Content
        ...
        """
        if not skill_file.exists():
            raise FileNotFoundError(f"Skill file not found: {skill_file}")
        
        content = skill_file.read_text(encoding="utf-8")
        
        metadata = SkillMetadata()
        
        frontmatter_match = re.match(
            r'^---\s*\n(.*?)\n---\s*\n(.*)$',
            content,
            re.DOTALL
        )
        
        if frontmatter_match:
            frontmatter_str = frontmatter_match.group(1)
            skill_content = frontmatter_match.group(2)
            
            for line in frontmatter_str.split('\n'):
                if ':' in line:
                    key, value = line.split(':', 1)
                    key = key.strip()
                    value = value.strip()
                    if key == 'name':
                        metadata.name = value
                    elif key == 'description':
                        metadata.description = value
        else:
            skill_content = content
            metadata.name = skill_file.parent.name
        
        if not metadata.name:
            metadata.name = skill_file.parent.name
        
        return cls(
            metadata=metadata,
            skill_path=skill_file,
            content=skill_content.strip(),
        )
    
    def get_prompt(self) -> str:
        """获取 Skill 的完整提示词"""
        return self.content
