"""
版本控制服务
提供版本管理、版本对比、版本合并等功能
"""

from typing import List, Dict, Optional, Any
from dataclasses import dataclass
import copy

from core.models import BidDocument, Section, Version, User
from core.utils import generate_id, now


@dataclass
class VersionDiff:
    """版本差异"""
    section_id: str
    section_title: str
    change_type: str  # added, deleted, modified, unchanged
    old_content: Optional[str] = None
    new_content: Optional[str] = None


class VersionControlService:
    """
    版本控制服务
    管理标书的版本历史、版本对比、版本回滚等
    """

    def __init__(self):
        self._versions: Dict[str, List[Version]] = {}  # bid_id -> [versions]

    def create_version(
        self,
        bid: BidDocument,
        description: str = "",
        created_by: Optional[str] = None,
    ) -> Version:
        """
        创建版本快照
        Args:
            bid: 标书文档
            description: 版本描述
            created_by: 创建人
        Returns:
            版本对象
        """
        # 生成版本号
        existing = self._versions.get(bid.id, [])
        major = len(existing) + 1
        version_number = f"v{major}.0"

        # 创建快照
        snapshot = self._create_snapshot(bid)

        version = Version(
            id=generate_id("ver"),
            bid_id=bid.id,
            version_number=version_number,
            description=description,
            created_by=created_by,
            created_at=now(),
            snapshot=snapshot,
            is_current=True,
        )

        # 旧版本标记为非当前
        if bid.id not in self._versions:
            self._versions[bid.id] = []

        for v in self._versions[bid.id]:
            v.is_current = False

        self._versions[bid.id].append(version)

        return version

    def _create_snapshot(self, bid: BidDocument) -> Dict[str, Any]:
        """创建标书快照"""
        sections_snapshot = []
        for section in bid.sections:
            sections_snapshot.append({
                "id": section.id,
                "title": section.title,
                "content": section.content,
                "order": section.order,
                "status": section.status.value if hasattr(section.status, "value") else str(section.status),
                "assignee": section.assignee,
                "parent_id": section.parent_id,
            })

        return {
            "title": bid.title,
            "sections": sections_snapshot,
            "is_finalized": bid.is_finalized,
            "metadata": dict(bid.metadata),
        }

    def get_versions(self, bid_id: str) -> List[Version]:
        """获取标书的所有版本"""
        return sorted(
            self._versions.get(bid_id, []),
            key=lambda v: v.created_at,
            reverse=True,
        )

    def get_version(self, bid_id: str, version_id: str) -> Optional[Version]:
        """获取指定版本"""
        for v in self._versions.get(bid_id, []):
            if v.id == version_id:
                return v
        return None

    def get_current_version(self, bid_id: str) -> Optional[Version]:
        """获取当前版本"""
        for v in self._versions.get(bid_id, []):
            if v.is_current:
                return v
        return None

    def rollback_to_version(self, bid: BidDocument, version_id: str) -> bool:
        """
        回滚到指定版本
        注意：回滚操作会创建一个新版本，而不是删除历史
        """
        version = self.get_version(bid.id, version_id)
        if not version:
            return False

        snapshot = version.snapshot

        # 恢复标题
        bid.title = snapshot.get("title", bid.title)
        bid.is_finalized = snapshot.get("is_finalized", False)

        # 恢复章节
        sections_map = {s.id: s for s in bid.sections}
        snapshot_sections = snapshot.get("sections", [])

        for snap_sec in snapshot_sections:
            if snap_sec["id"] in sections_map:
                # 更新现有章节
                section = sections_map[snap_sec["id"]]
                section.title = snap_sec["title"]
                section.content = snap_sec["content"]
                section.order = snap_sec["order"]
                section.parent_id = snap_sec["parent_id"]
                section.assignee = snap_sec["assignee"]
            # 如果章节不存在了，这里不自动创建（保持当前结构）

        bid.updated_at = now()

        # 创建回滚版本
        self.create_version(
            bid=bid,
            description=f"回滚到版本 {version.version_number}",
        )

        return True

    def compare_versions(
        self,
        bid_id: str,
        version_id_1: str,
        version_id_2: str,
    ) -> List[VersionDiff]:
        """
        对比两个版本的差异
        Returns: 差异列表
        """
        v1 = self.get_version(bid_id, version_id_1)
        v2 = self.get_version(bid_id, version_id_2)

        if not v1 or not v2:
            return []

        sections1 = {s["id"]: s for s in v1.snapshot.get("sections", [])}
        sections2 = {s["id"]: s for s in v2.snapshot.get("sections", [])}

        diffs = []

        # 检查新增和修改
        for sec_id, sec2 in sections2.items():
            if sec_id not in sections1:
                # 新增
                diffs.append(VersionDiff(
                    section_id=sec_id,
                    section_title=sec2["title"],
                    change_type="added",
                    new_content=sec2["content"],
                ))
            else:
                sec1 = sections1[sec_id]
                # 修改
                if sec1["content"] != sec2["content"] or sec1["title"] != sec2["title"]:
                    diffs.append(VersionDiff(
                        section_id=sec_id,
                        section_title=sec2["title"],
                        change_type="modified",
                        old_content=sec1["content"],
                        new_content=sec2["content"],
                    ))
                else:
                    diffs.append(VersionDiff(
                        section_id=sec_id,
                        section_title=sec2["title"],
                        change_type="unchanged",
                        old_content=sec1["content"],
                        new_content=sec2["content"],
                    ))

        # 检查删除
        for sec_id, sec1 in sections1.items():
            if sec_id not in sections2:
                diffs.append(VersionDiff(
                    section_id=sec_id,
                    section_title=sec1["title"],
                    change_type="deleted",
                    old_content=sec1["content"],
                ))

        return diffs

    def merge_versions(
        self,
        bid: BidDocument,
        source_version_id: str,
        target_sections: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """
        合并版本（将源版本的内容合并到当前标书）
        Args:
            bid: 当前标书
            source_version_id: 源版本ID
            target_sections: 要合并的章节ID列表（None表示全部）
        Returns:
            合并结果统计
        """
        source_version = self.get_version(bid.id, source_version_id)
        if not source_version:
            return {"success": False, "message": "源版本不存在"}

        source_sections = {s["id"]: s for s in source_version.snapshot.get("sections", [])}
        current_sections = {s.id: s for s in bid.sections}

        merged = 0
        added = 0

        for sec_id, src_sec in source_sections.items():
            if target_sections and sec_id not in target_sections:
                continue

            if sec_id in current_sections:
                # 合并到现有章节
                current = current_sections[sec_id]
                current.content = src_sec["content"]
                current.title = src_sec["title"]
                merged += 1
            else:
                # 新增章节（可选，这里不自动新增）
                pass

        bid.updated_at = now()

        # 创建合并后的版本
        self.create_version(
            bid=bid,
            description=f"合并版本 {source_version.version_number}",
        )

        return {
            "success": True,
            "merged_sections": merged,
            "added_sections": added,
        }

    def get_version_summary(self, bid_id: str) -> List[Dict[str, Any]]:
        """获取版本列表摘要"""
        versions = self.get_versions(bid_id)
        result = []
        for v in versions:
            section_count = len(v.snapshot.get("sections", []))
            result.append({
                "id": v.id,
                "version_number": v.version_number,
                "description": v.description,
                "created_by": v.created_by,
                "created_at": v.created_at,
                "section_count": section_count,
                "is_current": v.is_current,
            })
        return result

    def restore_section(
        self,
        bid: BidDocument,
        version_id: str,
        section_id: str,
    ) -> bool:
        """
        从历史版本恢复单个章节
        """
        version = self.get_version(bid.id, version_id)
        if not version:
            return False

        sections = {s["id"]: s for s in version.snapshot.get("sections", [])}
        if section_id not in sections:
            return False

        src_sec = sections[section_id]

        # 找到当前章节
        target_section = None
        for s in bid.sections:
            if s.id == section_id:
                target_section = s
                break

        if target_section:
            target_section.content = src_sec["content"]
            target_section.title = src_sec["title"]
            bid.updated_at = now()
            return True

        return False
