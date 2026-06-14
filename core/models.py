"""
核心领域模型
所有业务模块共享的数据结构定义
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import List, Dict, Optional, Any


class TenderClauseType(str, Enum):
    """招标条款类型"""
    QUALIFICATION = "qualification"
    TECHNICAL = "technical"
    COMMERCIAL = "commercial"
    SCORING = "scoring"
    OTHER = "other"


class SectionStatus(str, Enum):
    """章节状态"""
    DRAFT = "draft"
    WRITING = "writing"
    REVIEWING = "reviewing"
    COMPLETED = "completed"
    LOCKED = "locked"


class MaterialType(str, Enum):
    """素材类型"""
    QUALIFICATION = "qualification"
    CASE = "case"
    PERSONNEL = "personnel"
    PRODUCT = "product"
    TEMPLATE = "template"


class ComplianceSeverity(str, Enum):
    """合规严重级别"""
    CRITICAL = "critical"
    WARNING = "warning"
    INFO = "info"


class ComplianceRuleType(str, Enum):
    """合规规则类型"""
    MANDATORY_CLAUSE = "mandatory_clause"
    FORMAT_CHECK = "format_check"
    CONTENT_CHECK = "content_check"
    STRUCTURE_CHECK = "structure_check"
    CUSTOM = "custom"


class ApprovalStatus(str, Enum):
    """审批状态"""
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    CANCELED = "canceled"


@dataclass
class User:
    """用户"""
    id: str
    name: str
    role: str
    email: Optional[str] = None


@dataclass
class TenderClause:
    """招标条款"""
    id: str
    clause_type: TenderClauseType
    title: str
    content: str
    is_mandatory: bool = False
    page_number: Optional[int] = None
    score_weight: Optional[float] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class TenderDocument:
    """招标文件"""
    id: str
    title: str
    file_path: str
    file_name: str
    clauses: List[TenderClause] = field(default_factory=list)
    uploaded_by: Optional[str] = None
    uploaded_at: datetime = field(default_factory=datetime.now)
    parsed: bool = False
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class Section:
    """标书章节"""
    id: str
    title: str
    content: str = ""
    order: int = 0
    status: SectionStatus = SectionStatus.DRAFT
    assignee: Optional[str] = None
    parent_id: Optional[str] = None
    children: List["Section"] = field(default_factory=list)
    locked_by: Optional[str] = None
    locked_at: Optional[datetime] = None
    material_refs: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class BidDocument:
    """标书文档"""
    id: str
    title: str
    tender_id: Optional[str] = None
    template_id: Optional[str] = None
    sections: List[Section] = field(default_factory=list)
    created_by: Optional[str] = None
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)
    is_finalized: bool = False
    finalized_at: Optional[datetime] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class MaterialItem:
    """素材项"""
    id: str
    name: str
    material_type: MaterialType
    content: str = ""
    file_path: Optional[str] = None
    tags: List[str] = field(default_factory=list)
    version: str = "1.0"
    created_by: Optional[str] = None
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)
    is_active: bool = True
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ComplianceRule:
    """合规规则
    可配置规则定义，支持动态扩展
    """
    id: str
    name: str
    description: str
    rule_type: ComplianceRuleType
    severity: ComplianceSeverity
    enabled: bool = True
    config: Dict[str, Any] = field(default_factory=dict)
    """
    config 配置项示例：
    - mandatory_clause 类型:
        {"clause_keywords": ["必须", "应当", "不得"], "check_section": "all"}
    - format_check 类型:
        {"font_family": "宋体", "font_size": 12, "line_spacing": 1.5}
    - content_check 类型:
        {"required_keywords": ["ISO9001", "质量管理体系"], "min_occurrence": 1}
    - structure_check 类型:
        {"required_sections": ["技术方案", "商务响应", "资质证明"]}
    """
    rule_handler: Optional[str] = None
    """自定义规则处理器名称，用于扩展点"""
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)


@dataclass
class ComplianceIssue:
    """合规问题"""
    rule_id: str
    rule_name: str
    severity: ComplianceSeverity
    message: str
    section_id: Optional[str] = None
    location: Optional[str] = None
    suggestion: Optional[str] = None


@dataclass
class ComplianceCheckResult:
    """合规检查结果"""
    id: str
    bid_id: str
    issues: List[ComplianceIssue] = field(default_factory=list)
    total_rules: int = 0
    passed_rules: int = 0
    checked_at: datetime = field(default_factory=datetime.now)
    is_passed: bool = False


@dataclass
class Version:
    """版本记录"""
    id: str
    bid_id: str
    version_number: str
    description: str = ""
    created_by: Optional[str] = None
    created_at: datetime = field(default_factory=datetime.now)
    snapshot: Dict[str, Any] = field(default_factory=dict)
    is_current: bool = False


@dataclass
class Comment:
    """批注"""
    id: str
    bid_id: str
    section_id: str
    content: str
    author: str
    created_at: datetime = field(default_factory=datetime.now)
    resolved: bool = False
    resolved_by: Optional[str] = None
    resolved_at: Optional[datetime] = None
    parent_id: Optional[str] = None
    position: Optional[Dict[str, int]] = None


@dataclass
class ApprovalNode:
    """审批节点"""
    id: str
    flow_id: str
    node_name: str
    approver: Optional[str] = None
    status: ApprovalStatus = ApprovalStatus.PENDING
    order: int = 0
    comment: Optional[str] = None
    approved_at: Optional[datetime] = None
    is_current: bool = False


@dataclass
class ApprovalFlow:
    """审批流"""
    id: str
    bid_id: str
    flow_name: str
    nodes: List[ApprovalNode] = field(default_factory=list)
    status: ApprovalStatus = ApprovalStatus.PENDING
    initiator: Optional[str] = None
    created_at: datetime = field(default_factory=datetime.now)
    completed_at: Optional[datetime] = None
