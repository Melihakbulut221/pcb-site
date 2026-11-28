#!/usr/bin/env python3
"""Turn every projects/<slug>/kicad/ folder into the files the site shows.

For each project with exactly one .kicad_pcb in its kicad/ folder this writes
public/p/<slug>/:

  board.json         board size, stack-up, counts, check results, part boxes
  top.jpg bottom.jpg 3D renders cropped to the board outline
  layers/<L>.svg     one SVG per copper layer, colours replaced by CSS variables
  model.glb          3D model for the browser viewer
  gerbers.zip        Gerbers + drill files for fabrication
  bom.csv            grouped bill of materials
  schematic.pdf      schematic, if a .kicad_sch with the same name exists
  kicad.zip          the KiCad source folder
  media/...          copied from projects/<slug>/media/

Needs kicad-cli (KiCad 10) and Pillow. Point KICAD_CLI at kicad-cli if it is
not on PATH. Usage: python3 tools/export_kicad.py [slug ...]
"""
import csv, io, json, math, os, re, shutil, subprocess, sys, tempfile, zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROJECTS = ROOT / "projects"
OUT = ROOT / "public" / "p"
KICAD_CLI = os.environ.get("KICAD_CLI", "kicad-cli")
RENDER_W = 2400

# --------------------------------------------------------------------------
# Minimal S-expression reader for .kicad_pcb files

def parse_sexpr(text):
    tokens = re.finditer(r'\(|\)|"((?:[^"\\]|\\.)*)"|[^\s()"]+', text)
    stack, cur = [], []
    for m in tokens:
        t = m.group(0)
        if t == "(":
            stack.append(cur); cur = []
        elif t == ")":
            done = cur; cur = stack.pop(); cur.append(done)
        elif t.startswith('"'):
            cur.append(Str(m.group(1).replace('\\"', '"').replace("\\\\", "\\")))
        else:
            cur.append(t)
    return cur[0]


class Str(str):
    """A quoted string, so it is never mistaken for a keyword."""


def kids(node, name):
    return [c for c in node[1:] if isinstance(c, list) and c and c[0] == name]


def kid(node, name):
    k = kids(node, name)
    return k[0] if k else None


def num(x):
    return float(x)

# --------------------------------------------------------------------------
# Board facts

def rot(x, y, deg):
    """KiCad rotates counter-clockwise on screen with y pointing down."""
    a = math.radians(deg)
    return x * math.cos(a) + y * math.sin(a), -x * math.sin(a) + y * math.cos(a)


def shape_points(g):
    """Corner points of a graphic item (line, rect, arc, circle, poly)."""
    pts = []
    for key in ("start", "end", "mid", "center"):
        k = kid(g, key)
        if k:
            pts.append((num(k[1]), num(k[2])))
    if g[0] in ("fp_circle", "gr_circle") and kid(g, "center") and kid(g, "end"):
        cx, cy = map(num, kid(g, "center")[1:3]); ex, ey = map(num, kid(g, "end")[1:3])
        r = math.hypot(ex - cx, ey - cy)
        pts += [(cx - r, cy - r), (cx + r, cy + r)]
    pl = kid(g, "pts")
    if pl:
        pts += [(num(p[1]), num(p[2])) for p in kids(pl, "xy")]
    return pts


def layer_of(node):
    l = kid(node, "layer")
    return str(l[1]) if l else ""


def board_facts(pcb_path):
    tree = parse_sexpr(pcb_path.read_text(encoding="utf-8"))

    # outline
    xs, ys = [], []
    for g in tree[1:]:
        if isinstance(g, list) and g and str(g[0]).startswith("gr_") and layer_of(g) == "Edge.Cuts":
            for x, y in shape_points(g):
                xs.append(x); ys.append(y)
    if not xs:
        raise SystemExit(f"{pcb_path}: no Edge.Cuts outline")
    x0, y0, x1, y1 = min(xs), min(ys), max(xs), max(ys)

    # copper layers and stack-up
    copper = [str(l[1]) for l in kid(tree, "layers")[1:] if isinstance(l, list) and str(l[1]).endswith(".Cu")]
    general = kid(tree, "general")
    thickness = num(kid(general, "thickness")[1]) if general is not None and kid(general, "thickness") else None
    stack = []
    su = kid(kid(tree, "setup") or ["setup"], "stackup")
    if su is not None:
        for l in kids(su, "layer"):
            t = kid(l, "type"); th = kid(l, "thickness")
            stack.append({"layer": str(l[1]), "type": str(t[1]) if t else "",
                          "thickness_mm": num(th[1]) if th else None})
    cu_thick = {s["layer"]: s["thickness_mm"] for s in stack if s["type"] == "copper"}

    vias = len(kids(tree, "via"))
    nets = set()

    parts = []
    for fp in kids(tree, "footprint"):
        side = "B" if layer_of(fp) == "B.Cu" else "F"
        at = kid(fp, "at"); fx, fy = num(at[1]), num(at[2]); fr = num(at[3]) if len(at) > 3 and at[3] != "unlocked" else 0.0
        props = {str(p[1]): str(p[2]) for p in kids(fp, "property")}
        name = str(fp[1]).split(":")[-1]

        def to_board(px, py):
            dx, dy = rot(px, py, fr)
            return fx + dx, fy + dy

        crt, pads = [], []
        for g in fp[1:]:
            if not isinstance(g, list) or not g:
                continue
            if str(g[0]) in ("fp_line", "fp_rect", "fp_arc", "fp_circle", "fp_poly"):
                crt += [to_board(*p) for p in shape_points(g)]
            if g[0] == "pad":
                pa = kid(g, "at"); sz = kid(g, "size")
                px, py = num(pa[1]), num(pa[2]); pr = num(pa[3]) if len(pa) > 3 else fr
                w, h = (num(sz[1]), num(sz[2])) if sz else (0.0, 0.0)
                cx, cy = to_board(px, py)
                for sx, sy in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)):
                    dx, dy = rot(sx, sy, pr)
                    pads.append((cx + dx, cy + dy))
                n = kid(g, "net")
                if n is not None and len(n) > 1:
                    nets.add(str(n[-1]))
        pts = crt + pads or [(fx, fy)]
        bx0, by0 = min(p[0] for p in pts), min(p[1] for p in pts)
        bx1, by1 = max(p[0] for p in pts), max(p[1] for p in pts)
        parts.append({
            "ref": props.get("Reference", "?"), "value": props.get("Value", ""), "footprint": name,
            "side": side, "x": round(fx - x0, 3), "y": round(fy - y0, 3),
            "box": [round(bx0 - x0, 3), round(by0 - y0, 3), round(bx1 - bx0, 3), round(by1 - by0, 3)],
        })

    nets.discard("")
    return {
        "width_mm": round(x1 - x0, 2), "height_mm": round(y1 - y0, 2), "thickness_mm": thickness,
        "copper_layers": [{"name": c, "thickness_um": round(cu_thick[c] * 1000) if cu_thick.get(c) else None} for c in copper],
        "stackup": stack, "vias": vias, "nets": len(nets), "parts": parts,
    }

# --------------------------------------------------------------------------
# kicad-cli steps

def cli(*args, check=True):
    r = subprocess.run([KICAD_CLI, *map(str, args)], capture_output=True, text=True)
    if check and r.returncode != 0:
        raise RuntimeError(f"kicad-cli {' '.join(map(str, args[:3]))} failed:\n{r.stdout}\n{r.stderr}")
    return r


def render_side(pcb, side, aspect, dest, tmp):
    """Render one side, then crop the transparent margin away."""
    from PIL import Image
    h = int(RENDER_W / aspect * 1.25)
    probe = tmp / f"probe_{side}.png"
    cli("pcb", "render", "--side", side, "--width", 800, "--height", int(h / 3), "--background", "transparent",
        "--quality", "basic", "--zoom", 1, "-o", probe, pcb)
    a = Image.open(probe).getchannel("A")
    bx = a.point(lambda v: 255 if v > 250 else 0).getbbox()
    fw, fh = (bx[2] - bx[0]) / a.width, (bx[3] - bx[1]) / a.height
    zoom = round(min(0.94 / fw, 0.94 / fh), 3)
    full = tmp / f"render_{side}.png"
    cli("pcb", "render", "--side", side, "--width", RENDER_W, "--height", h, "--background", "transparent",
        "--quality", "high", "--zoom", zoom, "-o", full, pcb)
    im = Image.open(full).convert("RGBA")
    bx = im.getchannel("A").point(lambda v: 255 if v > 250 else 0).getbbox()
    im = im.crop(bx)
    bg = Image.new("RGB", im.size, (30, 58, 42)); bg.paste(im, mask=im.getchannel("A"))
    bg.save(dest, quality=86)


LAYER_COLOURS = {  # KiCad's default plot colours -> CSS variables set by the page
    "fill:#FFFFFF": "fill:var(--drill)",
    "stroke:#D0D2CD": "stroke:var(--edge)",
}


def export_layers(pcb, layers, dest, tmp):
    dest.mkdir(parents=True, exist_ok=True)
    svgdir = tmp / "svg"; svgdir.mkdir()
    cli("pcb", "export", "svg", "--mode-multi", "--layers", ",".join(layers), "--cl", "Edge.Cuts",
        "--page-size-mode", 2, "--exclude-drawing-sheet", "--drill-shape-opt", 2, "-o", svgdir, pcb)
    for layer in layers:
        src = next(svgdir.glob(f"*-{layer.replace('.', '_')}.svg"))
        s = src.read_text(encoding="utf-8")
        s = re.sub(r"<\?xml.*?\?>|<!DOCTYPE.*?>|<title>.*?</title>|<desc>.*?</desc>", "", s, flags=re.S)
        for k, v in LAYER_COLOURS.items():
            s = s.replace(k, v)
        # whatever colour is left on filled copper becomes the copper colour
        s = re.sub(r"fill:#[0-9A-Fa-f]{6}", lambda m: m.group(0) if m.group(0) == "fill:#000000" else "fill:var(--cu)", s)
        s = re.sub(r'width="[^"]*mm" height="[^"]*mm"', 'width="100%"', s, count=1)
        (dest / f"{layer.replace('.', '_')}.svg").write_text(s.strip(), encoding="utf-8")


FAB_LAYERS = ["F.Paste", "F.Silkscreen", "F.Mask", "B.Mask", "B.Silkscreen", "B.Paste", "Edge.Cuts"]


def export_fab(pcb, copper, dest, tmp):
    g = tmp / "gerbers"; g.mkdir()
    cli("pcb", "export", "gerbers", "--layers", ",".join(copper + FAB_LAYERS), "-o", g, pcb)
    cli("pcb", "export", "drill", "--format", "excellon", "--generate-map", "--map-format", "pdf", "-o", str(g) + "/", pcb)
    with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(g.iterdir()):
            z.write(f, f.name)


def check_counts(pcb, sch, tmp):
    """Violation counts from DRC (with schematic parity) and ERC, and unrouted connections; None if a check could not run."""
    out = {"drc": None, "erc": None, "parity": None, "unrouted": None}
    rep = tmp / "drc.json"
    args = ["pcb", "drc", "--format", "json", "--severity-error"] + (["--schematic-parity"] if sch else [])
    cli(*args, "-o", rep, pcb, check=False)
    if rep.exists():
        d = json.loads(rep.read_text())
        out["drc"] = len(d.get("violations", []))
        out["unrouted"] = len(d.get("unconnected_items", []))     # connections still to route, shown apart
        if sch:
            out["parity"] = len(d.get("schematic_parity", []))
    if sch:
        rep = tmp / "erc.json"
        cli("sch", "erc", "--format", "json", "--severity-error", "-o", rep, sch, check=False)
        if rep.exists():
            d = json.loads(rep.read_text())
            out["erc"] = sum(len(s.get("violations", [])) for s in d.get("sheets", []))
    return out


def write_bom(parts, dest):
    groups = {}
    for p in parts:
        groups.setdefault((p["value"], p["footprint"]), []).append(p["ref"])
    nat = lambda r: [int(t) if t.isdigit() else t for t in re.split(r"(\d+)", r)]
    rows = sorted(([sorted(v, key=nat), k[0], k[1]] for k, v in groups.items()), key=lambda r: nat(r[0][0]))
    with open(dest, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Qty", "References", "Value", "Footprint"])
        for refs, val, fp in rows:
            w.writerow([len(refs), " ".join(refs), val, fp])

# --------------------------------------------------------------------------

def export_project(proj):
    kdir = proj / "kicad"
    boards = sorted(kdir.glob("*.kicad_pcb")) if kdir.is_dir() else []
    out = OUT / proj.name
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    if (proj / "media").is_dir():
        shutil.copytree(proj / "media", out / "media")
    if len(boards) != 1:
        print(f"[{proj.name}] no single .kicad_pcb in kicad/, copied media only")
        return
    pcb = boards[0]
    sch = pcb.with_suffix(".kicad_sch")
    sch = sch if sch.exists() else None
    print(f"[{proj.name}] {pcb.name}")

    facts = board_facts(pcb)
    copper = [c["name"] for c in facts["copper_layers"]]
    aspect = facts["width_mm"] / facts["height_mm"]
    with tempfile.TemporaryDirectory() as t:
        tmp = Path(t)
        for side, name in (("top", "top.jpg"), ("bottom", "bottom.jpg")):
            render_side(pcb, side, aspect, out / name, tmp); print(f"  render {side}")
        export_layers(pcb, copper, out / "layers", tmp); print("  layers")
        cli("pcb", "export", "glb", "--subst-models", "--include-tracks", "--include-pads", "--include-zones",
            "--include-soldermask", "--include-silkscreen", "-o", out / "model.glb", pcb); print("  3D model")
        export_fab(pcb, copper, out / "gerbers.zip", tmp); print("  gerbers")
        if sch:
            cli("sch", "export", "pdf", "-o", out / "schematic.pdf", sch); print("  schematic")
        facts["checks"] = check_counts(pcb, sch, tmp); print(f"  checks {facts['checks']}")
    write_bom(facts["parts"], out / "bom.csv")
    with zipfile.ZipFile(out / "kicad.zip", "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(kdir.rglob("*")):
            if f.is_file() and not f.name.endswith((".kicad_prl", ".lck")) and "-backups" not in str(f):
                z.write(f, f.relative_to(kdir))
    facts["source"] = pcb.name
    facts["kicad_version"] = cli("version").stdout.strip()
    files = {}
    for f in ("gerbers.zip", "kicad.zip", "bom.csv", "schematic.pdf", "model.glb"):
        if (out / f).exists():
            files[f] = (out / f).stat().st_size
    facts["files"] = files
    (out / "board.json").write_text(json.dumps(facts, indent=1), encoding="utf-8")
    print(f"  done: {facts['width_mm']} x {facts['height_mm']} mm, {len(copper)} layers, {len(facts['parts'])} parts")


def main():
    wanted = set(sys.argv[1:])
    projs = [p for p in sorted(PROJECTS.iterdir()) if p.is_dir() and (not wanted or p.name in wanted)]
    if not projs:
        raise SystemExit("no projects found")
    for p in projs:
        export_project(p)


if __name__ == "__main__":
    main()
