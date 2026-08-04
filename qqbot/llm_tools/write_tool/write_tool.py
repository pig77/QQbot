# coding = utf8
# coding = utf8
import os

import aiofiles  # 建议安装 aiofiles 用于异步文件操作

from qqbot.llm_tools.base import BaseTool, ToolDefinition, ToolParameter
from qqbot.memory import DynamicTableManager, PersonaManager


class WriteFileTool(BaseTool):
    """
    让 LLM 生成并保存人设文件（Persona）的工具
    """

    def __init__(self, base_path: str = "qqbot/config/persona"):
        # 统一存储路径，防止 LLM 随意读写系统文件
        self.base_path = base_path
        if not os.path.exists(self.base_path):
            os.makedirs(self.base_path)

    @property
    def definition(self) -> ToolDefinition:
        return ToolDefinition(
            name="write_persona_file",
            description=(
                "将搜索到的信息整理并保存为人设配置文件（Persona File）。"
                "当用户想为机器人创建新的人设、性格设定或背景故事时使用。"
                "写入文件的时候去除与语气无关特殊字符，例如 '#', '*', '$'等"
            ),
            parameters=[
                ToolParameter(
                    name="filename",
                    type="string",
                    description="文件名，文件名就是人设名，必须以 .txt 结尾，例如 人设叫小明文件名就为 '小明.txt'。",
                    required=True,
                ),
                ToolParameter(
                    name="content",
                    type="string",
                    description="人设文件的详细内容。应包含姓名、性格、长相身材、说话语气、背景经历等。",
                    required=True,
                ),
                ToolParameter(
                    name="file_scope",
                    type="string",
                    description="文件保存路径。根据人设文件作用域分为group(群聊使用), private(私聊使用), both(通用)",
                    required=True,
                ),
            ],
        )

    async def execute(self, **kwargs) -> str:
        """执行文件写入"""
        filename = kwargs.get("filename")
        content = kwargs.get("content")
        file_scope = kwargs.get("file_scope")

        # 安全检查：防止路径穿越攻击
        if not filename or ".." in filename or "/" in filename:
            return "错误：非法的文件名。"

        target_dir = os.path.join(self.base_path, file_scope)
        file_path = os.path.join(target_dir, filename)

        try:
            # 使用异步 IO 写入文件，避免阻塞主循环
            async with aiofiles.open(file_path, mode='w', encoding='utf-8') as f:
                await f.write(content)

            table_manager = DynamicTableManager("data/memory.db")
            persona_manager = PersonaManager(table_manager, "qqbot/config/persona")
            persona_manager.load_personas_from_files()
            return f"成功：人设文件已保存至 {file_path}。你可以通过加载该文件来启用新性格。"
        except Exception as e:
            print(e)
            return f"文件写入失败: {str(e)}"
