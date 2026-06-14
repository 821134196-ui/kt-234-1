"""
Word 生成器
（独立文件，便于替换为 python-docx 实现）
"""

from typing import Optional, Dict, Any
from core.models import BidDocument


class WordGenerator:
    """Word 文档生成器 - 基于 python-docx 的 Stub 实现"""

    def __init__(self):
        self.default_style = {
            "font_family": "宋体",
            "font_size": 12,
            "line_spacing": 1.5,
        }

    def generate(self, bid: BidDocument, options: Optional[Dict[str, Any]] = None) -> str:
        """
        生成 Word 文档
        Returns: 文档内容（文本表示）
        """
        options = options or {}
        lines = []

        # 封面
        lines.append("=" * 60)
        lines.append("")
        lines.append(" " * 10 + bid.title)
        lines.append("")
        lines.append(" " * 15 + "投 标 文 件")
        lines.append("")
        lines.append("=" * 60)
        lines.append("")

        # 目录占位
        lines.append("[目录 - 自动生成]")
        lines.append("")
        lines.append("-" * 60)
        lines.append("")

        # 章节内容
        for section in sorted(bid.sections, key=lambda s: s.order):
            if not section.parent_id:
                # 一级标题
                lines.append(f"\n{'='*40}")
                lines.append(f"第{section.order}章 {section.title}")
                lines.append(f"{'='*40}\n")
            else:
                # 子标题
                lines.append(f"\n【{section.title}】\n")

            if section.content:
                # 段落处理
                paragraphs = section.content.split("\n\n")
                for para in paragraphs:
                    if para.strip():
                        lines.append(f"    {para.strip()}\n")

        return "\n".join(lines)

    def generate_bytes(self, bid: BidDocument, options: Optional[Dict[str, Any]] = None) -> bytes:
        """
        生成 Word 二进制文件
        实际部署时使用 python-docx 实现
        """
        content = self.generate(bid, options)
        return content.encode("utf-8")
