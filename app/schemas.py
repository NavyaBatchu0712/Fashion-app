from __future__ import annotations

from typing import List, Optional
from pydantic import BaseModel, Field


class GarmentAttributes(BaseModel):
    garment_type: Optional[str] = None
    style: Optional[str] = None
    material: Optional[str] = None
    color_palette: List[str] = Field(default_factory=list)
    pattern: Optional[str] = None
    season: Optional[str] = None
    occasion: Optional[str] = None
    consumer_profile: Optional[str] = None
    trend_notes: List[str] = Field(default_factory=list)
    location_continent: Optional[str] = None
    location_country: Optional[str] = None
    location_city: Optional[str] = None
    captured_year: Optional[int] = None
    captured_month: Optional[int] = None
    captured_season: Optional[str] = None
    designer: Optional[str] = None


class ClassificationResult(BaseModel):
    description: str
    attributes: GarmentAttributes


class DesignerAnnotation(BaseModel):
    tags: List[str] = Field(default_factory=list)
    notes: str = ""


class ImageRecord(BaseModel):
    id: int
    filename: str
    image_url: str
    description: str
    attributes: GarmentAttributes
    annotations: DesignerAnnotation
