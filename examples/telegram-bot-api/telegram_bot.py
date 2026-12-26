#!/usr/bin/env python3
"""Minimal Telegram Bot API helper. Token comes only from the environment."""
import argparse, json, os, sys, urllib.request

API = "https://api.telegram.org"

def build_url(token: str, method: str) -> str:
    if not token or ":" not in token:
        raise ValueError("TELEGRAM_BOT_TOKEN is missing or malformed")
    return f"{API}/bot{token}/{method}"

def call(method: str, payload: dict | None = None, token: str | None = None) -> dict:
    token = token or os.environ.get("TELEGRAM_BOT_TOKEN", "")
    req = urllib.request.Request(
        build_url(token, method),
        data=json.dumps(payload or {}).encode(),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=30) as response:
        return json.load(response)

def main() -> int:
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("get-me")
    updates = sub.add_parser("updates")
    updates.add_argument("--limit", type=int, default=20)
    updates.add_argument("--offset", type=int)
    send = sub.add_parser("send")
    send.add_argument("chat_id")
    send.add_argument("text")
    args = parser.parse_args()
    if args.cmd == "get-me":
        result = call("getMe")
    elif args.cmd == "updates":
        payload = {"limit": args.limit, "timeout": 0}
        if args.offset is not None:
            payload["offset"] = args.offset
        result = call("getUpdates", payload)
    else:
        result = call("sendMessage", {"chat_id": args.chat_id, "text": args.text})
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
