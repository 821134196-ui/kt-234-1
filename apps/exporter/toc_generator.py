"""
目录生成器
根据章节结构自动生成目录和页码
"""

from typing import List, Dict, Any, Tuple
from dataclasses import dataclass

from core.models import BidDocument, Section


@dataclass
class TOCEntry:
    """目录条目"""
    title: str
    level: int
    page_number: int
    section_id: str
    order: int


class TOCGenerator:
    """目录生成器"""

    def __init__(self):
        self.toc_title = "目  录"

    def generate(self, bid: BidDocument, format: str = "text") -> str:
        """生成目录"""
        entries = self._build_toc_entries(bid)

        if format == "markdown":
            return self._render_markdown(entries)
        elif format == "html":
            return self._render_html(entries)
        elif format == "word":
            return self._render_word(entries)
        elif format == "pdf":
            return self._render_pdf(entries)
        else:
            return self._render_text(entries)

    def _build_toc_entries(self, bid: BidDocument) -> List[TOCEntry]:
        """构建目录条目列表"""
        entries = []
        sections = sorted(bid.sections, key=lambda s: s.order)

        # 计算页码（简单估算）
        current_page = 3  # 从第3页开始（封面、目录之后）
        pages_per_section = 2  # 每个一级章节占2页

        for section in sections:
            level = self._get_level(bid, section)

            if level == 1:
                page_number = current_page
                current_page += pages_per_section
            else:
                # 子章节使用父章节的页码
                page_number = self._get_parent_page(bid, section, entries)

            entries.append(TOCEntry(
                title=section.title,
                level=level,
                page_number=page_number,
                section_id=section.id,
                order=section.order,
            ))

        return entries

    def _get_level(self, bid: BidDocument, section: Section) -> int:
        """获取章节层级"""
        level = 1
        current = section
        while current.parent_id:
            level += 1
            parent = next((s for s in bid.sections if s.id == current.parent_id), None)
            if parent:
                current = parent
            else:
                break
        return level

    def _get_parent_page(self, bid: BidDocument, section: Section, entries: List[TOCEntry]) -> int:
        """获取父章节的页码"""
        if not section.parent_id:
            return 1

        parent_entry = next((e for e in entries if e.section_id == section.parent_id), None)
        if parent_entry:
            return parent_entry.page_number

        return 1

    def _render_text(self, entries: List[TOCEntry]) -> str:
        """渲染纯文本目录"""
        lines = []
        lines.append(self.toc_title)
        lines.append("")

        max_width = 50
        for entry in entries:
            indent = "  " * (entry.level - 1)
            title_text = f"{indent}{entry.title}"
            dots = "." * max(1, max_width - len(title_text) - len(str(entry.page_number)))
            lines.append(f"{title_text} {dots} {entry.page_number}")

        return "\n".join(lines)

    def _render_markdown(self, entries: List[TOCEntry]) -> str:
        """渲染 Markdown 目录"""
        lines = []
        lines.append(f"## {self.toc_title}")
        lines.append("")

        for entry in entries:
            indent = "  " * (entry.level - 1)
            anchor = entry.title.replace(" ", "-").lower()
            lines.append(f"{indent}- [{entry.title}](#{anchor}) (第 {entry.page_number} 页)")

        return "\n".join(lines)

    def _render_html(self, entries: List[TOCEntry]) -> str:
        """渲染 HTML 目录"""
        lines = ['<nav class="toc">', f"<h2>{self.toc_title}</h2>", "<ul>"]

        current_level = 1
        for entry in entries:
            while entry.level > current_level:
                lines.append("<ul>")
                current_level += 1
            while entry.level < current_level:
                lines.append("</ul>")
                current_level -= 1

            lines.append(
                f'  <li><a href="#{entry.section_id}">{entry.title}'
                f' <span class="page-num">{entry.page_number}</span></a></li>'
            )

        while current_level > 0:
            lines.append("</ul>")
            current_level -= 1

        lines.append("</nav>")
        return "\n".join(lines)

    def _render_word(self, entries: List[TOCEntry]) -> str:
        """渲染 Word 目录（域代码）"""
        # Word 的自动目录通过域代码实现
        return '{ TOC \\o "1-3" \\h \\z \\u }'

    def _render_pdf(self, entries: List[TOCEntry]) -> str:
        """渲染 PDF 目录"""
        return self._render_text(entries)

    def update_page_numbers(self, bid: BidDocument, page_mapping: Dict[str, int]) -> List[TOCEntry]:
        """
        根据实际分页更新页码
        Args:
            bid: 标书文档
            page_mapping: 章节ID到页码的映射
        Returns:
            更新后的目录条目
        """
        entries = self._build_toc_entries(bid)
        for entry in entries:
            if entry.section_id in page_mapping:
                entry.page_number = page_mapping[entry.section_id]
        return entries
