"""
基础服务
提供 LLM、存储等共享服务的抽象与 stub 实现
"""

from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
import uuid


class LLMSProvider(ABC):
    """LLM 服务提供者抽象基类"""

    @abstractmethod
    def generate_text(self, prompt: str, **kwargs) -> str:
        """生成文本"""
        pass

    @abstractmethod
    def extract_keywords(self, text: str, **kwargs) -> List[str]:
        """提取关键词"""
        pass

    @abstractmethod
    def classify_text(self, text: str, categories: List[str], **kwargs) -> str:
        """文本分类"""
        pass

    @abstractmethod
    def answer_question(self, context: str, question: str, **kwargs) -> str:
        """基于上下文回答问题"""
        pass


class StubLLMProvider(LLMSProvider):
    """
    LLM Stub 实现
    用于开发测试，返回模拟结果
    """

    def generate_text(self, prompt: str, **kwargs) -> str:
        """根据提示生成模拟文本"""
        template = kwargs.get("template", "section")
        if template == "technical":
            return self._generate_technical_content(prompt)
        elif template == "commercial":
            return self._generate_commercial_content(prompt)
        else:
            return f"【LLM生成内容】\n\n基于需求：{prompt[:100]}...\n\n此处为模拟生成的标书内容。在实际部署时，将接入真实大语言模型API，智能生成高质量的投标响应内容。\n\n（本内容为Stub模拟生成）"

    def extract_keywords(self, text: str, **kwargs) -> List[str]:
        """模拟提取关键词"""
        words = [w for w in text.replace("，", " ").replace("。", " ").split() if len(w) > 2]
        return list(set(words[:10]))

    def classify_text(self, text: str, categories: List[str], **kwargs) -> str:
        """模拟文本分类"""
        text_lower = text.lower()
        category_scores = {}
        for cat in categories:
            cat_lower = cat.lower()
            score = sum(1 for word in text_lower if word in cat_lower)
            category_scores[cat] = score
        return max(category_scores, key=category_scores.get) if category_scores else categories[0]

    def answer_question(self, context: str, question: str, **kwargs) -> str:
        """模拟问答"""
        return f"根据招标文件分析，{question}的相关要求如下：\n1. 需要提供相应的资质证明文件\n2. 满足技术规格书中的各项指标\n3. 符合商务条款中的付款条件\n\n（本回答为Stub模拟输出）"

    def _generate_technical_content(self, prompt: str) -> str:
        """生成技术方案模拟内容"""
        return f"""【技术方案】

一、项目概述
本方案针对本次招标项目的技术要求，提供全面的技术解决方案。

二、技术架构
1. 整体架构设计
   - 采用分层架构模式
   - 支持高可用、可扩展部署
   - 符合行业最佳实践

2. 核心技术选型
   - 后端：微服务架构
   - 前端：响应式设计
   - 数据库：关系型+非关系型混合

三、功能实现方案
基于招标文件要求，实现以下核心功能：
（此处根据具体需求详细阐述技术实现方案）

四、性能指标
- 系统响应时间：<2秒
- 并发用户数：≥1000
- 系统可用性：≥99.9%

五、安全保障
- 身份认证与授权
- 数据加密传输与存储
- 安全审计与日志

（本技术方案为Stub模拟生成）
"""

    def _generate_commercial_content(self, prompt: str) -> str:
        """生成商务响应模拟内容"""
        return f"""【商务响应】

一、投标函
致：[招标单位名称]

我方收到贵方招标文件，经研究，我方决定参加本项目投标。

二、报价一览表
| 序号 | 项目名称 | 数量 | 单价（元） | 合价（元） | 备注 |
|------|----------|------|------------|------------|------|
| 1    | 主产品   | 1    | XXX,XXX.00 | XXX,XXX.00 |      |
| 2    | 实施服务 | 1    | XX,XXX.00  | XX,XXX.00  |      |
| 3    | 运维服务 | 1年  | X,XXX.00   | X,XXX.00   |      |
| 合计 |          |      |            | XXX,XXX.00 |      |

三、付款方式响应
完全响应招标文件付款方式要求。

四、交货期响应
承诺在合同签订后 XX 个工作日内完成交付。

五、质保期响应
提供 XX 个月免费质保服务。

（本商务响应为Stub模拟生成）
"""


class StorageProvider(ABC):
    """存储服务提供者抽象基类"""

    @abstractmethod
    def save_file(self, file_name: str, content: bytes, **kwargs) -> str:
        """保存文件，返回文件路径/标识"""
        pass

    @abstractmethod
    def get_file(self, file_path: str) -> Optional[bytes]:
        """获取文件内容"""
        pass

    @abstractmethod
    def delete_file(self, file_path: str) -> bool:
        """删除文件"""
        pass

    @abstractmethod
    def file_exists(self, file_path: str) -> bool:
        """检查文件是否存在"""
        pass


class MemoryStorageProvider(StorageProvider):
    """
    内存存储实现
    用于开发测试
    """

    def __init__(self):
        self._files: Dict[str, bytes] = {}

    def save_file(self, file_name: str, content: bytes, **kwargs) -> str:
        file_id = f"mem://{uuid.uuid4().hex}/{file_name}"
        self._files[file_id] = content
        return file_id

    def get_file(self, file_path: str) -> Optional[bytes]:
        return self._files.get(file_path)

    def delete_file(self, file_path: str) -> bool:
        if file_path in self._files:
            del self._files[file_path]
            return True
        return False

    def file_exists(self, file_path: str) -> bool:
        return file_path in self._files


def create_llm_provider(provider_type: str = "stub") -> LLMSProvider:
    """工厂方法创建 LLM 提供者"""
    if provider_type == "stub":
        return StubLLMProvider()
    raise ValueError(f"Unknown LLM provider: {provider_type}")


def create_storage_provider(provider_type: str = "memory") -> StorageProvider:
    """工厂方法创建存储提供者"""
    if provider_type == "memory":
        return MemoryStorageProvider()
    raise ValueError(f"Unknown storage provider: {provider_type}")
