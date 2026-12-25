"""Copy a few released sections into examples/ for the README.

    uv run python tools/examples.py [~/bsg-cross/release]

For each section in EXAMPLES: the printed drawing as released (scaled down to
1,800 px wide), the section drawn from its released record, and that record
(SPEC.md). The drawing is what the data says, not the check plot: each
polygon in its unit's legend color and labeled with the map's own symbol,
faults as heavy lines, at the vertical exaggeration printed on the map so its
shapes can be laid beside the print, with the 3DEP ground surface over it and
the units' names from the map's legend below (not their ages, which
legends read off scans often give mixed with a group's name). Only sections from
public-domain sheets belong here.
"""

import glob
import json
import shutil
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402
from matplotlib.ticker import FuncFormatter  # noqa: E402
from PIL import Image  # noqa: E402
from shapely import make_valid  # noqa: E402
from shapely.geometry import Polygon, box  # noqa: E402
from shapely.ops import polylabel  # noqa: E402

from bsgx.config import HOME, OUT_DIR, REPO_ROOT  # noqa: E402

# (NGMDB id, section label, a short name for the files)
EXAMPLES = [
    (96925, "C", "fish-creek-C"),
    (9171, "A", "moccasin-A"),
    (2349, "S3", "pisgah-S3"),
]
WIDTH = 1800
FT = 0.3048
# DejaVu (matplotlib's own) lacks the Cambrian Ꞓ; a glyph a font lacks falls
# back to the next on the list (STIX Two Text comes with macOS).
FONT = ["DejaVu Sans", "STIX Two Text"]


def _rgb(text) -> tuple | None:
    try:
        r, g, b = (int(v) / 255 for v in str(text).split(","))
        return r, g, b
    except ValueError:
        return None


def _polygons(rec: dict) -> list[tuple]:
    out = []
    for p in rec["MapUnitPolys"]:
        g = Polygon(p["coordinates"][0], p["coordinates"][1:])
        g = g if g.is_valid else make_valid(g)
        out += [(part, p) for part in getattr(g, "geoms", [g]) if part.geom_type == "Polygon"]
    return out


def _ground(ngmdb_id: int, label: str) -> tuple[list, list] | None:
    """The 3DEP profile `check` sampled along the line, in meters."""
    recs = sorted(glob.glob(str(OUT_DIR / str(ngmdb_id) / "*" / f"{label}.json")), key=lambda p: Path(p).stat().st_mtime)
    prof = json.loads(Path(recs[-1]).read_text()).get("profile") if recs else None
    if not prof:
        return None
    return list(prof["distance_m"]), [v * FT if v is not None else None for v in prof["dem_ft"]]


def draw(rec: dict, ground, path: Path) -> None:
    """The section as the released record has it (see the module's docstring)."""
    polys = _polygons(rec)
    dmu = {d["MapUnit"]: d for d in rec["DescriptionOfMapUnits"] if isinstance(d, dict)}
    ve = float(rec.get("PrintedVerticalExaggeration") or 1.0)

    def colour(p):
        """Its unit's color in the map's legend, as QGIS shows it (SPEC §5.6), else its own on the drawing."""
        d = dmu.get(p["MapUnit"]) or {}
        return _rgb(d.get("AreaFillRGB")) or _rgb(p.get("FillRGB")) or (0.85, 0.85, 0.85)

    seen: dict[str, list] = {}
    for _, p in polys:
        if _rgb(p.get("FillRGB")):
            seen.setdefault(p["MapUnit"], []).append(_rgb(p["FillRGB"]))

    def unit_colour(u):
        """A unit's swatch: as its polygons, the commonest of theirs where the legend has none."""
        cs = seen.get(u)
        return _rgb((dmu.get(u) or {}).get("AreaFillRGB")) or (max(set(cs), key=cs.count) if cs else colour({"MapUnit": u}))

    x0 = min(g.bounds[0] for g, _ in polys)
    x1 = max(g.bounds[2] for g, _ in polys)
    y0 = min(g.bounds[1] for g, _ in polys)
    y1 = max(g.bounds[3] for g, _ in polys)
    if ground:
        y1 = max(y1, max(v for v in ground[1] if v is not None))
    pad = 0.05 * (y1 - y0)
    units = sorted({p["MapUnit"] for _, p in polys if p["MapUnit"] in dmu and not p["MapUnit"].startswith("UNID")},
                   key=lambda u: (str(dmu[u].get("HierarchyKey") or "~"), u))
    # Inches: the axes take the section's own shape at the printed exaggeration.
    W, left, right, top, under = 14.0, 0.75, 0.25, 0.12, 0.5
    aw = W - left - right
    shape = ve * (y1 - y0 + 2 * pad) / (x1 - x0)
    ah = min(6.0, max(1.0, aw * shape))
    aw = min(aw, ah / shape)
    leg = 0.165 * -(-(len(units) + bool(ground)) // 3) + 0.1
    H = top + ah + under + leg
    fig = plt.figure(figsize=(W, H), dpi=130)
    ax = fig.add_axes([left / W, (leg + under) / H, aw / W, ah / H])
    for g, p in polys:
        ax.fill(*g.exterior.xy, color=colour(p), linewidth=0.35, edgecolor=(0.25, 0.25, 0.25))
        for hole in g.interiors:
            ax.fill(*hole.xy, color="white", linewidth=0)
    for ln in rec["ContactsAndFaults"]:
        if "fault" in (ln.get("Type") or "") and "not distinguished" not in ln["Type"]:
            xs, ys = zip(*ln["coordinates"])
            ax.plot(xs, ys, color="black", linewidth=1.6, solid_capstyle="round")
    if ground:
        ax.plot(*ground, color="black", linewidth=1.0)
    ax.set_xlim(x0, x1)
    ax.set_ylim(y0 - pad, y1 + pad)
    ax.set_aspect(ve, adjustable="datalim")
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v / 1000:g}"))
    ax.set_xlabel("km along the section line", fontsize=8, family=FONT)
    ax.set_ylabel("elevation (m)", fontsize=8, family=FONT)
    ax.tick_params(labelsize=7)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)

    # Each polygon's symbol, where it fits inside the polygon as drawn.
    fig.canvas.draw()
    to_px = ax.transData.transform
    renderer = fig.canvas.get_renderer()
    for g, p in polys:
        sym = p.get("Label") or (dmu.get(p["MapUnit"]) or {}).get("Label")
        if not sym or p["MapUnit"].startswith("UNID"):
            continue
        px = Polygon(to_px(list(g.exterior.coords)), [to_px(list(h.coords)) for h in g.interiors])
        if not px.is_valid:
            px = make_valid(px)
            px = max(getattr(px, "geoms", [px]), key=lambda q: q.area)
            if px.geom_type != "Polygon":
                continue
        if px.area < 120:
            continue
        at = polylabel(px, tolerance=1.0)
        r, gg, b = colour(p)
        ink = "white" if 0.299 * r + 0.587 * gg + 0.114 * b < 0.45 else "black"
        xy = ax.transData.inverted().transform((at.x, at.y))
        for size in (8, 6.5):
            t = ax.text(*xy, sym, fontsize=size, family=FONT, color=ink, ha="center", va="center")
            bb = t.get_window_extent(renderer)
            if px.contains(box(bb.x0 - 1, bb.y0 - 1, bb.x1 + 1, bb.y1 + 1)):
                break
            t.remove()

    from matplotlib.lines import Line2D
    handles = [Line2D([], [], color="black", linewidth=1.0, label="3DEP ground surface")] if ground else []
    for u in units:
        d = dmu[u]
        name = " ".join(str(d.get("Name") or "").split())
        name = name if not name.isupper() else name.capitalize()
        text = f"{d.get('Label') or u}   {name}"
        handles.append(Patch(facecolor=unit_colour(u), edgecolor=(0.25, 0.25, 0.25), linewidth=0.4,
                             label=text if len(text) <= 62 else text[:60] + "…"))
    if handles:
        fig.legend(handles=handles, loc="lower left", bbox_to_anchor=(left / W, 0.02 / H), ncol=3, frameon=False,
                   prop={"family": FONT, "size": 7.5}, handlelength=1.6, columnspacing=1.6, borderaxespad=0.2)
    fig.savefig(path, facecolor="white")
    plt.close(fig)


def main(release: Path) -> None:
    out = REPO_ROOT / "examples"
    out.mkdir(exist_ok=True)
    for ngmdb_id, label, name in EXAMPLES:
        uid = f"ngmdb-{ngmdb_id}-{label}"
        rec_path = release / f"ngmdb-{ngmdb_id}" / "sections" / f"{uid}.json"
        rec = json.loads(rec_path.read_text())
        if not rec.get("LicenseVerified"):
            raise SystemExit(f"{uid}: license not verified; not an example")
        shutil.copy(rec_path, out / f"{name}.json")

        img = Image.open(release / f"ngmdb-{ngmdb_id}" / "images" / f"{uid}.png").convert("RGB")
        if img.width > WIDTH:
            img = img.resize((WIDTH, round(img.height * WIDTH / img.width)), Image.LANCZOS)
        img.save(out / f"{name}-printed.png", optimize=True)

        draw(rec, _ground(ngmdb_id, label), out / f"{name}-extracted.png")

        qa = rec["QA"]
        print(f"{name}: {rec['Label']}, {qa.get('QAStatus')}, {len(rec['MapUnitPolys'])} polygons, "
              f"{rec['LengthMeters'] / 1000:.1f} km")


if __name__ == "__main__":
    main(Path(sys.argv[1]).expanduser() if len(sys.argv) > 1 else HOME / "release")
