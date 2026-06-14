# 智能标书撰写与合规检查平台

## 项目概述

面向企业投标团队的智能标书撰写与合规检查平台，提供招标解析、智能生成、合规检查、素材复用、协作撰写、多格式导出及审批全流程能力。

## 模块架构

```
bid-platform/
├── core/                    # 共享内核（领域模型、基础服务、工具类）
├── apps/
│   ├── tender_parser/       # 招标解析模块
│   ├── bid_generator/       # 标书生成编排模块
│   ├── compliance_engine/   # 合规规则引擎模块
│   ├── material_library/    # 素材库模块
│   ├── collaboration/       # 协作与版本模块
│   ├── exporter/            # 导出模块
│   └── approval/            # 审批模块
├── config/                  # 配置与规则定义
└── main.py                  # 入口演示
```

## 核心模块说明

### 1. 招标解析 (tender_parser)
- PDF 招标文件上传与解析
- 关键条款智能抽取（资质/技术/商务/评分标准）
- 条款结构化存储

### 2. 标书生成编排 (bid_generator)
- 标书模板管理
- LLM 辅助撰写（stub 实现）
- 章节编排与内容填充

### 3. 合规规则引擎 (compliance_engine)
- 硬性条款响应检查
- 缺失项告警
- 格式要求校验
- **规则可配置化**，支持动态新增规则

### 4. 素材库 (material_library)
- 公司资质管理
- 项目案例库
- 人员简历库
- 产品手册库
- 素材标签与检索

### 5. 协作与版本 (collaboration)
- 多人分工撰写
- 章节锁定机制
- 批注系统
- 版本管理与合并

### 6. 导出 (exporter)
- Word 导出
- PDF 导出
- 自动目录生成
- 页码自动编排

### 7. 审批 (approval)
- 内部审批流
- 定稿锁定
- 审批记录追溯

## 合规规则扩展方式

详见 `apps/compliance_engine/README.md`
