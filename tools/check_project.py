#!/usr/bin/env python3
"""Check a project folder before it goes into a pull request.

    python3 tools/check_project.py projects/<name>            layout, project.md fields, sizes
    python3 tools/check_project.py projects/<name> --export   also run tools/export_kicad.py on it

Standard library only. Exit code 1 when something must be fixed; warnings do not fail.
"""
import os
import re
import subprocess
import sys

MAX_PROJECT = 25e6
MAX_FILE = 10e6
REQUIRED = ("title", "summary", "status", "date")
GENERATED = re.compile(r"(\.kicad_prl|\.zip|\.g[btm][lsopx0-9]?|\.drl|\.gbr|\.lck|-backups|\.bak|~)$", re.I)
ALLOWED_TOP = {"kicad", "media", "project.md"}
SLUG = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")


def front_matter(text):
    """Top-level keys and the author block of the YAML front matter (no YAML library needed)."""
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n", text, re.S)
    if not m:
        return None, {}
    keys, author, in_author = set(), {}, False
    for line in m.group(1).splitlines():
        k = re.match(r"^([A-Za-z]\w*):(.*)$", line)
        if k:
            keys.add(k.group(1))
            in_author = k.group(1) == "author"
            continue
        a = re.match(r"^\s+(name|github|url):\s*\"?([^\"#]*?)\"?\s*(#.*)?$", line)
        if in_author and a:
            author[a.group(1)] = a.group(2).strip()
    return keys, author


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) != 1:
        sys.exit(__doc__)
    folder = os.path.normpath(args[0])
    errors, warnings = [], []
    err, warn = errors.append, warnings.append
    slug = os.path.basename(folder)

    if not os.path.isdir(folder):
        sys.exit(f"{folder} is not a folder")
    if os.path.basename(os.path.dirname(os.path.abspath(folder))) != "projects":
        err("the folder must sit directly in projects/")
    if not SLUG.match(slug):
        err(f"folder name '{slug}' must be lowercase words joined by dashes (it becomes the page address)")

    for name in os.listdir(folder):
        if name not in ALLOWED_TOP and not name.startswith("."):
            warn(f"'{name}' is not used by the site (only kicad/, media/ and project.md are)")

    kicad = os.path.join(folder, "kicad")
    pcbs = sorted(f for f in os.listdir(kicad) if f.endswith(".kicad_pcb")) if os.path.isdir(kicad) else []
    if not os.path.isdir(kicad):
        err("kicad/ is missing")
    elif len(pcbs) != 1:
        err(f"kicad/ must hold exactly one .kicad_pcb, found {len(pcbs)}")
    else:
        stem = pcbs[0][: -len(".kicad_pcb")]
        if not os.path.exists(os.path.join(kicad, stem + ".kicad_sch")):
            warn(f"no {stem}.kicad_sch next to the board: no schematic PDF, BOM groups or ERC")
        if not os.path.exists(os.path.join(kicad, stem + ".kicad_pro")):
            warn(f"no {stem}.kicad_pro: KiCad will use default rules for DRC")

    total = 0
    for root, dirs, files in os.walk(folder):
        dirs[:] = [d for d in dirs if not d.startswith(".")]
        for f in files:
            p = os.path.join(root, f)
            size = os.path.getsize(p)
            total += size
            rel = os.path.relpath(p, folder)
            if size > MAX_FILE:
                err(f"{rel} is {size / 1e6:.1f} MB (limit {MAX_FILE / 1e6:.0f} MB per file)")
            if GENERATED.search(f) or "-backups" in root:
                warn(f"{rel} looks generated or a backup; the site makes its own outputs, leave it out")
    if total > MAX_PROJECT:
        err(f"the project is {total / 1e6:.1f} MB (limit {MAX_PROJECT / 1e6:.0f} MB)")

    md = os.path.join(folder, "project.md")
    if not os.path.exists(md):
        err("project.md is missing")
    else:
        with open(md, encoding="utf-8") as f:
            text = f.read()
        keys, author = front_matter(text)
        if keys is None:
            err("project.md must start with front matter between two --- lines")
        else:
            for k in REQUIRED:
                if k not in keys:
                    err(f"project.md needs '{k}:'")
            if "author" not in keys:
                warn("no 'author:' in project.md: the board would be listed under the site owner")
            elif not author.get("name"):
                err("author needs a name")
            if author.get("github") and not re.match(r"^[A-Za-z0-9-]+$", author["github"]):
                err("author.github must be the user name only, not a URL")
            for src in re.findall(r"src:\s*\"?([^\"\n]+?)\"?\s*$", text, re.M):
                if not os.path.exists(os.path.join(folder, src.strip())):
                    err(f"project.md points to {src.strip()}, which is not in the folder")

    if "--export" in sys.argv and not errors:
        here = os.path.dirname(os.path.abspath(__file__))
        print(f"Running the export for {slug} ...")
        r = subprocess.run([sys.executable, os.path.join(here, "export_kicad.py"), slug], cwd=os.path.dirname(here))
        if r.returncode:
            err("the export failed (see above)")

    for w in warnings:
        print(f"warning: {w}")
    for e in errors:
        print(f"error:   {e}")
    if errors:
        sys.exit(1)
    print(f"{slug}: ready for a pull request ({total / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
