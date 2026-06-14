"""
审批模块
提供内部审批流、定稿锁定、审批记录追溯等功能
"""

from .approval import ApprovalService, ApprovalFlowEngine

__all__ = [
    "ApprovalService",
    "ApprovalFlowEngine",
]
