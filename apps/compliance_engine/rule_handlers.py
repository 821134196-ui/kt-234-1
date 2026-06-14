"""
规则处理器
定义各类合规检查的具体实现

内置处理器：
- MandatoryClauseHandler: 硬性条款响应检查
- ContentCheckHandler: 内容检查（关键词、字数等）
- StructureCheckHandler: 结构完整性检查
- FormatCheckHandler: 格式检查
- CustomRuleHandler: 自定义规则（可通过配置扩展）

扩展方式：
1. 继承 RuleHandler 基类
2. 实现 check 方法
3. 通过 rule_registry.register() 或 @register_rule_handler 装饰器注册
"""

import re
from typing import List, Dict, Any, Optional
from abc import ABC, abstractmethod

from core.models import (
    ComplianceRule,
    ComplianceIssue,
    ComplianceSeverity,
    BidDocument,
    Section,
    TenderClause,
)
from core.utils import count_words, flatten_sections

from .rule_registry import rule_registry, register_rule_handler


class RuleHandler(ABC):
    """
    规则处理器基类
    所有自定义规则处理器必须继承此类
    """

    handler_name: str = "base"

    def __init__(self):
        pass

    @abstractmethod
    def check(
        self,
        rule: ComplianceRule,
        bid: BidDocument,
        tender_clauses: Optional[List[TenderClause]] = None,
        **kwargs,
    ) -> List[ComplianceIssue]:
        """
        执行合规检查
        Args:
            rule: 合规规则配置
            bid: 标书文档
            tender_clauses: 招标条款（可选）
        Returns:
            合规问题列表
        """
        pass

    def _create_issue(
        self,
        rule: ComplianceRule,
        message: str,
        section_id: Optional[str] = None,
        location: Optional[str] = None,
        suggestion: Optional[str] = None,
    ) -> ComplianceIssue:
        """创建合规问题"""
        return ComplianceIssue(
            rule_id=rule.id,
            rule_name=rule.name,
            severity=rule.severity,
            message=message,
            section_id=section_id,
            location=location,
            suggestion=suggestion,
        )


@register_rule_handler("mandatory_clause")
class MandatoryClauseHandler(RuleHandler):
    """
    硬性条款响应检查
    检查标书中是否对所有硬性招标条款做出了响应

    config 配置：
    - check_scope: 检查范围（"all" / 指定章节列表）
    - required_response: 是否必须有明确响应
    - response_keywords: 响应关键词列表
    """

    handler_name = "mandatory_clause"

    def check(
        self,
        rule: ComplianceRule,
        bid: BidDocument,
        tender_clauses: Optional[List[TenderClause]] = None,
        **kwargs,
    ) -> List[ComplianceIssue]:
        issues = []

        if not tender_clauses:
            return issues

        # 获取所有硬性条款
        mandatory_clauses = [c for c in tender_clauses if c.is_mandatory]

        # 获取标书所有内容
        all_content = "\n".join(s.content for s in bid.sections)

        # 响应关键词
        response_keywords = rule.config.get(
            "response_keywords",
            ["响应", "满足", "符合", "承诺", "保证", "完全响应"],
        )

        for clause in mandatory_clauses:
            clause_text = clause.title + clause.content
            has_response = False

            # 检查标书中是否提到了该条款的关键词
            clause_keywords = self._extract_clause_keywords(clause)
            matched_keywords = [kw for kw in clause_keywords if kw in all_content]

            # 如果有关键词匹配，再检查是否有响应类词汇
            if matched_keywords:
                for section in bid.sections:
                    if any(kw in section.content for kw in clause_keywords):
                        if any(rkw in section.content for rkw in response_keywords):
                            has_response = True
                            break

            if not has_response and len(clause.content) > 10:
                issues.append(
                    self._create_issue(
                        rule=rule,
                        message=f"硬性条款未明确响应：{clause.title}",
                        section_id=None,
                        location=f"招标条款（第{clause.page_number}页）" if clause.page_number else None,
                        suggestion=f"请在标书中明确响应该条款要求，使用'响应'、'满足'、'符合'等词汇表明态度",
                    )
                )

        return issues

    def _extract_clause_keywords(self, clause: TenderClause) -> List[str]:
        """提取条款关键词"""
        keywords = []
        # 简单提取：标题中的核心词汇
        title_words = re.findall(r"[\u4e00-\u9fa5a-zA-Z0-9]+", clause.title)
        keywords.extend([w for w in title_words if len(w) > 2])
        return keywords[:5]


@register_rule_handler("content_check")
class ContentCheckHandler(RuleHandler):
    """
    内容检查处理器
    检查内容是否满足关键词、字数等要求

    config 配置：
    - required_keywords: 必填关键词列表
    - min_occurrence: 最少出现次数
    - max_occurrence: 最多出现次数
    - min_words: 最少字数
    - max_words: 最多字数
    - check_sections: 检查的章节列表（空表示全部）
    - exclude_sections: 排除的章节列表
    """

    handler_name = "content_check"

    def check(
        self,
        rule: ComplianceRule,
        bid: BidDocument,
        tender_clauses: Optional[List[TenderClause]] = None,
        **kwargs,
    ) -> List[ComplianceIssue]:
        issues = []

        config = rule.config
        required_keywords = config.get("required_keywords", [])
        min_occurrence = config.get("min_occurrence", 1)
        min_words = config.get("min_words", 0)
        check_sections = config.get("check_sections", [])
        exclude_sections = config.get("exclude_sections", [])

        # 过滤要检查的章节
        sections_to_check = []
        for section in bid.sections:
            if exclude_sections and section.title in exclude_sections:
                continue
            if check_sections and section.title not in check_sections:
                continue
            sections_to_check.append(section)

        # 检查关键词
        if required_keywords:
            total_occurrences = 0
            missing_keywords = []

            for keyword in required_keywords:
                count = sum(s.content.count(keyword) for s in sections_to_check)
                total_occurrences += count
                if count < min_occurrence:
                    missing_keywords.append((keyword, count))

            if missing_keywords:
                missing_desc = ", ".join(
                    f"{kw}（出现{cnt}次）" for kw, cnt in missing_keywords
                )
                issues.append(
                    self._create_issue(
                        rule=rule,
                        message=f"缺少必要内容关键词：{missing_desc}",
                        suggestion=f"请在标书相关章节补充上述关键词，每个关键词至少出现{min_occurrence}次",
                    )
                )

        # 检查字数
        if min_words > 0:
            for section in sections_to_check:
                word_count = count_words(section.content)
                if word_count < min_words and word_count > 0:
                    issues.append(
                        self._create_issue(
                            rule=rule,
                            message=f"章节「{section.title}」字数不足：当前{word_count}字，要求至少{min_words}字",
                            section_id=section.id,
                            suggestion="请补充完善该章节内容，达到最低字数要求",
                        )
                    )

        return issues


@register_rule_handler("structure_check")
class StructureCheckHandler(RuleHandler):
    """
    结构完整性检查
    检查标书结构是否完整，是否包含必需的章节

    config 配置：
    - required_sections: 必填章节标题列表
    - required_subsections: 必填写子章节列表
    - check_hierarchy: 是否检查层级结构
    - allow_alternative_titles: 是否允许替代标题
    """

    handler_name = "structure_check"

    def check(
        self,
        rule: ComplianceRule,
        bid: BidDocument,
        tender_clauses: Optional[List[TenderClause]] = None,
        **kwargs,
    ) -> List[ComplianceIssue]:
        issues = []

        config = rule.config
        required_sections = config.get("required_sections", [])
        required_subsections = config.get("required_subsections", [])

        all_section_titles = [s.title for s in bid.sections]

        # 检查必填章节
        if required_sections:
            missing_sections = []
            for req_section in required_sections:
                if not self._section_exists(req_section, all_section_titles):
                    missing_sections.append(req_section)

            if missing_sections:
                issues.append(
                    self._create_issue(
                        rule=rule,
                        message=f"缺少必需章节：{', '.join(missing_sections)}",
                        suggestion=f"请在标书中添加上述必需章节，确保标书结构完整",
                    )
                )

        # 检查子章节（对每个一级章节检查其下的子章节）
        if required_subsections:
            top_sections = [s for s in bid.sections if not s.parent_id]
            for top_sec in top_sections:
                child_titles = [
                    s.title for s in bid.sections if s.parent_id == top_sec.id
                ]
                missing_subs = [
                    sub
                    for sub in required_subsections
                    if not self._section_exists(sub, child_titles)
                ]
                # 只有部分匹配时才报告（避免每个一级章节都报告）
                if len([s for s in required_subsections if self._section_exists(s, child_titles)]) > 0 and missing_subs:
                    issues.append(
                        self._create_issue(
                            rule=rule,
                            message=f"章节「{top_sec.title}」缺少子章节：{', '.join(missing_subs)}",
                            section_id=top_sec.id,
                            suggestion="请补充完善该章节下的子章节内容",
                        )
                    )

        return issues

    def _section_exists(self, section_title: str, all_titles: List[str]) -> bool:
        """检查章节是否存在（支持模糊匹配）"""
        if section_title in all_titles:
            return True
        # 模糊匹配：包含关系
        for title in all_titles:
            if section_title in title or title in section_title:
                return True
        return False


@register_rule_handler("format_check")
class FormatCheckHandler(RuleHandler):
    """
    格式检查处理器
    检查标书格式是否符合要求

    config 配置：
    - require_table: 是否要求有表格
    - require_total: 是否要求有总计
    - require_signature_place: 是否要求有签字位置
    - check_section: 检查的章节
    - font_family: 字体要求（暂不检查）
    - font_size: 字号要求（暂不检查）
    """

    handler_name = "format_check"

    def check(
        self,
        rule: ComplianceRule,
        bid: BidDocument,
        tender_clauses: Optional[List[TenderClause]] = None,
        **kwargs,
    ) -> List[ComplianceIssue]:
        issues = []

        config = rule.config
        require_table = config.get("require_table", False)
        require_total = config.get("require_total", False)
        check_section = config.get("check_section", "")

        # 定位要检查的章节
        sections_to_check = bid.sections
        if check_section:
            sections_to_check = [
                s for s in bid.sections if check_section in s.title
            ]

        for section in sections_to_check:
            # 检查是否有表格
            if require_table:
                has_table = self._has_table(section.content)
                if not has_table and len(section.content) > 50:
                    issues.append(
                        self._create_issue(
                            rule=rule,
                            message=f"章节「{section.title}」可能缺少表格",
                            section_id=section.id,
                            suggestion="请确认该章节是否需要以表格形式呈现相关内容",
                        )
                    )

            # 检查是否有总计
            if require_total:
                has_total = any(
                    kw in section.content
                    for kw in ["合计", "总计", "总价", "总报价", "Total"]
                )
                if not has_total and len(section.content) > 50:
                    issues.append(
                        self._create_issue(
                            rule=rule,
                            message=f"章节「{section.title}」可能缺少总计/合计",
                            section_id=section.id,
                            suggestion="请确认该章节是否需要明确的总计/合计金额",
                        )
                    )

        return issues

    def _has_table(self, content: str) -> bool:
        """检查内容中是否有表格"""
        # Markdown 表格
        if "|" in content and "---" in content:
            return True
        # 列表式表格
        lines = content.split("\n")
        table_lines = [l for l in lines if l.strip().startswith("|")]
        if len(table_lines) >= 2:
            return True
        return False


@register_rule_handler("custom")
class CustomRuleHandler(RuleHandler):
    """
    自定义规则处理器
    通过配置实现简单的自定义规则检查

    config 配置：
    - check_type: 检查类型（"keyword_presence" / "keyword_absence" / "regex_match" / "length_check"）
    - pattern: 检查模式（关键词或正则）
    - expected_result: 期望结果（True/False/数字）
    - check_sections: 检查的章节列表

    示例：
        rule = ComplianceRule(
            name="检查必须包含'投标函'",
            rule_type=ComplianceRuleType.CUSTOM,
            config={
                "check_type": "keyword_presence",
                "pattern": "投标函",
                "expected_result": True,
            },
            rule_handler="custom",
        )
    """

    handler_name = "custom"

    def check(
        self,
        rule: ComplianceRule,
        bid: BidDocument,
        tender_clauses: Optional[List[TenderClause]] = None,
        **kwargs,
    ) -> List[ComplianceIssue]:
        issues = []

        config = rule.config
        check_type = config.get("check_type", "keyword_presence")
        pattern = config.get("pattern", "")
        expected_result = config.get("expected_result", True)
        check_sections = config.get("check_sections", [])

        if not pattern:
            return issues

        # 确定检查范围
        sections_to_check = bid.sections
        if check_sections:
            sections_to_check = [
                s for s in bid.sections if s.title in check_sections
            ]

        all_content = "\n".join(s.content for s in sections_to_check)

        # 执行检查
        if check_type == "keyword_presence":
            actual = pattern in all_content
            if actual != expected_result:
                issues.append(
                    self._create_issue(
                        rule=rule,
                        message=f"{'缺少' if expected_result else '不应包含'}内容：{pattern}",
                        suggestion=f"请{'添加' if expected_result else '移除'}相关内容",
                    )
                )

        elif check_type == "keyword_absence":
            actual = pattern not in all_content
            if actual != expected_result:
                issues.append(
                    self._create_issue(
                        rule=rule,
                        message=f"{'包含了' if not expected_result else '缺少'}禁止内容：{pattern}",
                        suggestion=f"请{'移除' if not expected_result else '添加'}相关内容",
                    )
                )

        elif check_type == "regex_match":
            try:
                actual = bool(re.search(pattern, all_content))
                if actual != expected_result:
                    issues.append(
                        self._create_issue(
                            rule=rule,
                            message=f"正则匹配结果不符合预期：{pattern}",
                            suggestion="请检查内容是否符合格式要求",
                        )
                    )
            except re.error:
                pass  # 正则表达式无效，跳过

        elif check_type == "length_check":
            actual_len = len(all_content)
            if isinstance(expected_result, (int, float)):
                if actual_len < expected_result:
                    issues.append(
                        self._create_issue(
                            rule=rule,
                            message=f"内容长度不足：当前{actual_len}字符，要求至少{expected_result}字符",
                            suggestion="请补充内容，达到长度要求",
                        )
                    )

        return issues


def register_builtin_handlers():
    """注册所有内置处理器"""
    # 已经通过装饰器自动注册了，这里确保都注册上
    handler_names = [
        "mandatory_clause",
        "content_check",
        "structure_check",
        "format_check",
        "custom",
    ]
    return handler_names


# 初始化时确保内置处理器已注册
register_builtin_handlers()
