"""
规则处理器注册表
核心扩展点：所有合规规则处理器通过此注册表进行管理

新增规则的两种方式：
1. 配置方式：使用内置处理器，新增 ComplianceRule 配置即可
2. 代码方式：继承 RuleHandler，注册到 rule_registry
"""

from typing import Dict, Type, Optional
from abc import ABC, abstractmethod


class RuleRegistry:
    """
    规则处理器注册表
    单例模式，全局唯一
    """

    def __init__(self):
        self._handlers: Dict[str, Type] = {}
        self._handler_instances: Dict[str, object] = {}

    def register(self, handler_name: str, handler_class: Type) -> None:
        """
        注册规则处理器
        Args:
            handler_name: 处理器名称（唯一标识）
            handler_class: 处理器类（需继承 RuleHandler）
        """
        self._handlers[handler_name] = handler_class

    def unregister(self, handler_name: str) -> bool:
        """
        注销规则处理器
        Args:
            handler_name: 处理器名称
        Returns:
            是否成功
        """
        if handler_name in self._handlers:
            del self._handlers[handler_name]
            if handler_name in self._handler_instances:
                del self._handler_instances[handler_name]
            return True
        return False

    def get_handler(self, handler_name: str):
        """
        获取规则处理器实例（单例）
        Args:
            handler_name: 处理器名称
        Returns:
            处理器实例
        """
        if handler_name not in self._handlers:
            return None

        if handler_name not in self._handler_instances:
            handler_class = self._handlers[handler_name]
            self._handler_instances[handler_name] = handler_class()

        return self._handler_instances[handler_name]

    def has_handler(self, handler_name: str) -> bool:
        """检查是否存在指定处理器"""
        return handler_name in self._handlers

    def list_handlers(self) -> Dict[str, Type]:
        """列出所有已注册的处理器"""
        return dict(self._handlers)

    def get_handler_names(self) -> list:
        """获取所有处理器名称"""
        return list(self._handlers.keys())


# 全局单例
rule_registry = RuleRegistry()


def register_rule_handler(handler_name: str):
    """
    装饰器：注册规则处理器
    使用方式：
        @register_rule_handler("my_custom_rule")
        class MyCustomRuleHandler(RuleHandler):
            ...
    """
    def decorator(cls):
        rule_registry.register(handler_name, cls)
        return cls
    return decorator
