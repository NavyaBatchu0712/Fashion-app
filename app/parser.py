from __future__ import annotations

import json
import re
from typing import Any, Dict

from app.schemas import ClassificationResult, GarmentAttributes

JSON_BLOCK_RE = re.compile(r"\{.*\}", re.DOTALL)


def _normalize_str(value: Any, default: str = "unknown") -> str:
    if value is None:
        return default
    text = str(value).strip()
    return text if text else default


def _normalize_list(value: Any, default: list[str] | None = None) -> list[str]:
    if default is None:
        default = []
    if value is None:
        return default
    if isinstance(value, list):
        cleaned = [str(v).strip() for v in value if str(v).strip()]
        return cleaned or default
    text = str(value).strip()
    if not text:
        return default
    return [part.strip() for part in text.split(",") if part.strip()] or default


def _safe_int(value: Any, default: int) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _fallback_extract(text: str) -> Dict[str, Any]:
    return {
        "description": text[:300].strip() or "No description available.",
        "attributes": {
            "garment_type": "unknown",
            "style": "unknown",
            "material": "unknown",
            "color_palette": ["unknown"],
            "pattern": "unknown",
            "season": "unknown",
            "occasion": "unknown",
            "consumer_profile": "unknown",
            "trend_notes": [],
            "location_continent": "unknown",
            "location_country": "unknown",
            "location_city": "unknown",
            "captured_year": 2026,
            "captured_month": 1,
            "captured_season": "unknown",
            "designer": "field team",
        },
    }


def _extract_payload(raw_input: Any) -> Dict[str, Any]:
    if isinstance(raw_input, dict):
        return raw_input

    if not isinstance(raw_input, str):
        raise ValueError("Model output must be a JSON string or dict")

    raw_text = raw_input.strip()
    if not raw_text:
        raise ValueError("Model output is empty")

    raw_text = re.sub(r"```json|```", "", raw_text, flags=re.IGNORECASE).strip()

    try:
        return json.loads(raw_text)
    except json.JSONDecodeError:
        match = JSON_BLOCK_RE.search(raw_text)
        if match:
            try:
                return json.loads(match.group(0))
            except json.JSONDecodeError:
                pass

    return _fallback_extract(raw_text)


def parse_model_output(raw_input: Any) -> ClassificationResult:
    payload = _extract_payload(raw_input)
    attrs = payload.get("attributes", {}) or {}

    normalized = {
        "garment_type": _normalize_str(attrs.get("garment_type"), "unknown"),
        "style": _normalize_str(attrs.get("style"), "unknown"),
        "material": _normalize_str(attrs.get("material"), "unknown"),
        "color_palette": _normalize_list(attrs.get("color_palette"), ["unknown"]),
        "pattern": _normalize_str(attrs.get("pattern"), "unknown"),
        "season": _normalize_str(attrs.get("season"), "unknown"),
        "occasion": _normalize_str(attrs.get("occasion"), "unknown"),
        "consumer_profile": _normalize_str(attrs.get("consumer_profile"), "unknown"),
        "trend_notes": _normalize_list(attrs.get("trend_notes"), []),
        "location_continent": _normalize_str(attrs.get("location_continent"), "unknown"),
        "location_country": _normalize_str(attrs.get("location_country"), "unknown"),
        "location_city": _normalize_str(attrs.get("location_city"), "unknown"),
        "captured_year": _safe_int(attrs.get("captured_year"), 2026),
        "captured_month": _safe_int(attrs.get("captured_month"), 1),
        "captured_season": _normalize_str(attrs.get("captured_season"), "unknown"),
        "designer": _normalize_str(attrs.get("designer"), "field team"),
    }

    return ClassificationResult(
        description=_normalize_str(payload.get("description"), "No description available."),
        attributes=GarmentAttributes(**normalized),
    )