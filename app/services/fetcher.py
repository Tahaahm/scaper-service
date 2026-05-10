import httpx

_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/122.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Encoding": "gzip, deflate, br",
    "Connection": "keep-alive",
    "Upgrade-Insecure-Requests": "1",
    "Sec-Fetch-Dest": "document",
    "Sec-Fetch-Mode": "navigate",
    "Sec-Fetch-Site": "none",
    "Sec-Fetch-User": "?1",
    "Cache-Control": "max-age=0",
}


async def fetch_page(url: str, timeout: int = 30) -> str:
    async with httpx.AsyncClient(
        headers=_HEADERS,
        follow_redirects=True,
        timeout=timeout,
    ) as client:
        try:
            response = await client.get(url)
            if response.status_code == 403:
                raise RuntimeError(
                    "HTTP 403 — site is blocking the request. "
                    "Run 'python -m playwright install chromium' for full browser support."
                )
            if response.status_code >= 400:
                raise RuntimeError(f"HTTP {response.status_code} for: {url}")
            html = response.text
            if not html or len(html) < 500:
                raise RuntimeError(f"Empty response ({len(html)} bytes).")
            return html
        except httpx.TimeoutException:
            raise RuntimeError(f"Timed out after {timeout}s for: {url}")
        except RuntimeError:
            raise
        except Exception as e:
            raise RuntimeError(f"Failed to fetch: {type(e).__name__}: {e}") from e