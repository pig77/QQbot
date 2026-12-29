"""按配置别名创建和复用 LangChain 聊天模型，不依赖 QQ 或会话数据。"""

from contextlib import AsyncExitStack
from threading import Lock

from httpx import AsyncClient, Client
from langchain.chat_models import BaseChatModel, init_chat_model

from qqbot.config.settings import load_settings


_models: dict[str, BaseChatModel] = {}
_resources = AsyncExitStack()
_lock = Lock()


def get_llm(name: str | None = None) -> BaseChatModel:
    """获取指定别名的模型，省略时使用默认值。消息、工具和生成参数由每次请求提供。"""
    # 只锁住缓存和创建过程，模型调用在锁外执行，不同请求可并发处理。
    with _lock:
        settings = load_settings()
        alias = settings.resolve_alias(name)
        if alias in _models:
            return _models[alias]

        config = settings.models[alias]
        # 两个适配器都需要同步和异步连接。显式提供连接池，退出时只关闭本工厂的资源，
        # 避免关闭 LangChain 默认共享的连接池后，重新创建的模型仍拿到已关闭的连接。
        client = _resources.enter_context(Client())
        async_client = AsyncClient()
        _resources.push_async_callback(async_client.aclose)

        model = init_chat_model(
            model=config.model,
            model_provider=config.provider,
            base_url=str(config.base_url),
            api_key=settings.api_key_for(config),
            timeout=config.timeout,
            stream_usage=True,
            http_client=client,
            http_async_client=async_client,
            http_socket_options=(),  # 由上面的 HTTPX 客户端处理系统代理和连接选项。
        )
        _models[alias] = model
        return model


async def close_llms() -> None:
    """请求处理结束后清空模型缓存，并关闭所有连接池。允许重复调用。"""
    with _lock:
        _models.clear()
        resources = _resources.pop_all()
    await resources.aclose()
