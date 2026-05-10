import re


def clean_text(text: str) -> str:
    """Strip and normalize all whitespace."""
    if not text:
        return ""
    return re.sub(r"\s+", " ", text).strip()


def clean_price(text: str) -> str | None:
    """
    Extract a clean decimal price string from raw text.
    Handles: '$12.99', 'AED 1,299.00', '12,99 €', 'USD 45.00', etc.
    Returns string like '12.99' or None if nothing found.
    """
    if not text:
        return None
    t = text.strip()
    # Remove known currency words/symbols to isolate the number
    t = re.sub(r"(USD|EUR|GBP|AED|SAR|KWD|OMR|BHD|EGP|د\.إ|ر\.س|£|\$|€)", "", t, flags=re.I)
    t = t.strip()
    # European decimal: e.g. "12,99" (no thousands separator)
    if re.match(r"^\d{1,3},\d{2}$", t):
        return t.replace(",", ".")
    # Thousands separator with decimal: "1,299.00"
    t = t.replace(",", "")
    match = re.search(r"\d+(\.\d+)?", t)
    return match.group(0) if match else None


def detect_currency(text: str) -> str | None:
    """Detect ISO currency code from raw price text."""
    t = text.upper()
    if "AED" in t or "د.إ" in t or "دإ" in t:
        return "AED"
    if "SAR" in t or "ر.س" in t:
        return "SAR"
    if "GBP" in t or "£" in t:
        return "GBP"
    if "EUR" in t or "€" in t:
        return "EUR"
    if "USD" in t or "$" in t:
        return "USD"
    if "EGP" in t:
        return "EGP"
    if "KWD" in t:
        return "KWD"
    return None
