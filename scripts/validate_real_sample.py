from __future__ import annotations

from pathlib import Path

from agent_framework.business.material_classification.local_store import LocalKnowledgeStore
from agent_framework.business.material_classification.models import CompletionRequest
from agent_framework.business.material_classification.service import MaterialClassificationAgent


def main() -> None:
    root = Path("/private/tmp/material_classification_rag_validation")
    agent = MaterialClassificationAgent(store=LocalKnowledgeStore(root / "knowledge_bases"))
    kb = agent.create_knowledge_base("tv-material-validation", "real Excel validation")
    import_result = agent.import_excel(
        kb["kb_id"],
        Path("../AI物料测试/试点物料 AI/IOT PLM TV整机-TV成品-TV整机  100201.xls"),
    )
    completion = agent.complete(
        CompletionRequest(
            kb_id=kb["kb_id"],
            template_file=Path("../AI物料测试/试点物料 AI/10整机-TV成品-TV整机 目标模板.xlsx"),
            output_file=root / "outputs" / "tv_material_completion.xlsx",
            limit=30,
        )
    )
    print(
        {
            "kb_id": kb["kb_id"],
            "chunk_count": import_result["chunk_count"],
            "rows": completion.rows,
            "fields": completion.fields,
            "exceptions": completion.exceptions,
            "requires_human_intervention": completion.requires_human_intervention,
            "intervention_reasons": completion.intervention_reasons,
            "pipeline": completion.pipeline.get("name"),
            "output": str(completion.output),
        }
    )


if __name__ == "__main__":
    main()
