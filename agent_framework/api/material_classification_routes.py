from __future__ import annotations

import shutil
import tempfile
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse

from agent_framework.business.material_classification.models import CompletionRequest
from agent_framework.business.material_classification.service import MaterialClassificationAgent

router = APIRouter(prefix="/agents/material-classification", tags=["物料分类 Agent"])
agent = MaterialClassificationAgent()


@router.post("/knowledge-bases")
async def create_knowledge_base(
    name: str = Form(...),
    description: str = Form(""),
):
    return agent.create_knowledge_base(name=name, description=description)


@router.get("/knowledge-bases")
async def list_knowledge_bases():
    return {"knowledge_bases": agent.list_knowledge_bases()}


@router.post("/knowledge-bases/{kb_id}/chunks/upload")
async def upload_excel_chunks(
    kb_id: str,
    file: UploadFile = File(...),
    source_type: str = Form("material_knowledge"),
):
    try:
        path = _save_upload(file)
        return agent.import_excel(kb_id=kb_id, file_path=path, source_type=source_type)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.post("/knowledge-bases/{kb_id}/search")
async def search_knowledge_base(
    kb_id: str,
    query: str = Form(...),
    top_k: int = Form(5),
    row_type: Optional[str] = Form(None),
):
    try:
        return {"results": agent.search(kb_id=kb_id, query=query, top_k=top_k, row_type=row_type)}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.post("/knowledge-bases/{kb_id}/complete")
async def complete_from_paths(
    kb_id: str,
    template_file: str = Form(...),
    output_file: str = Form("data/outputs/material_completion_result.xlsx"),
    limit: int = Form(30),
):
    try:
        result = agent.complete(
            CompletionRequest(
                kb_id=kb_id,
                template_file=Path(template_file),
                output_file=Path(output_file),
                limit=limit,
            )
        )
        return {
            "output": str(result.output),
            "rows": result.rows,
            "fields": result.fields,
            "exceptions": result.exceptions,
            "metrics": result.metrics,
            "requires_human_intervention": result.requires_human_intervention,
            "intervention_reasons": result.intervention_reasons,
            "missing_fields": result.missing_fields,
            "pipeline": result.pipeline,
        }
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.get("/download")
async def download_result(path: str):
    file_path = Path(path)
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="file not found")
    return FileResponse(file_path)


def _save_upload(file: UploadFile) -> Path:
    suffix = Path(file.filename or "upload.xlsx").suffix
    temp_dir = Path(tempfile.mkdtemp(prefix="material_classification_upload_"))
    path = temp_dir / f"upload{suffix}"
    with path.open("wb") as output:
        shutil.copyfileobj(file.file, output)
    return path
