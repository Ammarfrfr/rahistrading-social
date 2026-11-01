#!/usr/bin/env python3
"""Build a Rahis Instagram Reel from a recipe JSON (footage shots + Arabic overlays + music).

Usage:  python3 reel.py reels/01-kitchen-reel.json [--check] [--variant {a,b,all}] [--out out]

Validation runs first and prints every problem (check.py style); the music track is
optional — without one the reel builds with the worksite audio alone.
"""
import argparse
import html
import json
import shutil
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
                end = (h["end"] - h["start"])
                end += sum(shots.get(b.get("shot"), {}).get("end", 0)
                           - shots.get(b.get("shot"), {}).get("start", 0)
                           for b in recipe.get("beats", []))
                end += ec["dur"]
                variant_ends.append((vname, end))
                if not 30 <= end <= 40:
                    errors.append(f"variant {vname}: reel total {end:.1f}s outside 30-40s")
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
        elif variant_ends and frm + dur > min(e for _, e in variant_ends) + 1e-6:
            errors.append(f"{where}: {frm + dur:.1f}s beyond reel end "
                          f"({min(e for _, e in variant_ends):.1f}s)")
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
    # captions are screened like slides: no invented figures, and the combined
    # Instagram text must fit before we encode anything
    _check_figures(cap_en, "caption_en", errors)
    _check_figures(recipe.get("caption_ar", ""), "caption_ar", errors)
    if (recipe.get("caption_en") and recipe.get("caption_ar")
            and recipe.get("hashtags_en") and recipe.get("hashtags_ar")):
        try:
            build_instagram(recipe)
        except SystemExit as e:
            errors.append(str(e))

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
        # assets anchor to the repo root, never to the caller's cwd
        return {"shot": shot_name, "source": HERE / recipe["sources"][s["source"]],
                "start": float(s["start"]), "dur": float(s["end"] - s["start"])}

    segments = [seg(variant["hook"])] + [seg(b["shot"]) for b in recipe.get("beats", [])]

    endcard_cfg = variant["endcard"]
    endcard = {"type": endcard_cfg["type"],
               "image": HERE / endcard_cfg["image"] if endcard_cfg.get("image") else None,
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
            timeline["endcard"]["card_png"] = str(outdir / "card.png")
        browser.close()
    (outdir / "overlays.json").write_text(json.dumps(entries, ensure_ascii=False, indent=2) + "\n",
                                          encoding="utf-8")
    return outdir


VIDEO_FILTERS = "fps=30,scale=1080:1920:flags=lanczos,unsharp=5:5:0.6:5:5:0.0,setsar=1"
# Every encoded stream carries identical colour tags (bt709/tv/yuv420p): a JPEG end card
# with foreign tags made the -c copy concat hand the final filtergraph a mid-stream param
# change, which dropped frames (2.9s hole) and corrupted loudnorm when no music was mixed.
ENCODE_V = ["-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p",
            "-colorspace", "bt709", "-color_primaries", "bt709",
            "-color_trc", "bt709", "-color_range", "tv"]
ENCODE_A = ["-c:a", "aac", "-ar", "48000", "-ac", "2", "-b:a", "128k"]


def probe(path):
    """ffprobe summary: {width, height, fps, dur, has_audio}."""
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-print_format", "json", "-show_format", "-show_streams", str(path)],
        capture_output=True, text=True, check=True)
    data = json.loads(out.stdout)
    video = next(s for s in data["streams"] if s["codec_type"] == "video")
    num, _, den = video.get("r_frame_rate", "30/1").partition("/")
    return {"width": int(video["width"]), "height": int(video["height"]),
            "fps": float(num) / float(den or 1),
            "dur": float(data["format"]["duration"]),
            "has_audio": any(s["codec_type"] == "audio" for s in data["streams"]),
            "rate": next((int(s.get("sample_rate", 0)) for s in data["streams"]
                          if s["codec_type"] == "audio"), 0),
            "frames": int(video.get("nb_frames") or 0),
            "color_space": video.get("color_space", "unknown"),
            "color_range": video.get("color_range", "unknown")}


def _run(cmd, what):
    try:
        subprocess.run(cmd, check=True, capture_output=True, text=True)
    except subprocess.CalledProcessError as e:
        raise SystemExit(f"ffmpeg failed ({what}): {(e.stderr or '')[-400:]}")


def prep_segments(timeline, workdir, site_db):
    """Normalise every segment (and the end card) to identical 1080x1920/30fps/aac specs."""
    workdir = Path(workdir)
    workdir.mkdir(parents=True, exist_ok=True)
    paths = []

    for i, seg in enumerate(timeline["segments"], 1):
        dest = workdir / f"{i:02d}-{seg['shot']}.mp4"
        # -ss on input (fast seek), -t on output: input-side -t overshot ~2 frames per
        # segment and accumulated into a 0.4s end-card drift
        _run(["ffmpeg", "-y", "-v", "error",
              "-ss", str(seg["start"]), "-i", str(seg["source"]),
              "-vf", VIDEO_FILTERS, "-af", f"volume={site_db}dB",
              *ENCODE_V, *ENCODE_A, "-t", str(seg["dur"]), str(dest)], dest.name)
        paths.append(dest)

    ec = timeline["endcard"]
    dur = str(ec["dur"])
    dest = workdir / f"{len(timeline['segments']) + 1:02d}-endcard.mp4"
    still = ec.get("card_png") if ec["type"] == "card" else ec.get("image")
    if ec["type"] == "card":
        if not still or not Path(still).exists():
            raise SystemExit("card.png not rendered yet — call render_overlays first")
        # RGB in, bt709/limited out — matches every other segment's tags
        pre = ["-vf", "fps=30,scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,setsar=1"]
    else:
        # stills (JPEG full-range yuvj, PNG rgb) round-trip through RGB so swscale does
        # the matrix/range work with the source's real tags — never a mislabel
        graph = ("[0:v]format=rgb24,scale=1080:1920:force_original_aspect_ratio=increase,"
                 "crop=1080:1920,boxblur=20:2,setsar=1[bg];"
                 "[0:v]format=rgb24,scale=1080:1920:force_original_aspect_ratio=decrease[fg];"
                 "[bg][fg]overlay=(W-w)/2:(H-h)/2,fps=30,"
                 "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,setsar=1[vo]")
        pre = ["-filter_complex", graph, "-map", "[vo]", "-map", "1:a"]
    _run(["ffmpeg", "-y", "-v", "error",
          "-loop", "1", "-t", dur, "-i", str(still),
          "-f", "lavfi", "-t", dur, "-i", "anullsrc=channel_layout=stereo:sample_rate=48000",
          *pre, "-t", dur, *ENCODE_V, *ENCODE_A, str(dest)], dest.name)
    paths.append(dest)
    return paths


def assemble(timeline, seg_paths, overlays_dir, music, out_mp4):
    """Concat normalised segments, composite overlays, mix music, loudnorm -> reel.mp4."""
    overlays_dir = Path(overlays_dir)
    out_mp4 = Path(out_mp4)
    work = out_mp4.parent / "_work"  # intermediates stay out of the deliverable folder
    work.mkdir(parents=True, exist_ok=True)
    entries = json.loads((overlays_dir / "overlays.json").read_text(encoding="utf-8"))

    concat = work / "concat.txt"
    concat.write_text("".join(f"file '{str(Path(p).resolve()).replace(chr(39), chr(39) * 2)}'\n"
                              for p in seg_paths), encoding="utf-8")
    base = work / "base.mp4"
    _run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0",
          "-i", str(concat), "-c", "copy", str(base)], "concat")

    # inputs: 0 = base video, 1..N = overlay PNGs (looped, so they exist in their windows),
    # N+1 = music when present
    inputs = ["-i", str(base)]
    for e in entries:
        inputs += ["-loop", "1", "-i", str(overlays_dir / e["file"])]
    music_idx = 1 + len(entries)
    if music is not None:
        inputs += ["-stream_loop", "-1", "-i", str(music)]

    # video: chained overlays, each visible only in its window; every branch ends in ";"
    if entries:
        graph, prev = "", "[0:v]"
        for i, e in enumerate(entries):
            label = "[v]" if i == len(entries) - 1 else f"[v{i}]"
            end = e["from"] + e["dur"]
            graph += (f"{prev}[{i + 1}:v]overlay=enable='between(t,{e['from']},{end})'"
                      f"{label};")
            prev = label
    else:
        graph = "[0:v]null[v];"
    # audio: loudnorm then a pure ceiling limiter. AAC encoding overshoots the sample
    # ceiling by up to ~1.8 dB on real music, so a -4 dBFS ceiling lands the encoded
    # file safely under the -0.5 dB contract (0.631 linear = -4 dBFS).
    LIMIT = "alimiter=limit=0.631:level=0"
    if music is not None:
        graph += (f"[0:a][{music_idx}:a]amix=inputs=2:duration=first:dropout_transition=0:normalize=0,"
                  f"loudnorm=I=-14:TP=-1.5:LRA=11,{LIMIT}[a]")
    else:
        graph += f"[0:a]loudnorm=I=-14:TP=-1.5:LRA=11,{LIMIT}[a]"

    _run(["ffmpeg", "-y", "-v", "error", *inputs,
          "-filter_complex", graph, "-map", "[v]", "-map", "[a]", "-t", str(timeline["total"]),
          *ENCODE_V, "-fps_mode", "cfr", "-r", "30",
          "-c:a", "aac", "-ar", "48000", "-b:a", "192k", str(out_mp4)], out_mp4.name)
    return out_mp4


def write_outputs(recipe, timeline, outdir):
    """caption_ar/caption_en/instagram.txt + local post.json manifest (no scheduler hooks)."""
    outdir = Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    (outdir / "caption_ar.txt").write_text(
        recipe["caption_ar"].strip() + "\n\n" + " ".join(recipe["hashtags_ar"]) + "\n", encoding="utf-8")
    (outdir / "caption_en.txt").write_text(
        recipe["caption_en"].strip() + "\n\n" + " ".join(recipe["hashtags_en"]) + "\n", encoding="utf-8")
    ig = build_instagram(recipe)
    (outdir / "instagram.txt").write_text(ig + "\n", encoding="utf-8")
    variant = timeline["outdir_name"][len(recipe["id"]) + 1:]
    post = {"id": recipe["id"], "variant": variant, "reel": "reel.mp4", "instagram": ig,
            "status": "draft",
            "note": "Post manually in the IG app — pick a day with no carousel (strategy.md)."}
    (outdir / "post.json").write_text(json.dumps(post, ensure_ascii=False, indent=2) + "\n",
                                      encoding="utf-8")


def build_instagram(recipe):
    """Arabic first, English second, music credit, Doha line, deduped hashtags."""
    body = recipe["caption_ar"].strip() + DIVIDER + recipe["caption_en"].strip()
    if recipe.get("music_credit"):
        body += "\n\n" + recipe["music_credit"].strip()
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

    names = [v["name"] for v in recipe["variants"]] if a.variant == "all" else [a.variant]
    music = HERE / recipe["music"] if recipe.get("music") else None
    outbase = Path(a.out)
    outbase = outbase if outbase.is_absolute() else HERE / outbase
    for vn in names:
        timeline = build_timeline(recipe, vn)
        outdir = outbase / timeline["outdir_name"]
        outdir.mkdir(parents=True, exist_ok=True)
        render_overlays(recipe, timeline, outdir / "_overlays")
        segs = prep_segments(timeline, outdir / "_segments", recipe.get("site_audio_db", -12))
        assemble(timeline, segs, outdir / "_overlays", music, outdir / "reel.mp4")
        write_outputs(recipe, timeline, outdir)
        # success -> only reel.mp4 + the 4 text files remain (intermediates kept on failure)
        for junk_dir in ("_overlays", "_segments", "_work"):
            shutil.rmtree(outdir / junk_dir, ignore_errors=True)
        print(f"-> {outdir / 'reel.mp4'}  ({timeline['total']}s)")


if __name__ == "__main__":
    main()
