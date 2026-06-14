"""
共享内核模块
提供领域模型、基础服务、工具类等共享能力
"""

from .models import (
    TenderDocument,
    BidDocument,
    Section,
    MaterialItem,
    ComplianceRule,
    ComplianceCheckResult,
    User,
    Version,
    Comment,
    ApprovalNode,
    ApprovalFlow,
)
from .services import LLMSProvider, StorageProvider

__all__ = [
    "TenderDocument",
    "BidDocument",
    "Section",
    "MaterialItem",
    "ComplianceRule",
    "ComplianceCheckResult",
    "User",
    "Version",
    "Comment",
    "ApprovalNode",
    "ApprovalFlow",
    "LLMSProvider",
    "StorageProvider",
]
