from __future__ import annotations

import os
from pathlib import Path
from typing import Protocol

from app.schemas import ClassificationResult, GarmentAttributes


class Classifier(Protocol):
    def classify(self, image_path: str) -> ClassificationResult:
        ...


class MockClassifier:
    """Deterministic fallback classifier for local demos and tests."""

    def classify(self, image_path: str) -> ClassificationResult:
        name = Path(image_path).stem.lower()

        garment_type = "dress"
        style = "streetwear"
        material = "cotton"
        pattern = "solid"
        occasion = "casual"
        consumer_profile = "women"
        trend_notes = ["layering", "everyday styling"]
        colors = ["black", "white"]

        if "jacket" in name:
            garment_type = "jacket"
            style = "utility"
            material = "denim"
            occasion = "casual"
            trend_notes = ["oversized", "street styling"]
            colors = ["blue"]
        elif "shirt" in name:
            garment_type = "shirt"
            style = "minimal"
            material = "linen"
            occasion = "resort"
            colors = ["beige"]
        elif "embroidered" in name:
            garment_type = "top"
            style = "bohemian"
            material = "cotton"
            pattern = "embroidered"
            trend_notes = ["artisan detailing"]
            colors = ["cream", "red"]

        description = (
            f"A {style} {garment_type} with {pattern} details in {', '.join(colors)} tones. "
            f"Likely made from {material}, suitable for {occasion} wear, and aligned with {', '.join(trend_notes)}."
        )

        return ClassificationResult(
            description=description,
            attributes=GarmentAttributes(
                garment_type=garment_type,
                style=style,
                material=material,
                color_palette=colors,
                pattern=pattern,
                season="spring",
                occasion=occasion,
                consumer_profile=consumer_profile,
                trend_notes=trend_notes,
                location_continent="North America",
                location_country="United States",
                location_city="New York",
                captured_year=2026,
                captured_month=4,
                captured_season="spring",
                designer="field team",
            ),
        )


class OpenAICompatibleClassifier:
    """
    Scaffold for a real multimodal model integration.

    In a production submission, wire this to your preferred API / model and return
    the same ClassificationResult shape.
    """

    def __init__(self) -> None:
        self.model_name = os.getenv("FASHION_MODEL_NAME", "gpt-4.1-mini")

    def classify(self, image_path: str) -> ClassificationResult:
        raise NotImplementedError(
            "Wire this class to your preferred multimodal API. "
            "For local demo/testing, use FASHION_APP_CLASSIFIER=mock."
        )



def get_classifier() -> Classifier:
    mode = os.getenv("FASHION_APP_CLASSIFIER", "mock").lower()
    if mode == "openai":
        return OpenAICompatibleClassifier()
    return MockClassifier()
