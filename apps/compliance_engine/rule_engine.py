"""
合规规则引擎
调度执行所有合规规则检查，生成检查报告
"""

from typing import List, Dict, Optional, Any
from datetime import datetime

from core.models import (
    ComplianceRule,
    ComplianceCheckResult,
    ComplianceIssue,
    ComplianceSeverity,
    BidDocument,
    TenderClause,
    TenderDocument,
)
from core.utils import generate_id, now

from .rule_registry import rule_registry
from .rule_handlers import RuleHandler
from config.compliance_rules import (
    default_rules,
    get_rule_by_id,
    add_rule,
    get_rules_by_type,
)


class ComplianceEngine:
    """
    合规规则引擎
    提供合规检查、规则管理、报告生成等功能
    """

    def __init__(self):
        self._custom_rules: List[ComplianceRule] = []
        self._check_history: List[ComplianceCheckResult] = []

    def run_check(
        self,
        bid: BidDocument,
        tender_doc: Optional[TenderDocument] = None,
        rule_ids: Optional[List[str]] = None,
        **kwargs,
    ) -> ComplianceCheckResult:
        """
        执行合规检查
        Args:
            bid: 标书文档
            tender_doc: 招标文件（可选，用于硬性条款检查）
            rule_ids: 指定要执行的规则ID列表（None表示执行所有启用的规则）
        Returns:
            检查结果
        """
        tender_clauses = tender_doc.clauses if tender_doc else None

        # 获取要执行的规则
        rules = self._get_rules_to_run(rule_ids)

        all_issues: List[ComplianceIssue] = []
        passed_rules = 0
        executed_rules = 0

        for rule in rules:
            if not rule.enabled:
                continue

            executed_rules += 1
            issues = self._run_single_rule(rule, bid, tender_clauses, **kwargs)

            if not issues:
                passed_rules += 1
            else:
                all_issues.extend(issues)

        # 构建结果
        result = ComplianceCheckResult(
            id=generate_id("check"),
            bid_id=bid.id,
            issues=all_issues,
            total_rules=executed_rules,
            passed_rules=passed_rules,
            checked_at=now(),
            is_passed=self._calculate_pass_status(all_issues),
        )

        self._check_history.append(result)

        return result

    def _get_rules_to_run(self, rule_ids: Optional[List[str]]) -> List[ComplianceRule]:
        """获取要执行的规则列表"""
        if rule_ids:
            rules = []
            for rid in rule_ids:
                rule = get_rule_by_id(rid)
                if rule:
                    rules.append(rule)
            return rules
        else:
            return default_rules() + self._custom_rules

    def _run_single_rule(
        self,
        rule: ComplianceRule,
        bid: BidDocument,
        tender_clauses: Optional[List[TenderClause]],
        **kwargs,
    ) -> List[ComplianceIssue]:
        """
        执行单条规则
        根据 rule_handler 或 rule_type 选择对应的处理器
        """
        # 优先使用指定的 handler
        handler_name = rule.rule_handler
        if not handler_name:
            # 根据 rule_type 映射默认 handler
            handler_map = {
                "mandatory_clause": "mandatory_clause",
                "format_check": "format_check",
                "content_check": "content_check",
                "structure_check": "structure_check",
                "custom": "custom",
            }
            handler_name = handler_map.get(rule.rule_type.value, "custom")

        # 获取处理器
        handler = rule_registry.get_handler(handler_name)
        if not handler:
            # 处理器不存在，使用自定义处理器
            handler = rule_registry.get_handler("custom")

        if handler and isinstance(handler, RuleHandler):
            return handler.check(rule, bid, tender_clauses, **kwargs)

        return []

    def _calculate_pass_status(self, issues: List[ComplianceIssue]) -> bool:
        """计算是否通过（有 CRITICAL 级别问题则不通过）"""
        for issue in issues:
            if issue.severity == ComplianceSeverity.CRITICAL:
                return False
        return True

    def check_rule(self, rule_id: str, bid: BidDocument, **kwargs) -> List[ComplianceIssue]:
        """执行单条规则检查"""
        rule = get_rule_by_id(rule_id)
        if not rule:
            return []

        return self._run_single_rule(rule, bid, None, **kwargs)

    def add_custom_rule(self, rule: ComplianceRule) -> ComplianceRule:
        """
        添加自定义规则
        扩展点：通过此方法可以动态添加新的合规规则

        使用示例：
            from core.models import ComplianceRule, ComplianceRuleType, ComplianceSeverity

            new_rule = ComplianceRule(
                id="",
                name="检查保密承诺",
                description="检查标书中是否包含保密承诺",
                rule_type=ComplianceRuleType.CUSTOM,
                severity=ComplianceSeverity.WARNING,
                enabled=True,
                config={
                    "check_type": "keyword_presence",
                    "pattern": "保密",
                    "expected_result": True,
                },
                rule_handler="custom",
            )
            engine.add_custom_rule(new_rule)
        """
        if not rule.id:
            rule.id = generate_id("rule")
        self._custom_rules.append(rule)
        return rule

    def list_all_rules(self) -> List[ComplianceRule]:
        """列出所有规则（内置 + 自定义）"""
        return default_rules() + self._custom_rules

    def list_enabled_rules(self) -> List[ComplianceRule]:
        """列出所有启用的规则"""
        return [r for r in self.list_all_rules() if r.enabled]

    def get_check_history(self, bid_id: Optional[str] = None) -> List[ComplianceCheckResult]:
        """获取检查历史"""
        if bid_id:
            return [r for r in self._check_history if r.bid_id == bid_id]
        return list(self._check_history)

    def get_latest_result(self, bid_id: str) -> Optional[ComplianceCheckResult]:
        """获取最新的检查结果"""
        history = self.get_check_history(bid_id)
        if history:
            return history[-1]
        return None

    def generate_report(self, result: ComplianceCheckResult, format: str = "text") -> str:
        """
        生成检查报告
        Args:
            result: 检查结果
            format: 报告格式（text/markdown）
        Returns:
            报告内容
        """
        if format == "markdown":
            return self._generate_markdown_report(result)
        else:
            return self._generate_text_report(result)

    def _generate_text_report(self, result: ComplianceCheckResult) -> str:
        """生成文本格式报告"""
        lines = []
        lines.append("=" * 60)
        lines.append("合规检查报告")
        lines.append("=" * 60)
        lines.append(f"检查时间：{result.checked_at.strftime('%Y-%m-%d %H:%M:%S')}")
        lines.append(f"检查规则：{result.total_rules} 条")
        lines.append(f"通过规则：{result.passed_rules} 条")
        lines.append(f"问题数量：{len(result.issues)} 个")
        lines.append(f"检查结果：{'通过' if result.is_passed else '未通过'}")
        lines.append("")

        # 按严重程度分组
        critical_issues = [i for i in result.issues if i.severity == ComplianceSeverity.CRITICAL]
        warning_issues = [i for i in result.issues if i.severity == ComplianceSeverity.WARNING]
        info_issues = [i for i in result.issues if i.severity == ComplianceSeverity.INFO]

        if critical_issues:
            lines.append(f"【严重问题】({len(critical_issues)})")
            for i, issue in enumerate(critical_issues, 1):
                lines.append(f"  {i}. {issue.message}")
                if issue.suggestion:
                    lines.append(f"     建议：{issue.suggestion}")
            lines.append("")

        if warning_issues:
            lines.append(f"【警告】({len(warning_issues)})")
            for i, issue in enumerate(warning_issues, 1):
                lines.append(f"  {i}. {issue.message}")
                if issue.suggestion:
                    lines.append(f"     建议：{issue.suggestion}")
            lines.append("")

        if info_issues:
            lines.append(f"【提示】({len(info_issues)})")
            for i, issue in enumerate(info_issues, 1):
                lines.append(f"  {i}. {issue.message}")
            lines.append("")

        lines.append("=" * 60)
        return "\n".join(lines)

    def _generate_markdown_report(self, result: ComplianceCheckResult) -> str:
        """生成 Markdown 格式报告"""
        lines = []
        lines.append("# 合规检查报告")
        lines.append("")
        lines.append(f"- **检查时间**：{result.checked_at.strftime('%Y-%m-%d %H:%M:%S')}")
        lines.append(f"- **检查规则**：{result.total_rules} 条")
        lines.append(f"- **通过规则**：{result.passed_rules} 条")
        lines.append(f"- **问题数量**：{len(result.issues)} 个")
        lines.append(f"- **检查结果**：{'✅ 通过' if result.is_passed else '❌ 未通过'}")
        lines.append("")

        # 按严重程度分组
        critical_issues = [i for i in result.issues if i.severity == ComplianceSeverity.CRITICAL]
        warning_issues = [i for i in result.issues if i.severity == ComplianceSeverity.WARNING]
        info_issues = [i for i in result.issues if i.severity == ComplianceSeverity.INFO]

        if critical_issues:
            lines.append(f"## 🔴 严重问题 ({len(critical_issues)})")
            lines.append("")
            for i, issue in enumerate(critical_issues, 1):
                lines.append(f"### {i}. {issue.message}")
                if issue.suggestion:
                    lines.append(f"> **建议**：{issue.suggestion}")
                lines.append("")

        if warning_issues:
            lines.append(f"## 🟡 警告 ({len(warning_issues)})")
            lines.append("")
            for i, issue in enumerate(warning_issues, 1):
                lines.append(f"### {i}. {issue.message}")
                if issue.suggestion:
                    lines.append(f"> **建议**：{issue.suggestion}")
                lines.append("")

        if info_issues:
            lines.append(f"## 🔵 提示 ({len(info_issues)})")
            lines.append("")
            for i, issue in enumerate(info_issues, 1):
                lines.append(f"### {i}. {issue.message}")
            lines.append("")

        return "\n".join(lines)

    def register_handler(self, handler_name: str, handler_class) -> None:
        """
        注册自定义规则处理器
        扩展点：通过此方法注册新的规则处理器类型

        使用示例：
            class MyRuleHandler(RuleHandler):
                def check(self, rule, bid, tender_clauses=None, **kwargs):
                    # 自定义检查逻辑
                    return issues

            engine.register_handler("my_rule", MyRuleHandler)
        """
        rule_registry.register(handler_name, handler_class)

    def get_available_handlers(self) -> List[str]:
        """获取所有可用的规则处理器"""
        return rule_registry.get_handler_names()
