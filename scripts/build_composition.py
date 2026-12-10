#!/usr/bin/env python3
"""Build a HyperFrames index.html from a script + SRT + voiceover (script-to-video).

Parses a sentence-level SRT, pairs each cue with optional script wording, and emits
a time-driven HTML composition with one scene per sentence. Every template keeps
continuous background motion so HyperFrames `check` does not flag dead_stretch,
and uses only generic fonts so Chinese never trips font_family_without_font_face.

Optional user-supplied images (--images) are copied into assets/images/, assigned
to scenes in order (cycled if fewer than scenes), rendered as a full-bleed
background with a legibility scrim and a slow Ken Burns push-in.

Usage:
  python build_composition.py --srt subtitles/captions.srt \
      --audio assets/voiceover.mp3 --script script.txt \
      --out video/index.html --template statement --resolution landscape \
      --images "path/to/images"  (or a comma-separated list of image files)
"""

import argparse
import html
import re
import shutil
from pathlib import Path

SRT_TIME = re.compile(
    r"(\d{1,2}):(\d{2}):(\d{2})[,.](\d{1,3})\s*-->\s*"
    r"(\d{1,2}):(\d{2}):(\d{2})[,.](\d{1,3})"
)
IMG_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp"}


def parse_srt(path):
    raw = Path(path).read_text(encoding="utf-8-sig")
    cues = []
    for block in re.split(r"\n\s*\n", raw.strip()):
        lines = [ln for ln in block.splitlines() if ln.strip()]
        m = None
        time_idx = None
        for i, ln in enumerate(lines):
            m = SRT_TIME.search(ln)
            if m:
                time_idx = i
                break
        if not m:
            continue
        sh, sm, ss, sms, eh, em, es, ems = m.groups()
        start = int(sh) * 3600 + int(sm) * 60 + int(ss) + int(sms) / (10 ** len(sms))
        end = int(eh) * 3600 + int(em) * 60 + int(es) + int(ems) / (10 ** len(ems))
        text = " ".join(lines[time_idx + 1:]).strip()
        if text:
            cues.append({"start": round(start, 3), "end": round(end, 3), "text": text})
    if not cues:
        raise ValueError("No cues parsed from SRT: " + str(path))
    return cues


def load_script(path):
    if not path:
        return None
    lines = [ln.strip() for ln in Path(path).read_text(encoding="utf-8-sig").splitlines()]
    return [ln for ln in lines if ln]


def scenes_from_cues(cues, script_lines):
    if script_lines and len(script_lines) == len(cues):
        out = []
        for i, c in enumerate(cues):
            out.append({"start": c["start"], "end": c["end"], "text": script_lines[i]})
        return out
    # Never silently drop the user's wording. If edge-tts split/merged a line,
    # the line count no longer matches the cue count and we would otherwise
    # fall back to SRT text without telling anyone.
    if script_lines:
        print(
            "WARN: script has %d non-empty line(s) but SRT has %d cue(s); "
            "falling back to SRT wording. One sentence per line is required "
            "to keep your exact text." % (len(script_lines), len(cues)),
            flush=True,
        )
    return cues


def prepare_images(images_arg, project_dir, scene_count):
    """Resolve --images into one distinct web-relative path per scene.

    Accepts a directory or comma-separated files. Produces exactly `scene_count`
    paths (cycling source images when there are fewer), each with a unique
    filename so HyperFrames does not flag duplicate media discovery.
    """
    if not images_arg:
        return []
    paths = []
    for part in images_arg.split(","):
        part = part.strip()
        if not part:
            continue
        p = Path(part)
        if p.is_dir():
            paths.extend(sorted(f for f in p.iterdir() if f.suffix.lower() in IMG_EXTS))
        elif p.is_file() and p.suffix.lower() in IMG_EXTS:
            paths.append(p)
        else:
            print("WARN: ignoring unsupported image path: " + part, flush=True)
    if not paths:
        return []
    dest_dir = project_dir / "assets" / "images"
    dest_dir.mkdir(parents=True, exist_ok=True)
    rels = []
    for i in range(scene_count):
        src = paths[i % len(paths)]
        dest = dest_dir / ("scene%02d_%s" % (i, src.name))
        shutil.copy2(src, dest)
        rels.append("./assets/images/" + dest.name)
    return rels


def make_scene(i, n, c, inner_html, photo_src=None):
    start = c["start"]
    duration = round(c["end"] - c["start"], 3)
    photo_html = ""
    if photo_src:
        photo_html = (
            '        <img class="scene-photo" id="s%d-photo" src="%s" />\n'
            '        <div class="scene-scrim"></div>\n'
        ) % (i, esc(photo_src, quote=True))
    return (
        '      <div class="scene clip" id="s%d" data-start="%s" data-duration="%s" data-track-index="0">\n'
        '%s%s\n'
        '      </div>'
    ) % (i, start, duration, photo_html, inner_html)


def esc(t, quote=False):
    return html.escape(t, quote=quote)


def build_statement(i, n, c, photo_src=None):
    t = esc(c["text"])
    inner = (
        '        <div class="kicker">%02d / %02d</div>\n'
        '        <div class="quote" id="s%d-main">%s</div>\n'
        '        <div class="caption">%s</div>'
    ) % (i + 1, n, i, t, t)
    anim = (
        '{ y: 60 }, { y: 0, duration: 0.6, ease: "power3.out" }'
        if i == 0
        else '{ y: 60, opacity: 0 }, { y: 0, opacity: 1, duration: 0.6, ease: "power3.out" }'
    )
    return make_scene(i, n, c, inner, photo_src), anim


def build_card(i, n, c, photo_src=None):
    t = esc(c["text"])
    inner = (
        '        <div class="kicker">POINT %d</div>\n'
        '        <div class="card" id="s%d-main">\n'
        '          <div class="num">%02d</div>\n'
        '          <div class="card-text">%s</div>\n'
        '        </div>\n'
        '        <div class="caption">%s</div>'
    ) % (i + 1, i, i + 1, t, t)
    anim = (
        '{ scale: 0.92 }, { scale: 1, duration: 0.6, ease: "power3.out" }'
        if i == 0
        else '{ y: 80, opacity: 0, scale: 0.92 }, { y: 0, opacity: 1, scale: 1, duration: 0.6, ease: "back.out(1.5)" }'
    )
    return make_scene(i, n, c, inner, photo_src), anim


def build_minimal(i, n, c, photo_src=None):
    t = esc(c["text"])
    inner = (
        '        <div class="line"></div>\n'
        '        <div class="quote small" id="s%d-main">%s</div>\n'
        '        <div class="caption">%s</div>'
    ) % (i, t, t)
    anim = (
        '{ scale: 0.94, opacity: 0 }, { scale: 1, opacity: 1, duration: 0.6, ease: "power3.out" }'
        if i == 0
        else '{ y: 40, opacity: 0 }, { y: 0, opacity: 1, duration: 0.6, ease: "power2.out" }'
    )
    return make_scene(i, n, c, inner, photo_src), anim


BUILDERS = {"statement": build_statement, "cards": build_card, "minimal": build_minimal}

CSS = """
      :root {
        --ground: #080b16; --ink: #ffffff; --muted: #b9c2d6;
        --accent: #5eead4; --accent2: #a78bfa; --font-display: sans-serif;
      }
      * { margin: 0; padding: 0; box-sizing: border-box; }
      html, body { margin: 0; width: __W__px; height: __H__px; overflow: hidden; background: var(--ground); }
      #root { position: relative; width: 100%; height: 100%; font-family: var(--font-display); color: var(--ink); }
      .bg-orbs { position: absolute; inset: 0; pointer-events: none; }
      .orb { position: absolute; border-radius: 50%; filter: blur(90px); opacity: 0.5; }
      .orb-a { width: 760px; height: 760px; left: -180px; top: -220px; background: #3b4fb8; }
      .orb-b { width: 700px; height: 700px; right: -140px; bottom: -260px; background: #6d28d9; }
      .grid {
        position: absolute; inset: 0; pointer-events: none;
        background-image: linear-gradient(rgba(255,255,255,0.045) 1px, transparent 1px),
          linear-gradient(90deg, rgba(255,255,255,0.045) 1px, transparent 1px);
        background-size: 80px 80px;
      }
      .brand { position: absolute; top: 62px; left: 84px; font-size: 26px; letter-spacing: 0.22em; font-weight: 600; color: var(--accent); opacity: 0.9; z-index: 5; }
      .scene { position: absolute; inset: 0; display: flex; flex-direction: column; align-items: center; justify-content: center; text-align: center; padding: 0 140px; }
      .scene-photo { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; z-index: 0; will-change: transform; }
      .scene-scrim { position: absolute; inset: 0; z-index: 1; pointer-events: none;
        background: linear-gradient(180deg, rgba(3,6,16,0.60) 0%, rgba(3,6,16,0.22) 42%, rgba(3,6,16,0.86) 100%); }
      .scene > .kicker, .scene > .quote, .scene > .card, .scene > .line { position: relative; z-index: 2; }
      .scene > .caption { z-index: 2; }
      .kicker { font-size: 32px; letter-spacing: 0.2em; font-weight: 600; color: var(--accent); margin-bottom: 46px; }
      .quote { font-size: 92px; font-weight: 700; line-height: 1.25; max-width: 1500px; text-shadow: 0 6px 30px rgba(0,0,0,0.55); }
      .quote.small { font-size: 76px; }
      .card { width: 1200px; min-height: 300px; border-radius: 28px; background: rgba(255,255,255,0.06);
        border: 2px solid rgba(255,255,255,0.14); display: flex; flex-direction: column;
        align-items: center; justify-content: center; gap: 24px; box-shadow: 0 20px 60px rgba(0,0,0,0.35); }
      .card .num { font-size: 30px; color: var(--accent); letter-spacing: 0.2em; }
      .card-text { font-size: 62px; font-weight: 600; }
      .line { width: 120px; height: 6px; border-radius: 3px; background: var(--accent); margin-bottom: 46px; }
      .caption { position: absolute; bottom: 92px; left: 50%; transform: translateX(-50%); min-width: 900px; max-width: 1600px;
        padding: 20px 40px; border-radius: 16px; background: rgba(6,9,20,0.85);
        border: 1px solid rgba(255,255,255,0.18); font-size: 40px; line-height: 1.3; color: #ffffff; white-space: nowrap; }
      .clip { will-change: transform, opacity; }
"""


def main():
    ap = argparse.ArgumentParser(description="Build HyperFrames index.html from script + SRT + audio")
    ap.add_argument("--srt", required=True)
    ap.add_argument("--audio", required=True)
    ap.add_argument("--script", default=None)
    ap.add_argument("--out", required=True)
    ap.add_argument("--template", default="statement", choices=sorted(BUILDERS))
    ap.add_argument("--resolution", default="landscape", choices=["landscape", "portrait", "square"])
    ap.add_argument("--brand", default="AI VIDEO PIPELINE")
    ap.add_argument("--title", default="Video")
    ap.add_argument("--images", default=None,
                    help="Comma-separated image files or an image directory; assigned to scenes in order (cycled)")
    args = ap.parse_args()

    if args.resolution == "portrait":
        width, height, res_attr = 1080, 1920, "portrait"
    elif args.resolution == "square":
        width, height, res_attr = 1080, 1080, "square"
    else:
        width, height, res_attr = 1920, 1080, "landscape"

    cues = parse_srt(args.srt)
    script_lines = load_script(args.script)
    cues = scenes_from_cues(cues, script_lines)
    total = round(cues[-1]["end"] + 0.2, 3)
    n = len(cues)

    out = Path(args.out)
    project_dir = out.parent
    photos = prepare_images(args.images, project_dir, n)
    photo_for_scene = [photos[i % len(photos)] if photos else None for i in range(n)]

    builder = BUILDERS[args.template]
    scene_parts = []
    gsap_parts = []
    for i, c in enumerate(cues):
        photo = photo_for_scene[i]
        scene_html, anim = builder(i, n, c, photo)
        scene_parts.append(scene_html)
        gsap_parts.append('      tl.fromTo("#s%d-main", %s, %.3f);' % (i, anim, c["start"]))
        if photo:
            dur = round(c["end"] - c["start"], 3)
            gsap_parts.append(
                '      tl.fromTo("#s%d-photo", { scale: 1.0, xPercent: 0 }, '
                '{ scale: 1.12, xPercent: -2, duration: %.3f, ease: "none" }, %.3f);'
                % (i, dur, c["start"])
            )

    css = CSS.replace("__W__", str(width)).replace("__H__", str(height))
    audio_rel = Path(args.audio).as_posix().replace("\\", "/")
    if not audio_rel.startswith(("./", "../", "/")):
        audio_rel = "./" + audio_rel

    doc = f'''<!doctype html>
<html lang="zh-CN" data-resolution="{res_attr}">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width={width}, height={height}" />
    <script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
    <style>{css}
    </style>
  </head>
  <body>
    <div id="root" data-composition-id="main" data-start="0" data-duration="{total:.3f}" data-width="{width}" data-height="{height}">
      <div class="bg-orbs"><div class="orb orb-a"></div><div class="orb orb-b"></div></div>
      <div class="grid"></div>
      <div class="brand">{esc(args.brand)}</div>
{chr(10).join(scene_parts)}
      <audio id="vo" src="{esc(audio_rel)}" data-start="0" data-duration="{total:.3f}" data-volume="1" data-fade-out="0.3" preload="auto"></audio>
    </div>
    <script>
      const tl = gsap.timeline({{ paused: true }});
      tl.to(".orb-a", {{ x: 220, y: 120, duration: {total:.3f}, ease: "none" }}, 0);
      tl.to(".orb-b", {{ x: -180, y: -100, duration: {total:.3f}, ease: "none" }}, 0);
      tl.to(".grid", {{ x: -40, y: -40, duration: {total:.3f}, ease: "none" }}, 0);
{chr(10).join(gsap_parts)}
      window.__timelines["main"] = tl;
      tl.seek(0);
    </script>
  </body>
</html>
'''

    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(doc, encoding="utf-8")
    scene_count = "%d images" % len(photo_for_scene) if photo_for_scene else "no images"
    print("Wrote %s (%d scenes, %.3fs, %s, %s, %s)" % (out, n, total, args.template, res_attr, scene_count))


if __name__ == "__main__":
    main()
