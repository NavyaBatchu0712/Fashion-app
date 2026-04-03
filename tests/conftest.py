from __future__ import annotations

import io
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from app.main import app
from app import db


@pytest.fixture(autouse=True)
def clean_db():
    db.init_db()
    db_path = Path("app/data/app.db")
    if db_path.exists():
        db_path.unlink()
    db.init_db()
    uploads = Path("app/data/uploads")
    uploads.mkdir(parents=True, exist_ok=True)
    for file in uploads.iterdir():
        if file.is_file():
            file.unlink()
    yield


@pytest.fixture()
def client():
    return TestClient(app)


@pytest.fixture()
def sample_image_bytes() -> bytes:
    image = Image.new("RGB", (64, 64), color=(255, 255, 255))
    buf = io.BytesIO()
    image.save(buf, format="JPEG")
    return buf.getvalue()
