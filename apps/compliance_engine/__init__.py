"""
合规规则引擎模块
提供可配置的合规检查能力，支持动态扩展规则

核心设计：
- 规则处理器注册表（RuleRegistry）：所有规则处理器在此注册
- 规则配置（ComplianceRule）：定义规则的参数和行为
- 规则引擎（ComplianceEngine）：调度执行所有规则检查
- 扩展点：通过注册自定义规则处理器实现新规则
"""

from .rule_engine import ComplianceEngine
from .rule_handlers import (
    RuleHandler,
    MandatoryClauseHandler,
    ContentCheckHandler,
    StructureCheckHandler,
    FormatCheckHandler,
    CustomRuleHandler,
)
from .rule_registry import rule_registry

__all__ = [
    "ComplianceEngine",
    "RuleHandler",
    "MandatoryClauseHandler",
    "ContentCheckHandler",
    "StructureCheckHandler",
    "FormatCheckHandler",
    "CustomRuleHandler",
    "rule_registry",
]
