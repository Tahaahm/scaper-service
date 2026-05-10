"""
Amazon product parser.
Extracts: name, price, currency, images, description, brand, variants, rating, review_count, availability, asin.
"""
from bs4 import BeautifulSoup
import json
import re
from app.utils.helpers import clean_text, clean_price, detect_currency


def parse_amazon(soup: BeautifulSoup) -> dict:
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
        "asin": None,
        "attributes": {},
        "source": "amazon",
    }

    # ── NAME ──────────────────────────────────────────────────────────────────
    for tag, attrs in [
        ("span", {"id": "productTitle"}),
        ("span", {"id": "title"}),
        ("h1", {"id": re.compile(r"title", re.I)}),
        ("span", {"class": re.compile(r"product-title", re.I)}),
    ]:
        el = soup.find(tag, attrs)
        if el:
            r["name"] = clean_text(el.get_text())
            break

    # ── PRICE ─────────────────────────────────────────────────────────────────
    # Method 1: whole + fraction
    pw = soup.select_one("span.a-price-whole")
    pf = soup.select_one("span.a-price-fraction")
    if pw:
        whole = re.sub(r"[^\d]", "", pw.get_text())
        frac = re.sub(r"[^\d]", "", pf.get_text()) if pf else "00"
        r["price"] = f"{whole}.{frac}"
    else:
        # Method 2: various price selectors
        for sel in [
            "span.priceToPay span.a-offscreen",
            "span.apexPriceToPay span.a-offscreen",
            "#corePriceDisplay_desktop_feature_div span.a-offscreen",
            "#corePrice_feature_div span.a-offscreen",
            "#apex_offerDisplay_desktop span.a-offscreen",
            "span[data-a-color='price'] span.a-offscreen",
            ".a-price .a-offscreen",
            "#priceblock_ourprice",
            "#priceblock_dealprice",
            "#priceblock_saleprice",
            "span#price_inside_buybox",
            "#buyNewSection span.a-color-price",
            ".a-color-price",
            "span.a-offscreen",
        ]:
            el = soup.select_one(sel)
            if el:
                raw = clean_text(el.get_text())
                if any(c.isdigit() for c in raw):
                    r["price"] = clean_price(raw)
                    if not r["currency"]:
                        r["currency"] = detect_currency(raw)
                    break

    # Original / was-price
    for sel in [
        "span.a-price.a-text-price span.a-offscreen",
        "#listPrice",
        "span.basisPrice span.a-offscreen",
    ]:
        el = soup.select_one(sel)
        if el:
            raw = clean_text(el.get_text())
            if any(c.isdigit() for c in raw):
                r["original_price"] = clean_price(raw)
                break

    # ── CURRENCY ──────────────────────────────────────────────────────────────
    if not r["currency"]:
        sym_el = soup.select_one("span.a-price-symbol")
        if sym_el:
            sym = sym_el.get_text().strip()
            r["currency"] = {"$": "USD", "€": "EUR", "£": "GBP"}.get(sym, sym)
    if not r["currency"]:
        # Scan price-adjacent text
        for sel in ["span.a-offscreen", "#priceblock_ourprice", ".a-color-price"]:
            el = soup.select_one(sel)
            if el:
                r["currency"] = detect_currency(el.get_text())
                if r["currency"]:
                    break

    # ── IMAGES ────────────────────────────────────────────────────────────────
    # Method 1: colorImages JSON in inline scripts
    for script in soup.find_all("script", type="text/javascript"):
        if not script.string:
            continue
        for pattern in [
            r"'colorImages'\s*:\s*\{.*?'initial'\s*:\s*(\[.*?\])\s*\}",
            r'"colorImages"\s*:\s*\{.*?"initial"\s*:\s*(\[.*?\])\s*\}',
        ]:
            m = re.search(pattern, script.string, re.S)
            if m:
                try:
                    imgs = json.loads(m.group(1))
                    for img in imgs:
                        src = img.get("hiRes") or img.get("large") or img.get("main")
                        if src and src not in r["images"]:
                            r["images"].append(src)
                    if r["images"]:
                        break
                except Exception:
                    pass
        if r["images"]:
            break

    # Method 2: ImageBlockATF / data-a-dynamic-image
    if not r["images"]:
        for selector in ["#landingImage", "#imgBlkFront", "#ebooksImgBlkFront", "img#main-image"]:
            img_el = soup.select_one(selector)
            if img_el:
                dynamic = img_el.get("data-a-dynamic-image")
                if dynamic:
                    try:
                        img_map = json.loads(dynamic)
                        best = max(img_map.items(), key=lambda x: x[1][0] * x[1][1])
                        r["images"] = [best[0]]
                    except Exception:
                        pass
                if not r["images"]:
                    src = img_el.get("data-old-hires") or img_el.get("src")
                    if src:
                        r["images"] = [src]
                break

    # Method 3: imgTagWrapperId
    if not r["images"]:
        block = soup.find("div", id="imgTagWrapperId")
        if block:
            img = block.find("img")
            if img:
                src = img.get("data-old-hires") or img.get("data-src") or img.get("src")
                if src:
                    r["images"] = [src]

    # Method 4: thumbnail strip (upscale URLs)
    if not r["images"]:
        seen = set()
        for img in soup.select("#altImages img, .imageThumbnail img"):
            src = img.get("src", "")
            # Strip sizing params to get full-res URL
            src = re.sub(r"\._[A-Z]{2}\d+_\.", ".", src)
            src = re.sub(r"\._[^.]+\.", ".", src)
            if src and src not in seen and src.startswith("http"):
                seen.add(src)
                r["images"].append(src)

    # ── BRAND ─────────────────────────────────────────────────────────────────
    for sel in [
        "#bylineInfo",
        "a#bylineInfo",
        "#brand",
        "span#brand",
        "tr.po-brand td.a-span9 span",
        "#productOverview_feature_div tr.po-brand span.a-size-base",
        "#productDetails_techSpec_section_1 tr th:contains('Brand') + td",
    ]:
        el = soup.select_one(sel)
        if el:
            text = re.sub(r"(Brand:|Visit the|Store|by\s)", "", clean_text(el.get_text()), flags=re.I).strip()
            if text:
                r["brand"] = text
                break

    # Fallback: product details tables
    if not r["brand"]:
        for row in soup.select(
            "table.prodDetTable tr, "
            "#productDetails_techSpec_section_1 tr, "
            "#productDetails_detailBullets_sections1 tr, "
            "#detailBulletsWrapper_feature_div li"
        ):
            label_el = row.find(["th", "span"])
            value_el = row.find(["td", "span"])
            if label_el and value_el:
                label = clean_text(label_el.get_text()).lower()
                if "brand" in label:
                    r["brand"] = clean_text(value_el.get_text())
                    break

    # ── DESCRIPTION ───────────────────────────────────────────────────────────
    # Full product description
    for sel in ["#productDescription", "#productDescription_feature_div"]:
        el = soup.select_one(sel)
        if el:
            text = clean_text(el.get_text())
            if len(text) > 20:
                r["description"] = text[:1000]
                break

    # Feature bullets as description fallback
    if not r["description"]:
        bullets = soup.select(
            "#feature-bullets ul li span.a-list-item, "
            "#featurebullets_feature_div li span.a-list-item"
        )
        texts = [clean_text(b.get_text()) for b in bullets if len(clean_text(b.get_text())) > 5]
        if texts:
            r["description"] = " | ".join(texts[:6])

    # A+ content fallback
    if not r["description"]:
        for sel in ["#aplus", "#aplus_feature_div", "#aplusProductDescription_feature_div"]:
            el = soup.select_one(sel)
            if el:
                text = clean_text(el.get_text())
                if len(text) > 20:
                    r["description"] = text[:1000]
                    break

    # ── RATING ────────────────────────────────────────────────────────────────
    rating_el = soup.select_one(
        "span[data-hook='rating-out-of-text'], "
        "span.a-icon-alt, "
        "#acrPopover span.a-icon-alt"
    )
    if rating_el:
        m = re.search(r"(\d+(\.\d+)?)", rating_el.get_text())
        if m:
            r["rating"] = m.group(1)

    review_el = soup.select_one(
        "#acrCustomerReviewText, "
        "span[data-hook='total-review-count']"
    )
    if review_el:
        m = re.search(r"[\d,]+", review_el.get_text().replace(",", ""))
        if m:
            r["review_count"] = int(m.group(0).replace(",", ""))

    # ── AVAILABILITY ──────────────────────────────────────────────────────────
    avail_el = soup.select_one(
        "#availability span, "
        "#outOfStock span, "
        "span.qa-availability-message"
    )
    if avail_el:
        r["availability"] = clean_text(avail_el.get_text())

    # ── ASIN ──────────────────────────────────────────────────────────────────
    asin_input = soup.find("input", {"name": "ASIN"}) or soup.find("input", {"id": "ASIN"})
    if asin_input:
        r["asin"] = asin_input.get("value")
    if not r["asin"]:
        # Try detail bullets
        for li in soup.select("#detailBulletsWrapper_feature_div li, #productDetails_detailBullets_sections1 tr"):
            text = clean_text(li.get_text())
            if "ASIN" in text:
                m = re.search(r"ASIN[:\s]+([A-Z0-9]{10})", text)
                if m:
                    r["asin"] = m.group(1)
                    break

    # ── PRODUCT ATTRIBUTES (tech specs table) ─────────────────────────────────
    for row in soup.select(
        "#productDetails_techSpec_section_1 tr, "
        "#productDetails_detailBullets_sections1 tr, "
        "table.prodDetTable tr"
    ):
        th = row.find("th")
        td = row.find("td")
        if th and td:
            key = clean_text(th.get_text())
            val = clean_text(td.get_text())
            if key and val:
                r["attributes"][key] = val

    # ── VARIANTS ──────────────────────────────────────────────────────────────
    # Color / size twister
    for btn in soup.select(
        "#variation_color_name li, "
        "#variation_size_name li, "
        "#variation_style_name li, "
        ".a-button-text.a-declarative"
    ):
        label = clean_text(btn.get_text())
        if label and label not in r["variants"]:
            r["variants"].append(label)

    return r
