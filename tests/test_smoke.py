import importlib.util, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]

def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

def test_telegram_url_without_network():
    mod = load("telegram_bot", ROOT / "examples/telegram-bot-api/telegram_bot.py")
    assert mod.build_url("123:abc", "getMe").endswith("/bot123:abc/getMe")

def test_patterns():
    mod = load("patterns", ROOT / "examples/api-client-patterns/patterns.py")
    assert mod.auth_headers("x")["Authorization"] == "Bearer x"
    assert "api_key=x" in mod.with_query_key("https://example.com/a", "x")
    assert mod.retry_delay(2) == 4
    assert list(mod.paginate(lambda c: {"items": [1], "next_cursor": None})) == [1]
    import hashlib, hmac
    sig = hmac.new(b"s", b"body", hashlib.sha256).hexdigest()
    assert mod.verify_webhook(b"s", b"body", sig)
