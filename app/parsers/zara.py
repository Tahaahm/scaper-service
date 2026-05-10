"""
Zara product parser.
Extracts: name, price, currency, images, description, brand, variants (sizes/colors),
          availability, sku, attributes, care instructions.
"""
from bs4 import BeautifulSoup
import json
import re
from app.utils.helpers import clean_text, clean_price, detect_currency


def parse_zara(soup: BeautifulSoup) -> dict:
    r = {
        "name": None,
        "price": None,
        "original_price": None,
        "currency": None,
        "images": [],
        "description": None,
        "brand": "Zara",
        "variants": [],
        "availability": None,
        "sku": None,
        "attributes": {},
        "care": [],
        "source": "zara",
    }

    # ── NAME ──────────────────────────────────────────────────────────────────
    for sel in [
        "h1.product-detail-info__header-name",
        "h1[class*='product-detail-info__header-name']",
        "h1.product-name",
        "[data-qa-id='product-name']",
        "h1",
    ]:
        el = soup.select_one(sel)
        if el:
            r["name"] = clean_text(el.get_text())
            break

    # ── PRICE ─────────────────────────────────────────────────────────────────
    for sel in [
        "span.price__amount-current",
        "span.price__amount",
        "[data-qa-id='price'] span",
        "span.product-price",
        ".price-current",
    ]:
        el = soup.select_one(sel)
        if el:
            raw = clean_text(el.get_text())
            if any(c.isdigit() for c in raw):
                r["price"] = clean_price(raw)
                r["currency"] = detect_currency(raw)
                break

    # Original price
    for sel in [
        "span.price__amount-original",
        "span.price__amount--old",
        "[data-qa-id='price-old'] span",
        ".price-old",
    ]:
        el = soup.select_one(sel)
        if el:
            raw = clean_text(el.get_text())
            if any(c.isdigit() for c in raw):
                r["original_price"] = clean_price(raw)
                break

    # ── IMAGES ────────────────────────────────────────────────────────────────
    seen = set()
    # JSON-LD structured data (most reliable for Zara)
    for script in soup.find_all("script", type="application/ld+json"):
        try:
            data = json.loads(script.string or "")
            if isinstance(data, dict):
                items = data.get("image") or []
                if isinstance(items, str):
                    items = [items]
                for src in items:
                    if src and src not in seen:
                        seen.add(src)
                        r["images"].append(src)
        except Exception:
            pass

    # srcset / data-src images
    if not r["images"]:
        for img in soup.select(
            "img.media-image__image, "
            "img[class*='media-image'], "
            "picture source, "
            "img.product-media-image"
        ):
            srcset = img.get("srcset") or img.get("data-srcset") or ""
            # Pick largest from srcset
            if srcset:
                parts = [p.strip().split(" ")[0] for p in srcset.split(",") if p.strip()]
                if parts:
                    src = parts[-1]  # Last entry typically highest res
                    if src and src not in seen:
                        seen.add(src)
                        r["images"].append(src)
                    continue
            src = img.get("src") or img.get("data-src") or ""
            if src and src.startswith("http") and src not in seen:
                seen.add(src)
                r["images"].append(src)
        r["images"] = r["images"][:12]

    # ── DESCRIPTION ───────────────────────────────────────────────────────────
    for sel in [
        "div.product-detail-info__description",
        "div[class*='product-detail-info__description']",
        "[data-qa-id='product-description']",
        "div.product-description",
        "section.product-detail-description p",
    ]:
        el = soup.select_one(sel)
        if el:
            text = clean_text(el.get_text())
            if len(text) > 10:
                r["description"] = text[:800]
                break

    # ── VARIANTS — SIZES ──────────────────────────────────────────────────────
    for btn in soup.select(
        "ul.size-selector__size-options li button, "
        "div.size-selector__size-option button, "
        "[data-qa-id='size-selector'] li, "
        "button[data-qa-id*='size']"
    ):
        label = clean_text(btn.get_text())
        avail = "disabled" not in (btn.get("class") or []) and not btn.get("disabled")
        if label:
            r["variants"].append({"type": "size", "value": label, "available": avail})

    # ── VARIANTS — COLORS ─────────────────────────────────────────────────────
    for item in soup.select(
        "ul.product-detail-info__color-selector li, "
        "[data-qa-id='color-selector'] li, "
        "li[class*='color-selector__item']"
    ):
        label = item.get("aria-label") or clean_text(item.get_text())
        if label:
            r["variants"].append({"type": "color", "value": clean_text(label)})

    # ── AVAILABILITY ──────────────────────────────────────────────────────────
    avail_el = soup.select_one(
        "[data-qa-id='product-availability'], "
        "span.product-detail-info__availability, "
        "p.out-of-stock-message"
    )
    if avail_el:
        r["availability"] = clean_text(avail_el.get_text())

    # ── SKU / REFERENCE ───────────────────────────────────────────────────────
    sku_el = soup.select_one(
        "[data-qa-id='product-reference'], "
        "span.product-detail-info__reference, "
        "p.product-sku"
    )
    if sku_el:
        text = clean_text(sku_el.get_text())
        m = re.search(r"[\w\-]{5,}", text)
        if m:
            r["sku"] = m.group(0)

    # ── CARE INSTRUCTIONS ─────────────────────────────────────────────────────
    for icon in soup.select(
        "ul.product-detail-info__care-list li, "
        "[data-qa-id='care-instructions'] li"
    ):
        label = icon.get("aria-label") or clean_text(icon.get_text())
        if label:
            r["care"].append(clean_text(label))

    # ── ATTRIBUTES (composition / fabric) ─────────────────────────────────────
    for row in soup.select(
        "ul.product-detail-info__composition li, "
        "[data-qa-id='composition'] li, "
        "div.product-detail-info__composition p"
    ):
        text = clean_text(row.get_text())
        if text:
            r["attributes"]["composition"] = r["attributes"].get("composition", "") + " " + text

    if "composition" in r["attributes"]:
        r["attributes"]["composition"] = r["attributes"]["composition"].strip()

    return r
