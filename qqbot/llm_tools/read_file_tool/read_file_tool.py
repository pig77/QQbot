# coding = utf8
"""
项目文件读取工具

让 LLM 能够探索和读取项目代码文件，支持：
1. 列出项目目录结构
2. 分页读取文件内容
"""

import os
from pathlib import Path

import aiofiles

from qqbot.llm_tools.base import BaseTool, ToolDefinition, ToolParameter


# 需要忽略的目录（不显示在结构中）
IGNORED_DIRS = {'.git', '__pycache__', '.idea', '.vscode', 'node_modules', '.venv', 'venv', 'env', 'data'}

# 需要忽略的文件扩展名
IGNORED_EXTENSIONS = {'.pyc', '.pyo', '.pyd', '.so', '.dll', '.exe', '.bin', '.db', '.sqlite'}


class ReadFileTool(BaseTool):
    """
    项目文件读取工具
    
    让 LLM 读取项目代码文件的工具，支持列出项目结构和读取文件内容两种操作。
    只能读取项目根目录下的文件，防止路径穿越攻击。
    """

    def __init__(self, project_root: str = None):
        """
        初始化工具
        
        Args:
            project_root: 项目根目录路径，默认为当前工作目录
        """
        self.project_root = Path(project_root or os.getcwd()).resolve()

    @property
    def definition(self) -> ToolDefinition:
        """
        获取工具定义（OpenAI Function Calling 格式）
        """
        return ToolDefinition(
            name="read_project_file",
            description=(
                "探索和读取项目代码文件。"
                "支持两种操作："
                "1. list_structure - 列出项目目录结构，了解项目有哪些文件"
                "2. read_file - 读取指定文件的内容，支持分页读取大文件"
                "建议先使用 list_structure 查看项目结构，再决定读取哪些文件。"
            ),
            parameters=[
                ToolParameter(
                    name="action",
                    type="string",
                    description="操作类型：'list_structure' 列出项目结构，'read_file' 读取文件内容",
                    enum=["list_structure", "read_file"],
                    required=True,
                ),
                ToolParameter(
                    name="file_path",
                    type="string",
                    description=(
                        "相对于项目根目录的文件路径（仅 read_file 操作需要）。"
                        "例如: 'qqbot/llm_tools/base.py' 或 'main.py'"
                    ),
                    required=False,
                ),
                ToolParameter(
                    name="start_line",
                    type="integer",
                    description="起始行号，从1开始。默认为1。（仅 read_file 操作有效）",
                    required=False,
                    default=1,
                ),
                ToolParameter(
                    name="end_line",
                    type="integer",
                    description="结束行号。默认读取到文件末尾。（仅 read_file 操作有效）",
                    required=False,
                    default=None,
                ),
            ],
        )

    def _validate_path(self, file_path: str) -> Path:
        """
        验证文件路径，确保在项目根目录下
        
        Args:
            file_path: 相对路径
            
        Returns:
            Path: 解析后的绝对路径
            
        Raises:
            ValueError: 如果路径不在项目根目录下或文件不存在
        """
        # 解析为绝对路径
        path = (self.project_root / file_path).resolve()
        
        # 安全检查：确保路径在项目根目录下（防止路径穿越攻击）
        if not str(path).startswith(str(self.project_root)):
            raise ValueError("只能读取项目根目录下的文件")
        
        # 检查文件是否存在
        if not path.exists():
            raise ValueError(f"文件不存在: {file_path}")
        
        # 检查是否为文件
        if not path.is_file():
            raise ValueError(f"路径不是文件: {file_path}")
        
        return path

    def _should_ignore_file(self, item: Path) -> bool:
        """
        判断文件是否应该被忽略
        
        Args:
            item: 文件路径
            
        Returns:
            bool: 是否应该忽略
        """
        # 忽略以点开头的隐藏文件
        if item.name.startswith('.'):
            return True
        
        # 忽略特定扩展名的文件
        if any(item.name.endswith(ext) for ext in IGNORED_EXTENSIONS):
            return True
        
        return False

    def _list_structure(self) -> str:
        """
        列出项目目录结构
        
        使用树形结构展示项目文件，自动忽略不需要的目录和文件。
        
        Returns:
            str: 格式化的目录结构
        """
        lines = []
        lines.append(f"项目根目录: {self.project_root}")
        lines.append("")
        
        def walk_dir(path: Path, prefix: str = ""):
            """
            递归遍历目录并构建树形结构
            
            Args:
                path: 当前目录路径
                prefix: 当前行的前缀（用于缩进和连接线）
            """
            try:
                # 获取目录下的所有项目，按类型和名称排序（目录在前）
                items = sorted(path.iterdir(), key=lambda x: (not x.is_dir(), x.name.lower()))
            except PermissionError:
                return
            
            for i, item in enumerate(items):
                is_last = i == len(items) - 1
                
                if item.is_dir():
                    # 跳过忽略的目录
                    if item.name in IGNORED_DIRS:
                        continue
                    # 添加目录行
                    connector = "└── " if is_last else "├── "
                    lines.append(f"{prefix}{connector}{item.name}/")
                    # 递归处理子目录
                    new_prefix = prefix + ("    " if is_last else "│   ")
                    walk_dir(item, new_prefix)
                else:
                    # 跳过忽略的文件
                    if self._should_ignore_file(item):
                        continue
                    # 添加文件行
                    connector = "└── " if is_last else "├── "
                    lines.append(f"{prefix}{connector}{item.name}")
        
        walk_dir(self.project_root)
        
        return "\n".join(lines)

    async def _read_file(self, file_path: str, start_line: int, end_line: int) -> str:
        """
        读取文件内容
        
        支持分页读取，返回带行号的内容。
        
        Args:
            file_path: 相对路径
            start_line: 起始行号（从1开始）
            end_line: 结束行号
            
        Returns:
            str: 格式化的文件内容
        """
        # 验证路径
        try:
            validated_path = self._validate_path(file_path)
        except ValueError as e:
            return f"错误：{str(e)}"

        try:
            # 异步读取文件
            async with aiofiles.open(validated_path, mode='r', encoding='utf-8') as f:
                lines = await f.readlines()
            
            total_lines = len(lines)
            
            # 计算读取范围
            start_idx = max(0, (start_line or 1) - 1)
            end_idx = total_lines if end_line is None else min(end_line, total_lines)
            
            # 获取指定范围的行
            selected_lines = lines[start_idx:end_idx]
            
            # 格式化输出（带行号）
            result_lines = []
            for i, line in enumerate(selected_lines, start=start_idx + 1):
                # 行号右对齐，宽度为4，后面跟箭头和内容
                result_lines.append(f"{i:4d}→{line.rstrip()}")
            
            content = "\n".join(result_lines)
            
            # 返回带元信息的结果
            return (
                f"文件: {file_path}\n"
                f"总行数: {total_lines}\n"
                f"读取范围: {start_idx + 1}-{end_idx}\n"
                f"---\n"
                f"{content}"
            )
        except UnicodeDecodeError:
            return f"错误：无法读取文件（可能不是文本文件）: {file_path}"
        except Exception as e:
            return f"读取文件失败: {str(e)}"

    async def execute(self, **kwargs) -> str:
        """
        执行工具操作
        
        根据 action 参数决定执行哪种操作：
        - list_structure: 列出项目目录结构
        - read_file: 读取文件内容
        
        Args:
            **kwargs: 工具参数
            
        Returns:
            str: 操作结果
        """
        action = kwargs.get("action")
        
        if not action:
            return "错误：请指定操作类型（list_structure 或 read_file）"
        
        # 列出项目结构
        if action == "list_structure":
            return self._list_structure()
        
        # 读取文件内容
        if action == "read_file":
            file_path = kwargs.get("file_path")
            start_line = kwargs.get("start_line", 1)
            end_line = kwargs.get("end_line")
            
            if not file_path:
                return "错误：read_file 操作需要提供 file_path 参数"
            
            return await self._read_file(file_path, start_line, end_line)
        
        return f"错误：未知的操作类型: {action}"
