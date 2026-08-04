# coding = utf8
"""
人设管理器

负责：
1. 从数据库加载人设元数据
2. 从文件加载人设详细配置
3. 管理群聊/私聊的默认人设
"""

import time
from pathlib import Path
from typing import Optional, List

from qqbot.memory.entities import Persona, PersonaScope


class PersonaManager:
    """
    人设管理器

    负责：
    1. 从数据库加载人设元数据
    2. 从文件加载人设详细配置
    3. 管理群聊/私聊的默认人设
    """

    def __init__(
        self,
        table_manager,
        config_dir: str = "qqbot/config/persona",
    ):
        self.table_manager = table_manager
        self.config_dir = Path(config_dir)
        self._cache: dict[str, Persona] = {}

    def register_persona(
        self,
        name: str,
        file_path: str,
        scope: PersonaScope = PersonaScope.BOTH,
        description: str = "",
    ) -> Persona:
        """注册人设到数据库"""
        now = int(time.time())

        self.table_manager.execute(
            """INSERT OR REPLACE INTO personas 
               (name, description, file_path, scope, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (name, description, file_path, scope.value, now, now),
        )

        row = self.table_manager.execute(
            "SELECT id FROM personas WHERE name = ?", (name,), fetch_one=True
        )

        persona = Persona(
            id=row["id"] if row else 0,
            name=name,
            description=description,
            file_path=file_path,
            scope=scope,
        )

        return persona

    def get_persona(self, name: str, load_content: bool = True) -> Optional[Persona]:
        """通过名称获取人设"""
        if name in self._cache:
            return self._cache[name]

        row = self.table_manager.execute(
            "SELECT * FROM personas WHERE name = ?", (name,), fetch_one=True
        )

        if not row:
            return None

        persona = Persona(
            id=row["id"],
            name=row["name"],
            description=row["description"] or "",
            file_path=row["file_path"],
            scope=PersonaScope(row["scope"]),
        )

        if load_content:
            self._load_persona_content(persona)

        self._cache[name] = persona
        return persona

    def get_persona_by_id(self, persona_id: int, load_content: bool = True) -> Optional[Persona]:
        """通过ID获取人设"""
        for cached_persona in self._cache.values():
            if cached_persona.id == persona_id:
                return cached_persona

        row = self.table_manager.execute(
            "SELECT * FROM personas WHERE id = ?", (persona_id,), fetch_one=True
        )

        if not row:
            return None

        persona = Persona(
            id=row["id"],
            name=row["name"],
            description=row["description"] or "",
            file_path=row["file_path"],
            scope=PersonaScope(row["scope"]),
        )

        if load_content:
            self._load_persona_content(persona)

        self._cache[persona.name] = persona
        return persona

    def _load_persona_content(self, persona: Persona) -> bool:
        """从 TXT 文件加载人设内容"""
        file_path = self.config_dir / persona.file_path

        if not file_path.exists():
            print(f"[人设] 文件不存在: {file_path}")
            return False

        try:
            with open(file_path, "r", encoding="utf-8") as f:
                content = f.read()

            lines = content.split("\n")
            
            skills: list[str] = []
            content_start = 0
            for i, line in enumerate(lines):
                if line.startswith("# description:"):
                    pass
                elif line.startswith("# skills:"):
                    skills_str = line.replace("# skills:", "").strip()
                    skills = [s.strip() for s in skills_str.split(",") if s.strip()]
                elif not line.startswith("#"):
                    content_start = i
                    break
            
            persona._content = "\n".join(lines[content_start:]).strip()
            persona._loaded = True
            
            if skills:
                persona.skills = skills
            
            return True
        except Exception as e:
            print(f"[人设] 加载失败 {file_path}: {e}")
            return False

    def get_default_persona(self, scope: PersonaScope) -> Optional[Persona]:
        """获取指定作用域的默认人设"""
        row = self.table_manager.execute(
            "SELECT * FROM personas WHERE scope = ? AND file_path LIKE '%default%'",
            (scope.value,),
            fetch_one=True,
        )
        if not row:
            row = self.table_manager.execute(
                "SELECT * FROM personas WHERE scope = ? AND file_path LIKE '%default%'",
                (PersonaScope.BOTH.value,),
                fetch_one=True,
            )

        if row:
            return self.get_persona(row["name"])

        return None

    def list_personas(self, scope: PersonaScope | None = None) -> List[Persona]:
        """列出所有人设"""
        if scope:
            rows = self.table_manager.execute(
                "SELECT * FROM personas WHERE scope IN (?, 'both')",
                (scope.value,),
                fetch_all=True,
            )
        else:
            rows = self.table_manager.execute("SELECT * FROM personas", (), fetch_all=True)

        return [
            Persona(
                id=row["id"],
                name=row["name"],
                description=row["description"] or "",
                file_path=row["file_path"],
                scope=PersonaScope(row["scope"]),
            )
            for row in rows
        ]

    def get_group_persona(self, session_id: str) -> Optional[Persona]:
        """获取群的当前人设"""
        row = self.table_manager.execute(
            "SELECT persona_id FROM conversations WHERE session_id = ?",
            (session_id,),
            fetch_one=True,
        )

        if row and row["persona_id"]:
            return self.get_persona_by_id(row["persona_id"])

        return self.get_default_persona(PersonaScope.GROUP)

    def get_private_persona(self, session_id: str) -> Optional[Persona]:
        """获取私聊的当前人设"""
        row = self.table_manager.execute(
            "SELECT persona_id FROM conversations WHERE session_id = ?",
            (session_id,),
            fetch_one=True,
        )

        if row and row["persona_id"]:
            return self.get_persona_by_id(row["persona_id"])

        return self.get_default_persona(PersonaScope.PRIVATE)

    def set_persona(self, session_id: str, persona_name: str) -> bool:
        """设置会话的人设"""
        persona = self.get_persona(persona_name, load_content=False)
        if not persona:
            return False

        row = self.table_manager.execute(
            "SELECT session_type FROM conversations WHERE session_id = ?",
            (session_id,),
            fetch_one=True,
        )
        if not row:
            return False

        session_type = row["session_type"]
        if session_type == "group":
            if persona.scope not in [PersonaScope.GROUP, PersonaScope.BOTH]:
                return False
        else:
            if persona.scope not in [PersonaScope.PRIVATE, PersonaScope.BOTH]:
                return False

        now = int(time.time())
        self.table_manager.execute(
            "UPDATE conversations SET persona_id = ?, updated_at = ? WHERE session_id = ?",
            (persona.id, now, session_id),
        )

        return True

    def clear_cache(self):
        """清空人设缓存"""
        self._cache.clear()

    def load_personas_from_files(self) -> int:
        """从配置文件目录加载所有人设到数据库"""
        loaded_count = 0

        loaded_count += self._scan_persona_directory("group", PersonaScope.GROUP)
        loaded_count += self._scan_persona_directory("private", PersonaScope.PRIVATE)
        loaded_count += self._scan_persona_directory("both", PersonaScope.BOTH)

        self._cache.clear()

        return loaded_count

    def _scan_persona_directory(self, subdir: str, scope: PersonaScope) -> int:
        """扫描指定子目录的人设文件"""
        dir_path = self.config_dir / subdir

        if not dir_path.exists():
            print(f"[人设] 目录不存在: {dir_path}")
            return 0

        loaded_count = 0

        for file_path in dir_path.glob("*.txt"):
            try:
                with open(file_path, "r", encoding="utf-8") as f:
                    content = f.read()

                name = file_path.stem

                description = ""
                lines = content.split("\n")
                if lines and lines[0].startswith("# description:"):
                    description = lines[0].replace("# description:", "").strip()

                relative_path = f"{subdir}/{file_path.name}"

                if self.get_persona(name):
                    continue

                self.register_persona(
                    name=name,
                    file_path=relative_path,
                    scope=scope,
                    description=description,
                )

                loaded_count += 1
                is_default = "default" in file_path.stem
                print(f"[人设] 加载: {name} ({scope.value}, {'默认' if is_default else '普通'})")

            except Exception as e:
                print(f"[人设] 加载失败 {file_path}: {e}")

        return loaded_count
