"""
NovaCart product-image upload endpoint.

Add this router to the FastAPI application and include it before the
dynamic /products/{product_id} route if you place it in products.py.

The endpoint stores uploaded files under:
    frontend/uploads/products/

The returned URL is:
    /static/uploads/products/<filename>

Authentication is required and only sellers may upload images.
"""

from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status

from app.core.security import get_current_user

router = APIRouter(prefix="/products", tags=["Product Images"])

BASE_DIR = Path(__file__).resolve().parents[2]
UPLOAD_DIR = BASE_DIR / "frontend" / "uploads" / "products"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

ALLOWED_TYPES = {
    "image/jpeg": ".jpg",
    "image/png": ".png",
    "image/webp": ".webp",
    "image/gif": ".gif",
}

MAX_SIZE = 5 * 1024 * 1024


@router.post("/upload-image", status_code=status.HTTP_201_CREATED)
async def upload_product_image(
    file: UploadFile = File(...),
    current_user=Depends(get_current_user),
):
    role = getattr(current_user, "role", None)

    if role != "seller":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only sellers can upload product images.",
        )

    if file.content_type not in ALLOWED_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only JPG, PNG, WEBP and GIF images are allowed.",
        )

    content = await file.read()

    if not content:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The uploaded image is empty.",
        )

    if len(content) > MAX_SIZE:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="Image must be smaller than 5 MB.",
        )

    extension = ALLOWED_TYPES[file.content_type]
    filename = f"{uuid4().hex}{extension}"

    destination = UPLOAD_DIR / filename
    destination.write_bytes(content)

    return {
        "url": f"/static/uploads/products/{filename}",
        "image_url": f"/static/uploads/products/{filename}",
        "filename": filename,
    }
