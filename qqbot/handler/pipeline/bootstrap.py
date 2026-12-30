# coding = utf8
"""
Pipeline 初始化

创建和配置 Pipeline 实例。
"""

from typing import TYPE_CHECKING

from qqbot.config.settings import Settings, load_settings
from qqbot.llm.factory import get_llm
from qqbot.llm_tools.manager import ToolManager
from qqbot.llm_tools.qqmusic_tool.qqmusic_tool import QQMusicTool
from qqbot.llm_tools.search_tool.search_tool import SearchTool
from .context import PipelineContext
from .dispatcher import PipelineDispatcher
from .stage import Stage

if TYPE_CHECKING:
    from qqbot.handler.config.handler_config import HandlerConfig


async def _enable_memory(ctx: PipelineContext, settings: Settings) -> None:
    """只在显式启用向量后才创建客户端和后台保存队列。普通聊天历史始终由 SQLite 管理。"""
    if settings.embedding_provider == "off" or not settings.tool_roles.query_memory:
        return

    from qqbot.llm.embedding_providers import OllamaEmbeddingProvider, QwenEmbeddingProvider
    from qqbot.llm.embedding_providers.config import OllamaEmbeddingConfig, QwenEmbeddingConfig
    from qqbot.llm_tools.memory_tool import QueryMemoryTool
    from qqbot.memory_store import MemoryStore, MemoryStoreConfig

    if settings.embedding_provider == "ollama":
        config = OllamaEmbeddingConfig(
            model=settings.embedding_model or "bge-m3", dimensions=settings.embedding_dimensions,
        )
        provider = OllamaEmbeddingProvider(config)
    else:
        config = QwenEmbeddingConfig(
            model=settings.embedding_model or "text-embedding-v3", dimensions=settings.embedding_dimensions,
            api_key=settings.dashscope_api_key.get_secret_value(),
        )
        provider = QwenEmbeddingProvider(config)

    ctx.resources.push_async_callback(provider.close)
    store = MemoryStore(MemoryStoreConfig(), embedding_provider=provider)
    await store.start()
    # 清理时顺序相反，先排空待保存的记忆，再关闭向量客户端。
    ctx.resources.push_async_callback(store.stop)
    ctx.memory_store = store
    ctx.tool_manager.register(QueryMemoryTool(store))


def _register_tools(ctx: PipelineContext, settings: Settings) -> None:
    """按服务依赖注册。文件读写、记忆写入与付费生图未开放给聊天模型。"""
    roles = settings.tool_roles
    ctx.tool_manager.register(QQMusicTool())
    if roles.tavily_search and settings.tavily_api_key:
        ctx.tool_manager.register(SearchTool(settings.tavily_api_key.get_secret_value()))

    if roles.analyze_image and settings.vision_model and settings.vision_api_key:
        from qqbot.llm.vision_providers import QwenVisionProvider
        from qqbot.llm.vision_providers.config import QwenVisionConfig
        from qqbot.llm_tools.vision_tool import AnalyzeImageTool

        vision = QwenVisionProvider(QwenVisionConfig(
            api_key=settings.vision_api_key.get_secret_value(), model=settings.vision_model,
        ))
        ctx.resources.push_async_callback(vision.close)
        ctx.tool_manager.register(AnalyzeImageTool(vision))


async def create_pipeline_context(config: "HandlerConfig", bot=None) -> PipelineContext:
    """创建进程共享的服务，聊天模型由 ProcessStage 在每次请求开始时选择。"""
    from qqbot.memory import (
        MemoryConfig, SessionManager, ContextManager, MessageStore,
        PersonaManager, LongTermMemory, DynamicTableManager,
    )
    from qqbot.skills import SkillManager

    settings = load_settings()
    memory_config = MemoryConfig()
    table_manager = DynamicTableManager("data/memory.db")
    message_store = MessageStore(table_manager)
    persona_manager = PersonaManager(table_manager, "qqbot/config/persona")
    persona_manager.load_personas_from_files()

    # 摘要模型显式指定但失效时停用摘要，不能悄悄改用别的服务发送历史。
    summary = None
    if settings.summary_model in settings.models:
        summary = get_llm(settings.summary_model)
    else:
        print("[Pipeline] SUMMARY_MODEL 不可用，已停用模型摘要。")

    ctx = PipelineContext(
        config=config,
        session_manager=SessionManager(
            table_manager, persona_manager, message_store, config=memory_config, llm_provider=summary,
        ),
        context_manager=ContextManager(config=memory_config, llm_provider=summary),
        message_store=message_store,
        persona_manager=persona_manager,
        tool_manager=ToolManager(settings.tool_roles),
        skill_manager=SkillManager(),
        bot=bot,
    )
    if memory_config.long_term_memory_enabled:
        ctx.long_term_memory = LongTermMemory(max_count=memory_config.long_term_memory_max_count)
    ctx.skill_manager.load_skills()
    _register_tools(ctx, settings)
    try:
        await _enable_memory(ctx, settings)
    except Exception as exc:
        print(f"[Pipeline] 向量记忆初始化失败（{type(exc).__name__}），其他工具仍可用。")
    return ctx


def load_stages() -> list[Stage]:
    """按固定顺序装配管道。白名单等节点不可用时中止启动，避免跳过权限检查。"""
    from qqbot.handler.stages import (
        WakingCheckStage, WhitelistCheckStage, RateLimitStage, ContentSafetyStage,
        PreprocessStage, ProcessStage, ResultDecorateStage, RespondStage,
    )

    return [
        WakingCheckStage(), WhitelistCheckStage(), RateLimitStage(), ContentSafetyStage(),
        PreprocessStage(), ProcessStage(), ResultDecorateStage(), RespondStage(),
    ]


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

    stages = load_stages()
    ctx = await create_pipeline_context(config, bot)

    # 初始化还没完成时，单例尚未创建，失败需要在此处清理已经启动的服务。
    try:
        for stage in stages:
            await stage.initialize(ctx)
    except BaseException:
        await ctx.resources.aclose()
        raise

    print(f"[Pipeline] 已加载 {len(stages)} 个 Stage")

    return PipelineDispatcher(stages, ctx)


# 单例 Pipeline
_pipeline: PipelineDispatcher | None = None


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
    global _pipeline

    if _pipeline is None:
        _pipeline = await create_pipeline(config, bot)

    return _pipeline


async def close_pipeline() -> None:
    """退出时释放当前管道的向量、视觉客户端和后台保存任务。"""
    global _pipeline
    pipeline, _pipeline = _pipeline, None
    if pipeline is not None and pipeline.context is not None:
        await pipeline.context.resources.aclose()
