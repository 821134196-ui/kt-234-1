"""
配置模块
提供合规规则、模板配置等全局配置
"""

from .compliance_rules import default_rules, get_rule_by_id, add_rule
from .templates import default_templates

__all__ = [
    "default_rules",
    "get_rule_by_id",
    "add_rule",
    "default_templates",
]
