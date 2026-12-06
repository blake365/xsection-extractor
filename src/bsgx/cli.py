import json

import typer

from . import db
from .config import OUT_DIR
from .http import client

app = typer.Typer(no_args_is_help=True, add_completion=False)


@app.command()
def inventory(area: str = typer.Option(..., help="Area slug from areas/<slug>.json.")):
    """Step 1: list NGMDB maps in an area and tag the ones with cross sections."""
    from .inventory import load_area, run

    a = load_area(area)
    conn = db.connect()
    with client() as c:
        stats = run(conn, c, a)
    print(f"{a['name']}: {stats['maps']} maps, {stats['detailed']} at 1:250k or finer, "
          f"{stats['with_xsec']} with cross sections")


@app.command()
def maps(
    area: str = typer.Option(..., help="Area slug."),
    xsec_only: bool = typer.Option(False, "--xsec-only", help="Only maps with cross sections."),
):
    """Show an area's detailed maps; `*` marks the newest edition of each quad."""
    from .inventory import area_maps, newest_editions

    conn = db.connect()
    rows = area_maps(conn, area, xsec_only=xsec_only)
    newest = newest_editions(rows)
    fetched = {r["ngmdb_id"] for r in conn.execute("SELECT ngmdb_id FROM sheets")}
    for r in rows:
        flags = ("X" if r["has_xsec"] else " ") + ("*" if r["ngmdb_id"] in newest else " ") + \
                ("F" if r["ngmdb_id"] in fetched else " ")
        print(f"[{flags}] {r['ngmdb_id']:>6}  1:{r['scale']:<7} {r['year'] or '':<5} "
              f"{(r['series'] or '')[:30]:30}  {r['title'][:70]}")
    print("\nX = cross section, * = newest edition, F = sheet fetched")


@app.command()
def fetch(
    id: int = typer.Option(None, "--id", help="NGMDB id; default is every entry in sources/sheets.json."),
    force: bool = typer.Option(False, help="Re-download even if already fetched."),
):
    """Download openly available sheets listed in sources/sheets.json."""
    from .sources import fetch as fetch_one
    from .sources import load_sources

    conn = db.connect()
    srcs = [s for s in load_sources() if id is None or s["ngmdb_id"] == id]
    if not srcs:
        raise SystemExit(f"NGMDB {id} has no entry in sources/sheets.json")
    with client(timeout=300) as c:
        for s in srcs:
            path = fetch_one(conn, c, s, force=force)
            print(f"{s['ngmdb_id']}: {path} ({path.stat().st_size / 1e6:.1f} MB)")


@app.command()
def inspect(id: int = typer.Option(..., "--id", help="NGMDB id of a fetched sheet.")):
    """Steps 2–3: find the plate, say how it was made, and list the sections found."""
    import pymupdf

    from .plate import plate_pages, profile
    from .section import find_sections
    from .sources import sheet_path

    conn = db.connect()
    pdf, sha = sheet_path(conn, id)
    doc = pymupdf.open(pdf)
    out = OUT_DIR / str(id) / sha[:16]
    out.mkdir(parents=True, exist_ok=True)
    for pno in plate_pages(doc):
        page = doc[pno]
        prof = profile(page)
        print(json.dumps(prof))
        page.get_pixmap(dpi=40).save(out / f"plate-p{pno + 1}.png")
        if prof["kind"] == "raster":
            continue
        for s in find_sections(page):
            ax = s["axis"]
            print(f"  section {s['label']}–{s['label']}′: {s['n_fills']} filled polygons, "
                  f"{len(s['fill_colors'])} colours; axis {ax['unit']} {min(ax['values']):.0f}–"
                  f"{max(ax['values']):.0f} ({ax['ft_per_pt'] if 'ft_per_pt' in ax else abs(ax['b']):.2f}/pt); "
                  f"trace via {s['trace_method']} with {len(s['trace_pt'] or [])} vertices")
    print(f"previews in {out}")


@app.command()
def check(
    id: int = typer.Option(..., "--id", help="NGMDB id of a fetched sheet."),
    label: str = typer.Option(None, help="Only this section letter."),
    samples: int = typer.Option(400, help="Points sampled along each trace."),
):
    """Steps 3–5: frame, georeference and compare each section with 3DEP."""
    from .check import check_sheet

    conn = db.connect()
    with client() as c:
        recs = check_sheet(conn, c, id, n_samples=samples, only=label)
    for r in recs:
        q, sc = r["qa"], r["scales"]
        print(f"{r['map']['series']} {r['label']}–{r['label']}′  {q['status']}: r={q['corr']:.3f} "
              f"RMSE={q['rmse_ft']:.0f} ft bias={q['bias_ft']:+.0f} ft relief={q['dem_relief_ft']:.0f} ft "
              f"best offset={q['best_offset_m']:+.0f} m (r={q['corr_at_best_offset']:.3f}, "
              f"RMSE {q['rmse_at_best_offset_ft']:.0f} ft)")
        print(f"    trace {r['trace']['length_m'] / 1000:.2f} km via {r['trace']['method']}; "
              f"section/trace length {sc['section_length_vs_trace']:.3f}; "
              f"VE {sc['vertical_exaggeration']:.2f}; face size error "
              f"{r['map_face']['size_check']['max_size_error'] * 100:.2f}%; "
              f"bounds snapped {r['bounds_snap_deg'] * 60:.2f}′; datum {r['datum']['note']}")
        print(f"    transform: {r['datum']['transform']}")
    if not recs:
        print("no sections checked")
