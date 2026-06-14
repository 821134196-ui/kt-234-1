"""
素材库服务
提供素材的增删改查、分类管理、标签管理等功能
"""

from typing import List, Dict, Optional, Any
from datetime import datetime

from core.models import MaterialItem, MaterialType
from core.utils import generate_id, now
from core.services import StorageProvider


class MaterialLibraryService:
    """
    素材库服务
    管理各类投标素材的全生命周期
    """

    def __init__(self, storage_provider: Optional[StorageProvider] = None):
        self.storage_provider = storage_provider
        self._materials: Dict[str, MaterialItem] = {}
        self._init_sample_data()

    def _init_sample_data(self):
        """初始化示例素材数据"""
        # 资质类素材
        self.add_material(
            name="企业营业执照",
            material_type=MaterialType.QUALIFICATION,
            content="企业法人营业执照\n统一社会信用代码：91110000XXXXXXXXXX\n名称：某某科技有限公司\n类型：有限责任公司\n注册资本：人民币5000万元\n成立日期：2015年01月01日\n经营范围：技术开发、技术服务、软件开发等",
            tags=["营业执照", "资质", "基础"],
        )

        self.add_material(
            name="ISO9001质量管理体系认证",
            material_type=MaterialType.QUALIFICATION,
            content="ISO9001:2015质量管理体系认证证书\n证书编号：XXX-2024-XXXX\n认证范围：软件开发、技术服务、系统集成\n有效期至：2027年12月31日\n发证机构：某某认证中心",
            tags=["ISO9001", "质量认证", "体系认证"],
        )

        self.add_material(
            name="软件企业认定证书",
            material_type=MaterialType.QUALIFICATION,
            content="软件企业认定证书\n证书编号：京R-2023-XXXX\n企业名称：某某科技有限公司\n认定依据：《软件企业认定标准及管理办法》\n有效期：三年",
            tags=["软件企业", "资质认证"],
        )

        self.add_material(
            name="高新技术企业证书",
            material_type=MaterialType.QUALIFICATION,
            content="高新技术企业证书\n证书编号：GR20231100XXXX\n企业名称：某某科技有限公司\n发证时间：2023年10月\n有效期：三年",
            tags=["高新技术企业", "资质认证"],
        )

        # 案例类素材
        self.add_material(
            name="智慧政务平台项目",
            material_type=MaterialType.CASE,
            content="项目名称：某市政府智慧政务平台建设项目\n项目时间：2022年3月 - 2023年6月\n项目金额：850万元\n项目描述：为某市政府打造一体化智慧政务平台，包含行政审批、电子监察、政务公开等模块。建设内容包括系统开发、硬件部署、数据迁移、培训运维等全流程服务。\n项目成果：实现了全市100+行政审批事项在线办理，办事效率提升60%，获得客户高度评价。",
            tags=["智慧政务", "政府", "平台项目", "成功案例"],
        )

        self.add_material(
            name="大型企业ERP系统实施项目",
            material_type=MaterialType.CASE,
            content="项目名称：某大型制造企业ERP系统实施\n项目时间：2021年5月 - 2022年10月\n项目金额：1200万元\n项目描述：为大型制造企业实施ERP系统，涵盖财务、采购、库存、生产、销售等核心模块。\n项目成果：帮助企业实现业务流程标准化，库存周转率提升30%，生产效率提升25%。",
            tags=["ERP", "制造业", "大型项目"],
        )

        # 人员类素材
        self.add_material(
            name="张三 - 高级项目经理",
            material_type=MaterialType.PERSONNEL,
            content="姓名：张三\n职位：高级项目经理\n学历：硕士研究生\n专业：计算机科学与技术\n工作年限：10年\n资质证书：PMP、软考高级（信息系统项目管理师）\n\n主要经历：\n- 10年软件项目管理经验\n- 主持过5个千万级以上项目\n- 精通敏捷开发和瀑布模型\n- 具有丰富的团队管理经验\n\n代表项目：\n1. 智慧政务平台项目（850万）- 项目经理\n2. ERP系统实施项目（1200万）- 项目总监",
            tags=["项目经理", "PMP", "高级", "技术管理"],
        )

        self.add_material(
            name="李四 - 资深架构师",
            material_type=MaterialType.PERSONNEL,
            content="姓名：李四\n职位：资深系统架构师\n学历：博士\n专业：软件工程\n工作年限：12年\n资质证书：系统架构设计师、AWS认证解决方案架构师\n\n专业技能：\n- 精通微服务架构设计\n- 精通Java/Python/Go等多种语言\n- 熟悉分布式系统设计\n- 具有丰富的高并发系统经验\n\n代表项目：\n1. 某电商平台架构重构（日活100万+）\n2. 某金融核心系统架构设计",
            tags=["架构师", "技术专家", "高级"],
        )

        # 产品类素材
        self.add_material(
            name="智能办公自动化系统",
            material_type=MaterialType.PRODUCT,
            content="产品名称：智能办公自动化系统（SmartOA）\n产品版本：V3.0\n产品简介：基于云端的一站式智能办公解决方案，融合AI技术，提供公文管理、流程审批、会议管理、文档协作等核心功能。\n\n核心功能：\n1. 智能公文管理 - AI辅助撰写、自动排版\n2. 灵活流程审批 - 可视化配置、移动端审批\n3. 会议智能管理 - 自动排程、智能纪要\n4. 文档协作中心 - 多人协作、版本管理\n5. 统一门户 - 个性化工作台、消息中心\n\n产品优势：\n- 快速部署，开箱即用\n- 灵活配置，按需定制\n- 安全可靠，等保三级\n- 移动办公，随时随地",
            tags=["OA", "办公自动化", "智能办公", "产品"],
        )

    def add_material(
        self,
        name: str,
        material_type: MaterialType,
        content: str = "",
        tags: Optional[List[str]] = None,
        file_path: Optional[str] = None,
        created_by: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> MaterialItem:
        """
        新增素材
        """
        material = MaterialItem(
            id=generate_id("mat"),
            name=name,
            material_type=material_type,
            content=content,
            file_path=file_path,
            tags=tags or [],
            created_by=created_by,
            created_at=now(),
            updated_at=now(),
            is_active=True,
            metadata=metadata or {},
        )
        self._materials[material.id] = material
        return material

    def get_material(self, material_id: str) -> Optional[MaterialItem]:
        """获取素材"""
        return self._materials.get(material_id)

    def update_material(
        self,
        material_id: str,
        **kwargs,
    ) -> Optional[MaterialItem]:
        """更新素材"""
        material = self._materials.get(material_id)
        if material:
            for key, value in kwargs.items():
                if hasattr(material, key) and key not in ("id", "created_at"):
                    setattr(material, key, value)
            material.updated_at = now()
            return material
        return None

    def delete_material(self, material_id: str) -> bool:
        """删除素材（软删除）"""
        material = self._materials.get(material_id)
        if material:
            material.is_active = False
            material.updated_at = now()
            return True
        return False

    def list_materials(
        self,
        material_type: Optional[MaterialType] = None,
        tags: Optional[List[str]] = None,
        only_active: bool = True,
    ) -> List[MaterialItem]:
        """
        获取素材列表
        """
        materials = list(self._materials.values())

        if only_active:
            materials = [m for m in materials if m.is_active]

        if material_type:
            materials = [m for m in materials if m.material_type == material_type]

        if tags:
            materials = [m for m in materials if any(t in m.tags for t in tags)]

        return sorted(materials, key=lambda m: m.updated_at, reverse=True)

    def get_materials_by_type(self) -> Dict[MaterialType, List[MaterialItem]]:
        """按类型分组获取素材"""
        result = {}
        for mtype in MaterialType:
            result[mtype] = self.list_materials(material_type=mtype)
        return result

    def add_tag(self, material_id: str, tag: str) -> bool:
        """添加标签"""
        material = self._materials.get(material_id)
        if material and tag not in material.tags:
            material.tags.append(tag)
            material.updated_at = now()
            return True
        return False

    def remove_tag(self, material_id: str, tag: str) -> bool:
        """移除标签"""
        material = self._materials.get(material_id)
        if material and tag in material.tags:
            material.tags.remove(tag)
            material.updated_at = now()
            return True
        return False

    def get_all_tags(self) -> List[str]:
        """获取所有标签"""
        all_tags = set()
        for material in self._materials.values():
            if material.is_active:
                all_tags.update(material.tags)
        return sorted(list(all_tags))

    def search_materials(self, keyword: str) -> List[MaterialItem]:
        """搜索素材"""
        keyword = keyword.lower()
        results = []
        for material in self._materials.values():
            if not material.is_active:
                continue
            if (
                keyword in material.name.lower()
                or keyword in material.content.lower()
                or any(keyword in tag.lower() for tag in material.tags)
            ):
                results.append(material)
        return sorted(results, key=lambda m: m.updated_at, reverse=True)

    def get_material_statistics(self) -> Dict[str, Any]:
        """获取素材库统计信息"""
        active_materials = [m for m in self._materials.values() if m.is_active]
        type_counts = {}
        for mtype in MaterialType:
            type_counts[mtype.value] = len(
                [m for m in active_materials if m.material_type == mtype]
            )

        all_tags = self.get_all_tags()

        return {
            "total": len(active_materials),
            "by_type": type_counts,
            "tag_count": len(all_tags),
            "tags": all_tags[:20],  # 前20个标签
        }

    def insert_material_into_section_content(
        self,
        material_id: str,
        section_content: str,
        position: str = "append",
    ) -> str:
        """
        将素材插入到章节内容中
        Args:
            material_id: 素材ID
            section_content: 章节原有内容
            position: 插入位置（append/prepend/replace）
        Returns:
            新的章节内容
        """
        material = self.get_material(material_id)
        if not material:
            return section_content

        material_content = f"\n\n--- 【素材引用：{material.name}】 ---\n{material.content}\n--- 【引用结束】 ---\n"

        if position == "append":
            return section_content + material_content
        elif position == "prepend":
            return material_content + section_content
        elif position == "replace":
            return material.content
        else:
            return section_content + material_content
