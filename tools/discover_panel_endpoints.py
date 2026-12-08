#!/usr/bin/env python3
"""
Gently discover HTTP endpoints on the inSite / Red IoT Colombia panel.

Default mode uses only GET, HEAD, and OPTIONS. That is intentional: it avoids
blind POST/PUT requests that might toggle relays, arm security, or change config.
"""

from __future__ import annotations

import argparse
import hashlib
import http.client
import json
import socket
import sys
from dataclasses import dataclass
from urllib.parse import quote


DEFAULT_WORDS = [
    "",
    "index.html",
    "favicon.ico",
    "network",
    "network/scan",
    "network/status",
    "network/info",
    "network/set-wifi",
    "wifi",
    "wifi/scan",
    "wifi/status",
    "api",
    "api/status",
    "api/state",
    "api/config",
    "api/info",
    "api/version",
    "status",
    "state",
    "config",
    "info",
    "version",
    "system",
    "device",
    "devices",
    "panel",
    "control",
    "controls",
    "domotica",
    "domotics",
    "iot",
    "inmote",
    "insite",
    "rediot",
    "red-iot",
    "rooms",
    "room",
    "zones",
    "zone",
    "areas",
    "area",
    "outputs",
    "output",
    "out",
    "gpio",
    "io",
    "relay",
    "relays",
    "rele",
    "reles",
    "switch",
    "switches",
    "light",
    "lights",
    "luces",
    "luz",
    "lamparas",
    "circuitos",
    "circuit",
    "escenas",
    "scenes",
    "scene",
    "seguridad",
    "security",
    "alarm",
    "alarma",
    "energy",
    "energia",
    "ahorro",
    "presencia",
    "simulador",
    "all",
    "alloff",
    "off",
    "on",
    "login",
    "auth",
    "user",
    "users",
    "admin",
    "debug",
    "test",
    "help",
    "docs",
    "swagger",
    "openapi.json",
    "robots.txt",
]


METHODS = ["GET", "HEAD", "OPTIONS"]


@dataclass(frozen=True)
class Result:
    method: str
    path: str
    status: int | None
    reason: str
    length: int
    content_type: str
    allow: str
    fingerprint: str
    preview: str


def request(host: str, port: int, method: str, path: str, timeout: float) -> Result:
    conn = http.client.HTTPConnection(host, port=port, timeout=timeout)
    route = "/" + path.lstrip("/")
    try:
        conn.request(method, route, headers={"User-Agent": "domotica-endpoint-discovery/1.0"})
        resp = conn.getresponse()
        body = resp.read(4096)
        fingerprint = hashlib.sha1(body).hexdigest()[:10] if body else "-"
        preview = body.decode("utf-8", errors="replace").replace("\r", " ").replace("\n", " ")
        return Result(
            method=method,
            path=route,
            status=resp.status,
            reason=resp.reason,
            length=len(body),
            content_type=resp.getheader("content-type", ""),
            allow=resp.getheader("allow", ""),
            fingerprint=fingerprint,
            preview=preview[:100],
        )
    except (OSError, http.client.HTTPException, socket.timeout) as exc:
        return Result(method, route, None, exc.__class__.__name__, 0, "", "", "-", "")
    finally:
        conn.close()


def load_words(path: str | None) -> list[str]:
    words = list(DEFAULT_WORDS)
    if path:
        with open(path, "r", encoding="utf-8") as handle:
            words.extend(line.strip() for line in handle)

    expanded: list[str] = []
    for word in words:
        clean = word.strip().strip("/")
        if clean.startswith("#"):
            continue
        expanded.append(clean)
        if clean and " " in clean:
            expanded.append(quote(clean))

    seen = set()
    return [word for word in expanded if not (word in seen or seen.add(word))]


def print_result(result: Result, marker: str = "") -> None:
    status = str(result.status) if result.status is not None else "ERR"
    bits = [
        marker,
        result.method.ljust(7),
        result.path.ljust(22),
        status.rjust(3),
        str(result.length).rjust(5),
        result.fingerprint.ljust(10),
    ]
    if result.content_type:
        bits.append(result.content_type)
    if result.allow:
        bits.append(f"Allow={result.allow}")
    if result.preview:
        bits.append(f":: {result.preview}")
    print(" ".join(part for part in bits if part))


def main() -> int:
    parser = argparse.ArgumentParser(description="Discover likely HTTP endpoints on the domotics panel.")
    parser.add_argument("host", help="Panel IP or hostname, e.g. 192.168.68.57")
    parser.add_argument("--port", type=int, default=80)
    parser.add_argument("--timeout", type=float, default=2.0)
    parser.add_argument("--wordlist", help="Optional newline-separated extra paths")
    parser.add_argument("--json", action="store_true", help="Emit full result rows as JSON lines")
    args = parser.parse_args()

    words = load_words(args.wordlist)

    baseline = request(args.host, args.port, "GET", "/definitely-not-a-real-route-499-13g", args.timeout)
    baseline_key = (baseline.status, baseline.length, baseline.fingerprint)
    print("# Baseline 404-ish response")
    print_result(baseline)
    print("# Results different from baseline are marked with *")

    interesting = 0
    for word in words:
        for method in METHODS:
            result = request(args.host, args.port, method, word, args.timeout)
            if args.json:
                print(json.dumps(result.__dict__, ensure_ascii=False))
                continue
            key = (result.status, result.length, result.fingerprint)
            marker = "*" if result.status is not None and key != baseline_key else " "
            if marker == "*":
                interesting += 1
            print_result(result, marker)

    if not args.json:
        print(f"# Interesting rows: {interesting}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
