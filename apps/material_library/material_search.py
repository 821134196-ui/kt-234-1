"""
素材搜索引擎
提供智能素材检索、推荐功能
"""

from typing import List, Dict, Optional, Any
from dataclasses import dataclass

from core.models import MaterialItem, MaterialType, Section
from core.services import LLMSProvider


@dataclass
class SearchResult:
    """搜索结果"""
    material: MaterialItem
    score: float
    match_reason: str = ""


class MaterialSearchEngine:
    """
    素材搜索引擎
    提供关键词搜索、语义搜索、智能推荐等功能
    """

    def __init__(self, llm_provider: Optional[LLMSProvider] = None):
        self.llm_provider = llm_provider

    def search(
        self,
        query: str,
        materials: List[MaterialItem],
        material_type: Optional[MaterialType] = None,
        top_k: int = 10,
    ) -> List[SearchResult]:
        """
        搜索素材
        Args:
            query: 搜索关键词
            materials: 素材列表
            material_type: 素材类型过滤
            top_k: 返回数量
        Returns:
            搜索结果列表
        """
        # 过滤类型
        if material_type:
            materials = [m for m in materials if m.material_type == material_type]

        # 计算匹配分数
        results = []
        for material in materials:
            score, reason = self._calculate_match_score(query, material)
            if score > 0:
                results.append(SearchResult(
                    material=material,
                    score=score,
                    match_reason=reason,
                ))

        # 排序并返回前 K 个
        results.sort(key=lambda r: r.score, reverse=True)
        return results[:top_k]

    def _calculate_match_score(self, query: str, material: MaterialItem) -> tuple:
        """
        计算匹配分数
        Returns: (score, reason)
        """
        score = 0.0
        reasons = []

        query_lower = query.lower()
        name_lower = material.name.lower()
        content_lower = material.content.lower()
        tags_lower = [t.lower() for t in material.tags]

        # 名称匹配（权重最高）
        if query_lower in name_lower:
            score += 50
            reasons.append("名称匹配")

        # 标签匹配
        matched_tags = [t for t in tags_lower if query_lower in t]
        if matched_tags:
            score += len(matched_tags) * 20
            reasons.append(f"标签匹配: {', '.join(matched_tags)}")

        # 内容匹配
        if query_lower in content_lower:
            count = content_lower.count(query_lower)
            score += min(count * 5, 30)
            reasons.append(f"内容匹配（出现{count}次）")

        # 关键词分词匹配（简单实现）
        query_words = [w for w in query_lower.split() if len(w) > 1]
        if not query_words:
            query_words = list(query_lower)

        matched_words = 0
        for word in query_words:
            if word in name_lower or word in content_lower or any(word in t for t in tags_lower):
                matched_words += 1

        if matched_words > 0 and len(query_words) > 0:
            word_score = (matched_words / len(query_words)) * 15
            score += word_score

        return score, "; ".join(reasons) if reasons else "部分匹配"

    def recommend_for_section(
        self,
        section: Section,
        materials: List[MaterialItem],
        top_k: int = 5,
    ) -> List[SearchResult]:
        """
        为章节推荐相关素材
        Args:
            section: 章节对象
            materials: 素材库
            top_k: 推荐数量
        Returns:
            推荐素材列表
        """
        # 使用章节标题和内容作为查询
        query = section.title + " " + section.content[:200]

        # 根据章节类型推测需要的素材类型
        suggested_type = self._suggest_material_type(section.title)

        return self.search(
            query=query,
            materials=materials,
            material_type=suggested_type,
            top_k=top_k,
        )

    def _suggest_material_type(self, section_title: str) -> Optional[MaterialType]:
        """根据章节标题推测需要的素材类型"""
        title_lower = section_title.lower()

        if any(kw in title_lower for kw in ["资质", "证书", "认证", "资格", "营业执照"]):
            return MaterialType.QUALIFICATION

        if any(kw in title_lower for kw in ["案例", "业绩", "项目经验", "类似项目"]):
            return MaterialType.CASE

        if any(kw in title_lower for kw in ["团队", "人员", "项目经理", "负责人", "简历"]):
            return MaterialType.PERSONNEL

        if any(kw in title_lower for kw in ["产品", "方案", "系统", "功能"]):
            return MaterialType.PRODUCT

        return None

    def get_semantic_search(
        self,
        query: str,
        materials: List[MaterialItem],
        top_k: int = 10,
    ) -> List[SearchResult]:
        """
        语义搜索（使用 LLM 进行更智能的匹配）
        需要配置 LLM Provider
        """
        if not self.llm_provider:
            # 没有 LLM 时退化为关键词搜索
            return self.search(query, materials, top_k=top_k)

        # 提取搜索关键词
        keywords = self.llm_provider.extract_keywords(query)
        expanded_query = query + " " + " ".join(keywords)

        return self.search(expanded_query, materials, top_k=top_k)

    def classify_material_relevance(
        self,
        material: MaterialItem,
        context: str,
    ) -> float:
        """
        评估素材与上下文的相关度
        Returns: 0-1 之间的相关度分数
        """
        # 简单实现：基于关键词匹配
        score, _ = self._calculate_match_score(context, material)
        return min(score / 100, 1.0)
