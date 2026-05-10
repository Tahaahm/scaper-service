"""
eBay product parser.
Extracts: name, price, currency, images, description, brand, variants,
          rating, review_count, availability, item_id, condition, attributes, seller.
"""
from bs4 import BeautifulSoup
import re
from app.utils.helpers import clean_text, clean_price, detect_currency


def parse_ebay(soup: BeautifulSoup) -> dict:
    r = {
        "name": None,
        "price": None,
        "original_price": None,
        "currency": None,
        "images": [],
        "description": None,
        "brand": None,
        "variants": [],
        "rating": None,
        "review_count": None,
        "availability": None,
        "item_id": None,
        "condition": None,
        "attributes": {},
        "seller": None,
        "source": "ebay",
    }

    # ── NAME ──────────────────────────────────────────────────────────────────
    for sel in [
        "h1.x-item-title__mainTitle span.ux-textspans--BOLD",
        "h1.x-item-title__mainTitle",
        "h1[itemprop='name']",
        ".it-ttl",
    ]:
        el = soup.select_one(sel)
        if el:
            r["name"] = clean_text(el.get_text())
            break

    # ── PRICE ─────────────────────────────────────────────────────────────────
    for sel in [
        "div.x-price-primary span.ux-textspans",
        "span.x-price-primary",
        "[itemprop='price']",
        "#prcIsum",
        "#mm-saleDscPrc",
        "span.mainprice",
        ".vi-price span",
    ]:
        el = soup.select_one(sel)
        if el:
            raw = clean_text(el.get_text())
            if any(c.isdigit() for c in raw):
                r["price"] = clean_price(raw)
                r["currency"] = detect_currency(raw)
                break

    # Was / strike-through price
    for sel in [
        "span.x-additional-info span.ux-textspans--STRIKETHROUGH",
        "span[id='orgPrc']",
        ".vi-originalPrice span",
    ]:
        el = soup.select_one(sel)
        if el:
            raw = clean_text(el.get_text())
            if any(c.isdigit() for c in raw):
                r["original_price"] = clean_price(raw)
                break

    # ── IMAGES ────────────────────────────────────────────────────────────────
    seen = set()
    # Main carousel
    for img in soup.select(
        "div.ux-image-carousel-item img, "
        "div.vi-image-gallery__image img, "
        "#icImg, "
        "img[itemprop='image']"
    ):
        src = (
            img.get("data-zoom-src")
            or img.get("data-src")
            or img.get("src")
            or ""
        )
        # Upscale eBay thumbnail URLs: s-l[N] → s-l1600
        src = re.sub(r"s-l\d+(\.\w+)$", r"s-l1600\1", src)
        if src and src.startswith("http") and src not in seen:
            seen.add(src)
            r["images"].append(src)
        if len(r["images"]) >= 12:
            break

    # Thumbnail strip fallback
    if not r["images"]:
        for img in soup.select("ul.ux-image-filmstrip-carousel-item img"):
            src = img.get("src", "")
            src = re.sub(r"s-l\d+(\.\w+)$", r"s-l1600\1", src)
            if src and src.startswith("http") and src not in seen:
                seen.add(src)
                r["images"].append(src)

    # ── BRAND ─────────────────────────────────────────────────────────────────
    # Structured item specifics
    for row in soup.select("dl.ux-labels-values, div.ux-layout-section-evo__item"):
        label_el = row.select_one("dt span.ux-textspans, .ux-labels-values__labels span")
        value_el = row.select_one("dd span.ux-textspans, .ux-labels-values__values span")
        if label_el and value_el:
            label = clean_text(label_el.get_text()).lower()
            if label == "brand":
                r["brand"] = clean_text(value_el.get_text())
                break

    # ── CONDITION ─────────────────────────────────────────────────────────────
    for sel in [
        "span.ux-textspans[data-testid='ux-textspans']",
        ".x-item-condition-text span.ux-textspans",
        "#vi-itm-cond",
        "div.x-item-condition-value span",
    ]:
        el = soup.select_one(sel)
        if el:
            text = clean_text(el.get_text())
            if text and len(text) < 60:
                r["condition"] = text
                break

    # ── DESCRIPTION ───────────────────────────────────────────────────────────
    for sel in [
        "div#desc_div",
        "div.item-description-text",
        "div[data-testid='ux-layout-section-evo__item'] div.ux-expandable-textual-display-block",
        "#viTabs_0_is",
    ]:
        el = soup.select_one(sel)
        if el:
            text = clean_text(el.get_text())
            if len(text) > 20:
                r["description"] = text[:1000]
                break

    # ── RATING ────────────────────────────────────────────────────────────────
    rating_el = soup.select_one(
        "span[data-testid='x-star-rating'] span.ux-textspans, "
        ".reviews-star-rating span"
    )
    if rating_el:
        m = re.search(r"(\d+(\.\d+)?)", rating_el.get_text())
        if m:
            r["rating"] = m.group(1)

    review_el = soup.select_one(
        "span[data-testid='ux-summary-stats-section'] a, "
        "a.reviews-link span"
    )
    if review_el:
        m = re.search(r"[\d,]+", review_el.get_text())
        if m:
            r["review_count"] = int(m.group(0).replace(",", ""))

    # ── AVAILABILITY / QUANTITY ────────────────────────────────────────────────
    for sel in [
        "span.d-quantity__availability span.ux-textspans",
        "span.qtyTxt",
        "span[data-testid='x-quantity-available'] span",
        "#qtySubTxt span",
    ]:
        el = soup.select_one(sel)
        if el:
            r["availability"] = clean_text(el.get_text())
            break

    # ── ITEM ID ───────────────────────────────────────────────────────────────
    # Try meta tag
    meta = soup.find("meta", {"itemprop": "productID"})
    if meta:
        r["item_id"] = meta.get("content", "").replace("epid:", "").strip()
    if not r["item_id"]:
        m = re.search(r"/itm/(?:[^/]+/)?(\d{10,13})", soup.get("data-url", "") or "")
        if not m:
            canonical = soup.find("link", {"rel": "canonical"})
            if canonical:
                m = re.search(r"/itm/(?:[^/]+/)?(\d{10,13})", canonical.get("href", ""))
        if m:
            r["item_id"] = m.group(1)

    # ── SELLER ────────────────────────────────────────────────────────────────
    seller_el = soup.select_one(
        "span[data-testid='ux-seller-section__item'] a, "
        "a.mbg-nw, "
        "span.seller-persona a"
    )
    if seller_el:
        r["seller"] = clean_text(seller_el.get_text())

    # ── ITEM SPECIFICS (attributes) ────────────────────────────────────────────
    for row in soup.select("dl.ux-labels-values"):
        label_el = row.select_one("dt span.ux-textspans")
        value_el = row.select_one("dd span.ux-textspans")
        if label_el and value_el:
            key = clean_text(label_el.get_text())
            val = clean_text(value_el.get_text())
            if key and val:
                r["attributes"][key] = val

    # ── VARIANTS ──────────────────────────────────────────────────────────────
    for btn in soup.select(
        "div.x-msku__select-box option, "
        "div.ux-selector-section button span.ux-textspans, "
        ".listbox-with-tray option"
    ):
        label = clean_text(btn.get_text())
        if label and label not in r["variants"] and label.lower() not in ("select", "-- select --", ""):
            r["variants"].append(label)

    return r
