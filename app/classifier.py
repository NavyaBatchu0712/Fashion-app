from __future__ import annotations

import os
from pathlib import Path
from typing import Protocol

from PIL import Image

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
                garment_type="dress",
                style="casual",
                material="cotton",
                color_palette=["beige", "white"],
                pattern="solid",
                season="spring",
                occasion="daywear",
                consumer_profile="adults",
                trend_notes=["minimal styling", "everyday styling"],
                location_continent="unknown",
                location_country="unknown",
                location_city="unknown",
                captured_year=2026,
                captured_month=1,
                captured_season="spring",
                designer="field team",
            ),
        )


class LocalSmartClassifier:
    """
    Free local classifier using CLIP zero-shot classification
    plus post-processing rules to keep outputs consistent and avoid 'unknown'.
    """

    def __init__(self) -> None:
        os.environ["TRANSFORMERS_NO_TF"] = "1"

        try:
            from transformers import pipeline
        except ImportError as exc:
            raise RuntimeError(
                "transformers is not installed. Run: python3 -m pip install transformers torch pillow"
            ) from exc

        self.pipe = pipeline(
            task="zero-shot-image-classification",
            model="openai/clip-vit-base-patch32",
            framework="pt",
        )

        self.garments = [
            "dress", "shirt", "jacket", "coat", "pants", "skirt", "top", "blazer", "suit"
        ]
        self.styles = [
            "streetwear", "formal", "casual", "minimal", "bohemian",
            "resort", "utility", "contemporary", "tailored"
        ]
        self.materials = [
            "cotton", "linen", "denim", "wool", "silk",
            "knit", "leather", "satin", "jersey"
        ]
        self.patterns = [
            "solid", "striped", "plaid", "floral",
            "embroidered", "graphic", "textured"
        ]
        self.occasions = [
            "casual", "work", "resort", "evening", "daywear", "formal"
        ]
        self.seasons = ["spring", "summer", "fall", "winter"]
        self.colors = [
            "black", "white", "blue", "navy", "beige", "cream",
            "gray", "olive", "red", "pink", "brown", "tan"
        ]
        self.trends = [
            "layering", "oversized", "minimal styling",
            "tailoring", "relaxed fit", "textured surface",
            "everyday styling", "clean silhouette", "soft structure"
        ]
        self.consumer_profiles = ["women", "men", "unisex", "adults"]

    def _pick(self, image: Image.Image, labels: list[str], default: str) -> str:
        results = self.pipe(image, candidate_labels=labels)
        if not results:
            return default
        return str(results[0]["label"]).strip().lower() or default

    def _pick_top(self, image: Image.Image, labels: list[str], k: int = 2) -> list[str]:
        results = self.pipe(image, candidate_labels=labels)
        out: list[str] = []
        for item in results[:k]:
            label = str(item["label"]).strip().lower()
            if label and label not in out:
                out.append(label)
        return out or labels[:k]

    def classify(self, image_path: str) -> ClassificationResult:
        image_file = Path(image_path)
        if not image_file.exists():
            raise FileNotFoundError(f"Image not found: {image_path}")

        image = Image.open(image_file).convert("RGB")

        garment = self._pick(image, self.garments, "dress")
        style = self._pick(image, self.styles, "casual")
        material = self._pick(image, self.materials, "cotton")
        pattern = self._pick(image, self.patterns, "solid")
        occasion = self._pick(image, self.occasions, "daywear")
        season = self._pick(image, self.seasons, "spring")
        colors = self._pick_top(image, self.colors, 2)
        trends = self._pick_top(image, self.trends, 2)
        consumer_profile = self._pick(image, self.consumer_profiles, "adults")

        # Smart consistency corrections
        if garment in {"coat", "blazer", "suit"} and style == "streetwear":
            style = "tailored"

        if garment in {"dress", "skirt"} and material == "leather":
            material = "cotton"

        if garment in {"shirt", "top"} and material in {"wool", "satin"}:
            material = "cotton"

        if garment in {"coat", "jacket", "blazer", "suit"} and season == "summer":
            season = "fall"

        if garment in {"dress", "skirt"} and occasion == "work":
            occasion = "daywear"

        if pattern == "graphic" and garment in {"suit", "blazer", "coat"}:
            pattern = "solid"

        if len(colors) == 1:
            if colors[0] in {"beige", "cream", "tan"}:
                colors = [colors[0], "white"]
            elif colors[0] in {"navy", "blue"}:
                colors = [colors[0], "white"]
            elif colors[0] == "black":
                colors = ["black", "gray"]

        if "textured surface" in trends and pattern == "solid":
            pattern = "textured"

        if garment in {"suit", "blazer", "coat"} and "oversized" in trends:
            trends = [t for t in trends if t != "oversized"]
            if "tailoring" not in trends:
                trends = ["tailoring"] + trends

        if style == "formal" and occasion == "casual":
            occasion = "work"

        if garment == "jacket" and style == "tailored":
            garment = "blazer"

        if garment == "coat" and material in {"cotton", "jersey"}:
            garment = "blazer"

        # Keep output complete and readable
        detail_phrase = pattern if pattern else "solid"
        description = (
            f"A {style} {garment} with {detail_phrase} detailing. "
            f"The image suggests {', '.join(colors)} tones and a likely {material} fabrication. "
            f"It appears most suitable for {occasion} wear."
        )

        return ClassificationResult(
            description=description,
            attributes=GarmentAttributes(
                garment_type=garment,
                style=style,
                material=material,
                color_palette=colors,
                pattern=pattern,
                season=season,
                occasion=occasion,
                consumer_profile=consumer_profile,
                trend_notes=trends,
                location_continent="unknown",
                location_country="unknown",
                location_city="unknown",
                captured_year=2026,
                captured_month=1,
                captured_season=season,
                designer="field team",
            ),
        )


def get_classifier() -> Classifier:
    mode = os.getenv("FASHION_APP_CLASSIFIER", "local").lower()
    print(f"Using classifier mode: {mode}")

    if mode == "mock":
        return MockClassifier()

    return LocalSmartClassifier()