from __future__ import annotations

from typing import List

from app import db
from app.schemas import ImageRecord


def get_all_records() -> List[ImageRecord]:
    rows = db.fetch_all_images()
    return [ImageRecord(**row) for row in rows]


def search_records(query: str = "", filters: dict | None = None) -> List[ImageRecord]:
    filters = filters or {}
    records = get_all_records()

    if query:
        q = query.lower().strip()

        def matches_query(record: ImageRecord) -> bool:
            description = (record.description or "").lower()
            tags = " ".join(record.annotations.tags or []).lower()
            notes = (record.annotations.notes or "").lower()

            return q in description or q in tags or q in notes

        records = [r for r in records if matches_query(r)]

    for key, value in filters.items():
        if not value or value == "All":
            continue

        value_lower = str(value).lower().strip()

        def matches_filter(record: ImageRecord) -> bool:
            attr_val = getattr(record.attributes, key, None)

            if attr_val is None:
                return False

            if isinstance(attr_val, list):
                return value_lower in [str(v).lower() for v in attr_val]

            return str(attr_val).lower() == value_lower

        records = [r for r in records if matches_filter(r)]

    return records


def get_record(image_id: int) -> ImageRecord | None:
    for record in get_all_records():
        if record.id == image_id:
            return record
    return None


def dynamic_filters():
    records = get_all_records()

    filters = {
        "garment_type": set(),
        "style": set(),
        "material": set(),
        "pattern": set(),
        "occasion": set(),
        "consumer_profile": set(),
        "location_continent": set(),
        "location_country": set(),
        "location_city": set(),
        "captured_year": set(),
        "captured_month": set(),
        "captured_season": set(),
        "designer": set(),
        "color_palette": set(),
        "trend_notes": set(),
    }

    for record in records:
        attrs = record.attributes

        for key in [
            "garment_type",
            "style",
            "material",
            "pattern",
            "occasion",
            "consumer_profile",
            "location_continent",
            "location_country",
            "location_city",
            "captured_year",
            "captured_month",
            "captured_season",
            "designer",
        ]:
            val = getattr(attrs, key, None)
            if val not in (None, "", []):
                filters[key].add(str(val))

        for value in getattr(attrs, "color_palette", []) or []:
            if value:
                filters["color_palette"].add(str(value))

        for value in getattr(attrs, "trend_notes", []) or []:
            if value:
                filters["trend_notes"].add(str(value))

    return {k: sorted(v) for k, v in filters.items()}