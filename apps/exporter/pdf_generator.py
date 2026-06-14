"""
PDF 生成器
（独立文件，便于替换为 reportlab/weasyprint 实现）
"""

from typing import Optional, Dict, Any
from core.models import BidDocument


class PDFGenerator:
    """PDF 文档生成器 - Stub 实现"""

    def __init__(self):
        self.page_size = "A4"
        self.margin = {"top": 2.54, "bottom": 2.54, "left": 3.17, "right": 3.17}

    def generate(self, bid: BidDocument, options: Optional[Dict[str, Any]] = None) -> str:
        """
        生成 PDF 文档内容
        Returns: 文档内容（文本表示）
        """
        options = options or {}
        lines = []

        # 模拟分页
        page_num = 1

        # 封面
        lines.append(f"===== 第 {page_num} 页（封面） =====")
        lines.append("")
        lines.append(" " * 8 + bid.title)
        lines.append("")
        lines.append(" " * 12 + "投标文件")
        lines.append("")
        lines.append(f"===== 第 {page_num} 页结束 =====\n")

        page_num += 1

        # 目录页
        lines.append(f"===== 第 {page_num} 页（目录） =====")
        lines.append("")
        lines.append(" " * 20 + "目  录")
        lines.append("")

        toc_page = page_num
        for i, section in enumerate(sorted(bid.sections, key=lambda s: s.order)):
            if not section.parent_id:
                sec_page = toc_page + 1 + i // 2
                lines.append(f"{section.order}. {section.title}" + "." * 30 + str(sec_page))
        lines.append("")
        lines.append(f"===== 第 {page_num} 页结束 =====\n")

        page_num += 1

        # 正文
        for section in sorted(bid.sections, key=lambda s: s.order):
            if not section.parent_id:
                lines.append(f"===== 第 {page_num} 页 =====")
                page_num += 1

            indent = "" if not section.parent_id else "    "
            lines.append(f"\n{indent}{section.title}")
            lines.append(f"{indent}{'-' * 30}")

            if section.content:
                content_lines = section.content.split("\n")
                for line in content_lines[:10]:  # 每页显示10行
                    lines.append(f"{indent}{line}")

            if not section.parent_id:
                lines.append(f"\n===== 页脚 {page_num - 1} =====")
                lines.append("")

        return "\n".join(lines)

    def generate_bytes(self, bid: BidDocument, options: Optional[Dict[str, Any]] = None) -> bytes:
        """
        生成 PDF 二进制文件
        实际部署时使用 reportlab / weasyprint 实现
        """
        content = self.generate(bid, options)
        return content.encode("utf-8")
