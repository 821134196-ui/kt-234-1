# 合规规则引擎 - 扩展指南

## 概述

合规规则引擎采用**可插拔架构设计**，支持两种扩展方式：

1. **配置式扩展**：使用内置处理器，通过新增规则配置实现新规则（无需写代码）
2. **代码式扩展**：编写自定义规则处理器，实现复杂检查逻辑

---

## 一、配置式扩展（推荐）

适用于简单的检查规则，通过配置即可实现，无需编写代码。

### 支持的检查类型

| 检查类型 | 说明 |
|---------|------|
| `keyword_presence` | 关键词存在性检查 |
| `keyword_absence` | 关键词不存在检查 |
| `regex_match` | 正则表达式匹配检查 |
| `length_check` | 内容长度检查 |

### 示例：新增一条"检查履约保证金"规则

```python
from core.models import ComplianceRule, ComplianceRuleType, ComplianceSeverity
from config.compliance_rules import add_rule

new_rule = ComplianceRule(
    id="",  # 自动生成
    name="履约保证金响应检查",
    description="检查标书中是否明确响应了履约保证金要求",
    rule_type=ComplianceRuleType.CUSTOM,
    severity=ComplianceSeverity.WARNING,
    enabled=True,
    config={
        "check_type": "keyword_presence",
        "pattern": "履约保证金",
        "expected_result": True,
        "check_sections": ["商务响应", "投标函"],
    },
    rule_handler="custom",  # 使用内置的 custom 处理器
)

add_rule(new_rule)
```

### 示例：新增"禁止出现'最低价'等敏感词"规则

```python
forbidden_rule = ComplianceRule(
    id="",
    name="禁用敏感词检查",
    description="检查标书中是否出现了不应该出现的敏感词",
    rule_type=ComplianceRuleType.CUSTOM,
    severity=ComplianceSeverity.CRITICAL,
    enabled=True,
    config={
        "check_type": "keyword_absence",
        "pattern": "最低价|最低报价|保证中标",
        "expected_result": True,  # 期望"不包含"为True
    },
    rule_handler="custom",
)
```

---

## 二、代码式扩展

适用于复杂的检查逻辑，需要编写自定义处理器。

### 扩展步骤

1. **继承 `RuleHandler` 基类**
2. **实现 `check` 方法**
3. **注册到规则注册表**

### 示例：自定义"资质有效期检查"处理器

```python
from apps.compliance_engine import RuleHandler, register_rule_handler
from core.models import ComplianceIssue

@register_rule_handler("qualification_expiry")
class QualificationExpiryHandler(RuleHandler):
    """
    资质有效期检查
    检查所有资质证明是否在有效期内
    """

    handler_name = "qualification_expiry"

    def check(self, rule, bid, tender_clauses=None, **kwargs):
        issues = []

        # 从配置中获取有效期阈值（天）
        min_valid_days = rule.config.get("min_valid_days", 90)

        # 检查所有资质章节
        for section in bid.sections:
            if "资质" in section.title or "证书" in section.title:
                # 解析有效期
                expiry_date = self._parse_expiry_date(section.content)
                if expiry_date:
                    days_left = (expiry_date - datetime.now()).days
                    if days_left < min_valid_days:
                        issues.append(
                            self._create_issue(
                                rule=rule,
                                message=f"资质「{section.title}」即将过期，剩余{days_left}天",
                                section_id=section.id,
                                suggestion=f"请确保资质有效期至少{min_valid_days}天，或更新资质",
                            )
                        )

        return issues

    def _parse_expiry_date(self, content):
        # 解析日期的逻辑...
        pass
```

### 示例：自定义"报价合理性检查"处理器

```python
import re
from apps.compliance_engine import RuleHandler, rule_registry

class PriceReasonablenessHandler(RuleHandler):
    """报价合理性检查"""

    handler_name = "price_reasonableness"

    def check(self, rule, bid, tender_clauses=None, **kwargs):
        issues = []

        # 获取预算金额（从配置或招标条款中）
        budget = rule.config.get("budget", 0)
        max_deviation = rule.config.get("max_deviation", 0.3)  # 30%

        # 从标书中提取报价
        bid_price = self._extract_bid_price(bid)

        if bid_price and budget:
            deviation = abs(bid_price - budget) / budget
            if deviation > max_deviation:
                direction = "高于" if bid_price > budget else "低于"
                issues.append(
                    self._create_issue(
                        rule=rule,
                        message=f"报价{direction}预算{deviation*100:.1f}%，可能存在异常",
                        suggestion=f"请核实报价的合理性，偏离度建议控制在{max_deviation*100}%以内",
                    )
                )

        return issues

    def _extract_bid_price(self, bid):
        # 提取报价的逻辑...
        pass

# 注册处理器
rule_registry.register("price_reasonableness", PriceReasonablenessHandler)
```

---

## 三、规则配置详解

### 通用配置

所有规则都支持以下通用配置：

```python
ComplianceRule(
    id="rule_id",           # 规则唯一ID
    name="规则名称",         # 规则显示名称
    description="规则描述",  # 规则详细说明
    rule_type=ComplianceRuleType.CUSTOM,  # 规则类型
    severity=ComplianceSeverity.WARNING,  # 严重级别
    enabled=True,           # 是否启用
    config={...},           # 规则配置（各处理器不同）
    rule_handler="custom",  # 使用的处理器名称
)
```

### 严重级别

| 级别 | 说明 | 影响 |
|-----|------|------|
| `CRITICAL` | 严重 | 导致检查不通过，必须修复 |
| `WARNING` | 警告 | 建议修复，不直接导致不通过 |
| `INFO` | 提示 | 仅供参考 |

---

## 四、内置处理器配置说明

### 1. MandatoryClauseHandler (`mandatory_clause`)

硬性条款响应检查。

```python
config = {
    "check_scope": "all",                    # 检查范围
    "required_response": True,               # 是否必须有明确响应
    "response_keywords": ["响应", "满足"],   # 响应关键词
}
```

### 2. ContentCheckHandler (`content_check`)

内容检查。

```python
config = {
    "required_keywords": ["ISO9001"],  # 必填关键词
    "min_occurrence": 1,               # 最少出现次数
    "min_words": 500,                  # 最少字数
    "check_sections": [],              # 检查的章节
    "exclude_sections": ["封面"],      # 排除的章节
}
```

### 3. StructureCheckHandler (`structure_check`)

结构完整性检查。

```python
config = {
    "required_sections": ["技术方案"],  # 必填章节
    "required_subsections": [],         # 必填子章节
    "check_hierarchy": True,            # 检查层级结构
}
```

### 4. FormatCheckHandler (`format_check`)

格式检查。

```python
config = {
    "require_table": True,       # 是否要求有表格
    "require_total": True,       # 是否要求有总计
    "check_section": "报价",     # 检查的章节
}
```

### 5. CustomRuleHandler (`custom`)

自定义规则检查。

```python
config = {
    "check_type": "keyword_presence",  # 检查类型
    "pattern": "关键词",               # 检查模式
    "expected_result": True,           # 期望结果
    "check_sections": [],              # 检查的章节
}
```

---

## 五、扩展点清单

### 代码扩展点

| 扩展点 | 位置 | 用途 |
|-------|------|------|
| `RuleHandler` 基类 | `apps/compliance_engine/rule_handlers.py` | 自定义规则处理器 |
| `rule_registry` | `apps/compliance_engine/rule_registry.py` | 处理器注册管理 |
| `@register_rule_handler` 装饰器 | `apps/compliance_engine/rule_registry.py` | 便捷注册处理器 |
| `ComplianceEngine.register_handler()` | `apps/compliance_engine/rule_engine.py` | 运行时注册处理器 |

### 配置扩展点

| 扩展点 | 位置 | 用途 |
|-------|------|------|
| `add_rule()` | `config/compliance_rules.py` | 新增内置规则 |
| `ComplianceEngine.add_custom_rule()` | `apps/compliance_engine/rule_engine.py` | 运行时添加规则 |
| `ComplianceRule.config` | `core/models.py` | 规则配置参数 |

---

## 六、最佳实践

1. **优先使用配置式扩展**：简单规则优先使用 `custom` 处理器，通过配置实现
2. **代码扩展遵循开闭原则**：新增处理器不修改原有代码
3. **合理设置严重级别**：只有会导致废标的才设为 `CRITICAL`
4. **提供修复建议**：每个问题都应包含 `suggestion` 字段，指导用户修复
5. **测试验证**：新增规则后，使用样例标书进行测试验证
