from __future__ import annotations

import json
from collections import defaultdict
from typing import Any

from app import db
from app.schemas import DesignerAnnotation, GarmentAttributes, ImageRecord

FILTERABLE_FIELDS = [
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
]

LIST_FIELDS = ["color_palette", "trend_notes"]



def _row_to_record(row: Any) -> ImageRecord:
    attrs = json.loads(row["attributes_json"])
    annotations = json.loads(row["annotation_json"])
    return ImageRecord(
        id=row["id"],
        filename=row["filename"],
        image_url=f"/uploads/{row['stored_path'].split('/')[-1]}",
        description=row["description"],
        attributes=GarmentAttributes(**attrs),
        annotations=DesignerAnnotation(**annotations),
    )



def all_records() -> list[ImageRecord]:
    return [_row_to_record(row) for row in db.list_images()]



def get_record(image_id: int) -> ImageRecord | None:
    row = db.get_image(image_id)
    if not row:
        return None
    return _row_to_record(row)



def search_records(query: str = "", filters: dict[str, str] | None = None) -> list[ImageRecord]:
    filters = filters or {}
    query_lower = query.lower().strip()
    matches: list[ImageRecord] = []

    for record in all_records():
        haystack = " ".join(
            [
                record.description,
                record.annotations.notes,
                " ".join(record.annotations.tags),
                " ".join(record.attributes.color_palette),
                " ".join(record.attributes.trend_notes),
                " ".join(
                    str(getattr(record.attributes, field) or "")
                    for field in FILTERABLE_FIELDS
                ),
            ]
        ).lower()

        if query_lower and query_lower not in haystack:
            continue

        failed = False
        for key, value in filters.items():
            if value in (None, ""):
                continue
            attr_val = getattr(record.attributes, key, None)
            if isinstance(attr_val, list):
                if value not in attr_val:
                    failed = True
                    break
            else:
                if str(attr_val) != value:
                    failed = True
                    break
        if not failed:
            matches.append(record)

    return matches



def dynamic_filters(records: list[ImageRecord] | None = None) -> dict[str, list[str]]:
    records = records or all_records()
    buckets: dict[str, set[str]] = defaultdict(set)

    for record in records:
        for field in FILTERABLE_FIELDS:
            value = getattr(record.attributes, field, None)
            if value not in (None, ""):
                buckets[field].add(str(value))
        for field in LIST_FIELDS:
            for item in getattr(record.attributes, field, []):
                if item:
                    buckets[field].add(str(item))

    return {key: sorted(values) for key, values in buckets.items()}
