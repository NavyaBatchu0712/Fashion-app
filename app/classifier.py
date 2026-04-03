from __future__ import annotations

from pathlib import Path
from typing import Protocol

from PIL import Image

from app.schemas import ClassificationResult, GarmentAttributes


class Classifier(Protocol):
    def classify(self, image_path: str) -> ClassificationResult:
        ...


def _best_label(results: list[dict], default: str = "unknown") -> str:
    if not results:
        return default
    label = str(results[0].get("label", "")).strip().lower()
    return label if label else default


def _top_labels(results: list[dict], limit: int = 2) -> list[str]:
    labels: list[str] = []
    for item in results[:limit]:
        label = str(item.get("label", "")).strip().lower()
        if label and label not in labels:
            labels.append(label)
    return labels or ["unknown"]


class LocalCLIPClassifier:
    """
    Fully local, no-paid-API classifier.

    Uses Hugging Face zero-shot image classification with CLIP.
    """

    def __init__(self) -> None:
        try:
            from transformers import pipeline
        except ImportError as exc:
            raise RuntimeError(
                "transformers is not installed. Run: python3 -m pip install transformers torch pillow"
            ) from exc

        checkpoint = "openai/clip-vit-base-patch32"
        self.pipe = pipeline(
            task="zero-shot-image-classification",
            model=checkpoint,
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

    def classify(self, image_path: str) -> ClassificationResult:
        image_file = Path(image_path)
        if not image_file.exists():
            raise FileNotFoundError(f"Image not found: {image_path}")

        image = Image.open(image_file).convert("RGB")

        garment_type = _best_label(self.pipe(image, candidate_labels=self.garment_labels))
        style = _best_label(self.pipe(image, candidate_labels=self.style_labels))
        material = _best_label(self.pipe(image, candidate_labels=self.material_labels))
        pattern = _best_label(self.pipe(image, candidate_labels=self.pattern_labels))
        season = _best_label(self.pipe(image, candidate_labels=self.season_labels))
        occasion = _best_label(self.pipe(image, candidate_labels=self.occasion_labels))
        consumer_profile = _best_label(self.pipe(image, candidate_labels=self.consumer_profile_labels))
        color_palette = _top_labels(self.pipe(image, candidate_labels=self.color_labels), limit=2)
        trend_notes = _top_labels(self.pipe(image, candidate_labels=self.trend_labels), limit=2)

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
    print("Using classifier mode: local-clip")
    return LocalCLIPClassifier()