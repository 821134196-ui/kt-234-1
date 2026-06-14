"""
协作与版本模块
提供多人分工撰写、章节锁定、批注、版本管理等协作功能
"""

from .collaboration import CollaborationService
from .version_control import VersionControlService

__all__ = [
    "CollaborationService",
    "VersionControlService",
]
