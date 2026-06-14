"""
标书模板配置
定义系统内置的标书模板
"""

from typing import List, Dict
from dataclasses import dataclass, field


@dataclass
class TemplateSection:
    """模板章节定义"""
    title: str
    order: int
    parent_title: str = ""
    description: str = ""
    required: bool = True
    template_content: str = ""


@dataclass
class BidTemplate:
    """标书模板"""
    id: str
    name: str
    description: str
    sections: List[TemplateSection] = field(default_factory=list)
    metadata: Dict[str, str] = field(default_factory=dict)


default_templates: List[BidTemplate] = [
    BidTemplate(
        id="tpl_standard",
        name="标准标书模板",
        description="适用于大多数招标项目的标准标书模板",
        sections=[
            TemplateSection(title="封面", order=1, description="项目名称、投标单位、日期等"),
            TemplateSection(title="目录", order=2, description="自动生成目录"),
            TemplateSection(title="投标函", order=3, parent_title="商务响应", description="投标致函"),
            TemplateSection(title="法定代表人身份证明", order=4, parent_title="商务响应", description="法人证明文件"),
            TemplateSection(title="授权委托书", order=5, parent_title="商务响应", description="投标授权书"),
            TemplateSection(title="报价一览表", order=6, parent_title="商务响应", description="总报价及分项报价"),
            TemplateSection(title="商务偏离表", order=7, parent_title="商务响应", description="商务条款偏离说明"),
            TemplateSection(title="付款方式响应", order=8, parent_title="商务响应", description="付款方式响应说明"),
            TemplateSection(title="交货期响应", order=9, parent_title="商务响应", description="交货/交付期承诺"),
            TemplateSection(title="质保期响应", order=10, parent_title="商务响应", description="质保期承诺"),
            TemplateSection(title="商务响应", order=11, description="商务响应总章节"),

            TemplateSection(title="项目概述", order=12, parent_title="技术方案", description="项目背景与目标"),
            TemplateSection(title="技术架构", order=13, parent_title="技术方案", description="整体技术架构设计"),
            TemplateSection(title="功能实现方案", order=14, parent_title="技术方案", description="各功能模块实现方案"),
            TemplateSection(title="性能指标", order=15, parent_title="技术方案", description="性能指标与保障措施"),
            TemplateSection(title="安全保障方案", order=16, parent_title="技术方案", description="安全设计与保障"),
            TemplateSection(title="技术方案", order=17, description="技术方案总章节"),

            TemplateSection(title="项目组织架构", order=18, parent_title="项目实施方案", description="项目团队组织"),
            TemplateSection(title="项目经理介绍", order=19, parent_title="项目实施方案", description="项目经理简历"),
            TemplateSection(title="实施计划", order=20, parent_title="项目实施方案", description="项目实施进度计划"),
            TemplateSection(title="质量管理", order=21, parent_title="项目实施方案", description="质量保障措施"),
            TemplateSection(title="风险管理", order=22, parent_title="项目实施方案", description="风险识别与应对"),
            TemplateSection(title="项目实施方案", order=23, description="项目实施方案总章节"),

            TemplateSection(title="营业执照", order=24, parent_title="资质证明文件", description="企业营业执照"),
            TemplateSection(title="资质证书", order=25, parent_title="资质证明文件", description="相关资质证书"),
            TemplateSection(title="ISO认证", order=26, parent_title="资质证明文件", description="ISO体系认证"),
            TemplateSection(title="类似项目案例", order=27, parent_title="资质证明文件", description="过往类似项目案例"),
            TemplateSection(title="资质证明文件", order=28, description="资质证明总章节"),

            TemplateSection(title="售后服务承诺", order=29, description="售后服务方案与承诺"),
            TemplateSection(title="培训方案", order=30, description="用户培训计划"),
            TemplateSection(title="封底", order=31, description="封底页"),
        ],
        metadata={
            "category": "通用",
            "industry": "全行业",
        },
    ),
    BidTemplate(
        id="tpl_software",
        name="软件项目标书模板",
        description="适用于软件开发与服务类项目",
        sections=[
            TemplateSection(title="封面", order=1, description="项目名称、投标单位、日期等"),
            TemplateSection(title="目录", order=2, description="自动生成目录"),

            TemplateSection(title="投标函", order=3, parent_title="商务部分", description="投标致函"),
            TemplateSection(title="报价明细表", order=4, parent_title="商务部分", description="软件及服务报价明细"),
            TemplateSection(title="商务偏离表", order=5, parent_title="商务部分", description="商务条款偏离说明"),
            TemplateSection(title="商务部分", order=6, description="商务部分总章节"),

            TemplateSection(title="需求理解与分析", order=7, parent_title="技术方案", description="对项目需求的理解"),
            TemplateSection(title="系统架构设计", order=8, parent_title="技术方案", description="整体系统架构"),
            TemplateSection(title="功能模块设计", order=9, parent_title="技术方案", description="各功能模块详细设计"),
            TemplateSection(title="数据库设计", order=10, parent_title="技术方案", description="数据库设计方案"),
            TemplateSection(title="接口设计方案", order=11, parent_title="技术方案", description="系统接口设计"),
            TemplateSection(title="技术方案", order=12, description="技术方案总章节"),

            TemplateSection(title="项目管理方案", order=13, description="项目管理方法与措施"),
            TemplateSection(title="实施进度计划", order=14, description="项目实施里程碑计划"),
            TemplateSection(title="人员配置", order=15, description="项目团队人员配置"),
            TemplateSection(title="质量保障措施", order=16, description="软件开发质量保障"),

            TemplateSection(title="公司资质", order=17, description="公司资质证明"),
            TemplateSection(title="软件著作权", order=18, description="相关软件著作权"),
            TemplateSection(title="类似项目经验", order=19, description="同类软件项目案例"),

            TemplateSection(title="运维服务方案", order=20, description="运维与技术支持"),
            TemplateSection(title="培训方案", order=21, description="用户培训方案"),
            TemplateSection(title="封底", order=22, description="封底页"),
        ],
        metadata={
            "category": "软件",
            "industry": "信息技术",
        },
    ),
]


def get_template(template_id: str) -> BidTemplate:
    """根据ID获取模板"""
    for tpl in default_templates:
        if tpl.id == template_id:
            return tpl
    return default_templates[0]


def list_templates() -> List[BidTemplate]:
    """获取所有模板"""
    return default_templates
