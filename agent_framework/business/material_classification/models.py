from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional


@dataclass
class TargetField:
    name: str
    group: str = ""
    required: str = ""
    rule: str = ""


@dataclass
class MaterialChunk:
    id: str
    kb_id: str
    content: str
    metadata: Dict[str, Any]
    structured: Dict[str, str] = field(default_factory=dict)


@dataclass
class CompletionIssue:
    material_code: str
    field: str
    reason: str
    suggestion: str


@dataclass
class CompletionRequest:
    kb_id: str
    template_file: Path
    output_file: Path
    limit: int = 30
    material_codes: Optional[List[str]] = None


@dataclass
class CompletionResult:
    output: Path
    rows: int
    fields: int
    exceptions: int
    metrics: Dict[str, Any] = field(default_factory=dict)
    requires_human_intervention: bool = False
    intervention_reasons: List[str] = field(default_factory=list)
    missing_fields: List[Dict[str, str]] = field(default_factory=list)
    pipeline: Dict[str, Any] = field(default_factory=dict)
