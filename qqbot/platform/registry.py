# coding = utf8
"""注册器"""

from qqbot.platform.schemas.register_data import RegisterData

# 全局注册表：存储 adapter 元数据
adapter_registry: dict[str, RegisterData] = {}
# 全局映射表：存储 adapter 类型名称到类的映射
adapter_cls_map: dict[str, type] = {}


def register_platform_adapter(
    adapter_name: str,
    desc: str,
):
    """
    用于注册的带参装饰器
    :param adapter_name: 适配器名称
    :param desc: 适配器描述
    :return:
    """

    def decorator(cls: type):
        """

        :param cls:
        :return:
        """
        if adapter_name in adapter_cls_map:
            raise ValueError(
                f"服务适配器 {adapter_name} 已经注册过了，可能发生了适配器命名冲突。",
            )

        rd = RegisterData(
            id=adapter_name,
            name=adapter_name,
            description=desc,
        )

        # 注册到全局表
        adapter_cls_map[adapter_name] = cls
        adapter_registry[adapter_name] = rd
        print(f"适配器 {adapter_name} 已注册")
        return cls

    return decorator
