from urllib.parse import urlparse
from bs4 import BeautifulSoup
from app.parsers import PARSER_MAP


def _detect_site(url: str) -> str | None:
    try:
        parsed = urlparse(url)
        host = (parsed.hostname or parsed.netloc or "").lower()
        if host.startswith("www."):
            host = host[4:]
    except Exception:
        return None

    for key in PARSER_MAP:
        if host == key or host.startswith(key + ".") or ("." + key + ".") in host:
            return key
    return None


async def parse_product(url: str, html: str) -> dict:
    site = _detect_site(url)
    if site is None:
        hostname = urlparse(url).hostname or url
        supported = list(PARSER_MAP.keys())
        raise ValueError(
            f"Unsupported site '{hostname}'. Supported: {supported}. "
            f"To add a new site see app/parsers/__init__.py"
        )
    try:
        soup = BeautifulSoup(html, "lxml")
        result = PARSER_MAP[site](soup)
        result["url"] = url
        result["site"] = site
        return result
    except Exception as e:
        raise RuntimeError(f"Parser '{site}' failed — {type(e).__name__}: {e}") from e