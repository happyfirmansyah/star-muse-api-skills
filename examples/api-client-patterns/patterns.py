"""Small dependency-free API client patterns."""
import hashlib, hmac, time, urllib.parse

def auth_headers(api_key: str) -> dict:
    return {"Authorization": f"Bearer {api_key}"}

def with_query_key(url: str, api_key: str, param: str = "api_key") -> str:
    parts = urllib.parse.urlsplit(url)
    query = urllib.parse.parse_qsl(parts.query) + [(param, api_key)]
    return urllib.parse.urlunsplit(parts._replace(query=urllib.parse.urlencode(query)))

def retry_delay(attempt: int, retry_after: str | None = None) -> float:
    if retry_after:
        try:
            return min(float(retry_after), 60.0)
        except ValueError:
            pass
    return min(2 ** attempt, 30.0)

def paginate(fetch_page, max_pages: int = 100):
    cursor = None
    for _ in range(max_pages):
        page = fetch_page(cursor)
        yield from page.get("items", [])
        cursor = page.get("next_cursor")
        if not cursor:
            return

def verify_webhook(secret: bytes, body: bytes, signature: str) -> bool:
    expected = hmac.new(secret, body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature.removeprefix("sha256="))
