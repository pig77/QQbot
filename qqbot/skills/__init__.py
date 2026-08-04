# coding = utf8
"""
Skill 系统

提供 Skill 的加载、管理和提示词构建功能。
"""

from .entities import Skill, SkillMetadata
from .manager import SkillManager, build_skills_prompt

__all__ = [
    "Skill",
    "SkillMetadata",
    "SkillManager",
    "build_skills_prompt",
]
