from __future__ import annotations

import shutil
from pathlib import Path
from typing import Optional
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

app = FastAPI(title="Fashion Inspiration App")
app.mount("/static", StaticFiles(directory="app/static"), name="static")
app.mount("/uploads", StaticFiles(directory=str(UPLOAD_DIR)), name="uploads")
templates = Jinja2Templates(directory="app/templates")


@app.on_event("startup")
def startup_event() -> None:
    db.init_db()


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
    if designer:
        result.attributes.designer = designer

    annotations = DesignerAnnotation(
        tags=[tag.strip() for tag in annotation_tags.split(",") if tag.strip()],
        notes=annotation_notes,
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
