#!/usr/bin/env python3
"""Build a Rahis Instagram Reel from a recipe JSON (footage shots + Arabic overlays + music).

Usage:  python3 reel.py reels/01-kitchen-reel.json [--check] [--variant {a,b,all}] [--out out]

Validation runs first and prints every problem (check.py style); the music track is
optional — without one the reel builds with the worksite audio alone.
"""
import argparse
import html
import json
import subprocess
import sys
from pathlib import Path

from check import FORBIDDEN
from make_pack import DIVIDER, IG_LIMIT

HERE = Path(__file__).resolve().parent
HANDLE = "@rahissheikhtrading"
NO_MUSIC = "no music track — building with site audio only"
BRAND = "RAHIS SHEIKH TRADING"
RED_BAR = "#AF1A1F"
INK, SOFT = "#1E1F21", "#D9D9D9"
FONT_LINK = ("https://fonts.googleapis.com/css2?family=IBM+Plex+Sans+Arabic:wght@400;600;700"
             "&family=Inter:wght@400;500;700;800&display=swap")


def err(msg):
    sys.exit("ERROR: " + msg)


def load_recipe(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def source_duration(path):
    """Seconds, via ffprobe. Raises ValueError when the file cannot be probed."""
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
        capture_output=True, text=True,
    )
    if out.returncode != 0:
        raise ValueError(out.stderr.strip() or "ffprobe failed")
    return float(out.stdout.strip())


def _check_figures(text, where, errors):
    m = FORBIDDEN.search(text or "")
    if m:
        errors.append(f"{where}: invented figure -> {m.group(0)!r}")


def validate_recipe(recipe, here):
    """Return (errors, warnings). Empty errors = valid."""
    errors, warnings = [], []
    here = Path(here)

    if not recipe.get("id"):
        errors.append("missing 'id'")

    # sources: files exist
    sources = recipe.get("sources", {})
    durations = {}
    for name, rel in sources.items():
        p = here / rel
        if not p.exists():
            errors.append(f"sources.{name}: missing source file -> {rel}")
            continue
        try:
            durations[name] = source_duration(p)
        except ValueError as e:
            errors.append(f"sources.{name}: cannot probe -> {e}")

    # shots: known source, sane window inside the clip
    shots = recipe.get("shots", {})
    for name, s in shots.items():
        src = s.get("source")
        if src not in sources:
            errors.append(f"shots.{name}: unknown source {src!r}")
            continue
        start, end = s.get("start"), s.get("end")
        if not (isinstance(start, (int, float)) and isinstance(end, (int, float))
                and 0 <= start < end):
            errors.append(f"shots.{name}: shot out of range (start/end)")
        elif src in durations and end > durations[src] + 0.05:
            errors.append(f"shots.{name}: shot out of range ({end:.2f}s > clip {durations[src]:.2f}s)")

    # beats: known shots
    for i, b in enumerate(recipe.get("beats", []), 1):
        if b.get("shot") not in shots:
            errors.append(f"beat {i}: unknown shot {b.get('shot')!r}")

    # end card copy (global) + per-variant end card config
    ec = recipe.get("endcard")
    if not isinstance(ec, dict) or not ec.get("ar") or not ec.get("en"):
        errors.append("missing endcard (ar/en copy)")
        ec = None
    elif not isinstance(ec.get("dur"), (int, float)) or ec["dur"] <= 0:
        errors.append("endcard: dur must be a positive number")
        ec = None
    else:
        _check_figures(ec.get("ar", ""), "endcard.ar", errors)
        _check_figures(ec.get("en", ""), "endcard.en", errors)

    variant_ends = []
    variants = recipe.get("variants", [])
    if not variants:
        errors.append("missing variants")
    for v in variants:
        vname = v.get("name", "?")
        if v.get("hook") not in shots:
            errors.append(f"variant {vname}: unknown hook {v.get('hook')!r}")
        else:
            h = shots[v["hook"]]
            if h.get("source") in durations and ec is not None:
                variant_ends.append((h["end"] - h["start"])
                                    + sum(shots.get(b.get("shot"), {}).get("end", 0)
                                          - shots.get(b.get("shot"), {}).get("start", 0)
                                          for b in recipe.get("beats", []))
                                    + ec["dur"])
        vec = v.get("endcard")
        if not isinstance(vec, dict) or vec.get("type") not in ("image", "card"):
            errors.append(f"variant {vname}: endcard type must be 'image' or 'card'")
        elif vec["type"] == "image":
            if not vec.get("image") or not (here / vec["image"]).exists():
                errors.append(f"variant {vname}: endcard image missing -> {vec.get('image')}")

    # overlays: sane windows inside the reel, no invented figures on screen
    for ov in recipe.get("overlays", []):
        where = f"overlay {ov.get('id', '?')}"
        frm, dur = ov.get("from"), ov.get("dur")
        if not (isinstance(frm, (int, float)) and isinstance(dur, (int, float)) and frm >= 0 and dur > 0):
            errors.append(f"{where}: bad window (from/dur)")
        elif variant_ends and frm + dur > min(variant_ends) + 1e-6:
            errors.append(f"{where}: {frm + dur:.1f}s beyond reel end ({min(variant_ends):.1f}s)")
        _check_figures(ov.get("ar", ""), f"{where}.ar", errors)
        _check_figures(ov.get("en", ""), f"{where}.en", errors)

    # captions: house rules
    cap_en = recipe.get("caption_en", "")
    words = len(cap_en.split())
    if not 60 <= words <= 110:
        errors.append(f"caption_en {words} words, expected 60-110")
    if HANDLE not in cap_en:
        errors.append(f"caption_en does not contain {HANDLE}")
    if not recipe.get("caption_ar"):
        errors.append("missing caption_ar")
    for key, lo, hi in (("hashtags_en", 8, 12), ("hashtags_ar", 6, 10)):
        tags = recipe.get(key, [])
        if not lo <= len(tags) <= hi:
            errors.append(f"{key} has {len(tags)}, expected {lo}-{hi}")
        for t in tags:
            if not t.startswith("#") or " " in t:
                errors.append(f"bad {key} tag -> {t!r}")

    # music: optional, but a named track must exist
    music = recipe.get("music")
    if music is None:
        warnings.append(NO_MUSIC)
    elif not (here / music).exists():
        errors.append(f"music: missing music file -> {music}")

    return errors, warnings


def build_timeline(recipe, variant_name):
    """Ordered segments + overlay windows + end-card spec for one variant."""
    variant = next((v for v in recipe.get("variants", []) if v.get("name") == variant_name), None)
    if variant is None:
        raise SystemExit(f"unknown variant {variant_name!r}")

    shots = recipe["shots"]

    def seg(shot_name):
        s = shots[shot_name]
        return {"shot": shot_name, "source": Path(recipe["sources"][s["source"]]),
                "start": float(s["start"]), "dur": float(s["end"] - s["start"])}

    segments = [seg(variant["hook"])] + [seg(b["shot"]) for b in recipe.get("beats", [])]

    endcard_cfg = variant["endcard"]
    endcard = {"type": endcard_cfg["type"],
               "image": Path(endcard_cfg["image"]) if endcard_cfg.get("image") else None,
               "dur": float(recipe["endcard"]["dur"])}

    total = sum(s["dur"] for s in segments) + endcard["dur"]

    overlays = [dict(o) for o in recipe.get("overlays", [])]
    if endcard["type"] == "image":
        overlays.append({"id": "cta", "ar": recipe["endcard"]["ar"], "en": recipe["endcard"]["en"],
                         "from": total - endcard["dur"], "dur": endcard["dur"]})

    return {"segments": segments, "overlays": overlays, "endcard": endcard,
            "total": total, "outdir_name": f"{recipe['id']}-{variant_name}"}


def _doc(body):
    return ('<!doctype html><html><head><meta charset="utf-8">'
            f'<link rel="stylesheet" href="{FONT_LINK}">'
            '<style>html,body{margin:0;background:transparent}</style></head>'
            f"<body>{body}</body></html>")


def overlay_html(overlay, width=1080, height=1920):
    """Full page for one text overlay: bottom scrim, red bar, Arabic big, English small."""
    ar, en = html.escape(overlay.get("ar") or ""), html.escape(overlay.get("en") or "")
    body = (
        f'<div id="s" dir="rtl" style="width:{width}px;height:{height}px;position:relative;overflow:hidden;'
        f"font-family:'IBM Plex Sans Arabic',Inter,Arial,sans-serif;"
        f'background:linear-gradient(rgba(0,0,0,0),rgba(0,0,0,.75))">'
        f'<div id="t" style="position:absolute;left:64px;right:64px;bottom:220px">'
        f'<div style="width:96px;height:8px;background:{RED_BAR};margin-bottom:26px"></div>'
        f'<div style="font-size:96px;font-weight:700;color:#fff;line-height:1.15;'
        f'text-shadow:0 2px 14px rgba(0,0,0,.65)">{ar}</div>'
        f'<div dir="ltr" style="direction:ltr;text-align:right;font-family:Inter,Arial,sans-serif;'
        f'font-size:44px;font-weight:500;color:#EDEAE4;margin-top:16px;'
        f'text-shadow:0 2px 10px rgba(0,0,0,.65)">{en}</div>'
        f"</div></div>"
    )
    return _doc(body)


def card_html(recipe, endcard, width=1080, height=1920):
    """End-card brand card: ink + dot-grid, brand header, question CTA, handle footer."""
    ec = recipe["endcard"]
    ar, en = html.escape(ec["ar"]), html.escape(ec["en"])
    footer = f"{HANDLE} · \U0001F4CD Doha, Qatar"
    body = (
        f'<div id="s" dir="rtl" style="width:{width}px;height:{height}px;box-sizing:border-box;padding:72px;'
        f"display:flex;flex-direction:column;justify-content:space-between;"
        f"font-family:'IBM Plex Sans Arabic',Inter,Arial,sans-serif;background:{INK};"
        f'background-image:radial-gradient(rgba(255,255,255,.10) 1.2px,transparent 1.2px);'
        f'background-size:38px 38px">'
        f'<div style="font-size:28px;font-weight:800;letter-spacing:5px;color:#fff">{BRAND}</div>'
        f"<div>"
        f'<div style="width:96px;height:8px;background:{RED_BAR};margin-bottom:36px"></div>'
        f'<div style="font-size:76px;font-weight:700;color:#fff;line-height:1.2">{ar}</div>'
        f'<div dir="ltr" style="direction:ltr;text-align:right;font-family:Inter,Arial,sans-serif;'
        f'font-size:40px;font-weight:500;color:{SOFT};margin-top:22px">{en}</div>'
        f"</div>"
        f'<div dir="ltr" style="direction:ltr;text-align:right;border-top:2px solid #4A4B4D;'
        f'padding-top:32px;font-family:Inter,Arial,sans-serif;font-size:30px;color:#fff">{footer}</div>'
        f"</div>"
    )
    return _doc(body)


def render_overlays(recipe, timeline, outdir):
    """Render every overlay (and the card, when the end card is HTML) to PNGs + overlays.json."""
    outdir = Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    from playwright.sync_api import sync_playwright

    entries = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page(viewport={"width": 1080, "height": 1920})
        for ov in timeline["overlays"]:
            page.set_content(overlay_html(ov), wait_until="load")
            page.evaluate("document.fonts.ready")
            over = page.evaluate(
                "(() => {const t=document.getElementById('t'), s=document.getElementById('s');"
                "const r=t.getBoundingClientRect(); return Math.max(0, -r.top) + Math.max(0, r.bottom - s.clientHeight)})()"
            )
            if over > 2:
                print(f"WARNING: overlay {ov['id']} overflows by {over}px — shorten the copy.")
            fname = f"{ov['id']}.png"
            page.screenshot(path=str(outdir / fname), omit_background=True)
            entries.append({"id": ov["id"], "from": ov["from"], "dur": ov["dur"], "file": fname})
        if timeline["endcard"]["type"] == "card":
            page.set_content(card_html(recipe, timeline["endcard"]), wait_until="load")
            page.evaluate("document.fonts.ready")
            page.screenshot(path=str(outdir / "card.png"))
        browser.close()
    (outdir / "overlays.json").write_text(json.dumps(entries, ensure_ascii=False, indent=2) + "\n",
                                          encoding="utf-8")
    return outdir


def build_instagram(recipe):
    """Arabic first, English second, Doha line, deduped hashtags. Same house shape as make_pack."""
    body = recipe["caption_ar"].strip() + DIVIDER + recipe["caption_en"].strip()
    body += "\n\n\U0001F4CD Doha, Qatar"
    tags = " ".join(dict.fromkeys(recipe["hashtags_ar"] + recipe["hashtags_en"]))
    ig = f"{body}\n\n{tags}"
    if len(ig) > IG_LIMIT:
        raise SystemExit(f"{recipe.get('id')}: Instagram caption is {len(ig)} chars, max {IG_LIMIT}")
    return ig


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("recipe")
    ap.add_argument("--check", action="store_true", help="validate only, no build")
    ap.add_argument("--variant", choices=["a", "b", "all"], default="all")
    ap.add_argument("--out", default="out")
    a = ap.parse_args(argv)

    recipe = load_recipe(a.recipe)
    errors, warnings = validate_recipe(recipe, HERE)
    name = Path(a.recipe).name

    if a.check or errors:
        status = "PASS" if not errors else "FAIL"
        print(f"[{status}] {name}")
        for e in errors:
            print(f"    ERROR  {e}")
        for w in warnings:
            print(f"    warn   {w}")
        print(f"\n{len(errors)} error(s)")
        sys.exit(1 if errors else 0)

    for w in warnings:
        print(f"note: {w}")
    raise SystemExit("assemble not implemented yet")


if __name__ == "__main__":
    main()
