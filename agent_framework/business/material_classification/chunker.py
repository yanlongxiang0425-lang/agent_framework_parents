from __future__ import annotations

import hashlib
import uuid
from pathlib import Path
from typing import Dict, Iterable, List

from agent_framework.business.material_classification.excel_io import ExcelWorkbookReader, find_column, normalize_header
from agent_framework.business.material_classification.models import MaterialChunk


def _stable_chunk_id(kb_id: str, source_file: Path, sheet_name: str, row_index: int, row_type: str) -> str:
    raw = f"{kb_id}|{source_file.resolve()}|{sheet_name}|{row_index}|{row_type}"
    return str(uuid.UUID(hashlib.md5(raw.encode("utf-8")).hexdigest()))


def _row_content(row: Dict[str, str]) -> str:
    return "\n".join(f"{key}: {value}" for key, value in row.items() if str(value).strip())


def _compact_row(row: Dict[str, str]) -> Dict[str, str]:
    return {str(key): str(value).strip() for key, value in row.items() if str(value).strip()}


class MaterialClassificationChunker:
    """Create row-level chunks for material Excel files.

    The generic RAG splitter in the base framework splits by text length. Material completion
    needs stable field boundaries, so this chunker keeps one Excel row as one chunk and stores
    the parsed key-value row in `structured`.
    """

    def __init__(self, reader: ExcelWorkbookReader | None = None):
        self.reader = reader or ExcelWorkbookReader()

    def chunk_file(self, kb_id: str, file_path: Path, source_type: str = "material_knowledge") -> List[MaterialChunk]:
        sheets = self.reader.read_workbook(file_path)
        chunks: List[MaterialChunk] = []
        for sheet in sheets.values():
            if sheet.dataframe.empty:
                continue
            df = sheet.dataframe
            if not df.empty and str(df.iloc[0].get("类型", "")).lower() == "type":
                df = df.iloc[1:].reset_index(drop=True)

            row_type = self._infer_row_type(df.columns.tolist(), source_type)
            material_col = find_column(df.columns.tolist(), ["编号", "物料编码", "新料号", "物料号"])
            old_material_col = find_column(df.columns.tolist(), ["旧物料号", "旧料号"])
            field_name_col = ""
            if row_type in {"field_standard", "target_template"}:
                field_name_col = find_column(df.columns.tolist(), ["属性名称", "新属性名称", "字段名称", "属性中文名称"])

            for idx, record in enumerate(df.to_dict(orient="records")):
                row = _compact_row(record)
                if not row:
                    continue
                material_code = row.get(material_col, "") if material_col else ""
                old_material_code = row.get(old_material_col, "") if old_material_col else ""
                field_name = row.get(field_name_col, "") if field_name_col else ""
                metadata = {
                    "kb_id": kb_id,
                    "source_file": str(file_path),
                    "source_name": file_path.name,
                    "source_type": source_type,
                    "sheet_name": sheet.name,
                    "row_index": idx + 1,
                    "header_row": sheet.header_row,
                    "chunk_strategy": "excel-row-v1",
                    "row_type": row_type,
                    "material_code": material_code,
                    "old_material_code": old_material_code,
                    "field_name": field_name,
                    "fields": list(row.keys()),
                    "normalized_fields": [normalize_header(key) for key in row.keys()],
                }
                chunks.append(
                    MaterialChunk(
                        id=_stable_chunk_id(kb_id, file_path, sheet.name, idx, row_type),
                        kb_id=kb_id,
                        content=_row_content(row),
                        metadata=metadata,
                        structured=row,
                    )
                )
        return chunks

    def _infer_row_type(self, columns: Iterable[str], source_type: str) -> str:
        joined = "|".join(normalize_header(col) for col in columns)
        if source_type in {"field_standard", "target_template"}:
            return source_type
        if any(key in joined for key in ["属性名称", "新属性名称", "字段名称", "属性中文名称"]):
            return "field_standard"
        return "material_record"
