from __future__ import annotations

import json
import re
from typing import Any, Dict

from app.schemas import ClassificationResult, GarmentAttributes


JSON_BLOCK_RE = re.compile(r"\{.*\}", re.DOTALL)


def _normalize_list(value: Any) -> list[str]:
    if value is None:
        return []
    if isinstance(value, list):
        return [str(v).strip() for v in value if str(v).strip()]
    return [part.strip() for part in str(value).split(",") if part.strip()]



def parse_model_output(raw_text: str) -> ClassificationResult:
    """
    Parses a model response that contains JSON.
    Expected shape:
    {
      "description": "...",
      "attributes": {...}
    }
    """
    match = JSON_BLOCK_RE.search(raw_text)
    if not match:
        raise ValueError("Could not find JSON object in model output")

    payload: Dict[str, Any] = json.loads(match.group(0))
    attrs = payload.get("attributes", {}) or {}

    normalized = {
        **attrs,
        "color_palette": _normalize_list(attrs.get("color_palette")),
        "trend_notes": _normalize_list(attrs.get("trend_notes")),
    }

    return ClassificationResult(
        description=payload.get("description", "").strip(),
        attributes=GarmentAttributes(**normalized),
    )
