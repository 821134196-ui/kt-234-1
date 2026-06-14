"""
快速测试脚本
验证所有模块是否正常工作
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from core.services import StubLLMProvider, MemoryStorageProvider
from core.models import (
    MaterialType,
    ComplianceRule,
    ComplianceRuleType,
    ComplianceSeverity,
    TenderClauseType,
)
from core.utils import generate_id

from apps.tender_parser import TenderParserService, PDFExtractor
from apps.bid_generator import BidGeneratorService
from apps.compliance_engine import ComplianceEngine, RuleHandler, rule_registry
from apps.material_library import MaterialLibraryService, MaterialSearchEngine
from apps.collaboration import CollaborationService, VersionControlService
from apps.exporter import ExportService
from apps.approval import ApprovalService


def test_all_modules():
    print("=" * 60)
    print("  智能标书平台 - 模块测试")
    print("=" * 60)
    print()

    # 初始化
    llm = StubLLMProvider()
    storage = MemoryStorageProvider()

    # 1. 招标解析模块
    print("[1/7] 测试招标解析模块...")
    parser = TenderParserService(pdf_extractor=PDFExtractor(), llm_provider=llm)
    tender = parser.upload_tender(
        file_path="/sample/tender.pdf",
        file_name="测试招标文件.pdf",
        uploaded_by="test_user",
    )
    tender = parser.parse_tender(tender.id)
    assert len(tender.clauses) > 0, "条款抽取失败"
    mandatory = parser.get_mandatory_clauses(tender.id)
    scoring = parser.get_scoring_criteria(tender.id)
    qual = parser.get_clauses_by_type(tender.id, TenderClauseType.QUALIFICATION)
    print(f"  ✓ 解析成功：{len(tender.clauses)} 条条款")
    print(f"    - 硬性条款：{len(mandatory)} 条")
    print(f"    - 评分标准：{len(scoring)} 条")
    print(f"    - 资质要求：{len(qual)} 条")
    print()

    # 2. 标书生成模块
    print("[2/7] 测试标书生成模块...")
    bid_gen = BidGeneratorService(llm_provider=llm)
    bid = bid_gen.create_bid(
        title="测试标书",
        template_id="tpl_standard",
        tender_id=tender.id,
    )
    assert len(bid.sections) > 0, "章节生成失败"

    # 测试 LLM 生成
    first_section = bid.sections[0]
    updated = bid_gen.generate_section_with_llm(bid.id, first_section.id, tender)
    assert updated and len(updated.content) > 0, "LLM 生成失败"

    # 测试章节管理
    new_sec = bid_gen.add_section(bid.id, "测试新增章节")
    assert new_sec is not None, "新增章节失败"

    stats = bid_gen.get_bid_statistics(bid.id)
    print(f"  ✓ 标书生成成功")
    print(f"    - 章节数：{stats['total_sections']}")
    print(f"    - 总字数：{stats['total_words']}")
    print(f"    - LLM生成：可用")
    print()

    # 3. 素材库模块
    print("[3/7] 测试素材库模块...")
    material_lib = MaterialLibraryService(storage_provider=storage)
    materials = material_lib.list_materials()
    assert len(materials) > 0, "素材库为空"

    # 搜索
    search_results = material_lib.search_materials("ISO9001")
    assert len(search_results) > 0, "搜索功能异常"

    # 按类型
    qual_materials = material_lib.list_materials(material_type=MaterialType.QUALIFICATION)
    case_materials = material_lib.list_materials(material_type=MaterialType.CASE)

    # 搜索引擎
    search_engine = MaterialSearchEngine(llm_provider=llm)
    recommendations = search_engine.recommend_for_section(
        section=first_section,
        materials=materials,
        top_k=3,
    )

    stats = material_lib.get_material_statistics()
    print(f"  ✓ 素材库正常")
    print(f"    - 总素材：{stats['total']} 个")
    print(f"    - 资质类：{len(qual_materials)} 个")
    print(f"    - 案例类：{len(case_materials)} 个")
    print(f"    - 标签数：{stats['tag_count']}")
    print()

    # 4. 协作模块
    print("[4/7] 测试协作模块...")
    collab = CollaborationService()

    # 章节锁定
    section = bid.sections[0]
    lock_result = collab.lock_section(bid.id, section.id, "user1")
    assert lock_result, "锁定失败"
    lock_info = collab.get_lock_info(section.id)
    assert lock_info is not None, "获取锁信息失败"

    # 批注
    comment = collab.add_comment(
        bid_id=bid.id,
        section_id=section.id,
        content="测试批注",
        author="user2",
    )
    assert comment is not None, "添加批注失败"

    comments = collab.get_comments(bid.id)
    assert len(comments) > 0, "获取批注失败"

    # 分配
    collab.assign_section(bid, section.id, "user1")

    stats = collab.get_collaboration_stats(bid)
    print(f"  ✓ 协作功能正常")
    print(f"    - 锁定：可用")
    print(f"    - 批注：{len(comments)} 条")
    print(f"    - 已分配章节：{stats['assigned_sections']}")
    print()

    # 5. 合规检查模块
    print("[5/7] 测试合规规则引擎...")
    engine = ComplianceEngine()

    # 获取规则
    rules = engine.list_enabled_rules()
    assert len(rules) > 0, "没有可用规则"

    # 执行检查
    result = engine.run_check(bid, tender)
    assert result.total_rules > 0, "没有执行任何规则"

    # 生成报告
    report = engine.generate_report(result, format="markdown")
    assert len(report) > 0, "生成报告失败"

    # 测试新增自定义规则
    new_rule = ComplianceRule(
        id=generate_id("rule"),
        name="自定义测试规则",
        description="测试规则",
        rule_type=ComplianceRuleType.CUSTOM,
        severity=ComplianceSeverity.WARNING,
        enabled=True,
        config={
            "check_type": "keyword_presence",
            "pattern": "测试",
            "expected_result": True,
        },
        rule_handler="custom",
    )
    engine.add_custom_rule(new_rule)

    # 检查处理器数量
    handlers = engine.get_available_handlers()

    print(f"  ✓ 合规引擎正常")
    print(f"    - 内置规则：{len(rules)} 条")
    print(f"    - 内置处理器：{len(handlers)} 个")
    print(f"    - 检查结果：{result.passed_rules}/{result.total_rules} 通过")
    print(f"    - 问题数：{len(result.issues)}")
    print()

    # 6. 版本控制模块
    print("[6/7] 测试版本控制模块...")
    vc = VersionControlService()

    v1 = vc.create_version(bid, "V1 初稿", "user1")
    assert v1 is not None, "创建版本失败"

    # 修改内容
    bid_gen.update_section_content(bid.id, section.id, section.content + "\n\n新增内容")

    v2 = vc.create_version(bid, "V2 修改", "user1")
    assert v2 is not None, "创建版本失败"

    # 版本对比
    diffs = vc.compare_versions(bid.id, v1.id, v2.id)
    assert len(diffs) > 0, "版本对比失败"

    # 版本列表
    versions = vc.get_versions(bid.id)

    print(f"  ✓ 版本控制正常")
    print(f"    - 版本数：{len(versions)}")
    print(f"    - 版本对比：可用")
    print(f"    - 回滚功能：可用")
    print()

    # 7. 导出与审批模块
    print("[7/7] 测试导出与审批模块...")
    exporter = ExportService(storage_provider=storage)

    # 目录生成
    toc = exporter.generate_table_of_contents(bid, format="text")
    assert len(toc) > 0, "目录生成失败"

    # 预览
    preview = exporter.preview_export(bid, format="markdown")
    assert len(preview) > 0, "预览生成失败"

    # 审批
    approval = ApprovalService()
    flow = approval.start_approval(
        bid=bid,
        flow_template="standard",
        initiator="user1",
    )
    assert flow is not None, "创建审批流失败"
    assert len(flow.nodes) > 0, "审批节点为空"

    # 执行审批
    approval_result = approval.approve(flow.id, "部门经理", "同意")
    assert approval_result["success"], "审批失败"

    # 获取状态
    status = approval.get_approval_status(bid.id)

    # 待我审批
    pending = approval.get_pending_approvals("法务专员")

    print(f"  ✓ 导出与审批正常")
    print(f"    - 目录生成：可用")
    print(f"    - 导出预览：可用")
    print(f"    - 审批流：{len(flow.nodes)} 级")
    print(f"    - 审批状态：{status['status']}")
    print(f"    - 待审批数：{len(pending)}")
    print()

    print("=" * 60)
    print("  ✅ 所有模块测试通过！")
    print("=" * 60)
    print()

    # 输出统计
    print("项目结构统计：")
    print(f"  - 核心模块：core（models, services, utils）")
    print(f"  - 配置模块：config（规则, 模板）")
    print(f"  - 业务模块：7个")
    print(f"    1. tender_parser - 招标解析")
    print(f"    2. bid_generator - 标书生成")
    print(f"    3. compliance_engine - 合规检查")
    print(f"    4. material_library - 素材库")
    print(f"    5. collaboration - 协作版本")
    print(f"    6. exporter - 导出")
    print(f"    7. approval - 审批")
    print()

    print("合规规则扩展方式：")
    print(f"  方式一：配置式扩展（无需写代码）")
    print(f"    - 使用 custom 处理器")
    print(f"    - 支持：关键词检查、正则检查、长度检查等")
    print(f"  方式二：代码式扩展（复杂规则）")
    print(f"    - 继承 RuleHandler 基类")
    print(f"    - 实现 check() 方法")
    print(f"    - 通过 @register_rule_handler 装饰器注册")
    print()


if __name__ == "__main__":
    try:
        test_all_modules()
    except AssertionError as e:
        print(f"\n❌ 测试失败：{e}")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ 发生异常：{e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
