#!/usr/bin/env python3
"""Skill-owned quick validator (extends WorkBuddy's built-in structure check).

Two independent checks, both optional:
  1) Skill structure: SKILL.md frontmatter (name / description / naming rules).
     Pass a skill directory positionally, or omit it (defaults to this skill).
  2) Image configuration (--images): verify the image source exists, contains
     supported images, and has enough of them for the requested scene count.

This file is part of the skill (not WorkBuddy's built-in validator), so it can
carry pipeline-specific --images logic without being overwritten on upgrade.

Usage:
  python quick_validate.py                          # validate this skill's structure
  python quick_validate.py <skill_dir>              # validate a given skill
  python quick_validate.py --images <dir-or-files>  # validate image config only
  python quick_validate.py <skill_dir> --images <path> --scenes 4
"""

import argparse
import re
import sys
from pathlib import Path

IMG_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp"}
SKILL_DIR = Path(__file__).resolve().parent.parent


def validate_structure(skill_path):
    """Mirror WorkBuddy's built-in SKILL.md frontmatter checks."""
    skill_path = Path(skill_path)
    skill_md = skill_path / "SKILL.md"
    if not skill_md.exists():
        return False, ["SKILL.md not found"]
    content = skill_md.read_text(encoding="utf-8")
    if not content.startswith("---"):
        return False, ["No YAML frontmatter found"]
    m = re.match(r"^---\n(.*?)\n---", content, re.DOTALL)
    if not m:
        return False, ["Invalid frontmatter format"]
    fm = m.group(1)
    issues = []
    if "name:" not in fm:
        issues.append("Missing 'name' in frontmatter")
    if "description:" not in fm:
        issues.append("Missing 'description' in frontmatter")
    name_m = re.search(r"name:\s*(.+)", fm)
    if name_m:
        name = name_m.group(1).strip()
        if not re.match(r"^[a-z0-9-]+$", name):
            issues.append("Name '%s' should be hyphen-case" % name)
        if name.startswith("-") or name.endswith("-") or "--" in name:
            issues.append("Name cannot start/end with hyphen or contain '--'")
    desc_m = re.search(r"description:\s*(.+)", fm)
    if desc_m and ("<" in desc_m.group(1) or ">" in desc_m.group(1)):
        issues.append("Description cannot contain angle brackets")
    return (len(issues) == 0), issues


def collect_images(images_arg):
    """Resolve --images into a list of concrete image files."""
    files = []
    for part in images_arg.split(","):
        part = part.strip()
        if not part:
            continue
        p = Path(part)
        if p.is_dir():
            files.extend(sorted(f for f in p.iterdir() if f.is_file() and f.suffix.lower() in IMG_EXTS))
        elif p.is_file() and p.suffix.lower() in IMG_EXTS:
            files.append(p)
    return files


def validate_images(images_arg, scenes):
    """Return (ok, issues, summary) for an image source."""
    issues = []
    p = Path(images_arg.split(",")[0].strip())
    if not p.exists():
        return False, ["Image path not found: %s" % images_arg], None
    files = collect_images(images_arg)
    if not files:
        return False, ["No supported images found (png/jpg/jpeg/webp/gif/bmp): %s" % images_arg], None
    for f in files:
        try:
            size = f.stat().st_size
        except OSError as e:
            issues.append("Cannot read %s: %s" % (f.name, e))
            continue
        if size == 0:
            issues.append("Empty image file: %s" % f.name)
    summary = {"count": len(files), "scenes": scenes}
    if scenes and scenes > 0:
        if len(files) < scenes:
            summary["cycled"] = True
            summary["note"] = "%d images for %d scenes -> cycled (distinct copies made)" % (len(files), scenes)
        else:
            summary["cycled"] = False
    return (len(issues) == 0), issues, summary


def main():
    ap = argparse.ArgumentParser(description="Skill validator with --images support")
    ap.add_argument("skill_dir", nargs="?", default=str(SKILL_DIR),
                    help="Skill directory to validate (defaults to this skill)")
    ap.add_argument("--images", default=None,
                    help="Image directory or comma-separated files to validate")
    ap.add_argument("--scenes", type=int, default=0,
                    help="Expected scene count; checks image quantity (images cycle if fewer)")
    args = ap.parse_args()

    ok = True
    messages = []

    struct_ok, struct_issues = validate_structure(args.skill_dir)
    if not struct_ok:
        ok = False
        messages.append("[structure] FAIL: " + "; ".join(struct_issues))
    else:
        messages.append("[structure] OK: %s" % args.skill_dir)

    if args.images:
        img_ok, img_issues, summary = validate_images(args.images, args.scenes)
        if not img_ok:
            ok = False
            messages.append("[images] FAIL: " + "; ".join(img_issues))
        else:
            line = "[images] OK: %d image(s)" % summary["count"]
            if summary.get("note"):
                line += ", " + summary["note"]
            messages.append(line)

    for msg in messages:
        print(msg, flush=True)
    print("VALID" if ok else "INVALID", flush=True)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
