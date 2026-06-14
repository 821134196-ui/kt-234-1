"""
协作服务
提供章节锁定、批注、分工等协作功能
"""

from typing import List, Dict, Optional, Any
from datetime import datetime, timedelta

from core.models import (
    BidDocument,
    Section,
    Comment,
    User,
    SectionStatus,
)
from core.utils import generate_id, now


class CollaborationService:
    """
    协作服务
    管理多人协作撰写的各种功能
    """

    def __init__(self):
        self._locks: Dict[str, Dict[str, Any]] = {}  # section_id -> {user, locked_at, expires_at}
        self._comments: Dict[str, List[Comment]] = {}  # bid_id -> [comments]
        self._lock_timeout_minutes = 30  # 锁定超时时间

    def lock_section(
        self,
        bid_id: str,
        section_id: str,
        user: str,
    ) -> bool:
        """
        锁定章节
        锁定后其他人不能编辑
        Args:
            bid_id: 标书ID
            section_id: 章节ID
            user: 锁定用户名
        Returns:
            是否锁定成功
        """
        # 检查是否已被锁定
        existing_lock = self._locks.get(section_id)
        if existing_lock:
            # 检查是否超时
            if existing_lock["expires_at"] > now():
                if existing_lock["user"] != user:
                    return False  # 被其他人锁定
            # 超时了，可以重新锁定

        # 设置锁定
        self._locks[section_id] = {
            "user": user,
            "bid_id": bid_id,
            "locked_at": now(),
            "expires_at": now() + timedelta(minutes=self._lock_timeout_minutes),
        }

        return True

    def unlock_section(self, section_id: str, user: str) -> bool:
        """
        解锁章节
        Args:
            section_id: 章节ID
            user: 用户名
        Returns:
            是否解锁成功
        """
        lock = self._locks.get(section_id)
        if not lock:
            return True  # 本来就没锁

        if lock["user"] != user:
            return False  # 不是自己锁的

        del self._locks[section_id]
        return True

    def get_lock_info(self, section_id: str) -> Optional[Dict[str, Any]]:
        """获取章节锁定信息"""
        lock = self._locks.get(section_id)
        if not lock:
            return None

        # 检查是否超时
        if lock["expires_at"] < now():
            del self._locks[section_id]
            return None

        return {
            "user": lock["user"],
            "locked_at": lock["locked_at"],
            "expires_at": lock["expires_at"],
            "remaining_minutes": int((lock["expires_at"] - now()).total_seconds() / 60),
        }

    def is_section_locked(self, section_id: str, user: Optional[str] = None) -> bool:
        """检查章节是否被锁定"""
        lock_info = self.get_lock_info(section_id)
        if not lock_info:
            return False
        if user and lock_info["user"] == user:
            return False  # 自己锁的不算锁定
        return True

    def renew_lock(self, section_id: str, user: str) -> bool:
        """续期锁定"""
        lock = self._locks.get(section_id)
        if not lock or lock["user"] != user:
            return False

        lock["expires_at"] = now() + timedelta(minutes=self._lock_timeout_minutes)
        return True

    def add_comment(
        self,
        bid_id: str,
        section_id: str,
        content: str,
        author: str,
        parent_id: Optional[str] = None,
        position: Optional[Dict[str, int]] = None,
    ) -> Comment:
        """
        添加批注
        Args:
            bid_id: 标书ID
            section_id: 章节ID
            content: 批注内容
            author: 作者
            parent_id: 父批注ID（用于回复）
            position: 位置信息
        Returns:
            批注对象
        """
        comment = Comment(
            id=generate_id("cmmt"),
            bid_id=bid_id,
            section_id=section_id,
            content=content,
            author=author,
            created_at=now(),
            parent_id=parent_id,
            position=position,
        )

        if bid_id not in self._comments:
            self._comments[bid_id] = []

        self._comments[bid_id].append(comment)
        return comment

    def get_comments(
        self,
        bid_id: str,
        section_id: Optional[str] = None,
        include_resolved: bool = False,
    ) -> List[Comment]:
        """
        获取批注列表
        """
        if bid_id not in self._comments:
            return []

        comments = self._comments[bid_id]

        if section_id:
            comments = [c for c in comments if c.section_id == section_id]

        if not include_resolved:
            comments = [c for c in comments if not c.resolved]

        return sorted(comments, key=lambda c: c.created_at, reverse=True)

    def resolve_comment(
        self,
        comment_id: str,
        resolved_by: str,
    ) -> Optional[Comment]:
        """
        标记批注已解决
        """
        for bid_id, comments in self._comments.items():
            for comment in comments:
                if comment.id == comment_id:
                    comment.resolved = True
                    comment.resolved_by = resolved_by
                    comment.resolved_at = now()
                    return comment
        return None

    def reply_comment(
        self,
        comment_id: str,
        content: str,
        author: str,
    ) -> Optional[Comment]:
        """
        回复批注
        """
        # 找到原批注
        original_comment = None
        bid_id = None
        for bid, comments in self._comments.items():
            for c in comments:
                if c.id == comment_id:
                    original_comment = c
                    bid_id = bid
                    break
            if original_comment:
                break

        if not original_comment:
            return None

        # 创建回复
        return self.add_comment(
            bid_id=bid_id,
            section_id=original_comment.section_id,
            content=content,
            author=author,
            parent_id=comment_id,
        )

    def delete_comment(self, comment_id: str, author: str) -> bool:
        """删除批注（仅作者可删）"""
        for bid_id, comments in self._comments.items():
            for i, comment in enumerate(comments):
                if comment.id == comment_id:
                    if comment.author == author:
                        comments.pop(i)
                        return True
                    return False
        return False

    def assign_section(
        self,
        bid: BidDocument,
        section_id: str,
        assignee: str,
    ) -> Optional[Section]:
        """
        分配章节负责人
        """
        for section in bid.sections:
            if section.id == section_id:
                section.assignee = assignee
                section.status = SectionStatus.WRITING
                bid.updated_at = now()
                return section
        return None

    def get_user_assignments(
        self,
        bid: BidDocument,
        user: str,
    ) -> List[Section]:
        """
        获取用户负责的章节
        """
        return [s for s in bid.sections if s.assignee == user]

    def get_collaboration_stats(self, bid: BidDocument) -> Dict[str, Any]:
        """
        获取协作统计信息
        """
        # 按负责人统计
        assignee_stats = {}
        for section in bid.sections:
            assignee = section.assignee or "未分配"
            if assignee not in assignee_stats:
                assignee_stats[assignee] = {"total": 0, "by_status": {}}
            assignee_stats[assignee]["total"] += 1
            status = section.status.value
            assignee_stats[assignee]["by_status"][status] = (
                assignee_stats[assignee]["by_status"].get(status, 0) + 1
            )

        # 锁定统计
        locked_count = len(
            [s for s in bid.sections if self.get_lock_info(s.id)]
        )

        # 批注统计
        comments = self.get_comments(bid.id, include_resolved=True)
        resolved_comments = [c for c in comments if c.resolved]

        return {
            "total_sections": len(bid.sections),
            "assigned_sections": len([s for s in bid.sections if s.assignee]),
            "assignee_stats": assignee_stats,
            "locked_sections": locked_count,
            "total_comments": len(comments),
            "resolved_comments": len(resolved_comments),
            "unresolved_comments": len(comments) - len(resolved_comments),
        }

    def batch_assign(
        self,
        bid: BidDocument,
        assignments: List[Dict[str, str]],
    ) -> int:
        """
        批量分配章节
        assignments: [{"section_id": "...", "assignee": "..."}, ...]
        Returns: 成功分配的数量
        """
        count = 0
        for assignment in assignments:
            result = self.assign_section(
                bid=bid,
                section_id=assignment["section_id"],
                assignee=assignment["assignee"],
            )
            if result:
                count += 1
        return count

    def get_comment_thread(self, comment_id: str) -> List[Comment]:
        """获取批注线程（含所有回复）"""
        # 先找到根批注和所属 bid
        root_comment = None
        bid_id = None
        for bid, comments in self._comments.items():
            for c in comments:
                if c.id == comment_id:
                    # 找到根节点
                    current = c
                    while current.parent_id:
                        parent = next((x for x in comments if x.id == current.parent_id), None)
                        if parent:
                            current = parent
                        else:
                            break
                    root_comment = current
                    bid_id = bid
                    break
            if root_comment:
                break

        if not root_comment or not bid_id:
            return []

        # 构建线程
        all_comments = self._comments.get(bid_id, [])
        thread = []

        def add_replies(parent_id: str, depth: int = 0):
            replies = [c for c in all_comments if c.parent_id == parent_id]
            for reply in sorted(replies, key=lambda c: c.created_at):
                reply._depth = depth  # 临时属性
                thread.append(reply)
                add_replies(reply.id, depth + 1)

        root_comment._depth = 0
        thread.append(root_comment)
        add_replies(root_comment.id, 1)

        return thread
