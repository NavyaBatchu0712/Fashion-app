from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path

from app.classifier import get_classifier

ATTRIBUTES_TO_EVAL = [
    "garment_type",
    "style",
    "material",
    "occasion",
    "location_country",
    "location_city",
    "season",
]


def evaluate(manifest_path: str) -> None:
    classifier = get_classifier()
    manifest = json.loads(Path(manifest_path).read_text())

    correct = defaultdict(int)
    total = defaultdict(int)
    mismatches = []

    for item in manifest:
        result = classifier.classify(item["image_path"])
        attrs = result.attributes.model_dump()

        for field in ATTRIBUTES_TO_EVAL:
            expected = item.get("expected", {}).get(field)
            if expected is None:
                continue
            total[field] += 1
            actual = attrs.get(field)
            if actual == expected:
                correct[field] += 1
            else:
                mismatches.append(
                    {
                        "image": item["image_path"],
                        "field": field,
                        "expected": expected,
                        "actual": actual,
                    }
                )

    print("Per-attribute accuracy")
    print("=" * 50)
    for field in ATTRIBUTES_TO_EVAL:
        if total[field] == 0:
            continue
        acc = correct[field] / total[field]
        print(f"{field}: {correct[field]}/{total[field]} = {acc:.2%}")

    print("\nSample mismatches")
    print("=" * 50)
    for item in mismatches[:10]:
        print(item)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", required=True)
    args = parser.parse_args()
    evaluate(args.manifest)
