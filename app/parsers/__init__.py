"""
Parser registry.

HOW TO ADD A NEW BRAND
──────────────────────
1. Create  app/parsers/<brand>.py  with a function  parse_<brand>(soup) -> dict
2. Add one line here:  "<domain_keyword>": parse_<brand>

The domain keyword is matched against the URL hostname (lowercase).
Examples:  "amazon" matches amazon.com, amazon.co.uk, amazon.ae, etc.
           "noon"   matches noon.com
"""
from app.parsers.amazon import parse_amazon
from app.parsers.ebay import parse_ebay
from app.parsers.zara import parse_zara


# ─── ADD NEW PARSERS HERE ────────────────────────────────────────────────────
PARSER_MAP: dict = {
    "amazon": parse_amazon,
    "ebay": parse_ebay,
    "zara": parse_zara,
    # "noon": parse_noon,
    # "namshi": parse_namshi,
    # "aliexpress": parse_aliexpress,
}
# ─────────────────────────────────────────────────────────────────────────────

__all__ = ["PARSER_MAP"]
