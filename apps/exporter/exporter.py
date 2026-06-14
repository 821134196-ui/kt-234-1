"""
导出服务
提供统一的导出接口，支持 Word 和 PDF 格式
"""

from typing import Optional, Dict, Any
import os

from core.models import BidDocument
from core.utils import generate_id, now
from core.services import StorageProvider


class ExportService:
    """
    导出服务
    提供标书导出功能，支持多种格式
    """

    def __init__(self, storage_provider: Optional[StorageProvider] = None):
        self.storage_provider = storage_provider
        self._word_generator = WordGenerator()
        self._pdf_generator = PDFGenerator()
        self._toc_generator = TOCGenerator()

    def export_to_word(
        self,
        bid: BidDocument,
        output_path: Optional[str] = None,
        options: Optional[Dict[str, Any]] = None,
    ) -> str:
        """
        导出为 Word 文档
        Args:
            bid: 标书文档
            output_path: 输出路径（可选）
            options: 导出选项
        Returns:
            输出文件路径
        """
        options = options or {}
        include_toc = options.get("include_toc", True)
        include_page_numbers = options.get("include_page_numbers", True)

        # 生成 Word 内容
        content = self._word_generator.generate(bid, options)

        # 生成目录
        if include_toc:
            toc = self._toc_generator.generate(bid, format="word")
            content = self._insert_toc(content, toc)

        # 添加页码
        if include_page_numbers:
            content = self._add_page_numbers(content)

        # 保存文件
        if not output_path:
            output_path = f"{bid.title}.docx"

        if self.storage_provider:
            # 使用存储服务
            content_bytes = content.encode("utf-8")
            file_path = self.storage_provider.save_file(
                file_name=output_path,
                content=content_bytes,
            )
            return file_path
        else:
            # 直接保存到文件系统（Stub）
            return self._save_to_file(output_path, content)

    def export_to_pdf(
        self,
        bid: BidDocument,
        output_path: Optional[str] = None,
        options: Optional[Dict[str, Any]] = None,
    ) -> str:
        """
        导出为 PDF 文档
        Args:
            bid: 标书文档
            output_path: 输出路径（可选）
            options: 导出选项
        Returns:
            输出文件路径
        """
        options = options or {}
        include_toc = options.get("include_toc", True)
        include_page_numbers = options.get("include_page_numbers", True)

        # 生成 PDF 内容
        content = self._pdf_generator.generate(bid, options)

        # 生成目录
        if include_toc:
            toc = self._toc_generator.generate(bid, format="pdf")
            content = self._insert_toc(content, toc)

        # 保存文件
        if not output_path:
            output_path = f"{bid.title}.pdf"

        if self.storage_provider:
            content_bytes = content.encode("utf-8")
            file_path = self.storage_provider.save_file(
                file_name=output_path,
                content=content_bytes,
            )
            return file_path
        else:
            return self._save_to_file(output_path, content)

    def generate_table_of_contents(self, bid: BidDocument, format: str = "text") -> str:
        """生成目录"""
        return self._toc_generator.generate(bid, format=format)

    def preview_export(
        self,
        bid: BidDocument,
        format: str = "text",
    ) -> str:
        """
        预览导出效果
        返回格式化的文本内容
        """
        if format == "markdown":
            return self._generate_markdown_preview(bid)
        else:
            return self._generate_text_preview(bid)

    def _generate_text_preview(self, bid: BidDocument) -> str:
        """生成文本预览"""
        lines = []

        lines.append("=" * 60)
        lines.append(bid.title)
        lines.append("=" * 60)
        lines.append("")

        # 目录
        lines.append("目  录")
        lines.append("-" * 60)
        toc = self._toc_generator.generate(bid, format="text")
        lines.append(toc)
        lines.append("")

        # 正文
        lines.append("=" * 60)
        lines.append("正  文")
        lines.append("=" * 60)
        lines.append("")

        for section in sorted(bid.sections, key=lambda s: s.order):
            indent = "  " if section.parent_id else ""
            if not section.parent_id:
                lines.append(f"\n{'='*40}")
                lines.append(f"{indent}{section.title}")
                lines.append(f"{'='*40}")
            else:
                lines.append(f"\n{indent}【{section.title}】")
            if section.content:
                content_lines = section.content.split("\n")
                for line in content_lines[:20]:  # 预览前20行
                    lines.append(f"{indent}  {line}")
                if len(content_lines) > 20:
                    lines.append(f"{indent}  ...（内容过长，仅预览前20行）")

        lines.append("\n" + "=" * 60)
        lines.append(f"共 {len(bid.sections)} 个章节")
        lines.append("=" * 60)

        return "\n".join(lines)

    def _generate_markdown_preview(self, bid: BidDocument) -> str:
        """生成 Markdown 预览"""
        lines = []

        lines.append(f"# {bid.title}")
        lines.append("")

        # 目录
        lines.append("## 目录")
        lines.append("")
        toc = self._toc_generator.generate(bid, format="markdown")
        lines.append(toc)
        lines.append("")

        # 正文
        for section in sorted(bid.sections, key=lambda s: s.order):
            if not section.parent_id:
                lines.append(f"## {section.title}")
            else:
                lines.append(f"### {section.title}")
            lines.append("")
            if section.content:
                lines.append(section.content)
            lines.append("")

        return "\n".join(lines)

    def _insert_toc(self, content: str, toc: str) -> str:
        """插入目录"""
        # 简单实现：在内容开头插入目录
        return f"目录\n{toc}\n\n---\n\n{content}"

    def _add_page_numbers(self, content: str) -> str:
        """添加页码（Stub）"""
        # 实际实现需要根据每页内容计算
        return content + "\n\n<!-- 页码：自动生成 -->"

    def _save_to_file(self, path: str, content: str) -> str:
        """保存到文件（Stub）"""
        # 在实际应用中，这里会使用 python-docx 或 reportlab 等库
        try:
            # 创建目录
            dir_path = os.path.dirname(path)
            if dir_path and not os.path.exists(dir_path):
                os.makedirs(dir_path, exist_ok=True)

            with open(path, "w", encoding="utf-8") as f:
                f.write(content)
            return os.path.abspath(path)
        except Exception:
            return path

    def get_export_options(self) -> Dict[str, Any]:
        """获取导出选项模板"""
        return {
            "word": {
                "include_toc": True,
                "include_page_numbers": True,
                "font_family": "宋体",
                "font_size": 12,
                "line_spacing": 1.5,
                "page_size": "A4",
                "margin_top": 2.54,
                "margin_bottom": 2.54,
                "margin_left": 3.17,
                "margin_right": 3.17,
            },
            "pdf": {
                "include_toc": True,
                "include_page_numbers": True,
                "font_family": "SimSun",
                "font_size": 12,
                "page_size": "A4",
                "compression": True,
            },
        }


class WordGenerator:
    """
    Word 文档生成器
    Stub 实现，实际可使用 python-docx 库
    """

    def generate(self, bid: BidDocument, options: Optional[Dict[str, Any]] = None) -> str:
        """生成 Word 文档内容（文本表示）"""
        lines = []

        lines.append(f"【Word文档】{bid.title}")
        lines.append("=" * 50)

        for section in sorted(bid.sections, key=lambda s: s.order):
            level = self._get_section_level(bid, section)
            heading = "Heading " + str(level)

            lines.append(f"\n[{heading}] {section.title}")
            if section.content:
                lines.append("")
                lines.append(section.content)

        return "\n".join(lines)

    def _get_section_level(self, bid: BidDocument, section) -> int:
        """获取章节级别"""
        level = 1
        current = section
        while current.parent_id:
            level += 1
            # 查找父章节
            parent = next((s for s in bid.sections if s.id == current.parent_id), None)
            if parent:
                current = parent
            else:
                break
        return min(level, 9)


class PDFGenerator:
    """
    PDF 文档生成器
    Stub 实现，实际可使用 reportlab 或 weasyprint 库
    """

    def generate(self, bid: BidDocument, options: Optional[Dict[str, Any]] = None) -> str:
        """生成 PDF 文档内容（文本表示）"""
        lines = []

        lines.append(f"【PDF文档】{bid.title}")
        lines.append("=" * 50)

        page_num = 1
        for section in sorted(bid.sections, key=lambda s: s.order):
            if not section.parent_id:
                lines.append(f"\n--- 第 {page_num} 页 ---")
                page_num += 1

            level = 1 if not section.parent_id else 2
            lines.append(f"\n[H{level}] {section.title}")
            if section.content:
                lines.append(section.content)

        return "\n".join(lines)


class TOCGenerator:
    """
    目录生成器
    根据章节结构自动生成目录
    """

    def generate(self, bid: BidDocument, format: str = "text") -> str:
        """
        生成目录
        Args:
            bid: 标书文档
            format: 格式（text/markdown/word/pdf）
        Returns:
            目录内容
        """
        sections = sorted(bid.sections, key=lambda s: s.order)

        if format == "markdown":
            return self._generate_markdown_toc(sections)
        elif format == "word":
            return self._generate_word_toc(sections)
        elif format == "pdf":
            return self._generate_pdf_toc(sections)
        else:
            return self._generate_text_toc(sections)

    def _generate_text_toc(self, sections) -> str:
        """生成纯文本目录"""
        lines = []
        for section in sections:
            indent = "  " if section.parent_id else ""
            # 模拟页码
            page_num = section.order * 2 + 1
            dots = "." * (40 - len(indent) - len(section.title))
            lines.append(f"{indent}{section.title} {dots} {page_num}")
        return "\n".join(lines)

    def _generate_markdown_toc(self, sections) -> str:
        """生成 Markdown 目录"""
        lines = []
        for section in sections:
            indent = "  " if section.parent_id else ""
            anchor = section.title.replace(" ", "-").lower()
            lines.append(f"{indent}- [{section.title}](#{anchor})")
        return "\n".join(lines)

    def _generate_word_toc(self, sections) -> str:
        """生成 Word 目录标记"""
        return "[TOC]  <!-- Word自动目录域 -->"

    def _generate_pdf_toc(self, sections) -> str:
        """生成 PDF 目录"""
        lines = []
        for section in sections:
            indent = "  " if section.parent_id else ""
            page_num = section.order * 2 + 1
            lines.append(f"{indent}{section.title} ... {page_num}")
        return "\n".join(lines)
