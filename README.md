# Product Extractor API

Standalone FastAPI service that scrapes product data from e-commerce sites using Playwright (headless Chromium) and BeautifulSoup.

---

## Project Structure

```
product-extractor-api/
├── main.py                        ← FastAPI app entry point
├── requirements.txt
├── .env.example
└── app/
    ├── parsers/
    │   ├── __init__.py            ← Parser registry (add new brands here)
    │   ├── _template.py           ← Copy this to add a new brand
    │   ├── amazon.py
    │   ├── ebay.py
    │   └── zara.py
    ├── routes/
    │   └── extract.py             ← API endpoints
    ├── services/
    │   ├── fetcher.py             ← Playwright page fetcher
    │   └── parser.py             ← Site detection + parser dispatch
    └── utils/
        └── helpers.py             ← clean_text, clean_price, detect_currency
```

---

## Setup

```bash
# 1. Create virtual environment
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Install Playwright browser
playwright install chromium

# 4. Copy env file
cp .env.example .env

# 5. Run the server
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

---

## API Endpoints

### `POST /api/extract` — Extract a single product

**Request:**
```json
{ "url": "https://www.amazon.com/dp/B09XXXXX" }
```

**Response:**
```json
{
  "success": true,
  "url": "https://www.amazon.com/dp/...",
  "site": "amazon",
  "data": {
    "name": "Product Name",
    "price": "29.99",
    "original_price": "39.99",
    "currency": "USD",
    "images": ["https://..."],
    "description": "...",
    "brand": "BrandName",
    "variants": ["S", "M", "L"],
    "rating": "4.5",
    "review_count": 1234,
    "availability": "In Stock",
    "asin": "B09XXXXX",
    "attributes": { "Color": "Black", "Weight": "1.2 lbs" },
    "source": "amazon",
    "url": "..."
  }
}
```

---

### `POST /api/extract/batch` — Extract up to 10 products

**Request:**
```json
{
  "urls": [
    "https://www.amazon.com/dp/B09XXXXX",
    "https://www.ebay.com/itm/123456789"
  ]
}
```

**Response:** Array of the same response shape as single extract.

---

### `GET /api/supported` — List supported sites

**Response:**
```json
{
  "supported": ["amazon", "ebay", "zara"],
  "count": 3,
  "note": "To add a new site, create app/parsers/<site>.py and register it in app/parsers/__init__.py"
}
```

### `GET /health` — Health check
### `GET /docs` — Swagger UI (auto-generated)

---

## Adding a New Brand (3 steps)

### Step 1 — Create the parser file

```bash
cp app/parsers/_template.py app/parsers/noon.py
```

Edit `app/parsers/noon.py`:
- Rename the function to `parse_noon`
- Replace each `TODO` selector with the real CSS selector from DevTools
- Update `"source": "noon"`

### Step 2 — Register it

Open `app/parsers/__init__.py` and add two lines:

```python
from app.parsers.noon import parse_noon

PARSER_MAP: dict = {
    "amazon": parse_amazon,
    "ebay": parse_ebay,
    "zara": parse_zara,
    "noon": parse_noon,          # ← add this
}
```

### Step 3 — Done ✓

Restart the server. `GET /api/supported` will now include `"noon"`.

---

## Data Extracted Per Site

| Field           | Amazon | eBay | Zara |
|-----------------|--------|------|------|
| name            | ✓      | ✓    | ✓    |
| price           | ✓      | ✓    | ✓    |
| original_price  | ✓      | ✓    | ✓    |
| currency        | ✓      | ✓    | ✓    |
| images          | ✓      | ✓    | ✓    |
| description     | ✓      | ✓    | ✓    |
| brand           | ✓      | ✓    | —    |
| variants        | ✓      | ✓    | ✓    |
| rating          | ✓      | ✓    | —    |
| review_count    | ✓      | ✓    | —    |
| availability    | ✓      | ✓    | ✓    |
| attributes      | ✓      | ✓    | ✓    |
| asin/item_id    | ✓      | ✓    | —    |
| sku             | —      | —    | ✓    |
| condition       | —      | ✓    | —    |
| seller          | —      | ✓    | —    |
| care            | —      | —    | ✓    |
