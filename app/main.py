from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.db.database import Base, engine, ensure_schema
from app.models import models  # noqa: F401 - registers all SQLAlchemy models
from app.routers import products, categories, carts, users, auth, accounts, orders
from app.routers import product_image, reviews, seller

BASE_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIR = BASE_DIR / "frontend"

app = FastAPI(
    description="NovaCart marketplace API — buyer/seller accounts, products, carts, orders and email notifications.",
    title="NovaCart Marketplace API",
    version="2.0.0",
    swagger_ui_parameters={"syntaxHighlight.theme": "monokai", "filter": True, "tryItOutEnabled": True},
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:8000", "http://localhost:8000", "http://127.0.0.1:5173", "http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")


@app.on_event("startup")
def startup():
    ensure_schema()
    Base.metadata.create_all(bind=engine)


app.include_router(products.router)
app.include_router(categories.router)
app.include_router(carts.router)
app.include_router(orders.router)
app.include_router(users.router)
app.include_router(accounts.router)
app.include_router(auth.router)
app.include_router(product_image.router)
app.include_router(reviews.router)
app.include_router(seller.router)


@app.get("/", include_in_schema=False)
def frontend_home():
    return FileResponse(FRONTEND_DIR / "index.html")
