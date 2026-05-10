import asyncio
from fastapi import APIRouter
from pydantic import BaseModel, field_validator
from typing import Any
from app.services.fetcher import fetch_page
from app.services.parser import parse_product
from app.parsers import PARSER_MAP

router = APIRouter(prefix="/api", tags=["extraction"])


class ExtractRequest(BaseModel):
    url: str

    @field_validator("url")
    @classmethod
    def url_not_empty(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("url must not be empty")
        if not v.startswith(("http://", "https://")):
            raise ValueError("url must start with http:// or https://")
        return v.strip()


class BatchExtractRequest(BaseModel):
    urls: list[str]

    @field_validator("urls")
    @classmethod
    def check_urls(cls, v: list[str]) -> list[str]:
        if not v:
            raise ValueError("urls list must not be empty")
        if len(v) > 10:
            raise ValueError("Maximum 10 URLs per batch")
        return v


class ExtractResponse(BaseModel):
    success: bool
    url: str
    site: str | None = None
    data: dict[str, Any] | None = None
    error: str | None = None


async def _extract_one(url: str) -> ExtractResponse:
    try:
        html = await fetch_page(url)
        product = await parse_product(url, html)
        return ExtractResponse(success=True, url=url, site=product.get("site"), data=product)
    except Exception as e:
        error_msg = str(e) if str(e) else type(e).__name__
        return ExtractResponse(success=False, url=url, error=error_msg)


@router.post("/extract", response_model=ExtractResponse)
async def extract_single(body: ExtractRequest) -> ExtractResponse:
    return await _extract_one(body.url)


@router.post("/extract/batch", response_model=list[ExtractResponse])
async def extract_batch(body: BatchExtractRequest) -> list[ExtractResponse]:
    results = await asyncio.gather(*[_extract_one(url) for url in body.urls], return_exceptions=True)
    return [
        ExtractResponse(success=False, url=url, error=str(res)) if isinstance(res, Exception) else res
        for url, res in zip(body.urls, results)
    ]


@router.get("/supported")
async def supported_sites() -> dict:
    return {
        "supported": list(PARSER_MAP.keys()),
        "count": len(PARSER_MAP),
        "note": "To add a new site: create app/parsers/<site>.py and register in app/parsers/__init__.py",
    }