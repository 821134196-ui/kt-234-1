"""
标书生成服务
整合模板引擎和内容编排器，提供完整的标书生成能力
"""

from typing import List, Dict, Optional, Any
from core.models import (
    BidDocument,
    Section,
    SectionStatus,
    TenderDocument,
)
from core.utils import generate_id, now
from core.services import LLMSProvider

from .template_engine import TemplateEngine
from .content_orchestrator import ContentOrchestrator


class BidGeneratorService:
    """
    标书生成服务
    提供标书创建、内容生成、章节管理等功能
    """

    def __init__(
        self,
        template_engine: Optional[TemplateEngine] = None,
        content_orchestrator: Optional[ContentOrchestrator] = None,
        llm_provider: Optional[LLMSProvider] = None,
    ):
        self.template_engine = template_engine or TemplateEngine()
        self.content_orchestrator = content_orchestrator or ContentOrchestrator(llm_provider=llm_provider)
        self.llm_provider = llm_provider
        self._bids: Dict[str, BidDocument] = {}

    def create_bid(
        self,
        title: str,
        template_id: str = "tpl_standard",
        tender_id: Optional[str] = None,
        created_by: Optional[str] = None,
    ) -> BidDocument:
        """
        创建新标书
        Args:
            title: 标书标题
            template_id: 模板ID
            tender_id: 关联招标ID
            created_by: 创建人
        Returns:
            标书文档
        """
        bid = self.template_engine.create_bid_from_template(
            template_id=template_id,
            bid_title=title,
            tender_id=tender_id,
            created_by=created_by,
        )
        self._bids[bid.id] = bid
        return bid

    def get_bid(self, bid_id: str) -> Optional[BidDocument]:
        """获取标书"""
        return self._bids.get(bid_id)

    def list_bids(self) -> List[BidDocument]:
        """获取所有标书"""
        return list(self._bids.values())

    def get_section(self, bid_id: str, section_id: str) -> Optional[Section]:
        """获取指定章节"""
        bid = self._bids.get(bid_id)
        if not bid:
            return None
        for section in bid.sections:
            if section.id == section_id:
                return section
        return None

    def update_section_content(
        self,
        bid_id: str,
        section_id: str,
        content: str,
    ) -> Optional[Section]:
        """
        更新章节内容
        Args:
            bid_id: 标书ID
            section_id: 章节ID
            content: 新内容
        Returns:
            更新后的章节
        """
        section = self.get_section(bid_id, section_id)
        if section:
            section.content = content
            section.status = SectionStatus.WRITING
            bid = self._bids[bid_id]
            bid.updated_at = now()
            return section
        return None

    def update_section_status(
        self,
        bid_id: str,
        section_id: str,
        status: SectionStatus,
    ) -> Optional[Section]:
        """更新章节状态"""
        section = self.get_section(bid_id, section_id)
        if section:
            section.status = status
            bid = self._bids[bid_id]
            bid.updated_at = now()
            return section
        return None

    def assign_section(
        self,
        bid_id: str,
        section_id: str,
        assignee: str,
    ) -> Optional[Section]:
        """分配章节负责人"""
        section = self.get_section(bid_id, section_id)
        if section:
            section.assignee = assignee
            section.status = SectionStatus.WRITING
            bid = self._bids[bid_id]
            bid.updated_at = now()
            return section
        return None

    def generate_section_with_llm(
        self,
        bid_id: str,
        section_id: str,
        tender_doc: Optional[TenderDocument] = None,
        **kwargs,
    ) -> Optional[Section]:
        """
        使用 LLM 生成章节内容
        Args:
            bid_id: 标书ID
            section_id: 章节ID
            tender_doc: 关联招标文件
        Returns:
            更新后的章节
        """
        section = self.get_section(bid_id, section_id)
        if not section:
            return None

        tender_clauses = tender_doc.clauses if tender_doc else None

        # 生成内容
        content = self.content_orchestrator.generate_section_content(
            section=section,
            tender_clauses=tender_clauses,
            **kwargs,
        )

        section.content = content
        section.status = SectionStatus.WRITING

        bid = self._bids[bid_id]
        bid.updated_at = now()

        return section

    def auto_generate_all(
        self,
        bid_id: str,
        tender_doc: Optional[TenderDocument] = None,
    ) -> Dict[str, Any]:
        """
        一键自动生成所有章节
        Args:
            bid_id: 标书ID
            tender_doc: 招标文件
        Returns:
            生成结果统计
        """
        bid = self._bids.get(bid_id)
        if not bid:
            return {"success": False, "message": "标书不存在"}

        generated_count = 0
        failed_count = 0
        generated_sections = []

        for section in bid.sections:
            try:
                self.generate_section_with_llm(bid_id, section.id, tender_doc)
                generated_count += 1
                generated_sections.append(section.title)
            except Exception as e:
                failed_count += 1

        bid.updated_at = now()

        return {
            "success": True,
            "total": len(bid.sections),
            "generated": generated_count,
            "failed": failed_count,
            "generated_sections": generated_sections,
        }

    def add_section(
        self,
        bid_id: str,
        title: str,
        parent_id: Optional[str] = None,
        order: Optional[int] = None,
    ) -> Optional[Section]:
        """添加新章节"""
        bid = self._bids.get(bid_id)
        if not bid:
            return None

        if order is None:
            order = len(bid.sections) + 1

        new_section = Section(
            id=generate_id("sec"),
            title=title,
            order=order,
            parent_id=parent_id,
            status=SectionStatus.DRAFT,
        )

        bid.sections.append(new_section)
        bid.updated_at = now()

        return new_section

    def delete_section(self, bid_id: str, section_id: str) -> bool:
        """删除章节"""
        bid = self._bids.get(bid_id)
        if not bid:
            return False

        # 检查是否有子章节
        has_children = any(s.parent_id == section_id for s in bid.sections)
        if has_children:
            return False  # 不允许删除有子章节的章节

        bid.sections = [s for s in bid.sections if s.id != section_id]
        bid.updated_at = now()
        return True

    def reorder_sections(self, bid_id: str, section_orders: List[Dict[str, Any]]) -> bool:
        """
        重新排序章节
        Args:
            bid_id: 标书ID
            section_orders: [{"id": "sec_xxx", "order": 1, "parent_id": None}, ...]
        """
        bid = self._bids.get(bid_id)
        if not bid:
            return False

        section_map = {s.id: s for s in bid.sections}

        for order_info in section_orders:
            section_id = order_info.get("id")
            if section_id in section_map:
                section = section_map[section_id]
                if "order" in order_info:
                    section.order = order_info["order"]
                if "parent_id" in order_info:
                    section.parent_id = order_info["parent_id"]

        bid.updated_at = now()
        return True

    def get_bid_statistics(self, bid_id: str) -> Dict[str, Any]:
        """获取标书统计信息"""
        bid = self._bids.get(bid_id)
        if not bid:
            return {}

        total_sections = len(bid.sections)
        total_words = sum(len(s.content) for s in bid.sections)

        status_counts = {}
        for section in bid.sections:
            status = section.status.value
            status_counts[status] = status_counts.get(status, 0) + 1

        assignee_counts = {}
        for section in bid.sections:
            if section.assignee:
                assignee_counts[section.assignee] = assignee_counts.get(section.assignee, 0) + 1

        return {
            "bid_id": bid.id,
            "title": bid.title,
            "total_sections": total_sections,
            "total_words": total_words,
            "status_counts": status_counts,
            "assignee_counts": assignee_counts,
            "created_at": bid.created_at,
            "updated_at": bid.updated_at,
            "is_finalized": bid.is_finalized,
        }

    def finalize_bid(self, bid_id: str) -> bool:
        """定稿标书"""
        bid = self._bids.get(bid_id)
        if not bid:
            return False
        bid.is_finalized = True
        bid.finalized_at = now()
        return True

    def unfinalize_bid(self, bid_id: str) -> bool:
        """取消定稿"""
        bid = self._bids.get(bid_id)
        if not bid:
            return False
        bid.is_finalized = False
        bid.finalized_at = None
        return True
