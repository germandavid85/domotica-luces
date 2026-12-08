#!/usr/bin/env python3
"""
Build Siri Shortcuts (.shortcut files) for the INL8 lights panel.

Usage:
  python3 build_shortcuts.py [--host 192.168.68.57]

Writes unsigned plists to ./unsigned and signed, importable files to ./out
(signing uses macOS's `shortcuts sign --mode anyone`).
"""

from __future__ import annotations

import argparse
import os
import plistlib
import subprocess
import sys
import uuid
from pathlib import Path

ZONES = {
    1: "Master bedroom",
    2: "Guest room",
    3: "Hallway",
    4: "Study",
    5: "Kitchen",
    6: "Dining room",
    7: "Living room",
    8: "Balcony",
}

OBJ = "￼"  # placeholder char for a variable inside a text field

ICON_YELLOW = 4271458815
ICON_DARK = 255
GLYPH_BULB = 59446


def text(s: str) -> dict:
    return {"Value": {"string": s, "attachmentsByRange": {}}, "WFSerializationType": "WFTextTokenString"}


def text_with_vars(parts: list) -> dict:
    """parts: list of str or (uuid, output_name) tuples."""
    s = ""
    attachments = {}
    for p in parts:
        if isinstance(p, str):
            s += p
        else:
            pos = len(s.encode("utf-16-le")) // 2
            attachments[f"{{{pos}, 1}}"] = {"Type": "ActionOutput", "OutputUUID": p[0], "OutputName": p[1]}
            s += OBJ
    return {"Value": {"string": s, "attachmentsByRange": attachments}, "WFSerializationType": "WFTextTokenString"}


def var(uid: str, name: str) -> dict:
    return {"Value": {"Type": "ActionOutput", "OutputUUID": uid, "OutputName": name}, "WFSerializationType": "WFTextTokenAttachment"}


def action(identifier: str, **params) -> dict:
    return {"WFWorkflowActionIdentifier": identifier, "WFWorkflowActionParameters": params}


def get_url(url) -> dict:
    return action(
        "is.workflow.actions.downloadurl",
        WFURL=url if isinstance(url, dict) else url,
        WFHTTPMethod="GET",
        ShowHeaders=False,
    )


def speak_result(msg) -> dict:
    return action("is.workflow.actions.showresult", Text=msg if isinstance(msg, dict) else text(msg))


def dictionary(uid: str, items: list[tuple[str, str]]) -> dict:
    return action(
        "is.workflow.actions.dictionary",
        UUID=uid,
        WFItems={
            "Value": {
                "WFDictionaryFieldValueItems": [
                    {"WFItemType": 0, "WFKey": text(k), "WFValue": text(v)} for k, v in items
                ]
            },
            "WFSerializationType": "WFDictionaryFieldValue",
        },
    )


def workflow(actions: list[dict], color: int) -> dict:
    return {
        "WFWorkflowClientVersion": "2302.0.4",
        "WFWorkflowMinimumClientVersion": 900,
        "WFWorkflowMinimumClientVersionString": "900",
        "WFWorkflowIcon": {"WFWorkflowIconStartColor": color, "WFWorkflowIconGlyphNumber": GLYPH_BULB},
        "WFWorkflowTypes": [],
        "WFWorkflowInputContentItemClasses": [],
        "WFWorkflowImportQuestions": [],
        "WFWorkflowOutputContentItemClasses": [],
        "WFWorkflowHasShortcutInputVariables": False,
        "WFWorkflowActions": actions,
    }


def simple(base: str, route: str, reply: str, color: int) -> dict:
    return workflow([get_url(f"{base}{route}"), speak_result(reply)], color)


def menu(prompt: str, options: list[tuple[str, list[dict]]]) -> list[dict]:
    """A "Choose from Menu" block; each option runs its own list of actions."""
    gid = str(uuid.uuid4()).upper()
    titles = [t for t, _ in options]
    out = [action(
        "is.workflow.actions.choosefrommenu",
        WFControlFlowMode=0, GroupingIdentifier=gid, WFMenuPrompt=prompt, WFMenuItems=titles,
    )]
    for title, body in options:
        out.append(action(
            "is.workflow.actions.choosefrommenu",
            WFControlFlowMode=1, GroupingIdentifier=gid, WFMenuItemTitle=title,
        ))
        out.extend(body)
    out.append(action(
        "is.workflow.actions.choosefrommenu",
        WFControlFlowMode=2, GroupingIdentifier=gid, UUID=str(uuid.uuid4()).upper(),
    ))
    return out


def menu_shortcut(base: str) -> dict:
    # Nested menus with a fixed URL per option: no variables passed between actions.
    verbs = [("Turn on", "turn-on", "on"), ("Turn off", "turn-off", "off"), ("Toggle", "switch", "toggled")]
    rooms = []
    for n, name in ZONES.items():
        inner = menu(name, [
            (label, [get_url(f"{base}/api/v2/{route}/{n}"), speak_result(f"{name} {said}")])
            for label, route, said in verbs
        ])
        rooms.append((name, inner))
    return workflow(menu("Which room?", rooms), ICON_YELLOW)


def build(host: str, here: Path) -> list[tuple[str, dict]]:
    base = f"http://{host}"
    items: list[tuple[str, dict]] = []
    for n, name in ZONES.items():
        items.append((f"{name} lights on", simple(base, f"/api/v2/turn-on/{n}", f"{name} lights on", ICON_YELLOW)))
        items.append((f"{name} lights off", simple(base, f"/api/v2/turn-off/{n}", f"{name} lights off", ICON_DARK)))
    # The firmware has no /turn-on-all (404), so switch each zone on in turn.
    all_on = [get_url(f"{base}/api/v2/turn-on/{n}") for n in ZONES] + [speak_result("Whole house lights on")]
    items.append(("Whole house lights on", workflow(all_on, ICON_YELLOW)))
    items.append(("Whole house lights off", simple(base, "/api/v2/turn-off-all", "Whole house lights off", ICON_DARK)))
    # Generic names like "Lights" / "All lights off" get hijacked by Siri's Apple Home intents.
    items.append(("Light panel", menu_shortcut(base)))
    return items


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default=os.environ.get("PANEL_HOST", "192.168.68.57"))
    args = ap.parse_args()

    here = Path(__file__).resolve().parent
    unsigned, out = here / "unsigned", here / "out"
    unsigned.mkdir(exist_ok=True)
    out.mkdir(exist_ok=True)

    failures = 0
    for name, wf in build(args.host, here):
        src = unsigned / f"{name}.shortcut"
        dst = out / f"{name}.shortcut"
        with src.open("wb") as f:
            plistlib.dump(wf, f, fmt=plistlib.FMT_BINARY)
        proc = subprocess.run(
            ["shortcuts", "sign", "--mode", "anyone", "--input", str(src), "--output", str(dst)],
            capture_output=True, text=True,
        )
        ok = proc.returncode == 0 and dst.exists()
        failures += not ok
        print(("OK   " if ok else "FAIL ") + name + ("" if ok else f"  {proc.stderr.strip()}"))
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
