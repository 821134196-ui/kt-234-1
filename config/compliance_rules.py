"""
默认合规规则配置
定义系统内置的合规检查规则
"""

from typing import List, Dict, Optional
from core.models import (
    ComplianceRule,
    ComplianceRuleType,
    ComplianceSeverity,
)
from core.utils import generate_id


_rules_store: Dict[str, ComplianceRule] = {}


def _init_default_rules():
    """初始化默认规则"""
    default_rule_list = [
        ComplianceRule(
            id=generate_id("rule"),
            name="硬性条款必须响应",
            description="检查标书中是否对所有标记为硬性的招标条款做出了响应",
            rule_type=ComplianceRuleType.MANDATORY_CLAUSE,
            severity=ComplianceSeverity.CRITICAL,
            enabled=True,
            config={
                "check_scope": "all",
                "required_response": True,
            },
        ),
        ComplianceRule(
            id=generate_id("rule"),
            name="资质证明完整性",
            description="检查是否包含了招标要求的全部资质证明文件",
            rule_type=ComplianceRuleType.CONTENT_CHECK,
            severity=ComplianceSeverity.CRITICAL,
            enabled=True,
            config={
                "required_keywords": [
                    "营业执照",
                    "资质证书",
                    "ISO9001",
                    "质量管理体系",
                ],
                "min_occurrence": 1,
                "check_sections": ["资质证明文件"],
            },
        ),
        ComplianceRule(
            id=generate_id("rule"),
            name="技术方案完整性",
            description="检查技术方案章节是否包含必要的技术内容",
            rule_type=ComplianceRuleType.STRUCTURE_CHECK,
            severity=ComplianceSeverity.WARNING,
            enabled=True,
            config={
                "required_subsections": [
                    "项目概述",
                    "技术架构",
                    "功能实现",
                    "性能指标",
                ],
            },
        ),
        ComplianceRule(
            id=generate_id("rule"),
            name="商务响应完整性",
            description="检查商务响应章节是否包含必要的商务内容",
            rule_type=ComplianceRuleType.STRUCTURE_CHECK,
            severity=ComplianceSeverity.WARNING,
            enabled=True,
            config={
                "required_subsections": [
                    "投标函",
                    "报价一览表",
                    "付款方式",
                    "交货期",
                    "质保期",
                ],
            },
        ),
        ComplianceRule(
            id=generate_id("rule"),
            name="标书结构完整性",
            description="检查标书是否包含所有必要的核心章节",
            rule_type=ComplianceRuleType.STRUCTURE_CHECK,
            severity=ComplianceSeverity.CRITICAL,
            enabled=True,
            config={
                "required_sections": [
                    "技术方案",
                    "商务响应",
                    "资质证明文件",
                    "项目实施方案",
                ],
            },
        ),
        ComplianceRule(
            id=generate_id("rule"),
            name="字数要求检查",
            description="检查各章节是否满足最低字数要求",
            rule_type=ComplianceRuleType.CONTENT_CHECK,
            severity=ComplianceSeverity.WARNING,
            enabled=True,
            config={
                "min_words_per_section": 500,
                "exclude_sections": ["封面", "目录", "封底"],
            },
        ),
        ComplianceRule(
            id=generate_id("rule"),
            name="报价格式检查",
            description="检查报价是否按照招标文件要求的格式呈现",
            rule_type=ComplianceRuleType.FORMAT_CHECK,
            severity=ComplianceSeverity.WARNING,
            enabled=True,
            config={
                "require_table": True,
                "require_total": True,
                "currency": "CNY",
            },
        ),
        ComplianceRule(
            id=generate_id("rule"),
            name="项目经理资质检查",
            description="检查是否明确指定了项目经理及其资质",
            rule_type=ComplianceRuleType.CONTENT_CHECK,
            severity=ComplianceSeverity.CRITICAL,
            enabled=True,
            config={
                "required_keywords": ["项目经理", "项目负责人"],
                "min_occurrence": 1,
            },
        ),
    ]

    for rule in default_rule_list:
        _rules_store[rule.id] = rule


_init_default_rules()


def default_rules() -> List[ComplianceRule]:
    """获取所有默认规则"""
    return list(_rules_store.values())


def get_rule_by_id(rule_id: str) -> Optional[ComplianceRule]:
    """根据ID获取规则"""
    return _rules_store.get(rule_id)


def add_rule(rule: ComplianceRule) -> ComplianceRule:
    """
    新增规则
    扩展点：通过此方法可以动态添加新的合规规则

    示例：
        new_rule = ComplianceRule(
            id=generate_id("rule"),
            name="新规则名称",
            description="规则描述",
            rule_type=ComplianceRuleType.CUSTOM,
            severity=ComplianceSeverity.WARNING,
            config={"custom_param": "value"},
            rule_handler="custom_handler_name",
        )
        add_rule(new_rule)
    """
    if not rule.id:
        rule.id = generate_id("rule")
    _rules_store[rule.id] = rule
    return rule


def update_rule(rule_id: str, **kwargs) -> Optional[ComplianceRule]:
    """更新规则配置"""
    rule = _rules_store.get(rule_id)
    if rule:
        for key, value in kwargs.items():
            if hasattr(rule, key):
                setattr(rule, key, value)
        return rule
    return None


def delete_rule(rule_id: str) -> bool:
    """删除规则"""
    if rule_id in _rules_store:
        del _rules_store[rule_id]
        return True
    return False


def get_rules_by_type(rule_type: ComplianceRuleType) -> List[ComplianceRule]:
    """按类型获取规则"""
    return [r for r in _rules_store.values() if r.rule_type == rule_type and r.enabled]
