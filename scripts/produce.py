#!/usr/bin/env python3
"""One-shot script-to-video: text script -> voiceover + SRT -> auto composition -> MP4.

Chains edge-tts (free voiceover + SRT), build_composition.py (script-to-scenes HTML),
and HyperFrames (check + render). This is the "投文案即出片" entry point.

Usage:
  python produce.py --script script.txt --out-dir PROJECT \
      --template statement --voice zh-CN-XiaoxiaoNeural --resolution landscape

The script text should be one sentence per line; each line becomes one scene and
one SRT cue. Requires: edge-tts (pip), Node 22.19+, ffmpeg, HyperFrames via npx.

Images are auto-detected from the project folder (images/pictures/photos/图片/素材
or loose image files in root) and used as scene backgrounds; pass --images to
override or --no-images to disable. This is the "auto-run" image behaviour.
"""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
PIPELINE_SCRIPTS = Path(__file__).resolve().parent
DEFAULT_VOICE = "zh-CN-XiaoxiaoNeural"
IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp"}
IMAGE_DIR_NAMES = ("images", "pictures", "photos", "图片", "素材")
PRON_FIX_FILE = PIPELINE_SCRIPTS / "pronunciation_fixes.json"


def load_pron_fixes(path=None):
    """Load homophone pronunciation fixes: [{from, to}, ...].

    'from' is the wording displayed in captions/on-screen; 'to' is a same-length
    homophone fed to edge-tts only, to steer a wrong polyphone reading (e.g.
    一行 -> 一航 so it is spoken yī háng, not yī xíng). Missing/invalid file is
    non-fatal: returns [] and the pipeline runs unchanged.
    """
    f = Path(path).resolve() if path else PRON_FIX_FILE
    if not f.exists():
        print("[pron] no fix dictionary at %s; using raw script" % f, flush=True)
        return []
    try:
        data = json.loads(f.read_text(encoding="utf-8-sig"))
        fixes = data.get("fixes", []) if isinstance(data, dict) else []
    except (OSError, ValueError) as exc:
        print("[pron] WARN: could not read %s: %s; using raw script" % (f, exc), flush=True)
        return []
    pairs = []
    for item in fixes:
        if isinstance(item, dict) and item.get("from") and item.get("to"):
            pairs.append((str(item["from"]), str(item["to"])))
    if pairs:
        print("[pron] loaded %d fix(es) from %s" % (len(pairs), f), flush=True)
    return pairs


def apply_pron_fixes(text, pairs):
    """Replace 'from' tokens with homophone 'to' tokens for TTS input only."""
    for src, dst in pairs:
        text = text.replace(src, dst)
    return text


def restore_srt_text(srt_path, pairs):
    """Put the original wording back into SRT caption lines after TTS.

    Only caption text lines are touched; timing/sequence lines are preserved.
    """
    if not pairs:
        return 0
    raw = Path(srt_path).read_text(encoding="utf-8-sig")
    lines = raw.splitlines(keepends=True)
    out = []
    restored = 0
    for line in lines:
        if SRT_TIME_RE.search(line) or not line.strip() or line.strip().isdigit():
            out.append(line)
            continue
        changed = line
        for src, dst in pairs:
            if dst in changed:
                restored += changed.count(dst)
                changed = changed.replace(dst, src)
        out.append(changed)
    Path(srt_path).write_text("".join(out), encoding="utf-8")
    return restored


def auto_detect_images(out_dir):
    """Find user images under the project so --images is not needed every run.

    Looks in well-known image folders first (images/pictures/photos/图片/素材),
    then loose image files in the project root. Never scans assets/ (the script's
    own copy target) to avoid re-ingesting its own output.
    """
    for name in IMAGE_DIR_NAMES:
        d = out_dir / name
        if d.is_dir():
            found = sorted(f for f in d.iterdir() if f.is_file() and f.suffix.lower() in IMAGE_EXTS)
            if found:
                return str(d)
    loose = sorted(
        f for f in out_dir.iterdir()
        if f.is_file() and f.suffix.lower() in IMAGE_EXTS
    )
    return str(out_dir) if loose else None


def run(cmd, cwd=None, env=None):
    print("+ " + " ".join(str(c) for c in cmd), flush=True)
    r = subprocess.run([str(c) for c in cmd], cwd=cwd, env=env)
    if r.returncode != 0:
        raise SystemExit("FAILED (%d): %s" % (r.returncode, " ".join(str(c) for c in cmd)))


def _env_any(*names):
    """Read the first set env var from names (Windows env names are case-insensitive)."""
    for n in names:
        v = os.environ.get(n)
        if v:
            return v
    return None


def _system_tool_dirs():
    """Common install dirs derived from OS env vars — portable across machines."""
    dirs = []
    for var in ("ProgramFiles", "PROGRAMFILES", "ProgramFiles(x86)",
                "LOCALAPPDATA", "ProgramData", "SCOOP"):
        v = os.environ.get(var)
        if v:
            dirs += [Path(v) / "ffmpeg" / "bin", Path(v) / "bin",
                     Path(v) / "Microsoft" / "WinGet" / "Links"]
    dirs += [Path("/opt/homebrew/bin"), Path("/usr/local/bin"), Path("/usr/bin")]
    return dirs


def _project_tool_dirs(anchor):
    """Project-local tool dirs, e.g. <project>/tools/ffmpeg/bin, searched up the tree.

    Derived from an anchor path the caller already has (out-dir or rendered MP4),
    so no machine-specific absolute path is baked into the skill. A published
    copy simply skips these dirs when they don't exist on another machine.
    """
    dirs = []
    if anchor:
        for parent in list(Path(anchor).resolve().parents)[:5]:
            dirs.append(parent / "tools" / "ffmpeg" / "bin")
            dirs.append(parent / "tools")
    return dirs


def find_ff(anchor=None):
    candidates = [
        _env_any("HYPERFRAMES_FFMPEG_PATH", "FFMPEG_PATH"),
        shutil.which("ffmpeg"),
    ]
    for d in _project_tool_dirs(anchor) + _system_tool_dirs():
        candidates.append(d / ("ffmpeg.exe" if os.name == "nt" else "ffmpeg"))
        candidates.append(d / "ffmpeg")
    for c in candidates:
        if c and Path(c).is_file():
            return Path(c)
    return None


SRT_TIME_RE = re.compile(
    r"(\d{1,2}):(\d{2}):(\d{2})[,.](\d{1,3})\s*-->\s*"
    r"(\d{1,2}):(\d{2}):(\d{2})[,.](\d{1,3})"
)
EXPECTED_DIMS = {
    "landscape": (1920, 1080),
    "portrait": (1080, 1920),
    "square": (1080, 1080),
}


def probe_time_cues(srt):
    """Lightweight SRT timing parse (start/end only), shared by output validation."""
    try:
        text = Path(srt).read_text(encoding="utf-8-sig", errors="replace")
    except OSError:
        return []
    cues = []
    for m in SRT_TIME_RE.finditer(text):
        sh, sm, ss, sms, eh, em, es, ems = m.groups()
        start = int(sh) * 3600 + int(sm) * 60 + int(ss) + int(sms) / (10 ** len(sms))
        end = int(eh) * 3600 + int(em) * 60 + int(es) + int(ems) / (10 ** len(ems))
        cues.append({"start": round(start, 3), "end": round(end, 3)})
    return cues


def verify_tts_outputs(voiceover, srt, line_count):
    """Fail fast if edge-tts returned success but wrote missing/empty/unsynced outputs."""
    issues = []
    if not voiceover.exists():
        issues.append("voiceover audio not created: %s" % voiceover)
    elif voiceover.stat().st_size == 0:
        issues.append("voiceover audio is empty: %s" % voiceover)
    if not srt.exists():
        issues.append("SRT subtitles not created: %s" % srt)
    elif srt.stat().st_size == 0:
        issues.append("SRT subtitles are empty: %s" % srt)
    if issues:
        raise SystemExit("[verify] TTS outputs INVALID: " + "; ".join(issues))

    cues = probe_time_cues(srt)
    if not cues:
        raise SystemExit("[verify] TTS outputs INVALID: no valid SRT cues in %s" % srt)
    if len(cues) != line_count:
        raise SystemExit(
            "[verify] TTS outputs INVALID: script has %d non-empty line(s) but SRT has %d cue(s). "
            "edge-tts split or merged sentences; one line must equal one scene. "
            "Re-split the script (one sentence per line) and retry." % (line_count, len(cues))
        )
    print("[verify] TTS OK: audio %d bytes, %d SRT cues = %d script lines"
          % (voiceover.stat().st_size, len(cues), line_count), flush=True)
    return cues


def find_ffprobe(anchor=None):
    ff = find_ff(anchor)
    candidates = [
        _env_any("HYPERFRAMES_FFPROBE_PATH", "FFPROBE_PATH"),
        shutil.which("ffprobe"),
        str(ff.with_name("ffprobe.exe" if ff.suffix.lower() == ".exe" else "ffprobe")) if ff else None,
    ]
    for d in _project_tool_dirs(anchor) + _system_tool_dirs():
        candidates.append(d / ("ffprobe.exe" if os.name == "nt" else "ffprobe"))
        candidates.append(d / "ffprobe")
    for c in candidates:
        if c and Path(c).is_file():
            return Path(c)
    return None


def probe_video(path, ffprobe):
    """Return duration/width/height/audio presence via ffprobe, or None if unreadable."""
    try:
        r = subprocess.run(
            [str(ffprobe), "-v", "error", "-show_entries",
             "format=duration:stream=index,codec_type,width,height",
             "-of", "json", str(path)],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
        )
        if r.returncode != 0:
            return None
        data = json.loads(r.stdout)
    except (OSError, ValueError):
        return None
    fmt = data.get("format", {}) or {}
    streams = data.get("streams", []) or []
    try:
        duration = float(fmt.get("duration", 0) or 0)
    except (TypeError, ValueError):
        duration = 0.0
    video = next((s for s in streams if s.get("codec_type") == "video"), {})
    audio = [s for s in streams if s.get("codec_type") == "audio"]
    return {
        "duration": duration,
        "width": int(video.get("width", 0) or 0),
        "height": int(video.get("height", 0) or 0),
        "has_audio": bool(audio),
    }


def verify_rendered_mp4(mp4, resolution, expected_duration):
    """Return a list of hard issues with the rendered MP4 (empty means OK)."""
    issues = []
    if not mp4.exists():
        return ["MP4 not created: %s" % mp4]
    size = mp4.stat().st_size
    if size == 0:
        return ["MP4 is empty: %s" % mp4]
    ffprobe = find_ffprobe(mp4)
    if not ffprobe:
        print("[verify] WARN: ffprobe not found; checked file existence/size only", flush=True)
        return issues
    info = probe_video(mp4, ffprobe)
    if info is None:
        return ["ffprobe could not read MP4 metadata (file may be corrupt): %s" % mp4]
    if info["duration"] <= 0:
        issues.append("MP4 duration is %.3fs" % info["duration"])
    tol = max(2.0, expected_duration * 0.05)
    if abs(info["duration"] - expected_duration) > tol:
        issues.append("MP4 duration %.3fs != expected %.3fs (tolerance %.1fs)"
                      % (info["duration"], expected_duration, tol))
    ew, eh = EXPECTED_DIMS.get(resolution, (0, 0))
    if ew and (info["width"], info["height"]) != (ew, eh):
        issues.append("MP4 resolution %dx%d != expected %dx%d"
                      % (info["width"], info["height"], ew, eh))
    if not info["has_audio"]:
        issues.append("MP4 has no audio stream (voiceover missing)")
    if not issues:
        print("[verify] MP4 OK: %.3fs, %dx%d, audio=yes, %d bytes"
              % (info["duration"], info["width"], info["height"], size), flush=True)
    return issues


def find_chrome(anchor=None):
    """Locate an installed Chrome/Chromium without hardcoding a drive letter."""
    candidates = [
        _env_any("CHROME_PATH", "PUPPETEER_EXECUTABLE_PATH"),
    ]
    for exe in ("chrome", "chrome.exe", "google-chrome", "google-chrome.exe",
                "chromium", "chromium.exe", "chromium-browser"):
        found = shutil.which(exe)
        if found:
            candidates.append(found)
    progs = []
    for var in ("ProgramFiles", "PROGRAMFILES", "ProgramFiles(x86)", "LOCALAPPDATA"):
        v = os.environ.get(var)
        if v:
            progs.append(Path(v))
    for base in progs:
        candidates += [
            base / "Google" / "Chrome" / "Application" / "chrome.exe",
            base / "Chromium" / "Application" / "chrome.exe",
        ]
    for d in _system_tool_dirs():
        candidates.append(d / ("chrome.exe" if os.name == "nt" else "chrome"))
    for c in candidates:
        if c and Path(c).exists():
            return Path(c)
    return None


def make_env(anchor=None):
    env = os.environ.copy()
    ff = find_ff(anchor)
    if ff:
        env["HYPERFRAMES_FFMPEG_PATH"] = str(ff)
        fp = ff.with_name("ffprobe.exe" if ff.suffix.lower() == ".exe" else "ffprobe")
        if fp.exists():
            env["HYPERFRAMES_FFPROBE_PATH"] = str(fp)
        # Put the resolved ffmpeg dir on PATH for child processes that scan PATH.
        env["PATH"] = str(ff.parent) + os.pathsep + env.get("PATH", "")
    # Prefer an already-installed Chrome to dodge the throttled headless-shell
    # download; if none is found, leave env untouched and let HyperFrames decide.
    chrome = find_chrome(anchor)
    if chrome:
        env["CHROME_PATH"] = str(chrome)
        env["PUPPETEER_EXECUTABLE_PATH"] = str(chrome)
    return env


def main():
    ap = argparse.ArgumentParser(description="Script-to-video one-shot pipeline")
    ap.add_argument("--script", required=True, help="Plain-text script, one sentence per line")
    ap.add_argument("--out-dir", required=True, help="Project directory (will be created)")
    ap.add_argument("--template", default="statement", choices=["statement", "cards", "minimal"])
    ap.add_argument("--voice", default=DEFAULT_VOICE)
    ap.add_argument("--rate", default="+0%")
    ap.add_argument("--resolution", default="landscape", choices=["landscape", "portrait", "square"])
    ap.add_argument("--brand", default="AI VIDEO PIPELINE")
    ap.add_argument("--title", default="Video")
    ap.add_argument("--images", default=None,
                    help="Comma-separated image files or an image directory. Auto-detected from the project if omitted.")
    ap.add_argument("--no-images", action="store_true",
                    help="Disable automatic image detection even if the project contains images.")
    ap.add_argument("--no-render", action="store_true", help="Stop after building the composition (no check/render)")
    ap.add_argument("--output", default="final.mp4", help="MP4 filename inside out-dir")
    ap.add_argument("--pron-file", default=None,
                    help="Custom pronunciation-fix JSON (default: bundled scripts/pronunciation_fixes.json).")
    ap.add_argument("--no-pron", action="store_true",
                    help="Disable homophone pronunciation fixes (use raw script for TTS).")
    args = ap.parse_args()

    out = Path(args.out_dir).resolve()
    assets = out / "assets"
    subs = out / "subtitles"
    assets.mkdir(parents=True, exist_ok=True)
    subs.mkdir(parents=True, exist_ok=True)

    script = Path(args.script).resolve()
    if not script.exists():
        raise SystemExit("Script file not found: " + str(script))
    line_count = len([ln for ln in script.read_text(encoding="utf-8-sig").splitlines() if ln.strip()])
    if line_count < 1:
        raise SystemExit("Script file is empty")

    # 1) Free voiceover + SRT (one pass, time-aligned).
    voiceover = assets / "voiceover.mp3"
    srt = subs / "captions.srt"
    print("[1/4] edge-tts voiceover + SRT (%d lines)" % line_count, flush=True)

    # Homophone fix: feed a corrected script to TTS so polyphones are pronounced
    # right, then restore the original wording in the SRT. On-screen text comes
    # from the raw script in build_composition.py, so visuals stay as authored.
    pron_pairs = [] if args.no_pron else load_pron_fixes(args.pron_file)
    tts_script = script
    if pron_pairs:
        original_text = script.read_text(encoding="utf-8-sig")
        fixed_text = apply_pron_fixes(original_text, pron_pairs)
        if fixed_text != original_text:
            tts_script = assets / "script.tts.txt"
            tts_script.write_text(fixed_text, encoding="utf-8")
    run([
        sys.executable, "-m", "edge_tts",
        "--voice", args.voice, "--rate", args.rate,
        "--file", str(tts_script),
        "--write-media", str(voiceover),
        "--write-subtitles", str(srt),
        "--no-progress",
    ])
    if tts_script != script:
        n = restore_srt_text(srt, pron_pairs)
        print("[pron] restored %d caption occurrence(s) to original wording" % n, flush=True)

    # 1.2) Fail fast if edge-tts returned success but wrote nothing usable.
    # Also catch the silent-wording bug: one script line must equal one SRT cue.
    print("[verify] TTS outputs + script/SRT alignment", flush=True)
    cues = verify_tts_outputs(voiceover, srt, line_count)
    expected_duration = round(cues[-1]["end"] + 0.2, 3)

    # Resolve images: explicit --images > auto-detect from project > none.
    # --no-images opts out of detection entirely.
    if args.images:
        images_arg = args.images
        print("[img] using explicit --images", flush=True)
    elif args.no_images:
        images_arg = None
        print("[img] auto-detection disabled (--no-images)", flush=True)
    else:
        images_arg = auto_detect_images(out)
        if images_arg:
            print("[img] auto-detected images at: " + images_arg, flush=True)
        else:
            print("[img] no images found; using template background", flush=True)

    # 1.5) Auto-run skill validation (structure + image config) before building.
    validate_cmd = [sys.executable, str(PIPELINE_SCRIPTS / "quick_validate.py"), str(SKILL_DIR)]
    if images_arg:
        validate_cmd += ["--images", images_arg, "--scenes", str(line_count)]
    print("[validate] quick_validate.py (auto)", flush=True)
    run(validate_cmd)

    # 2) Auto composition from script + SRT (+ optional user images).
    print("[2/4] build composition", flush=True)
    index = out / "index.html"
    compose_cmd = [
        sys.executable, str(PIPELINE_SCRIPTS / "build_composition.py"),
        "--srt", str(srt),
        "--audio", "assets/" + voiceover.name,
        "--script", str(script),
        "--out", str(index),
        "--template", args.template,
        "--resolution", args.resolution,
        "--brand", args.brand,
        "--title", args.title,
    ]
    if images_arg:
        compose_cmd += ["--images", images_arg]
    run(compose_cmd)

    if args.no_render:
        print("[done] composition ready at " + str(index))
        return

    env = make_env(out)
    npx = "npx.cmd" if os.name == "nt" else "npx"

    # 3) Gate check.
    print("[3/4] hyperframes check", flush=True)
    run([npx, "--yes", "hyperframes@latest", "check", "--json"], cwd=out, env=env)

    # 4) Render.
    print("[4/4] hyperframes render", flush=True)
    mp4 = out / args.output
    render_cmd = [
        npx, "--yes", "hyperframes@latest", "render",
        "--quality", "looks", "--workers", "2", "--browser-timeout", "120",
        "-o", str(mp4),
    ]
    print("+ " + " ".join(str(c) for c in render_cmd), flush=True)
    # Some builds print a benign trailing command (e.g. telemetry) that gets
    # blocked by a security policy, so a non-zero exit alone is not conclusive.
    # Judge by the rendered artifact, not only by the process return code.
    r = subprocess.run([str(c) for c in render_cmd], cwd=out, env=env)
    issues = verify_rendered_mp4(mp4, args.resolution, expected_duration)
    if issues:
        raise SystemExit("FAILED (render exit %d): %s" % (r.returncode, "; ".join(issues)))
    if r.returncode != 0:
        print("[verify] WARN: render exit code %d but MP4 verified OK; "
              "treating as success (likely a benign trailing command)" % r.returncode,
              flush=True)

    print("[done] " + str(mp4))


if __name__ == "__main__":
    main()
