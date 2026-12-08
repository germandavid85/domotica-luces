#!/usr/bin/env python3
"""
Small CLI for an inSite / Red IoT Colombia INL8 lights panel.

Examples:
  ./control_lights.py status
  ./control_lights.py on 6
  ./control_lights.py off 6
  ./control_lights.py switch 6
  ./control_lights.py off-all
"""

from __future__ import annotations

import argparse
import http.client
import json
import os
import sys
from typing import Any


# Override with --host or the PANEL_HOST environment variable.
DEFAULT_HOST = os.environ.get("PANEL_HOST", "192.168.68.57")


def get_json(host: str, route: str, timeout: float = 4.0) -> dict[str, Any]:
    conn = http.client.HTTPConnection(host, 80, timeout=timeout)
    try:
        conn.request("GET", route, headers={"User-Agent": "domotica-light-control/1.0"})
        resp = conn.getresponse()
        body = resp.read().decode("utf-8", errors="replace")
        if resp.status != 200:
            raise RuntimeError(f"GET {route} returned HTTP {resp.status}: {body[:200]}")
        try:
            return json.loads(body)
        except json.JSONDecodeError as exc:
            raise RuntimeError(f"GET {route} did not return JSON: {body[:200]}") from exc
    finally:
        conn.close()


def zone_names(info: dict[str, Any]) -> dict[int, str]:
    lights = info.get("data", {}).get("graphics", {}).get("lights", {})
    names: dict[int, str] = {}
    for key, value in lights.items():
        if key.startswith("l") and key[1:].isdigit():
            names[int(key[1:])] = value.get("name", key)
    return names


def print_status(host: str) -> None:
    info = get_json(host, "/info")
    status = get_json(host, "/api/v2/status")
    relays = get_json(host, "/api/v2/status/relays")
    names = zone_names(info)

    print(f"Panel: {host}")
    print(f"Thing: {info.get('data', {}).get('thingName')}  firmware: {info.get('data', {}).get('hw', {}).get('fVersion')}")
    print()
    print("Zones")
    for zone in range(1, 9):
        z_state = status.get("zones", {}).get(f"z{zone}", "?")
        r_state = relays.get("relays", {}).get(f"r{zone}", "?")
        print(f"  {zone}: {names.get(zone, f'Zone {zone}'):<22} zone={z_state} relay={r_state}")


def run_action(host: str, action: str, zone: int | None) -> None:
    if action in {"on", "off", "switch"}:
        if zone is None or zone < 1 or zone > 8:
            raise SystemExit("zone must be an integer from 1 to 8")
        route = {
            "on": f"/api/v2/turn-on/{zone}",
            "off": f"/api/v2/turn-off/{zone}",
            "switch": f"/api/v2/switch/{zone}",
        }[action]
    elif action == "off-all":
        route = "/api/v2/turn-off-all"
    else:
        raise SystemExit(f"unknown action: {action}")

    result = get_json(host, route)
    print(json.dumps(result, indent=2, ensure_ascii=False))


def main() -> int:
    parser = argparse.ArgumentParser(description="Control the INL8 lights panel over its local HTTP API.")
    parser.add_argument("--host", default=DEFAULT_HOST, help=f"Panel IP address, default: {DEFAULT_HOST}")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("status", help="Show zone names and current states.")
    for name in ("on", "off", "switch"):
        p = sub.add_parser(name, help=f"{name} one zone.")
        p.add_argument("zone", type=int, help="Zone number from 1 to 8.")
    sub.add_parser("off-all", help="Run the panel's Apagar Todo scene.")

    args = parser.parse_args()
    if args.command == "status":
        print_status(args.host)
    else:
        run_action(args.host, args.command, getattr(args, "zone", None))
    return 0


if __name__ == "__main__":
    sys.exit(main())
