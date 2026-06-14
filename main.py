"""
智能标书撰写与合规检查平台 - 主入口
演示整个平台的功能流程
"""

import sys
import os

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from core.services import StubLLMProvider, MemoryStorageProvider
from core.models import (
    MaterialType,
    ComplianceRule,
    ComplianceRuleType,
    ComplianceSeverity,
)
from core.utils import generate_id

from apps.tender_parser import TenderParserService, PDFExtractor
from apps.bid_generator import BidGeneratorService, TemplateEngine, ContentOrchestrator
from apps.compliance_engine import ComplianceEngine, RuleHandler, rule_registry
from apps.material_library import MaterialLibraryService, MaterialSearchEngine
from apps.collaboration import CollaborationService, VersionControlService
from apps.exporter import ExportService
from apps.approval import ApprovalService


class BidPlatform:
    """
    智能标书撰写与合规检查平台
    整合所有模块，提供统一的操作入口
    """

    def __init__(self):
        # 基础服务
        self.llm_provider = StubLLMProvider()
        self.storage_provider = MemoryStorageProvider()

        # 业务模块
        self.tender_parser = TenderParserService(
            pdf_extractor=PDFExtractor(),
            llm_provider=self.llm_provider,
        )
        self.bid_generator = BidGeneratorService(
            template_engine=TemplateEngine(),
            content_orchestrator=ContentOrchestrator(llm_provider=self.llm_provider),
            llm_provider=self.llm_provider,
        )
        self.compliance_engine = ComplianceEngine()
        self.material_library = MaterialLibraryService(
            storage_provider=self.storage_provider,
        )
        self.material_search = MaterialSearchEngine(llm_provider=self.llm_provider)
        self.collaboration = CollaborationService()
        self.version_control = VersionControlService()
        self.exporter = ExportService(storage_provider=self.storage_provider)
        self.approval = ApprovalService()

    def demo_full_flow(self):
        """演示完整流程"""
        print("=" * 70)
        print("        智能标书撰写与合规检查平台 - 功能演示")
        print("=" * 70)
        print()

        # 第1步：招标解析
        self._demo_step_1_tender_parse()
        print()
        input("按 Enter 继续...")
        print()

        # 第2步：创建标书
        self._demo_step_2_create_bid()
        print()
        input("按 Enter 继续...")
        print()

        # 第3步：智能生成
        self._demo_step_3_generate_content()
        print()
        input("按 Enter 继续...")
        print()

        # 第4步：素材库使用
        self._demo_step_4_material_library()
        print()
        input("按 Enter 继续...")
        print()

        # 第5步：协作功能
        self._demo_step_5_collaboration()
        print()
        input("按 Enter 继续...")
        print()

        # 第6步：合规检查
        self._demo_step_6_compliance_check()
        print()
        input("按 Enter 继续...")
        print()

        # 第7步：版本管理
        self._demo_step_7_version_control()
        print()
        input("按 Enter 继续...")
        print()

        # 第8步：审批流程
        self._demo_step_8_approval()
        print()
        input("按 Enter 继续...")
        print()

        # 第9步：导出
        self._demo_step_9_export()
        print()

        print("=" * 70)
        print("        演示完成！")
        print("=" * 70)

    def _demo_step_1_tender_parse(self):
        """第1步：招标解析"""
        print("【第1步】招标解析")
        print("-" * 50)

        # 上传招标文件
        tender = self.tender_parser.upload_tender(
            file_path="/sample/tender.pdf",
            file_name="智慧办公系统建设项目招标文件.pdf",
            uploaded_by="张三",
        )
        print(f"✓ 上传招标文件：{tender.title}")
        print(f"  文件ID: {tender.id}")

        # 解析招标文件
        tender = self.tender_parser.parse_tender(tender.id)
        print(f"✓ 解析完成，共抽取 {len(tender.clauses)} 条条款")

        # 按类型统计
        from core.models import TenderClauseType
        type_counts = {}
        for clause in tender.clauses:
            t = clause.clause_type.value
            type_counts[t] = type_counts.get(t, 0) + 1

        print("  条款分类统计：")
        for ctype, count in type_counts.items():
            print(f"    - {ctype}: {count} 条")

        # 硬性条款
        mandatory = [c for c in tender.clauses if c.is_mandatory]
        print(f"  硬性条款: {len(mandatory)} 条")

        # 显示部分条款
        print()
        print("  部分条款示例：")
        for i, clause in enumerate(tender.clauses[:3], 1):
            mandatory_mark = " ⚠️硬性" if clause.is_mandatory else ""
            print(f"    {i}. [{clause.clause_type.value}]{mandatory_mark} {clause.title[:40]}")

        self._current_tender = tender
        return tender

    def _demo_step_2_create_bid(self):
        """第2步：创建标书"""
        print("【第2步】创建标书")
        print("-" * 50)

        # 从模板创建标书
        bid = self.bid_generator.create_bid(
            title="智慧办公系统建设项目投标文件",
            template_id="tpl_standard",
            tender_id=self._current_tender.id if hasattr(self, '_current_tender') else None,
            created_by="张三",
        )
        print(f"✓ 创建标书：{bid.title}")
        print(f"  标书ID: {bid.id}")
        print(f"  模板: 标准标书模板")
        print(f"  章节数: {len(bid.sections)}")

        # 显示章节结构
        print()
        print("  章节结构（部分）：")
        top_sections = [s for s in bid.sections if not s.parent_id]
        for i, section in enumerate(top_sections[:6], 1):
            child_count = len([s for s in bid.sections if s.parent_id == section.id])
            print(f"    {i}. {section.title}（含 {child_count} 个子章节）")

        # 统计信息
        stats = self.bid_generator.get_bid_statistics(bid.id)
        print()
        print(f"  标书统计：")
        print(f"    - 总章节数：{stats['total_sections']}")
        print(f"    - 总字数：{stats['total_words']}")
        print(f"    - 创建时间：{stats['created_at'].strftime('%Y-%m-%d %H:%M')}")

        self._current_bid = bid
        return bid

    def _demo_step_3_generate_content(self):
        """第3步：智能生成内容"""
        print("【第3步】LLM 智能生成")
        print("-" * 50)

        bid = self._current_bid
        tender = self._current_tender if hasattr(self, '_current_tender') else None

        # 选择一个章节进行生成
        tech_section = None
        for s in bid.sections:
            if "技术方案" in s.title and not s.parent_id:
                tech_section = s
                break

        if tech_section:
            print(f"✓ 选择章节：{tech_section.title}")
            print(f"  生成前字数：{len(tech_section.content)}")

            # 使用 LLM 生成
            updated = self.bid_generator.generate_section_with_llm(
                bid_id=bid.id,
                section_id=tech_section.id,
                tender_doc=tender,
            )

            if updated:
                print(f"  生成后字数：{len(updated.content)}")
                print(f"  状态：{updated.status.value}")
                print()
                print("  生成内容预览（前300字）：")
                print(f"    {updated.content[:300]}...")

        # 一键生成（模拟）
        print()
        print("  一键自动生成所有章节：")
        result = self.bid_generator.auto_generate_all(bid.id, tender)
        print(f"    总计: {result['total']} 章")
        print(f"    已生成: {result['generated']} 章")
        print(f"    失败: {result['failed']} 章")

        # 更新统计
        stats = self.bid_generator.get_bid_statistics(bid.id)
        print(f"    总字数：{stats['total_words']} 字")

        return bid

    def _demo_step_4_material_library(self):
        """第4步：素材库使用"""
        print("【第4步】素材库管理与复用")
        print("-" * 50)

        # 素材库统计
        stats = self.material_library.get_material_statistics()
        print(f"✓ 素材库统计：")
        print(f"  总素材数：{stats['total']}")
        print(f"  分类统计：")
        for mtype, count in stats['by_type'].items():
            print(f"    - {mtype}: {count} 个")
        print(f"  标签数：{stats['tag_count']}")

        # 搜索素材
        print()
        print("  搜索「资质」相关素材：")
        results = self.material_library.search_materials("资质")
        for i, mat in enumerate(results[:4], 1):
            print(f"    {i}. {mat.name}（{mat.material_type.value}）")
            print(f"       标签: {', '.join(mat.tags[:3])}")

        # 智能推荐
        print()
        print("  为「资质证明文件」章节推荐素材：")
        bid = self._current_bid
        qual_section = None
        for s in bid.sections:
            if "资质" in s.title and not s.parent_id:
                qual_section = s
                break

        if qual_section:
            all_materials = self.material_library.list_materials()
            recommendations = self.material_search.recommend_for_section(
                section=qual_section,
                materials=all_materials,
                top_k=3,
            )
            for i, rec in enumerate(recommendations, 1):
                print(f"    {i}. {rec.material.name}（匹配度: {rec.score:.1f}）")

    def _demo_step_5_collaboration(self):
        """第5步：协作功能"""
        print("【第5步】多人协作")
        print("-" * 50)

        bid = self._current_bid

        # 分配章节
        print("✓ 分配章节负责人：")

        # 选择几个章节分配
        top_sections = [s for s in bid.sections if not s.parent_id][:4]
        assignees = ["张三", "李四", "王五", "赵六"]

        assignments = []
        for i, section in enumerate(top_sections):
            self.collaboration.assign_section(bid, section.id, assignees[i])
            assignments.append({"section": section.title, "assignee": assignees[i]})

        for a in assignments:
            print(f"  - {a['section']} → {a['assignee']}")

        # 章节锁定
        print()
        print("✓ 章节锁定：")
        if top_sections:
            section = top_sections[0]
            success = self.collaboration.lock_section(
                bid_id=bid.id,
                section_id=section.id,
                user="张三",
            )
            lock_info = self.collaboration.get_lock_info(section.id)
            if lock_info:
                print(f"  {section.title} 已被 {lock_info['user']} 锁定")
                print(f"    剩余 {lock_info['remaining_minutes']} 分钟")

        # 批注
        print()
        print("✓ 添加批注：")
        if top_sections:
            section = top_sections[1]
            comment1 = self.collaboration.add_comment(
                bid_id=bid.id,
                section_id=section.id,
                content="这部分内容需要再详细一些，建议增加技术架构图说明。",
                author="李四",
            )
            comment2 = self.collaboration.reply_comment(
                comment_id=comment1.id,
                content="好的，我来补充架构图和详细说明。",
                author="张三",
            )
            print(f"  李四在「{section.title}」添加了批注")
            print(f"  张三回复了批注")

            comments = self.collaboration.get_comments(bid.id, section.id)
            print(f"  该章节共有 {len(comments)} 条批注")

        # 协作统计
        print()
        collab_stats = self.collaboration.get_collaboration_stats(bid)
        print(f"✓ 协作统计：")
        print(f"  已分配章节：{collab_stats['assigned_sections']} / {collab_stats['total_sections']}")
        print(f"  锁定中章节：{collab_stats['locked_sections']}")
        print(f"  批注总数：{collab_stats['total_comments']}")
        print(f"  未解决批注：{collab_stats['unresolved_comments']}")

    def _demo_step_6_compliance_check(self):
        """第6步：合规检查"""
        print("【第6步】合规检查")
        print("-" * 50)

        bid = self._current_bid
        tender = self._current_tender if hasattr(self, '_current_tender') else None

        # 显示可用规则
        rules = self.compliance_engine.list_enabled_rules()
        print(f"✓ 启用的合规规则：{len(rules)} 条")
        for i, rule in enumerate(rules[:5], 1):
            print(f"  {i}. [{rule.rule_type.value}] {rule.name}（{rule.severity.value}）")
        if len(rules) > 5:
            print(f"    ... 等 {len(rules)} 条规则")

        # 执行检查
        print()
        print("✓ 执行合规检查...")
        result = self.compliance_engine.run_check(bid, tender)

        # 生成报告
        report = self.compliance_engine.generate_report(result, format="text")

        # 简化输出
        print()
        print(f"  检查结果：{'❌ 未通过' if not result.is_passed else '✅ 通过'}")
        print(f"  执行规则：{result.total_rules} 条")
        print(f"  通过规则：{result.passed_rules} 条")
        print(f"  发现问题：{len(result.issues)} 个")

        # 按严重程度统计
        critical = [i for i in result.issues if i.severity == ComplianceSeverity.CRITICAL]
        warning = [i for i in result.issues if i.severity == ComplianceSeverity.WARNING]

        print(f"    - 严重问题：{len(critical)} 个")
        print(f"    - 警告：{len(warning)} 个")

        # 显示部分问题
        if result.issues:
            print()
            print("  主要问题：")
            for i, issue in enumerate(result.issues[:4], 1):
                severity_icon = "🔴" if issue.severity == ComplianceSeverity.CRITICAL else "🟡"
                print(f"    {i}. {severity_icon} {issue.message}")
                if issue.suggestion:
                    print(f"       建议：{issue.suggestion[:50]}...")

        # 演示：新增自定义规则
        print()
        print("✓ 扩展演示：动态新增合规规则")
        new_rule = ComplianceRule(
            id=generate_id("rule"),
            name="项目经理资质检查（自定义）",
            description="检查标书中是否明确说明了项目经理资质",
            rule_type=ComplianceRuleType.CUSTOM,
            severity=ComplianceSeverity.WARNING,
            enabled=True,
            config={
                "check_type": "keyword_presence",
                "pattern": "项目经理",
                "expected_result": True,
            },
            rule_handler="custom",
        )
        self.compliance_engine.add_custom_rule(new_rule)
        print(f"  新增规则：{new_rule.name}")
        print(f"  规则类型：{new_rule.rule_type.value}")
        print(f"  处理器：{new_rule.rule_handler}")
        print(f"  使用方式：配置式扩展，无需编写代码")

    def _demo_step_7_version_control(self):
        """第7步：版本管理"""
        print("【第7步】版本管理")
        print("-" * 50)

        bid = self._current_bid

        # 创建版本
        print("✓ 创建版本 V1.0")
        v1 = self.version_control.create_version(
            bid=bid,
            description="初稿完成",
            created_by="张三",
        )
        print(f"  版本号：{v1.version_number}")
        print(f"  创建时间：{v1.created_at.strftime('%Y-%m-%d %H:%M')}")
        print(f"  章节数：{len(v1.snapshot.get('sections', []))}")

        # 修改一些内容
        print()
        print("✓ 修改内容（模拟继续编写）")
        first_section = bid.sections[0]
        original_content = first_section.content
        self.bid_generator.update_section_content(
            bid_id=bid.id,
            section_id=first_section.id,
            content=first_section.content + "\n\n【补充内容】这是 V2 版本新增的内容。",
        )
        print(f"  修改了章节：{first_section.title}")

        # 创建 V2
        print()
        print("✓ 创建版本 V2.0")
        v2 = self.version_control.create_version(
            bid=bid,
            description="补充完善了部分章节",
            created_by="张三",
        )
        print(f"  版本号：{v2.version_number}")

        # 版本列表
        print()
        print("✓ 版本历史：")
        versions = self.version_control.get_versions(bid.id)
        for v in versions:
            current_mark = "（当前）" if v.is_current else ""
            print(f"  - {v.version_number}{current_mark} | {v.description} | {v.created_at.strftime('%Y-%m-%d %H:%M')}")

        # 版本对比
        print()
        print("✓ 版本对比（V1.0 vs V2.0）：")
        if len(versions) >= 2:
            diffs = self.version_control.compare_versions(
                bid_id=bid.id,
                version_id_1=versions[-1].id,
                version_id_2=versions[0].id,
            )
            added = [d for d in diffs if d.change_type == "added"]
            modified = [d for d in diffs if d.change_type == "modified"]
            deleted = [d for d in diffs if d.change_type == "deleted"]

            print(f"    新增：{len(added)} 个章节")
            print(f"    修改：{len(modified)} 个章节")
            print(f"    删除：{len(deleted)} 个章节")

            if modified:
                print(f"    修改的章节：{modified[0].section_title}")

    def _demo_step_8_approval(self):
        """第8步：审批流程"""
        print("【第8步】审批流程")
        print("-" * 50)

        bid = self._current_bid

        # 显示审批模板
        templates = self.approval.list_flow_templates()
        print(f"✓ 可用审批模板：{len(templates)} 个")
        for name, nodes in templates.items():
            print(f"  - {name}：{len(nodes)} 级审批")

        # 发起审批
        print()
        print("✓ 发起审批（使用标准模板）")
        flow = self.approval.start_approval(
            bid=bid,
            flow_template="standard",
            flow_name=f"{bid.title} - 正式审批",
            initiator="张三",
        )
        print(f"  流程名称：{flow.flow_name}")
        print(f"  审批节点：{len(flow.nodes)} 个")
        print(f"  发起人：{flow.initiator}")

        # 显示审批节点
        print()
        print("  审批流程：")
        for node in flow.nodes:
            status_icon = "⏳" if node.is_current else "⬜"
            print(f"    {status_icon} {node.order}. {node.node_name}（{node.approver}）")

        # 部门经理审批
        print()
        print("✓ 部门经理审批通过")
        result = self.approval.approve(
            flow_id=flow.id,
            approver="部门经理",
            comment="方案整体可行，同意进入下一环节。",
        )
        print(f"  审批结果：{'成功' if result['success'] else '失败'}")
        print(f"  当前状态：{result['flow_status']}")
        print(f"  下一节点：{result['current_node'].node_name if result['current_node'] else '无'}")

        # 审批状态
        print()
        status = self.approval.get_approval_status(bid.id)
        print(f"✓ 审批状态：{status['status']}")
        print(f"  当前节点：{status['current_node']}")
        print(f"  完成进度：{status['completed_nodes']}/{status['total_nodes']}")

        # 待我审批
        print()
        print("✓ 我的待审批（法务专员）：")
        pending = self.approval.get_pending_approvals("法务专员")
        for item in pending:
            print(f"  - {item['flow_name']}（节点：{item['node_name']}）")

    def _demo_step_9_export(self):
        """第9步：导出"""
        print("【第9步】导出标书")
        print("-" * 50)

        bid = self._current_bid

        # 导出选项
        options = self.exporter.get_export_options()
        print(f"✓ 导出格式支持：")
        for fmt in options.keys():
            print(f"  - {fmt.upper()}")

        # 生成目录
        print()
        print("✓ 自动生成目录：")
        toc = self.exporter.generate_table_of_contents(bid, format="text")
        toc_lines = toc.split("\n")
        for line in toc_lines[:10]:
            print(f"  {line}")
        if len(toc_lines) > 10:
            print(f"  ... 共 {len(toc_lines)} 条")

        # 预览
        print()
        print("✓ 导出预览：")
        preview = self.exporter.preview_export(bid, format="text")
        preview_lines = preview.split("\n")
        for line in preview_lines[:20]:
            print(f"  {line}")
        print(f"  ...")
        print(f"  （预览截断，全文共 {len(preview)} 字符）")

        # Word 导出
        print()
        print("✓ 导出 Word 文档")
        word_path = self.exporter.export_to_word(bid)
        print(f"  输出路径：{word_path}")

        # PDF 导出
        print()
        print("✓ 导出 PDF 文档")
        pdf_path = self.exporter.export_to_pdf(bid)
        print(f"  输出路径：{pdf_path}")

        print()
        print("  导出特性：")
        print("    ✅ 自动生成目录")
        print("    ✅ 自动页码编排")
        print("    ✅ 格式规范统一")
        print("    ✅ 支持 Word/PDF 双格式")


def main():
    """主函数"""
    platform = BidPlatform()
    platform.demo_full_flow()


if __name__ == "__main__":
    main()
