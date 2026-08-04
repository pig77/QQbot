# coding = utf8
"""
Skill 管理器

参考 AstrBot 的 SkillManager 实现，提供 Skill 的加载、列表、获取等功能。
"""

from pathlib import Path
from typing import Optional

from .entities import Skill


class SkillManager:
    """
    Skill 管理器
    
    负责：
    1. 从目录加载 Skills
    2. 管理 Skills 注册表
    3. 提供 Skills 查询接口
    """
    
    def __init__(self, skills_dir: str | Path = "qqbot/skills/skills"):
        self.skills_dir = Path(skills_dir)
        self._skills: dict[str, Skill] = {}
    
    def load_skills(self) -> list[Skill]:
        """从目录加载所有 Skills"""
        loaded_skills = []
        
        if not self.skills_dir.exists():
            return loaded_skills
        
        for skill_dir in self.skills_dir.iterdir():
            if skill_dir.is_dir():
                skill_file = skill_dir / "SKILL.md"
                if skill_file.exists():
                    try:
                        skill = Skill.from_markdown(skill_file)
                        self._skills[skill.metadata.name] = skill
                        loaded_skills.append(skill)
                    except Exception as e:
                        print(f"[SkillManager] 加载 Skill 失败 {skill_dir.name}: {e}")
        
        return loaded_skills
    
    def get_skill(self, name: str) -> Optional[Skill]:
        """获取指定名称的 Skill"""
        return self._skills.get(name)
    
    def has_skill(self, name: str) -> bool:
        """检查是否存在指定 Skill"""
        return name in self._skills
    
    def list_skills(self) -> list[Skill]:
        """列出所有已加载的 Skills"""
        return list(self._skills.values())
    
    def list_skill_names(self) -> list[str]:
        """列出所有 Skill 名称"""
        return list(self._skills.keys())
    
    def get_skills_by_names(self, names: list[str]) -> list[Skill]:
        """根据名称列表获取 Skills"""
        skills = []
        for name in names:
            skill = self.get_skill(name)
            if skill:
                skills.append(skill)
        return skills
    
    def reload_skill(self, name: str) -> Optional[Skill]:
        """重新加载指定 Skill"""
        skill = self.get_skill(name)
        if skill:
            skill_file = skill.skill_path
            try:
                new_skill = Skill.from_markdown(skill_file)
                self._skills[name] = new_skill
                return new_skill
            except Exception as e:
                print(f"[SkillManager] 重载 Skill 失败 {name}: {e}")
        return None
    
    def clear(self) -> None:
        """清空所有 Skills"""
        self._skills.clear()


def build_skills_prompt(skills: list[Skill]) -> str:
    """
    构建 Skills 提示词
    
    参考 AstrBot 的 build_skills_prompt 实现。
    """
    if not skills:
        return ""
    
    lines = [
        "",
        "## Skills",
        "You have many useful skills that can help you accomplish various tasks.",
        "",
        "### Available skills",
    ]
    
    for skill in skills:
        desc = skill.metadata.description[:100] if skill.metadata.description else ""
        lines.append(f"- **{skill.metadata.name}**: {desc}")
    
    lines.extend([
        "",
        "### Skill Rules",
        "1. **Discovery**: 使用 Skill 前，必须先读取其 SKILL.md 文件了解完整内容",
        "2. **Trigger**: 当用户请求或任务与 Skill 描述匹配时，自动使用该 Skill",
        "3. **Usage**: 通过 read_file 工具读取 SKILL.md 文件，然后按照其中的指令执行",
        "",
        "### Skill Files",
    ])
    
    for skill in skills:
        lines.append(f"- {skill.metadata.name}: `{skill.skill_path}`")
    
    return "\n".join(lines)
