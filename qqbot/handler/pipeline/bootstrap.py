# coding = utf8
"""
Pipeline 初始化

创建和配置 Pipeline 实例。
"""

from typing import TYPE_CHECKING

from qqbot.llm import get_manager
from .context import PipelineContext
from .dispatcher import PipelineDispatcher
from .stage import Stage
from ...llm.embedding_providers.config import OllamaEmbeddingConfig
from ...llm.providers.config.qwen_config import QwenConfig
from ...llm_tools.qqmusic_tool.qqmusic_tool import QQMusicTool
from ...llm_tools.read_file_tool import ReadFileTool
from ...llm_tools.search_tool.search_tool import SearchTool
from ...llm_tools.write_tool.write_tool import WriteFileTool
from ...llm_tools.vision_tool import AnalyzeImageTool
from ...llm_tools.image_gen_tool import GenerateImageTool
from ...llm.vision_providers import QwenVisionProvider
from ...llm.vision_providers.config import QwenVisionConfig
from ...llm.image_gen_providers import QwenImageGenProvider
from ...llm.image_gen_providers.config import QwenImageGenConfig

if TYPE_CHECKING:
    from qqbot.handler.config.handler_config import HandlerConfig


# 内置 Stage 模块列表（按执行顺序）
_BUILTIN_STAGE_MODULES = (
    "qqbot.handler.stages.waking_check",  # 唤醒检查
    "qqbot.handler.stages.whitelist_check",  # 白名单检查
    "qqbot.handler.stages.rate_limit",  # 限流检查
    "qqbot.handler.stages.content_safety",  # 内容安全检查
    "qqbot.handler.stages.preprocess",  # 预处理
    "qqbot.handler.stages.process",  # 核心处理
    "qqbot.handler.stages.result_decorate",  # 结果装饰
    "qqbot.handler.stages.respond",  # 发送响应
)


async def create_pipeline_context(
    config: "HandlerConfig",
    bot=None,
) -> PipelineContext:
    """
    创建 Pipeline 上下文

    Args:
        config: Handler 配置
        bot: Bot 实例（用于发送消息）

    Returns:
        PipelineContext 实例
    """
    from qqbot.memory import (
        MemoryConfig,
        SessionManager,
        ContextManager,
        MessageStore,
        PersonaManager,
        LongTermMemory,
        TokenCounter,
        DynamicTableManager,
    )
    from qqbot.memory_store import MemoryStore, MemoryStoreConfig
    from qqbot.llm_tools.memory_tool import ToolManager, SaveMemoryTool, QueryMemoryTool

    memory_config = MemoryConfig()

    table_manager = DynamicTableManager("data/memory.db")
    message_store = MessageStore(table_manager)

    persona_manager = PersonaManager(table_manager, "qqbot/config/persona")
    token_counter = TokenCounter()

    # 创建llm 和 embedding provider
    llm_manager = get_manager()
    llm_manager.create_provider("qwen3.5-plus", QwenConfig(model="qwen3.5-plus"))
    llm_manager.create_provider("ollama_embedding", OllamaEmbeddingConfig())

    session_manager = SessionManager(
        table_manager,
        persona_manager,
        message_store,
        config=memory_config,
        llm_provider=llm_manager.get_provider(),
    )

    context_manager = ContextManager(
        config=memory_config,
        llm_provider=llm_manager.get_provider(),
    )

    long_term_memory = None
    if memory_config.long_term_memory_enabled:
        long_term_memory = LongTermMemory(max_count=memory_config.long_term_memory_max_count)

    memory_store = None
    tool_manager = None

    memory_store_config = MemoryStoreConfig(
        enabled=True,
        db_path="data/vector_store/memory_store.db",
        vector_db_path="data/vector_store/memory_vectors",
    )

    if memory_store_config.enabled:
        try:
            embedding_provider = llm_manager.get_embedding_provider()

            if embedding_provider:
                memory_store = MemoryStore(
                    config=memory_store_config,
                    embedding_provider=embedding_provider,
                )
                await memory_store.start()

                tool_manager = ToolManager()
                tool_manager.register(SaveMemoryTool(memory_store))
                tool_manager.register(QueryMemoryTool(memory_store))
                tool_manager.register(SearchTool())
                tool_manager.register(WriteFileTool())
                tool_manager.register(QQMusicTool())
                tool_manager.register(ReadFileTool())
                
                # 注册图片识别工具
                llm_provider = llm_manager.get_provider()
                if llm_provider and hasattr(llm_provider, 'config') and llm_provider.config.api_key:
                    vision_config = QwenVisionConfig(api_key=llm_provider.config.api_key)
                    vision_provider = QwenVisionProvider(vision_config)
                    tool_manager.register(AnalyzeImageTool(vision_provider))
                    print("[Pipeline] 图片识别工具已启用")

                    # 注册图片生成工具
                    image_gen_config = QwenImageGenConfig(api_key=llm_provider.config.api_key)
                    image_gen_provider = QwenImageGenProvider(image_gen_config)
                    tool_manager.register(GenerateImageTool(image_gen_provider))
                    print("[Pipeline] 图片生成工具已启用")

                print("[Pipeline] 记忆系统已启用")
            else:
                print("[Pipeline] Embedding Provider 未初始化，记忆系统未启用")
        except Exception as e:
            print(f"[Pipeline] 记忆系统初始化失败: {e}")

    persona_manager.load_personas_from_files()

    # 创建 SkillManager
    from qqbot.skills import SkillManager
    skill_manager = SkillManager()
    skill_manager.load_skills()

    return PipelineContext(
        config=config,
        session_manager=session_manager,
        context_manager=context_manager,
        message_store=message_store,
        persona_manager=persona_manager,
        long_term_memory=long_term_memory,
        llm_manager=llm_manager,
        memory_store=memory_store,
        tool_manager=tool_manager,
        skill_manager=skill_manager,
        bot=bot,
    )


def load_stages() -> list[Stage]:
    """
    加载内置 Stage

    Returns:
        Stage 实例列表
    """
    import importlib

    stages = []
    for module_path in _BUILTIN_STAGE_MODULES:
        try:
            module = importlib.import_module(module_path)
            class_name = "".join(word.title() for word in module_path.split(".")[-1].split("_")) + "Stage"
            if hasattr(module, class_name):
                stage_cls = getattr(module, class_name)
                if isinstance(stage_cls, type) and issubclass(stage_cls, Stage) and stage_cls is not Stage:
                    stages.append(stage_cls())
        except Exception as e:
            print(f"[Pipeline] 加载 Stage 失败: {module_path}, 错误: {e}")

    return stages


async def create_pipeline(
    config: "HandlerConfig" = None,
    bot=None,
) -> PipelineDispatcher:
    """
    创建 Pipeline 实例

    Args:
        config: Handler 配置
        bot: Bot 实例

    Returns:
        PipelineDispatcher 实例
    """
    from qqbot.handler.config.handler_config import HandlerConfig

    config = config or HandlerConfig()

    # 创建上下文
    ctx = await create_pipeline_context(config, bot)

    # 加载 Stage
    stages = load_stages()

    # 初始化所有 Stage
    for stage in stages:
        await stage.initialize(ctx)

    print(f"[Pipeline] 已加载 {len(stages)} 个 Stage")

    return PipelineDispatcher(stages)


# 单例 Pipeline
_pipeline: PipelineDispatcher | None = None
_pipeline_ctx: PipelineContext | None = None


async def get_pipeline(
    config: "HandlerConfig" = None,
    bot=None,
) -> PipelineDispatcher:
    """
    获取 Pipeline 单例

    Args:
        config: Handler 配置
        bot: Bot 实例

    Returns:
        PipelineDispatcher 实例
    """
    global _pipeline, _pipeline_ctx

    if _pipeline is None:
        _pipeline = await create_pipeline(config, bot)

    return _pipeline
