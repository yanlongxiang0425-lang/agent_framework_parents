from __future__ import annotations

from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import pandas as pd

from agent_framework.business.material_classification.models import CompletionRequest
from agent_framework.business.material_classification.pipeline import MaterialClassificationPipeline
from agent_framework.business.material_classification.service import MaterialClassificationAgent
from agent_framework.business.material_classification.local_store import LocalKnowledgeStore
from agent_framework.business.material_classification.template import TargetTemplateAnalyzer
from agent_framework.business.material_classification.excel_io import ExcelResultWriter


def _write_sample_files(root: Path) -> tuple[Path, Path]:
    knowledge = root / "knowledge.xlsx"
    template = root / "template.xlsx"
    pd.DataFrame(
        [
            {
                "编号": "1001",
                "旧物料号": "OLD-1",
                "短描述": "55寸电视整机",
                "长描述": "55寸 4K 智能电视 黑色",
                "部件分类": "TV整机",
                "默认单位": "台",
                "追踪代码": "1",
                "版本": "0",
                "颜色": "黑色",
            }
        ]
    ).to_excel(knowledge, index=False, sheet_name="PLM")
    pd.DataFrame(
        [
            {"属性中文名称": "物料编码", "是否必填": "是"},
            {"属性中文名称": "物料短描述", "是否必填": "是"},
            {"属性中文名称": "物料长描述", "是否必填": "否"},
            {"属性中文名称": "物料分类", "是否必填": "是"},
            {"属性中文名称": "基本计量单位", "是否必填": "是"},
            {"属性中文名称": "是否批次管理", "是否必填": "否"},
            {"属性中文名称": "是否版本管理", "是否必填": "否"},
            {"属性中文名称": "颜色", "是否必填": "否"},
        ]
    ).to_excel(template, index=False, sheet_name="主数据标准")
    return knowledge, template


class MaterialClassificationAgentTests(unittest.TestCase):
    def test_import_chunks_keeps_one_material_row_as_one_chunk(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            knowledge, _ = _write_sample_files(root)
            agent = MaterialClassificationAgent(store=LocalKnowledgeStore(root / "kb"))
            kb = agent.create_knowledge_base("sample")

            result = agent.import_excel(kb["kb_id"], knowledge)
            chunks = agent.store.list_chunks(kb["kb_id"], row_type="material_record")

            self.assertEqual(result["strategy"], "excel-row-v1")
            self.assertEqual(result["chunk_count"], 1)
            self.assertEqual(chunks[0].metadata["material_code"], "1001")
            self.assertEqual(chunks[0].metadata["field_name"], "")
            self.assertEqual(chunks[0].structured["短描述"], "55寸电视整机")

    def test_complete_exports_target_excel_from_chunks(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            knowledge, template = _write_sample_files(root)
            output = root / "result.xlsx"
            agent = MaterialClassificationAgent(store=LocalKnowledgeStore(root / "kb"))
            kb = agent.create_knowledge_base("sample")
            agent.import_excel(kb["kb_id"], knowledge)

            result = agent.complete(
                CompletionRequest(
                    kb_id=kb["kb_id"],
                    template_file=template,
                    output_file=output,
                    limit=10,
                )
            )

            self.assertEqual(result.rows, 1)
            self.assertEqual(result.fields, 8)
            self.assertTrue(output.exists())
            frame = pd.read_excel(output, sheet_name="补全结果", dtype=str).fillna("")
            self.assertEqual(frame.iloc[0]["物料编码"], "1001")
            self.assertEqual(frame.iloc[0]["物料短描述"], "55寸电视整机")
            self.assertEqual(frame.iloc[0]["是否批次管理"], "是")
            self.assertEqual(frame.iloc[0]["是否版本管理"], "否")
            self.assertFalse(result.requires_human_intervention)
            self.assertEqual(result.metrics["pipeline_name"], "material_classification_completion")
            self.assertGreater(len(result.pipeline["steps"]), 0)

    def test_pipeline_reports_missing_fields_for_manual_intervention(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            knowledge, _ = _write_sample_files(root)
            template = root / "template_missing.xlsx"
            output = root / "result_missing.xlsx"
            pd.DataFrame(
                [
                    {"属性中文名称": "物料编码", "是否必填": "是"},
                    {"属性中文名称": "无法检索字段", "是否必填": "是"},
                ]
            ).to_excel(template, index=False, sheet_name="主数据标准")
            agent = MaterialClassificationAgent(store=LocalKnowledgeStore(root / "kb"))
            kb = agent.create_knowledge_base("sample")
            agent.import_excel(kb["kb_id"], knowledge)

            result = agent.complete(
                CompletionRequest(
                    kb_id=kb["kb_id"],
                    template_file=template,
                    output_file=output,
                    limit=10,
                )
            )

            frame = pd.read_excel(output, sheet_name="补全结果", dtype=str).fillna("")
            self.assertTrue(result.requires_human_intervention)
            self.assertEqual(result.exceptions, 1)
            self.assertEqual(result.missing_fields[0]["field"], "无法检索字段")
            self.assertEqual(frame.iloc[0]["无法检索字段"], "")

    def test_material_completion_pipeline_is_a_dag(self):
        with TemporaryDirectory() as tmp:
            pipeline = MaterialClassificationPipeline(
                store=LocalKnowledgeStore(Path(tmp) / "kb"),
                analyzer=TargetTemplateAnalyzer(),
                writer=ExcelResultWriter(),
            )

            self.assertEqual(
                pipeline.execution_order(),
                [
                    "load_target_template",
                    "load_material_chunks",
                    "retrieve_and_complete",
                    "evaluate_intervention",
                    "export_excel",
                ],
            )


if __name__ == "__main__":
    unittest.main()
