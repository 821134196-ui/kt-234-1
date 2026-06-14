"""
审批服务
提供审批流管理、审批操作、定稿锁定等功能
"""

from typing import List, Dict, Optional, Any
from datetime import datetime

from core.models import (
    ApprovalFlow,
    ApprovalNode,
    ApprovalStatus,
    BidDocument,
    User,
)
from core.utils import generate_id, now


class ApprovalFlowEngine:
    """
    审批流引擎
    管理审批流的创建、流转、状态变更等核心逻辑
    """

    def __init__(self):
        self._flows: Dict[str, ApprovalFlow] = {}

    def create_flow(
        self,
        bid_id: str,
        flow_name: str,
        node_configs: List[Dict[str, Any]],
        initiator: Optional[str] = None,
    ) -> ApprovalFlow:
        """
        创建审批流
        Args:
            bid_id: 标书ID
            flow_name: 流程名称
            node_configs: 节点配置 [{"name": "...", "approver": "..."}, ...]
            initiator: 发起人
        Returns:
            审批流对象
        """
        flow = ApprovalFlow(
            id=generate_id("flow"),
            bid_id=bid_id,
            flow_name=flow_name,
            initiator=initiator,
            status=ApprovalStatus.PENDING,
            created_at=now(),
        )

        # 创建节点
        nodes = []
        for i, config in enumerate(node_configs):
            node = ApprovalNode(
                id=generate_id("node"),
                flow_id=flow.id,
                node_name=config.get("name", f"审批节点{i+1}"),
                approver=config.get("approver"),
                order=i + 1,
                status=ApprovalStatus.PENDING,
                is_current=(i == 0),  # 第一个节点为当前节点
            )
            nodes.append(node)

        flow.nodes = nodes
        self._flows[flow.id] = flow

        return flow

    def get_flow(self, flow_id: str) -> Optional[ApprovalFlow]:
        """获取审批流"""
        return self._flows.get(flow_id)

    def get_flows_by_bid(self, bid_id: str) -> List[ApprovalFlow]:
        """获取标书的所有审批流"""
        return [f for f in self._flows.values() if f.bid_id == bid_id]

    def approve(
        self,
        flow_id: str,
        approver: str,
        comment: Optional[str] = None,
    ) -> bool:
        """
        审批通过
        Args:
            flow_id: 审批流ID
            approver: 审批人
            comment: 审批意见
        Returns:
            是否成功
        """
        flow = self._flows.get(flow_id)
        if not flow:
            return False

        # 找到当前节点
        current_node = None
        for node in flow.nodes:
            if node.is_current and node.status == ApprovalStatus.PENDING:
                current_node = node
                break

        if not current_node:
            return False

        # 验证审批人
        if current_node.approver and current_node.approver != approver:
            return False

        # 通过当前节点
        current_node.status = ApprovalStatus.APPROVED
        current_node.approver = approver
        current_node.comment = comment
        current_node.approved_at = now()
        current_node.is_current = False

        # 找下一个节点
        next_node = None
        for node in flow.nodes:
            if node.order > current_node.order and node.status == ApprovalStatus.PENDING:
                next_node = node
                break

        if next_node:
            # 流转到下一个节点
            next_node.is_current = True
        else:
            # 所有节点都通过了，流程结束
            flow.status = ApprovalStatus.APPROVED
            flow.completed_at = now()

        return True

    def reject(
        self,
        flow_id: str,
        approver: str,
        comment: Optional[str] = None,
    ) -> bool:
        """
        审批驳回
        """
        flow = self._flows.get(flow_id)
        if not flow:
            return False

        # 找到当前节点
        current_node = None
        for node in flow.nodes:
            if node.is_current:
                current_node = node
                break

        if not current_node:
            return False

        # 验证审批人
        if current_node.approver and current_node.approver != approver:
            return False

        # 驳回
        current_node.status = ApprovalStatus.REJECTED
        current_node.comment = comment
        current_node.approved_at = now()

        # 流程终止
        flow.status = ApprovalStatus.REJECTED
        flow.completed_at = now()

        return True

    def cancel_flow(self, flow_id: str, operator: str) -> bool:
        """
        取消审批流
        """
        flow = self._flows.get(flow_id)
        if not flow:
            return False

        if flow.initiator != operator:
            return False  # 只有发起人可以取消

        flow.status = ApprovalStatus.CANCELED
        flow.completed_at = now()

        # 所有未完成的节点标记为取消
        for node in flow.nodes:
            if node.status == ApprovalStatus.PENDING:
                node.status = ApprovalStatus.CANCELED

        return True

    def get_current_node(self, flow_id: str) -> Optional[ApprovalNode]:
        """获取当前审批节点"""
        flow = self._flows.get(flow_id)
        if not flow:
            return None
        for node in flow.nodes:
            if node.is_current:
                return node
        return None

    def get_approval_history(self, flow_id: str) -> List[Dict[str, Any]]:
        """获取审批历史"""
        flow = self._flows.get(flow_id)
        if not flow:
            return []

        history = []
        for node in flow.nodes:
            if node.status in (ApprovalStatus.APPROVED, ApprovalStatus.REJECTED):
                history.append({
                    "node_name": node.node_name,
                    "approver": node.approver,
                    "status": node.status.value,
                    "comment": node.comment,
                    "approved_at": node.approved_at,
                    "order": node.order,
                })

        return sorted(history, key=lambda h: h["order"])


class ApprovalService:
    """
    审批服务
    提供高级审批功能，包括定稿、审批流模板等
    """

    def __init__(self, flow_engine: Optional[ApprovalFlowEngine] = None):
        self.flow_engine = flow_engine or ApprovalFlowEngine()
        self._flow_templates: Dict[str, List[Dict[str, Any]]] = {}
        self._init_default_templates()

    def _init_default_templates(self):
        """初始化默认审批流模板"""
        self._flow_templates["standard"] = [
            {"name": "部门负责人审批", "approver": "部门经理"},
            {"name": "法务审核", "approver": "法务专员"},
            {"name": "财务审核", "approver": "财务专员"},
            {"name": "总经理审批", "approver": "总经理"},
        ]

        self._flow_templates["simple"] = [
            {"name": "部门负责人审批", "approver": "部门经理"},
            {"name": "总经理审批", "approver": "总经理"},
        ]

        self._flow_templates["fast"] = [
            {"name": "部门负责人审批", "approver": "部门经理"},
        ]

    def list_flow_templates(self) -> Dict[str, List[Dict[str, Any]]]:
        """获取审批流模板列表"""
        return dict(self._flow_templates)

    def add_flow_template(self, name: str, nodes: List[Dict[str, Any]]) -> None:
        """添加审批流模板"""
        self._flow_templates[name] = nodes

    def start_approval(
        self,
        bid: BidDocument,
        flow_template: str = "standard",
        flow_name: Optional[str] = None,
        initiator: Optional[str] = None,
        custom_nodes: Optional[List[Dict[str, Any]]] = None,
    ) -> ApprovalFlow:
        """
        发起审批
        Args:
            bid: 标书文档
            flow_template: 审批流模板名称
            flow_name: 流程名称
            initiator: 发起人
            custom_nodes: 自定义节点（覆盖模板）
        Returns:
            审批流对象
        """
        # 获取节点配置
        if custom_nodes:
            nodes = custom_nodes
        else:
            nodes = self._flow_templates.get(flow_template, self._flow_templates["standard"])

        flow_name = flow_name or f"{bid.title} - 审批"

        # 创建审批流
        flow = self.flow_engine.create_flow(
            bid_id=bid.id,
            flow_name=flow_name,
            node_configs=nodes,
            initiator=initiator,
        )

        return flow

    def approve(
        self,
        flow_id: str,
        approver: str,
        comment: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        审批通过
        """
        success = self.flow_engine.approve(flow_id, approver, comment)
        flow = self.flow_engine.get_flow(flow_id)

        return {
            "success": success,
            "flow_status": flow.status.value if flow else None,
            "current_node": self.flow_engine.get_current_node(flow_id),
            "is_completed": flow.status in (ApprovalStatus.APPROVED, ApprovalStatus.REJECTED) if flow else False,
        }

    def reject(
        self,
        flow_id: str,
        approver: str,
        comment: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        审批驳回
        """
        success = self.flow_engine.reject(flow_id, approver, comment)
        flow = self.flow_engine.get_flow(flow_id)

        return {
            "success": success,
            "flow_status": flow.status.value if flow else None,
        }

    def finalize_bid(self, bid: BidDocument, flow_id: str) -> bool:
        """
        定稿标书
        审批通过后才能定稿
        """
        flow = self.flow_engine.get_flow(flow_id)
        if not flow or flow.status != ApprovalStatus.APPROVED:
            return False

        bid.is_finalized = True
        bid.finalized_at = now()
        return True

    def unfinalize_bid(self, bid: BidDocument, operator: str) -> bool:
        """
        取消定稿
        需要特定权限（Stub实现）
        """
        if bid.is_finalized:
            bid.is_finalized = False
            bid.finalized_at = None
            return True
        return False

    def get_approval_status(self, bid_id: str) -> Dict[str, Any]:
        """
        获取标书的审批状态
        """
        flows = self.flow_engine.get_flows_by_bid(bid_id)

        if not flows:
            return {
                "has_approval": False,
                "status": "未发起",
                "current_flow": None,
            }

        # 取最新的流程
        latest_flow = max(flows, key=lambda f: f.created_at)
        current_node = self.flow_engine.get_current_node(latest_flow.id)

        return {
            "has_approval": True,
            "flow_id": latest_flow.id,
            "flow_name": latest_flow.flow_name,
            "status": latest_flow.status.value,
            "initiator": latest_flow.initiator,
            "created_at": latest_flow.created_at,
            "current_node": current_node.node_name if current_node else None,
            "current_approver": current_node.approver if current_node else None,
            "total_nodes": len(latest_flow.nodes),
            "completed_nodes": len([n for n in latest_flow.nodes if n.status == ApprovalStatus.APPROVED]),
            "is_completed": latest_flow.status in (ApprovalStatus.APPROVED, ApprovalStatus.REJECTED),
        }

    def get_approval_history(self, flow_id: str) -> List[Dict[str, Any]]:
        """获取审批历史"""
        return self.flow_engine.get_approval_history(flow_id)

    def get_pending_approvals(self, approver: str) -> List[Dict[str, Any]]:
        """
        获取待我审批的列表
        """
        pending = []
        for flow in self.flow_engine._flows.values():
            if flow.status != ApprovalStatus.PENDING:
                continue

            current_node = self.flow_engine.get_current_node(flow.id)
            if current_node and current_node.approver == approver:
                pending.append({
                    "flow_id": flow.id,
                    "bid_id": flow.bid_id,
                    "flow_name": flow.flow_name,
                    "node_name": current_node.node_name,
                    "initiator": flow.initiator,
                    "created_at": flow.created_at,
                })

        return sorted(pending, key=lambda p: p["created_at"], reverse=True)

    def can_edit(self, bid: BidDocument, user: str) -> bool:
        """
        判断用户是否可以编辑标书
        定稿后不可编辑，审批中视情况而定
        """
        if bid.is_finalized:
            return False

        # 检查是否有进行中的审批
        flows = self.flow_engine.get_flows_by_bid(bid.id)
        active_flows = [f for f in flows if f.status == ApprovalStatus.PENDING]

        if active_flows:
            # 审批中，只有发起人可以撤回后修改
            return False

        return True
