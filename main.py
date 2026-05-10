"""
Product Extractor API
─────────────────────
Standalone FastAPI service for scraping product data from e-commerce sites.

Docs:    http://localhost:8000/docs
Redoc:   http://localhost:8000/redoc
Health:  http://localhost:8000/health
"""
import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

from app.routes.extract import router

load_dotenv()

app = FastAPI(
    title="Product Extractor API",
    description=(
        "Scrapes product data (name, price, images, brand, description, variants, etc.) "
        "from Amazon, eBay, Zara, and other supported e-commerce sites."
    ),
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)


@app.get("/health", tags=["system"])
async def health() -> dict:
    return {"status": "ok", "service": "product-extractor-api", "version": "1.0.0"}


@app.get("/", tags=["system"])
async def root() -> dict:
    return {
        "message": "Product Extractor API",
        "docs": "/docs",
        "health": "/health",
        "endpoints": {
            "extract_single": "POST /api/extract",
            "extract_batch": "POST /api/extract/batch",
            "supported_sites": "GET /api/supported",
        },
    }
