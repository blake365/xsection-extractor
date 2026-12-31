import json
from pathlib import Path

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
            for path in fetch_one(conn, c, s, force=force):
                print(f"{s['ngmdb_id']}: {path} ({path.stat().st_size / 1e6:.1f} MB)")


@app.command()
def inspect(id: int = typer.Option(..., "--id", help="NGMDB id of a fetched sheet.")):
    """Steps 2–3: find the plates, say how each was made, and list the sections found."""
    from .plate import open_sheet, plate_pages, profile
    from .section import find_sections
    from .sources import sheet_files

    conn = db.connect()
    for pdf, sha, member in sheet_files(conn, id):
        doc = open_sheet(pdf)
        out = OUT_DIR / str(id) / sha[:16]
        out.mkdir(parents=True, exist_ok=True)
        print(f"{pdf.name}{f'  ({member})' if member else ''}: {doc.page_count} pages")
        for pno in plate_pages(doc):
            page = doc[pno]
            prof = profile(page)
            print("  " + json.dumps(prof))
            page.get_pixmap(dpi=30).save(out / f"plate-p{pno + 1}.png")
            if prof["kind"] == "raster":
                continue
            for s in find_sections(page):
                ax = s["axis"]
                print(f"    section {s['label']}–{s['label']}′: {s['n_fills']} filled polygons, "
                      f"{len(s['fill_colors'])} colors; axis {ax['unit']} {min(ax['values']):.0f}–"
                      f"{max(ax['values']):.0f}; trace via {s['trace_method']} with "
                      f"{len(s['trace_pt'] or [])} vertices")
        print(f"  previews in {out}")


@app.command()
def check(
    id: int = typer.Option(..., "--id", help="NGMDB id of a fetched sheet."),
    label: str = typer.Option(None, help="Only this section letter."),
    samples: int = typer.Option(400, help="Points sampled along each trace."),
    saved: bool = typer.Option(False, "--saved", help="Start from where the last check placed the sections, if no code "
                                                      "or input that placed them has changed since."),
):
    """Steps 3–5: frame, georeference and compare each section with 3DEP."""
    from .check import check_map

    from . import dem, vision

    conn = db.connect()
    try:
        with client() as c:
            recs = check_map(conn, c, id, n_samples=samples, only=label, saved=saved)
    except dem.NoAnswer as e:
        raise SystemExit(f"3DEP did not answer ({e}).\nThis map's check did not run to its end; run it again. "
                         "What the service did answer is cached.")
    except vision.UsageLimit as e:
        raise SystemExit(f"vision usage limit: {e}\nNothing was recorded for this map; run it again after the reset.")
    if vision.failed_calls:
        print(f"{vision.failed_calls} vision call(s) got no reply; they are asked again on the next run")
    if vision.not_cached:
        print(f"{vision.not_cached} vision question(s) were not in the cache (BSGX_VISION=cache) and went unanswered")
    from . import classify
    if classify.failed_calls:
        print(f"{classify.failed_calls} classifier call(s) got no answer; those sections were read as without it")
    if classify.not_cached:
        print(f"{classify.not_cached} classifier question(s) were not in the cache (BSGX_CLASSIFIER=cache) and went unanswered")
    for r in recs:
        q, sc = r["qa"], r["scales"]
        print(f"{r['map']['series']} {r['label']}–{r['label']}′  {q['status']}: r={q['corr']:.3f} "
              f"RMSE={q['rmse_ft']:.0f} ft bias={q['bias_ft']:+.0f} ft relief={q['dem_relief_ft']:.0f} ft "
              f"best offset={q['best_offset_m']:+.0f} m (r={q['corr_at_best_offset']:.3f}, "
              f"RMSE {q['rmse_at_best_offset_ft']:.0f} ft)")
        print(f"    surface {r['section'].get('surface_method', '-')}; "
              f"trace {r['trace']['length_m'] / 1000:.2f} km via {r['trace']['method']} on {r['trace']['plate']}; "
              f"section/trace length {sc['section_length_vs_trace']:.3f}; "
              f"VE {sc['vertical_exaggeration']:.2f}; face size error "
              f"{r['map_face']['size_check']['max_size_error'] * 100:.2f}% ({r['map_face'].get('source', 'vector')}); "
              f"bounds snapped {r['bounds_snap_deg'] * 60:.2f}′; datum {r['datum']['note']}")
        print(f"    transform: {r['datum']['transform']}")
    if not recs:
        print("no sections checked")


@app.command()
def status(area: str = typer.Option(None, help="Limit to one area slug.")):
    """Every extracted section and where it stands in QA."""
    conn = db.connect()
    rows = conn.execute(
        """SELECT s.*, m.series, m.year, m.scale FROM sections s JOIN maps m USING (ngmdb_id)
           WHERE (? IS NULL OR s.ngmdb_id IN (SELECT ngmdb_id FROM area_maps WHERE area = ?))
           ORDER BY m.series, s.label""",
        (area, area),
    ).fetchall()
    for r in rows:
        rec = json.loads(Path(r["record_path"]).read_text())
        q = rec.get("qa", {})
        sec = rec.get("section", {})
        fit = (f"r={q['corr_at_best_offset']:.3f} RMSE {q['rmse_at_best_offset_ft']:.0f} ft "
               f"@ {q['best_offset_m']:+.0f} m") if "corr" in q else ""
        print(f"{r['status']:12} {r['series'][:34]:34} {r['label']}–{r['label']}′  "
              f"{rec['plate']['kind']:6} {sec.get('surface_method', ''):18} "
              f"{rec.get('trace', {}).get('method', '-'):15} {fit}"
              + (f"  [{'; '.join(q['reasons'])}]" if q.get("reasons") else ""))
    counts = {}
    for r in rows:
        counts[r["status"]] = counts.get(r["status"], 0) + 1
    print("\n" + ", ".join(f"{k}: {v}" for k, v in sorted(counts.items())))
    # maps whose check was stopped before its end, and maps skipped with a reason
    marked = conn.execute(
        """SELECT c.*, m.series FROM checks c JOIN maps m USING (ngmdb_id)
           WHERE (c.finished_at IS NULL OR c.note IS NOT NULL)
             AND (? IS NULL OR c.ngmdb_id IN (SELECT ngmdb_id FROM area_maps WHERE area = ?))
           ORDER BY m.series""", (area, area)).fetchall()
    for r in marked:
        print(f"{r['series'][:34]:34} " + (f"skipped: {r['note']}" if r["note"] else
                                           f"check begun {r['started_at']} and not finished: its sections are held out of a release"))


@app.command()
def publish(
    review: bool = typer.Option(True, "--review/--pass-only", help="Include sections in review."),
):
    """Build publish/: one product per section, index.geojson, and the viewer."""
    from .publish import PUBLISH_DIR
    from .publish import publish as build
    from .viewer import write_viewer

    conn = db.connect()
    statuses = ("qa_pass", "qa_review") if review else ("qa_pass",)
    manifest = build(conn, statuses)
    page = write_viewer(PUBLISH_DIR, manifest)
    print(json.dumps(manifest, indent=1))
    print(f"viewer: {page}")


@app.command()
def review(
    port: int = typer.Option(8765, help="Port on 127.0.0.1."),
    browser: bool = typer.Option(True, "--open/--no-open", help="Open the page in a browser."),
    status: bool = typer.Option(False, "--status", help="Print the decisions and how they stand; don't serve."),
    reviewer: str = typer.Option(None, "--reviewer",
                                 help="Who is deciding (default BSGX_REVIEWER, else git's user.name)."),
):
    """Look at sections and decide on them: accept, reject, move the line, fix
    the heights, and judge the unit polygons laid over the drawing. Decisions
    are kept in reviews/<ngmdb_id>.json, each saying who made it."""
    import os

    from . import review as rv
    from . import reviewui

    if reviewer:
        os.environ["BSGX_REVIEWER"] = reviewer
    if not status:
        reviewui.serve(port, browser)
        return
    entries = rv.load()
    recs = reviewui.records(db.connect())
    matched = set()
    for rec in recs.values():
        e = rv.find_for(entries, rec)
        if not e:
            continue
        matched.add(id(e))
        st = rv.standing(entries, rec)
        fixes = ", ".join(k for k in st["corrections"]) or "-"
        geo = st["geology"]
        print(f"{rec['map']['series'][:34]:34} {rec['label']:3} {rec['qa']['status']:11} "
              f"{(st['verdict'] or ('(' + (e.get('verdict') or 'no verdict') + ')')):12} "
              f"by {e.get('by') or '?'} {e.get('date')}  corrections: {fixes}"
              + (f"  geology: {geo['verdict'] or '(' + geo['given'] + ')'}" if geo["given"] else "")
              + (f"  STALE: {st['stale']}" if st["stale"] else "")
              + (f"  GEOLOGY STALE: {geo['stale']}" if geo["stale"] else ""))
    for e in entries:
        if id(e) not in matched:
            print(f"{(e.get('series') or '')[:34]:34} {e.get('label') or '?':3} no section at that place now "
                  f"({e.get('verdict') or 'corrections only'}, by {e.get('by') or '?'}, {e.get('date')})")
    print(f"{len(entries)} decision(s) in {rv.REVIEWS}/")


@app.command()
def release(
    out: Path = typer.Option(None, help="Output directory (default ~/bsg-cross/release, or release-local "
                                       "with --include-unverified)."),
    include_unverified: bool = typer.Option(False, "--include-unverified",
                                            help="Also sections whose source license is unverified (local use "
                                                 "only: such a build is not for distribution)."),
    include_unidentified: bool = typer.Option(False, "--include-unidentified",
                                              help="Also sections on which no map unit was identified (every "
                                                   "polygon an unidentified unit)."),
    workers: int = typer.Option(6, help="Maps built at once."),
    before: Path = typer.Option(None, help="The folder of the release before, from which a section with an approved part "
                                           "(approved/) is kept where what is read now can't take it."),
    ids: list[int] = typer.Option(None, help="Only this map (more with more of them), to try something. Give --out with it."),
    approvals: Path = typer.Option(None, help="The folder of what people approved (default approved/), to try another."),
):
    """Build the open data release (SPEC.md): a GeMS-aligned GeoPackage per source
    map, JSON records, images with world files, catalog and manifest."""
    import shutil

    from .approved import APPROVED, NotReleasable
    from .config import HOME
    from .release import release as build

    if ids and not out:
        raise typer.BadParameter("a build of some maps alone needs a folder of its own (--out)")
    target = (out or HOME / ("release-local" if include_unverified else "release")).resolve()
    if before and (before.resolve() == target or target in before.resolve().parents):
        raise typer.BadParameter(f"{before} is where this one goes: move the release before to another folder first")
    if before and not (before / "manifest.json").exists():
        raise typer.BadParameter(f"there is no release in {before}")
    # built beside it, so that one that can't be built doesn't cost the one there is
    new = target.with_name(target.name + ".new")
    shutil.rmtree(new, ignore_errors=True)
    try:
        manifest = build(db.connect(), new, include_unverified, include_unidentified, workers, before=before,
                         ids=set(ids) if ids else None, approvals=approvals or APPROVED)
    except NotReleasable as e:
        raise typer.Exit(print(e) or 1)
    if target.exists():
        shutil.rmtree(target)
    new.rename(target)
    print(json.dumps(manifest, indent=1))
    print(f"release: {target}")


@app.command()
def near(
    lat: float = typer.Option(..., help="Latitude."),
    lon: float = typer.Option(..., help="Longitude."),
    radius_km: float = typer.Option(2.0, help="Search radius."),
):
    """Published sections near a point, and what's beneath it on each."""
    from .query import near as query

    hits = query(lat, lon, radius_km * 1000)
    if not hits:
        print("no published section within that radius")
    for h in hits:
        print(f"{h['title']}  [{h['status']}]")
        print(f"   {h['distance_m']:.0f} m from the line, {h['along_m'] / 1000:.2f} of {h['length_m'] / 1000:.1f} km "
              f"along; land surface {h['surface_m']:.0f} m")
        for c in h["column"]:
            u = h["units"][c["unit"]]
            print(f"     {u['name'] or u['id']} ({u['fill']}): {c['top_m']:.0f} → {c['bottom_m']:.0f} m")
