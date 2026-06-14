"""
内容编排器
负责 LLM 辅助撰写、素材填充、内容智能生成
"""

from typing import List, Dict, Optional, Any
from core.models import Section, TenderClause
from core.services import LLMSProvider


class ContentOrchestrator:
    """
    内容编排器
    提供 LLM 辅助撰写、智能内容生成等功能
    """

    def __init__(self, llm_provider: Optional[LLMSProvider] = None):
        self.llm_provider = llm_provider
        self._prompt_templates: Dict[str, str] = self._init_prompt_templates()

    def _init_prompt_templates(self) -> Dict[str, str]:
        """初始化提示词模板"""
        return {
            "technical_scheme": """
你是一位资深的投标方案撰写专家，请根据以下要求撰写技术方案：

【项目背景】
{tender_summary}

【技术要求】
{technical_requirements}

【撰写要求】
1. 内容要专业、详实、有深度
2. 结构清晰，层次分明
3. 充分响应招标要求
4. 突出我方技术优势

请撰写完整的技术方案内容：
""".strip(),
            "commercial_response": """
你是一位商务投标专家，请根据以下要求撰写商务响应：

【招标商务条款】
{commercial_terms}

【我方商务策略】
{our_strategy}

【撰写要求】
1. 完全响应招标要求
2. 商务表述准确规范
3. 突出我方商务优势
4. 格式符合招标文件要求

请撰写商务响应内容：
""".strip(),
            "qualification_section": """
请根据以下素材撰写资质证明章节：

【资质要求】
{qualification_requirements}

【我方资质】
{our_qualifications}

【撰写要求】
1. 按招标要求顺序排列
2. 每项资质附简要说明
3. 突出资质优势

请撰写资质证明章节内容：
""".strip(),
            "section_expand": """
请根据以下要点扩写章节内容：

【章节标题】
{section_title}

【已有内容】
{existing_content}

【写作要点】
{writing_points}

请生成完整的章节内容：
""".strip(),
        }

    def generate_section_content(
        self,
        section: Section,
        tender_clauses: Optional[List[TenderClause]] = None,
        **kwargs,
    ) -> str:
        """
        使用 LLM 生成章节内容
        Args:
            section: 章节对象
            tender_clauses: 相关招标条款
        Returns:
            生成的内容
        """
        if not self.llm_provider:
            return self._generate_stub_content(section.title)

        # 构建提示词
        prompt = self._build_prompt(section, tender_clauses, **kwargs)

        # 根据章节类型选择模板
        template_type = self._detect_template_type(section.title)

        # 调用 LLM
        content = self.llm_provider.generate_text(
            prompt,
            template=template_type,
            section_title=section.title,
        )

        return content

    def expand_section_content(
        self,
        section: Section,
        writing_points: List[str],
    ) -> str:
        """
        扩写章节内容
        Args:
            section: 章节对象
            writing_points: 写作要点
        Returns:
            扩写后的内容
        """
        if not self.llm_provider:
            return section.content + "\n\n【扩写内容】\n（此处为根据写作要点扩写的内容，Stub模拟）"

        prompt = self._prompt_templates["section_expand"].format(
            section_title=section.title,
            existing_content=section.content[:500],
            writing_points="\n".join(f"- {p}" for p in writing_points),
        )

        return self.llm_provider.generate_text(prompt, template="section")

    def polish_content(self, content: str, style: str = "professional") -> str:
        """
        润色内容
        Args:
            content: 原始内容
            style: 风格（professional/formal/casual）
        Returns:
            润色后的内容
        """
        if not self.llm_provider:
            return content + "\n\n【已润色】（Stub模拟润色效果）"

        prompt = f"""
请对以下内容进行润色，使其更加{self._get_style_desc(style)}：

{content}

润色后的内容：
""".strip()

        return self.llm_provider.generate_text(prompt)

    def generate_outline(self, topic: str, level: int = 3) -> List[str]:
        """
        生成章节大纲
        Args:
            topic: 主题
            level: 层级深度
        Returns:
            大纲条目列表
        """
        if not self.llm_provider:
            return [
                f"{topic}概述",
                f"{topic}详细方案",
                f"{topic}实施计划",
                f"{topic}保障措施",
            ]

        prompt = f"""
请为"{topic}"生成一个{level}级的章节大纲，列出主要小节标题：
"""

        result = self.llm_provider.generate_text(prompt)
        # 解析结果（简单按行分割）
        lines = [l.strip() for l in result.split("\n") if l.strip()]
        return lines[:10]

    def insert_material_into_section(
        self,
        section: Section,
        material_content: str,
        position: str = "append",
    ) -> str:
        """
        将素材插入到章节中
        Args:
            section: 章节对象
            material_content: 素材内容
            position: 插入位置（append/prepend/replace）
        Returns:
            更新后的内容
        """
        if position == "append":
            return section.content + "\n\n" + material_content
        elif position == "prepend":
            return material_content + "\n\n" + section.content
        elif position == "replace":
            return material_content
        else:
            return section.content + "\n\n" + material_content

    def _build_prompt(
        self,
        section: Section,
        tender_clauses: Optional[List[TenderClause]],
        **kwargs,
    ) -> str:
        """构建 LLM 提示词"""
        prompt_parts = [f"请撰写标书的以下章节：\n\n章节标题：{section.title}\n"]

        if section.content:
            prompt_parts.append(f"\n已有内容参考：\n{section.content[:300]}\n")

        if tender_clauses:
            relevant_clauses = [c for c in tender_clauses if self._is_clause_relevant(section.title, c)]
            if relevant_clauses:
                prompt_parts.append("\n相关招标要求：")
                for clause in relevant_clauses[:5]:
                    prompt_parts.append(f"- {clause.title}: {clause.content[:100]}")

        if "extra_requirements" in kwargs:
            prompt_parts.append(f"\n额外要求：\n{kwargs['extra_requirements']}")

        prompt_parts.append("\n请生成专业、详实的章节内容：")

        return "\n".join(prompt_parts)

    def _is_clause_relevant(self, section_title: str, clause: TenderClause) -> bool:
        """判断条款是否与章节相关"""
        title_lower = section_title.lower()
        clause_text = (clause.title + clause.content).lower()

        # 简单关键词匹配
        keywords_map = {
            "技术": ["技术", "功能", "系统", "架构", "性能"],
            "商务": ["商务", "报价", "合同", "付款", "投标"],
            "资质": ["资质", "资格", "证书", "认证", "业绩"],
            "实施": ["实施", "项目", "计划", "进度", "管理"],
        }

        for category, keywords in keywords_map.items():
            if category in title_lower:
                return any(kw in clause_text for kw in keywords)

        return True  # 默认认为相关

    def _detect_template_type(self, section_title: str) -> str:
        """检测章节对应的模板类型"""
        title_lower = section_title.lower()
        if "技术" in title_lower or "方案" in title_lower:
            return "technical"
        elif "商务" in title_lower or "报价" in title_lower or "投标" in title_lower:
            return "commercial"
        else:
            return "section"

    def _get_style_desc(self, style: str) -> str:
        """获取风格描述"""
        styles = {
            "professional": "专业、严谨",
            "formal": "正式、规范",
            "concise": "简洁、明了",
            "detailed": "详细、充实",
        }
        return styles.get(style, "专业、严谨")

    def _generate_stub_content(self, section_title: str) -> str:
        """生成Stub内容（无LLM时使用）"""
        return f"""
## {section_title}

### 概述

本章节根据招标文件相关要求编制，详细阐述了我方在{section_title}方面的方案与承诺。

### 详细内容

（此处为{section_title}的具体内容，将根据招标文件要求和我方实际情况进行详细撰写。）

### 特点与优势

- 专业团队保障
- 丰富项目经验
- 完善售后服务

（本章节内容为系统自动生成的框架，需进一步补充完善）
""".strip()
