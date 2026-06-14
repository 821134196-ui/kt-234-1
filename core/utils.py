"""
工具函数
通用工具方法集合
"""

import uuid
import re
from datetime import datetime
from typing import List, Dict, Any, Optional


def generate_id(prefix: str = "") -> str:
    """生成唯一ID"""
    uid = uuid.uuid4().hex[:16]
    return f"{prefix}_{uid}" if prefix else uid


def now() -> datetime:
    """获取当前时间"""
    return datetime.now()


def clean_html_tags(text: str) -> str:
    """清理 HTML 标签"""
    clean = re.compile("<.*?>")
    return re.sub(clean, "", text)


def extract_chinese_text(text: str) -> List[str]:
    """提取中文字符"""
    return re.findall(r"[\u4e00-\u9fa5]+", text)


def count_words(text: str) -> int:
    """统计字数（中英文混合）"""
    chinese_chars = len(re.findall(r"[\u4e00-\u9fa5]", text))
    english_words = len(re.findall(r"[a-zA-Z]+", text))
    return chinese_chars + english_words


def format_date(dt: datetime, fmt: str = "%Y-%m-%d %H:%M:%S") -> str:
    """格式化日期"""
    return dt.strftime(fmt)


def get_section_hierarchy(sections: List[Any], parent_id: Optional[str] = None) -> List[Any]:
    """构建章节层级结构"""
    result = []
    for section in sections:
        if section.parent_id == parent_id:
            children = get_section_hierarchy(sections, section.id)
            section.children = children
            result.append(section)
    result.sort(key=lambda s: s.order)
    return result


def flatten_sections(sections: List[Any]) -> List[Any]:
    """扁平化章节列表"""
    result = []
    for section in sections:
        result.append(section)
        if hasattr(section, "children") and section.children:
            result.extend(flatten_sections(section.children))
    return result
