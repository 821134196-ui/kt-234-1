"""
招标解析服务
负责招标文件的上传、解析和条款抽取
"""

import re
from typing import List, Optional, Dict, Any
from dataclasses import dataclass

from core.models import (
    TenderDocument,
    TenderClause,
    TenderClauseType,
)
from core.utils import generate_id, now
from core.services import LLMSProvider
from .pdf_extractor import PDFExtractor


class TenderParserService:
    """
    招标解析服务
    提供招标文件上传、解析、条款抽取等功能
    """

    def __init__(
        self,
        pdf_extractor: Optional[PDFExtractor] = None,
        llm_provider: Optional[LLMSProvider] = None,
    ):
        self.pdf_extractor = pdf_extractor or PDFExtractor()
        self.llm_provider = llm_provider
        self._documents: Dict[str, TenderDocument] = {}

    def upload_tender(self, file_path: str, file_name: str, uploaded_by: Optional[str] = None) -> TenderDocument:
        """
        上传招标文件
        Args:
            file_path: 文件路径
            file_name: 文件名
            uploaded_by: 上传人
        Returns:
            招标文件对象
        """
        doc = TenderDocument(
            id=generate_id("tender"),
            title=file_name.replace(".pdf", "").replace(".PDF", ""),
            file_path=file_path,
            file_name=file_name,
            uploaded_by=uploaded_by,
            uploaded_at=now(),
            parsed=False,
        )
        self._documents[doc.id] = doc
        return doc

    def parse_tender(self, tender_id: str) -> TenderDocument:
        """
        解析招标文件，抽取关键条款
        Args:
            tender_id: 招标文件ID
        Returns:
            解析后的招标文件对象
        """
        doc = self._documents.get(tender_id)
        if not doc:
            raise ValueError(f"招标文件不存在: {tender_id}")

        # 提取 PDF 文本
        pages = self.pdf_extractor.extract_pages(doc.file_path)
        full_text = "\n".join(p.text for p in pages)

        # 抽取条款
        clauses = self._extract_clauses(full_text, pages)
        doc.clauses = clauses
        doc.parsed = True

        # 保存 PDF 元数据
        doc.metadata["page_count"] = len(pages)
        doc.metadata["total_chars"] = len(full_text)

        return doc

    def get_tender(self, tender_id: str) -> Optional[TenderDocument]:
        """获取招标文件"""
        return self._documents.get(tender_id)

    def list_tenders(self) -> List[TenderDocument]:
        """获取所有招标文件"""
        return list(self._documents.values())

    def get_clauses_by_type(self, tender_id: str, clause_type: TenderClauseType) -> List[TenderClause]:
        """按类型获取条款"""
        doc = self._documents.get(tender_id)
        if not doc:
            return []
        return [c for c in doc.clauses if c.clause_type == clause_type]

    def get_mandatory_clauses(self, tender_id: str) -> List[TenderClause]:
        """获取硬性条款"""
        doc = self._documents.get(tender_id)
        if not doc:
            return []
        return [c for c in doc.clauses if c.is_mandatory]

    def get_scoring_criteria(self, tender_id: str) -> List[TenderClause]:
        """获取评分标准"""
        return self.get_clauses_by_type(tender_id, TenderClauseType.SCORING)

    def _extract_clauses(self, full_text: str, pages) -> List[TenderClause]:
        """
        抽取招标条款
        使用规则 + LLM 的方式进行条款识别和分类
        """
        clauses = []

        # 1. 基于章节标题的粗粒度切分
        section_patterns = [
            (r"第[一二三四五六七八九十]+章\s+(.+)", "chapter"),
            (r"\d+\.\d+\s+(.+)", "section"),
        ]

        lines = full_text.split("\n")
        current_section = None
        current_content = []

        for line in lines:
            line = line.strip()
            if not line:
                continue

            # 检查是否是章节标题
            is_chapter = False
            for pattern, _ in section_patterns:
                if re.match(pattern, line):
                    is_chapter = True
                    break

            if is_chapter and len(line) < 50:
                # 保存上一个章节
                if current_section and current_content:
                    clause = self._create_clause_from_section(
                        current_section,
                        "\n".join(current_content),
                        pages,
                    )
                    if clause:
                        clauses.append(clause)

                current_section = line
                current_content = []
            else:
                current_content.append(line)

        # 保存最后一个章节
        if current_section and current_content:
            clause = self._create_clause_from_section(
                current_section,
                "\n".join(current_content),
                pages,
            )
            if clause:
                clauses.append(clause)

        # 2. 识别硬性条款
        self._mark_mandatory_clauses(clauses)

        # 3. 提取评分项
        scoring_clauses = self._extract_scoring_criteria(full_text)
        clauses.extend(scoring_clauses)

        # 4. 提取资质要求
        qualification_clauses = self._extract_qualification_clauses(full_text)
        clauses.extend(qualification_clauses)

        # 去重和排序
        seen_titles = set()
        unique_clauses = []
        for clause in clauses:
            if clause.title not in seen_titles:
                seen_titles.add(clause.title)
                unique_clauses.append(clause)

        return unique_clauses

    def _create_clause_from_section(self, title: str, content: str, pages) -> Optional[TenderClause]:
        """从章节创建条款"""
        # 确定条款类型
        clause_type = self._classify_clause_type(title, content)

        # 估算页码
        page_number = self._estimate_page_number(content, pages)

        return TenderClause(
            id=generate_id("clause"),
            clause_type=clause_type,
            title=title,
            content=content[:2000],
            is_mandatory=False,
            page_number=page_number,
        )

    def _classify_clause_type(self, title: str, content: str) -> TenderClauseType:
        """
        分类条款类型
        使用关键词规则，可替换为 LLM 分类
        """
        title_lower = title.lower()
        content_lower = content.lower()

        # 资质类
        qual_keywords = ["资格", "资质", "投标人要求", "投标资格", "合格条件"]
        if any(kw in title for kw in qual_keywords):
            return TenderClauseType.QUALIFICATION

        # 技术类
        tech_keywords = ["技术", "功能", "性能", "系统", "架构", "技术要求", "技术标准"]
        if any(kw in title for kw in tech_keywords):
            return TenderClauseType.TECHNICAL

        # 商务类
        comm_keywords = ["商务", "合同", "付款", "报价", "投标", "投标文件", "投标有效期"]
        if any(kw in title for kw in comm_keywords):
            return TenderClauseType.COMMERCIAL

        # 评分类
        score_keywords = ["评标", "评分", "评审", "打分"]
        if any(kw in title for kw in score_keywords):
            return TenderClauseType.SCORING

        # 根据内容进一步判断
        if "评分标准" in content or "评标办法" in content[:500]:
            return TenderClauseType.SCORING

        if "资质" in title or "资格" in title:
            return TenderClauseType.QUALIFICATION

        # 默认按内容关键词密度判断
        tech_density = sum(content_lower.count(kw) for kw in ["技术", "功能", "系统", "性能", "数据"])
        comm_density = sum(content_lower.count(kw) for kw in ["合同", "付款", "报价", "商务", "投标"])
        qual_density = sum(content_lower.count(kw) for kw in ["资质", "资格", "证书", "业绩"])

        max_density = max(tech_density, comm_density, qual_density)
        if max_density == 0:
            return TenderClauseType.OTHER
        if max_density == tech_density:
            return TenderClauseType.TECHNICAL
        if max_density == comm_density:
            return TenderClauseType.COMMERCIAL
        return TenderClauseType.QUALIFICATION

    def _estimate_page_number(self, content: str, pages) -> Optional[int]:
        """估算内容所在页码"""
        if not pages:
            return None
        content_sample = content[:100]
        for page in pages:
            if content_sample[:50] in page.text[:500] or content_sample in page.text:
                return page.page_number
        return pages[0].page_number if pages else None

    def _mark_mandatory_clauses(self, clauses: List[TenderClause]):
        """标记硬性条款"""
        mandatory_keywords = [
            "必须", "应当", "不得", "严禁", "禁止", "务必",
            "应满足", "需提供", "必须提供", "须具有", "须具备",
            "实质性要求", "不满足则废标", "否决投标",
        ]

        for clause in clauses:
            content_text = clause.title + clause.content
            for kw in mandatory_keywords:
                if kw in content_text:
                    clause.is_mandatory = True
                    break

    def _extract_scoring_criteria(self, text: str) -> List[TenderClause]:
        """提取评分标准"""
        clauses = []

        # 评分项模式
        patterns = [
            (r"([\d.]+)\s+(.+?)（(\d+)分）", 2, 3, 1),
            (r"([\d.]+)\s+(.+?)\s*[:：]\s*.{0,20}?(\d+)\s*分", 2, 3, 1),
        ]

        for pattern, title_idx, score_idx, _ in patterns:
            matches = re.findall(pattern, text)
            for match in matches:
                try:
                    title = match[title_idx - 1].strip()
                    score = float(match[score_idx - 1])
                    if len(title) > 5 and len(title) < 100:
                        clauses.append(TenderClause(
                            id=generate_id("clause"),
                            clause_type=TenderClauseType.SCORING,
                            title=title,
                            content=f"评分项：{title}，分值：{score}分",
                            is_mandatory=False,
                            score_weight=score,
                        ))
                except (IndexError, ValueError):
                    continue

        return clauses

    def _extract_qualification_clauses(self, text: str) -> List[TenderClause]:
        """提取资质要求条款"""
        clauses = []

        # 资质项模式
        qual_patterns = [
            r"投标人.{0,10}(?:须具有|需具有|须具备|需具备|应具有|应具备)(.+?)[。；\n]",
            r"(\d+\.\d+)\s+(.+?资质.+?)[。；\n]",
            r"(\d+\.\d+)\s+(.+?资格.+?)[。；\n]",
        ]

        for pattern in qual_patterns:
            matches = re.findall(pattern, text)
            for match in matches:
                if isinstance(match, tuple):
                    content = match[-1].strip() if len(match) > 1 else match[0].strip()
                else:
                    content = match.strip()

                if len(content) > 5 and len(content) < 200:
                    clauses.append(TenderClause(
                        id=generate_id("clause"),
                        clause_type=TenderClauseType.QUALIFICATION,
                        title=content[:30],
                        content=content,
                        is_mandatory=True,
                    ))

        return clauses

    def analyze_with_llm(self, tender_id: str) -> Dict[str, Any]:
        """
        使用 LLM 深度分析招标文件
        返回结构化的分析结果
        """
        doc = self._documents.get(tender_id)
        if not doc:
            raise ValueError(f"招标文件不存在: {tender_id}")

        if not self.llm_provider:
            return {
                "summary": "LLM 服务未配置，无法进行深度分析",
                "key_points": [],
                "risks": [],
            }

        full_text = "\n".join(c.title + "\n" + c.content for c in doc.clauses[:5])

        # 使用 LLM 分析
        summary = self.llm_provider.answer_question(
            context=full_text[:5000],
            question="请总结这份招标文件的核心要求和关键信息",
        )

        return {
            "summary": summary,
            "clause_count": len(doc.clauses),
            "mandatory_count": len([c for c in doc.clauses if c.is_mandatory]),
            "qualification_count": len([c for c in doc.clauses if c.clause_type == TenderClauseType.QUALIFICATION]),
            "technical_count": len([c for c in doc.clauses if c.clause_type == TenderClauseType.TECHNICAL]),
            "commercial_count": len([c for c in doc.clauses if c.clause_type == TenderClauseType.COMMERCIAL]),
            "scoring_count": len([c for c in doc.clauses if c.clause_type == TenderClauseType.SCORING]),
        }
