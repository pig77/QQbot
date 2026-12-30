"""加载并校验 QQbot 的启动配置。导入本模块不会读取 .env 或连接外部服务。"""

from functools import cache
from ipaddress import ip_address
from pathlib import Path
from typing import Literal

from dotenv import load_dotenv
from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    HttpUrl,
    PositiveInt,
    SecretStr,
    ValidationError,
    ValidationInfo,
    field_validator,
    model_validator,
)
from pydantic_settings import BaseSettings, SettingsConfigDict


# 路径以本文件为准，从其他目录启动时也只使用项目根目录的 .env。
ENV_FILE = Path(__file__).resolve().parents[2] / ".env"


ToolRole = Literal["private", "member", "admin", "owner"]
ALL_ROLES = frozenset({"private", "member", "admin", "owner"})


class ToolRoles(BaseModel):
    """列出聊天入口允许启用的工具。角色按名单精确匹配，off 表示全员关闭。"""

    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)

    share_qq_music: frozenset[ToolRole] = ALL_ROLES
    tavily_search: frozenset[ToolRole] = ALL_ROLES
    analyze_image: frozenset[ToolRole] = ALL_ROLES
    # 目前记忆库只能按会话检索。群内尚不能区分个人记忆和共享记忆。
    query_memory: frozenset[Literal["private"]] = frozenset({"private"})

    @field_validator("*", mode="before")
    @classmethod
    def parse_roles(cls, value):
        if isinstance(value, str):
            value = value.strip().lower()
            return [] if value in ("", "off") else [role.strip() for role in value.split(",")]
        return value


class ModelSettings(BaseModel):
    """一个聊天模型的连接参数。多个别名可以引用同一份服务密钥。"""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, hide_input_in_errors=True)

    provider: Literal["openai", "deepseek"]
    model: str = Field(min_length=1)
    # 严格模式会拒绝漏写斜杠等拼写错误，避免自动修正成另一个地址。
    base_url: HttpUrl = Field(strict=True)
    api_key_env: Literal["DASHSCOPE_API_KEY", "DEEPSEEK_API_KEY"]
    timeout: PositiveInt = 60

    @field_validator("base_url")
    @classmethod
    def check_base_url(cls, url: HttpUrl) -> HttpUrl:
        """基础地址会随配置导出，禁止把凭据或请求参数写进地址。"""
        if url.username or url.password or url.query or url.fragment:
            raise ValueError("基础地址不能包含用户信息、查询参数或片段")
        return url


class Settings(BaseSettings):
    """一份进程内的配置。models 只保留通过校验且已提供密钥的模型。"""

    model_config = SettingsConfigDict(
        env_nested_delimiter="__",
        enable_decoding=False,  # 每个字段单独填写，避免把环境变量值当成 JSON 解析。
        hide_input_in_errors=True,
    )

    # Pydantic 按声明顺序校验。先确定默认别名，才能判断哪个模型配置出错时要停止启动。
    default_model: str = "qwen"
    models: dict[str, ModelSettings] = Field(default_factory=dict)
    # 摘要在启动时选定，随后切换某个会话的聊天模型不会改变它。
    summary_model: str = ""
    embedding_provider: Literal["off", "qwen", "ollama"] = "off"
    embedding_model: str = ""
    embedding_dimensions: PositiveInt = 1024
    vision_model: str = "qwen-vl-plus"
    image_gen_model: str = "wan2.7-image"
    tool_roles: ToolRoles = Field(default_factory=ToolRoles)

    # 离线检查模型配置不需要连接 QQ。启动 QQ 适配器时必须提供非空令牌。
    onebot_host: str = "127.0.0.1"
    onebot_port: int = Field(default=6199, ge=1, le=65535)
    onebot_allowed_ips: list[str] = Field(default_factory=lambda: ["127.0.0.1", "::1"])
    onebot_access_token: SecretStr = Field(default="", exclude=True, repr=False)

    # 即使打印或导出整个配置，也不包含密钥字段。
    dashscope_api_key: SecretStr = Field(default="", exclude=True, repr=False)
    deepseek_api_key: SecretStr = Field(default="", exclude=True, repr=False)
    tavily_api_key: SecretStr = Field(default="", exclude=True, repr=False)
    vision_api_key: SecretStr = Field(default="", exclude=True, repr=False)
    image_gen_api_key: SecretStr = Field(default="", exclude=True, repr=False)

    @field_validator(
        "onebot_access_token",
        "dashscope_api_key", "deepseek_api_key", "tavily_api_key", "vision_api_key", "image_gen_api_key",
        "summary_model", "embedding_model", "vision_model", "image_gen_model", mode="before",
    )
    @classmethod
    def strip_optional(cls, value: str | SecretStr) -> str | SecretStr:
        """去掉复制时带入的空白，只有空格的值按未配置处理。"""
        return value.strip() if isinstance(value, str) else value

    @field_validator("onebot_host")
    @classmethod
    def check_host(cls, value: str) -> str:
        return str(ip_address(value.strip()))

    @field_validator("onebot_allowed_ips", mode="before")
    @classmethod
    def check_sources(cls, value: str | list[str]) -> list[str]:
        """只接受具体的来源地址，避免将监听所有网卡误当作信任所有来源。"""
        addresses = value.split(",") if isinstance(value, str) else value
        if not addresses:
            raise ValueError("ONEBOT_ALLOWED_IPS 至少需要一个来源地址")
        ips = [ip_address(item.strip()) for item in addresses]
        if any(ip.is_unspecified for ip in ips):
            raise ValueError("ONEBOT_ALLOWED_IPS 需要填写具体的来源地址")
        return [str(ip) for ip in ips]

    @field_validator("default_model")
    @classmethod
    def normalize_default(cls, name: str) -> str:
        """只有未设置时才用 qwen，显式留空通常是配置失误。"""
        name = name.strip().lower()
        if not name:
            raise ValueError("DEFAULT_MODEL 不能为空")
        return name

    @field_validator("models", mode="before")
    @classmethod
    def parse_models(cls, models: dict, info: ValidationInfo) -> dict[str, ModelSettings]:
        """逐个校验别名，避免示例中尚未填完的备用模型影响启动。"""
        if not isinstance(models, dict):
            raise ValueError("请用 MODELS__别名__字段名 配置模型")
        available = {}
        for alias, fields in models.items():
            try:
                available[alias] = ModelSettings.model_validate(fields)
            except ValidationError as exc:
                if alias != info.data.get("default_model"):
                    continue
                # 报出可以在 .env 中直接搜索的字段名，不回显用户填写的值。
                error = exc.errors(include_input=False)[0]
                field = "__".join(("MODELS", alias, *error["loc"])).upper()
                reason = {
                    "provider": "请填写 openai 或 deepseek",
                    "model": "请填写模型 ID",
                    "base_url": "请填写有效的 HTTP 或 HTTPS 地址，不能带凭据、查询参数或片段",
                    "api_key_env": "请填写 DASHSCOPE_API_KEY 或 DEEPSEEK_API_KEY 这两个变量名之一",
                    "timeout": "超时秒数必须是正整数",
                }.get("__".join(error["loc"]), "请检查模型字段名和格式")
                raise ValueError(f"{field} 配置无效，{reason}") from None
        return available

    def api_key_for(self, model: ModelSettings) -> SecretStr:
        """仅从已声明的聊天服务取密钥，模型配置不能指定任意系统变量。"""
        return {
            "DASHSCOPE_API_KEY": self.dashscope_api_key,
            "DEEPSEEK_API_KEY": self.deepseek_api_key,
        }[model.api_key_env]

    @model_validator(mode="after")
    def check_services(self) -> "Settings":
        """默认模型必须能用。缺少凭据时只停用对应的可选服务。"""
        if self.default_model not in self.models:
            raise ValueError("DEFAULT_MODEL 未匹配到已配置的模型别名")

        for alias, model in list(self.models.items()):
            if self.api_key_for(model):
                continue
            if alias == self.default_model:
                raise ValueError(f"默认模型缺少 {model.api_key_env}")
            del self.models[alias]

        self.summary_model = self.summary_model.lower() or self.default_model
        if self.embedding_provider == "qwen" and not self.dashscope_api_key:
            self.embedding_provider = "off"
        return self

    def resolve_alias(self, name: str | None = None) -> str:
        """配置查询和工厂缓存共用同一个别名。只有省略别名时才使用默认值。"""
        alias = self.default_model if name is None else name.strip().lower()
        if alias not in self.models:
            raise ValueError("模型别名不存在或该模型配置不完整")
        return alias

    def get_model(self, name: str | None = None) -> ModelSettings:
        """按别名获取已校验的聊天模型配置。"""
        return self.models[self.resolve_alias(name)]


@cache
def load_settings() -> Settings:
    """首次调用时加载并校验配置，系统或 Supervisor 已设置的值优先。"""
    # 关闭变量替换，防止密钥被展开到模型名称等可展示的字段里。
    load_dotenv(ENV_FILE, override=False, encoding="utf-8-sig", interpolate=False)
    return Settings()


if __name__ == "__main__":
    # 独立复查默认模型的配置，尚未接入 QQ，也不会向模型发送请求。
    try:
        settings = load_settings()
    except ValidationError as exc:
        error = exc.errors(include_input=False)[0]
        if error["loc"] == ("embedding_provider",):
            raise SystemExit("EMBEDDING_PROVIDER 请填写 off、qwen 或 ollama") from None
        raise SystemExit(error["msg"].removeprefix("Value error, ")) from None
    print(f"{settings.default_model} | {settings.get_model().model} | 配置可用")
