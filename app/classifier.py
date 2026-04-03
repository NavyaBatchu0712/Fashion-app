from __future__ import annotations

import os
from pathlib import Path
from typing import Protocol

from app.schemas import ClassificationResult, GarmentAttributes


class Classifier(Protocol):
    def classify(self, image_path: str) -> ClassificationResult:
        ...


class MockClassifier:
    def classify(self, image_path: str) -> ClassificationResult:
        image_name = Path(image_path).stem.lower()
        return ClassificationResult(
            description=f"Mock classification for {image_name}.",
            attributes=GarmentAttributes(
                garment_type="unknown",
                style="unknown",
                material="unknown",
                color_palette=["unknown"],
                pattern="unknown",
                season="unknown",
                occasion="unknown",
                consumer_profile="unknown",
                trend_notes=["mock output"],
                location_continent="unknown",
                location_country="unknown",
                location_city="unknown",
                captured_year=2026,
                captured_month=1,
                captured_season="unknown",
                designer="field team",
            ),
        )


class LocalCLIPClassifier:
    def __init__(self) -> None:
        import os
        os.environ["TRANSFORMERS_NO_TF"] = "1"

        from transformers import pipeline

        self.pipe = pipeline(
            task="zero-shot-image-classification",
            model="openai/clip-vit-base-patch32",
            framework="pt",
        )

        self.garment_labels = [
            "dress", "shirt", "jacket", "coat", "pants", "skirt",
            "top", "blazer", "suit", "set", "unknown"
        ]
        self.style_labels = [
            "streetwear", "formal", "casual", "minimal",
            "bohemian", "resort", "utility", "contemporary",
            "tailored", "modest", "unknown"
        ]
        self.material_labels = [
            "cotton", "linen", "denim", "wool",
            "silk", "knit", "leather", "satin", "jersey", "unknown"
        ]
        self.pattern_labels = [
            "solid", "striped", "plaid", "floral",
            "embroidered", "graphic", "pinstripe", "checkered",
            "textured", "unknown"
        ]
        self.season_labels = ["spring", "summer", "fall", "winter", "unknown"]
        self.occasion_labels = ["casual", "work", "resort", "evening", "daywear", "formal", "unknown"]
        self.consumer_profile_labels = ["women", "men", "unisex", "adults", "modest fashion", "unknown"]
        self.color_labels = [
            "black", "white", "blue", "navy", "beige", "cream", "tan",
            "gray", "charcoal", "green", "olive", "red", "pink", "brown", "unknown"
        ]
        self.trend_labels = [
            "layering", "oversized", "clean silhouette", "tailoring",
            "relaxed fit", "artisan detailing", "textured surface",
            "minimal styling", "everyday styling", "soft structure"
        ]

    def _best_label(self, image, labels):
        results = self.pipe(image, candidate_labels=labels)
        if not results or results[0]["score"] < 0.30:
            return "unknown"
        return str(results[0]["label"]).strip().lower()

    def _top_labels(self, image, labels, limit=2):
        results = self.pipe(image, candidate_labels=labels)
        out = []
        for item in results[:limit]:
            if item["score"] >= 0.20:
                label = str(item["label"]).strip().lower()
                if label not in out:
                    out.append(label)
        return out or ["unknown"]

    def classify(self, image_path: str) -> ClassificationResult:
        from PIL import Image

        image = Image.open(image_path).convert("RGB")

        garment_type = self._best_label(image, self.garment_labels)
        style = self._best_label(image, self.style_labels)
        material = self._best_label(image, self.material_labels)
        pattern = self._best_label(image, self.pattern_labels)
        season = self._best_label(image, self.season_labels)
        occasion = self._best_label(image, self.occasion_labels)
        consumer_profile = self._best_label(image, self.consumer_profile_labels)
        color_palette = self._top_labels(image, self.color_labels)
        trend_notes = self._top_labels(image, self.trend_labels)

        description = (
            f"A {style} {garment_type} with {pattern} detailing. "
            f"The image suggests {', '.join(color_palette)} tones and a likely {material} fabrication. "
            f"It appears most suitable for {occasion} wear."
        )

        return ClassificationResult(
            description=description,
            attributes=GarmentAttributes(
                garment_type=garment_type,
                style=style,
                material=material,
                color_palette=color_palette,
                pattern=pattern,
                season=season,
                occasion=occasion,
                consumer_profile=consumer_profile,
                trend_notes=trend_notes,
                location_continent="unknown",
                location_country="unknown",
                location_city="unknown",
                captured_year=2026,
                captured_month=1,
                captured_season="unknown",
                designer="field team",
            ),
        )


def get_classifier() -> Classifier:
    explicit = os.getenv("FASHION_APP_CLASSIFIER")
    has_paid_key = bool(os.getenv("ANTHROPIC_API_KEY") or os.getenv("OPENAI_API_KEY"))

    mode = (explicit or ("real" if has_paid_key else "local")).lower()
    print(f"Using classifier mode: {mode}")

    if mode == "mock":
        return MockClassifier()

    if mode == "local":
        return LocalCLIPClassifier()

    # if user explicitly sets "real" but does not want to pay, fail clearly
    raise RuntimeError(
        "Real API classifier requested, but this app is configured to run locally. "
        "Use FASHION_APP_CLASSIFIER=local or unset it."
    )