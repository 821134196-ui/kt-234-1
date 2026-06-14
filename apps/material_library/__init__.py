"""
素材库模块
提供公司资质、项目案例、人员简历、产品手册等素材的管理与复用
"""

from .material_library import MaterialLibraryService
from .material_search import MaterialSearchEngine

__all__ = [
    "MaterialLibraryService",
    "MaterialSearchEngine",
]
