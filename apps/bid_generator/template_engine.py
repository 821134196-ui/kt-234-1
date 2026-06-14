"""
模板引擎
负责标书模板的加载、解析和章节结构生成
"""

from typing import List, Dict, Optional
from core.models import Section, SectionStatus, BidDocument
from core.utils import generate_id, now
from config.templates import BidTemplate, TemplateSection, get_template, list_templates


class TemplateEngine:
    """
    模板引擎
    提供模板管理和标书结构生成功能
    """

    def __init__(self):
        self._custom_templates: Dict[str, BidTemplate] = {}

    def list_available_templates(self) -> List[BidTemplate]:
        """获取所有可用模板"""
        templates = list_templates()
        templates.extend(self._custom_templates.values())
        return templates

    def get_template(self, template_id: str) -> Optional[BidTemplate]:
        """获取指定模板"""
        if template_id in self._custom_templates:
            return self._custom_templates[template_id]
        return get_template(template_id)

    def add_custom_template(self, template: BidTemplate) -> BidTemplate:
        """添加自定义模板"""
        self._custom_templates[template.id] = template
        return template

    def generate_bid_structure(self, template_id: str, bid_title: str) -> List[Section]:
        """
        根据模板生成标书章节结构
        Args:
            template_id: 模板ID
            bid_title: 标书标题
        Returns:
            章节列表
        """
        template = self.get_template(template_id)
        if not template:
            raise ValueError(f"模板不存在: {template_id}")

        sections = []
        title_to_id = {}

        # 第一遍：创建所有章节
        for tpl_section in template.sections:
            section = Section(
                id=generate_id("sec"),
                title=tpl_section.title,
                order=tpl_section.order,
                status=SectionStatus.DRAFT,
                content=tpl_section.template_content,
            )
            sections.append(section)
            title_to_id[tpl_section.title] = section.id

        # 第二遍：设置父子关系
        for i, tpl_section in enumerate(template.sections):
            if tpl_section.parent_title and tpl_section.parent_title in title_to_id:
                sections[i].parent_id = title_to_id[tpl_section.parent_title]

        # 按 order 排序
        sections.sort(key=lambda s: s.order)

        return sections

    def create_bid_from_template(
        self,
        template_id: str,
        bid_title: str,
        tender_id: Optional[str] = None,
        created_by: Optional[str] = None,
    ) -> BidDocument:
        """
        从模板创建标书
        Args:
            template_id: 模板ID
            bid_title: 标书标题
            tender_id: 关联的招标ID
            created_by: 创建人
        Returns:
            标书文档对象
        """
        sections = self.generate_bid_structure(template_id, bid_title)

        bid = BidDocument(
            id=generate_id("bid"),
            title=bid_title,
            tender_id=tender_id,
            template_id=template_id,
            sections=sections,
            created_by=created_by,
            created_at=now(),
            updated_at=now(),
        )

        return bid

    def get_section_titles_flat(self, sections: List[Section]) -> List[str]:
        """获取扁平化的章节标题列表"""
        result = []
        for section in sorted(sections, key=lambda s: s.order):
            if section.parent_id:
                result.append(f"  {section.title}")
            else:
                result.append(section.title)
        return result
