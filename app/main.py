from __future__ import annotations

import shutil
from contextlib import asynccontextmanager
from pathlib import Path
from uuid import uuid4

from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app import db, repository
from app.classifier import get_classifier
from app.schemas import DesignerAnnotation

UPLOAD_DIR = Path("app/data/uploads")
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


def _safe_int(value: str | int | None, default: int) -> int:
    try:
        return int(value) if value not in (None, "") else default
    except (TypeError, ValueError):
        return default


def _normalize_text(value: str | None, default: str = "") -> str:
    if value is None:
        return default
    return value.strip()


@asynccontextmanager
async def lifespan(app: FastAPI):
    db.init_db()
    yield


app = FastAPI(title="Fashion Inspiration App", lifespan=lifespan)
app.mount("/static", StaticFiles(directory="app/static"), name="static")
app.mount("/uploads", StaticFiles(directory=str(UPLOAD_DIR)), name="uploads")
templates = Jinja2Templates(directory="app/templates")


@app.get("/", response_class=HTMLResponse)
def home(
    request: Request,
    q: str = "",
    garment_type: str = "",
    style: str = "",
    material: str = "",
    pattern: str = "",
    occasion: str = "",
    consumer_profile: str = "",
    location_continent: str = "",
    location_country: str = "",
    location_city: str = "",
    captured_year: str = "",
    captured_month: str = "",
    captured_season: str = "",
    designer: str = "",
    color_palette: str = "",
    trend_notes: str = "",
):
    filters = {
        "garment_type": garment_type,
        "style": style,
        "material": material,
        "pattern": pattern,
        "occasion": occasion,
        "consumer_profile": consumer_profile,
        "location_continent": location_continent,
        "location_country": location_country,
        "location_city": location_city,
        "captured_year": captured_year,
        "captured_month": captured_month,
        "captured_season": captured_season,
        "designer": designer,
        "color_palette": color_palette,
        "trend_notes": trend_notes,
    }

    records = repository.search_records(query=q, filters=filters)

    return templates.TemplateResponse(
        "index.html",
        {
            "request": request,
            "records": records,
            "filters": repository.dynamic_filters(),
            "selected": filters,
            "query": q,
        },
    )


@app.post("/upload")
async def upload_image(
    image: UploadFile = File(...),
    designer: str = Form(default=""),
    location_continent: str = Form(default=""),
    location_country: str = Form(default=""),
    location_city: str = Form(default=""),
    captured_year: str = Form(default=""),
    captured_month: str = Form(default=""),
    captured_season: str = Form(default=""),
    annotation_tags: str = Form(default=""),
    annotation_notes: str = Form(default=""),
):
    original_name = Path(image.filename or "upload.jpg")
    suffix = original_name.suffix or ".jpg"
    stem = "_".join(part for part in original_name.stem.lower().split()) or "upload"
    stored_name = f"{stem}_{uuid4().hex}{suffix}"
    stored_path = UPLOAD_DIR / stored_name

    with stored_path.open("wb") as buffer:
        shutil.copyfileobj(image.file, buffer)

    classifier = get_classifier()
    result = classifier.classify(str(stored_path))

    # Override non-visual metadata from form input.
    # This avoids hallucinated contextual fields from the model.
    if _normalize_text(designer):
        result.attributes.designer = _normalize_text(designer)

    if _normalize_text(location_continent):
        result.attributes.location_continent = _normalize_text(location_continent)

    if _normalize_text(location_country):
        result.attributes.location_country = _normalize_text(location_country)

    if _normalize_text(location_city):
        result.attributes.location_city = _normalize_text(location_city)

    if _normalize_text(captured_season):
        result.attributes.captured_season = _normalize_text(captured_season)

    if _normalize_text(captured_year):
        result.attributes.captured_year = _safe_int(captured_year, result.attributes.captured_year)

    if _normalize_text(captured_month):
        result.attributes.captured_month = _safe_int(captured_month, result.attributes.captured_month)

    annotations = DesignerAnnotation(
        tags=[tag.strip() for tag in annotation_tags.split(",") if tag.strip()],
        notes=_normalize_text(annotation_notes),
    )

    db.insert_image(
        filename=image.filename or stored_name,
        stored_path=str(stored_path),
        description=result.description,
        attributes=result.attributes.model_dump(),
        annotations=annotations.model_dump(),
    )
    return RedirectResponse(url="/", status_code=303)


@app.get("/api/images")
def api_images(
    q: str = "",
    garment_type: str = "",
    style: str = "",
    material: str = "",
    pattern: str = "",
    occasion: str = "",
    consumer_profile: str = "",
    location_continent: str = "",
    location_country: str = "",
    location_city: str = "",
    captured_year: str = "",
    captured_month: str = "",
    captured_season: str = "",
    designer: str = "",
    color_palette: str = "",
    trend_notes: str = "",
):
    filters = {
        "garment_type": garment_type,
        "style": style,
        "material": material,
        "pattern": pattern,
        "occasion": occasion,
        "consumer_profile": consumer_profile,
        "location_continent": location_continent,
        "location_country": location_country,
        "location_city": location_city,
        "captured_year": captured_year,
        "captured_month": captured_month,
        "captured_season": captured_season,
        "designer": designer,
        "color_palette": color_palette,
        "trend_notes": trend_notes,
    }

    records = repository.search_records(query=q, filters=filters)

    return JSONResponse(
        {
            "count": len(records),
            "items": [record.model_dump() for record in records],
            "available_filters": repository.dynamic_filters(),
        }
    )


@app.post("/api/images/{image_id}/annotations")
def save_annotations(image_id: int, payload: DesignerAnnotation):
    record = repository.get_record(image_id)
    if not record:
        raise HTTPException(status_code=404, detail="Image not found")

    db.update_annotation(image_id, payload.model_dump())
    return {"status": "ok", "image_id": image_id}