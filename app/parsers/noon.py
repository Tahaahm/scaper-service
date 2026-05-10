"""
NEW BRAND parser template.
────────────────────────────────────────────────────────────────────
STEP 1 – Copy this file to:  app/parsers/<brand>.py
           Example:           app/parsers/noon.py

STEP 2 – Rename the function:  parse_<brand>(soup) -> dict
           Example:             parse_noon(soup) -> dict

STEP 3 – Fill in the CSS selectors for each field.
          Use your browser's DevTools (F12 → Inspector → right-click element → Copy selector)
          to find the right selectors for each field.

STEP 4 – Register the parser in app/parsers/__init__.py:
           from app.parsers.noon import parse_noon
           PARSER_MAP["noon"] = parse_noon

That's it — no other files need to change.
────────────────────────────────────────────────────────────────────
"""
from bs4 import BeautifulSoup
from app.utils.helpers import clean_text, clean_price, detect_currency


def parse_newbrand(soup: BeautifulSoup) -> dict:
    r = {
        "name": None,
        "price": None,
        "original_price": None,        # Strike-through / was-price (optional)
        "currency": None,
        "images": [],
        "description": None,
        "brand": None,
        "variants": [],                 # list of strings or dicts {"type":..,"value":..}
        "rating": None,                 # e.g. "4.5"
        "review_count": None,           # integer
        "availability": None,           # e.g. "In Stock"
        "attributes": {},               # key/value product specs
        "source": "newbrand",           # ← change to your brand name
    }

    # ── NAME ──────────────────────────────────────────────────────────────────
    # TODO: replace selector
    el = soup.select_one("h1.product-title")
    if el:
        r["name"] = clean_text(el.get_text())

    # ── PRICE ─────────────────────────────────────────────────────────────────
    # TODO: replace selector
    el = soup.select_one("span.product-price")
    if el:
        raw = clean_text(el.get_text())
        r["price"] = clean_price(raw)
        r["currency"] = detect_currency(raw)

    # Original / strike-through price (optional)
    # el = soup.select_one("span.was-price")
    # if el:
    #     r["original_price"] = clean_price(clean_text(el.get_text()))

    # ── IMAGES ────────────────────────────────────────────────────────────────
    # TODO: replace selector; use data-zoom-src / data-src / src
    seen = set()
    for img in soup.select("div.product-gallery img"):
        src = img.get("data-zoom-src") or img.get("data-src") or img.get("src") or ""
        if src and src.startswith("http") and src not in seen:
            seen.add(src)
            r["images"].append(src)

    # ── BRAND ─────────────────────────────────────────────────────────────────
    # TODO: replace selector
    el = soup.select_one("span.product-brand")
    if el:
        r["brand"] = clean_text(el.get_text())

    # ── DESCRIPTION ───────────────────────────────────────────────────────────
    # TODO: replace selector
    el = soup.select_one("div.product-description")
    if el:
        r["description"] = clean_text(el.get_text())[:1000]

    # ── VARIANTS ──────────────────────────────────────────────────────────────
    # TODO: replace selector
    for btn in soup.select("ul.size-options li button"):
        label = clean_text(btn.get_text())
        if label:
            r["variants"].append(label)

    # ── RATING ────────────────────────────────────────────────────────────────
    # TODO: replace selector
    # el = soup.select_one("span.rating-value")
    # if el:
    #     r["rating"] = clean_text(el.get_text())

    # ── AVAILABILITY ──────────────────────────────────────────────────────────
    # TODO: replace selector
    # el = soup.select_one("span.stock-status")
    # if el:
    #     r["availability"] = clean_text(el.get_text())

    # ── ATTRIBUTES ────────────────────────────────────────────────────────────
    # TODO: replace selector with table/list rows
    # for row in soup.select("table.specs tr"):
    #     th = row.find("th")
    #     td = row.find("td")
    #     if th and td:
    #         r["attributes"][clean_text(th.get_text())] = clean_text(td.get_text())

    return r
