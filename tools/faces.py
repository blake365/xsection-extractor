"""Why sections' lines were found and not placed: the plates with no map face.

    uv run python tools/faces.py                      # every such section, and a summary
    uv run python tools/faces.py --ids 4483 20841     # some maps
    uv run python tools/faces.py --sheet faces.png    # and a picture of each plate with its lines

A section's line can be found (by its letters, by the vision model, by its
length) on a plate that has no map face `check` can place on the ground; the
section then has no line (`needs_trace`), and its record lists those lines
(`unplaced_lines`). For each plate a line was found on, this says what might
place it and what might stand in for it:

- what the plate is (the decision model's sort, `classify.plate_kind`), its
  size, the size of the map face the map's bounds and scale call for, and
  how far it was re-laid (scans shrunk or grown to the size their graticule
  labels say);
- the scales printed on it ("1:62,500", "1 inch = 1 mile"), against the
  map's;
- its graticule labels (latitude and longitude), whether they hold a
  consistent frame (`georef.graticule_frame`), and its township and range
  labels (T. 3 N., R. 5 W.);
- named features printed near the line (creeks, peaks, mines...), which a
  gazetteer could place;
- on the section's drawing, wells, drill holes and named places along it;
- in the map's text (`texts`, the report), the section's letter, wells, and
  locations by township and section or by latitude and longitude.

Many lines found on such plates are not the section's at all: a plate's
edge, a legend column, a title, a scale bar, a drawn section's own frame.
Each line is shown to the decision model (`classify.is_line`): one it puts
under 0.5 is "not its line", and its section needs a line found, not a map
face. The others are put down to one cause, the first that holds: a plan
(the decision model says so, or the map is at 1:12,000 or larger), a plate
at another scale than the map's, a plate with graticule labels, one with
only township and range, or one with none of them. Reads records and cached
readings; asks the decision model only what it has not been asked.
"""

import argparse
import collections
import json
import re
import sys
from pathlib import Path

import numpy as np
import pymupdf

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from bsgx import classify, db  # noqa: E402
from bsgx.check import load_plates  # noqa: E402
from bsgx.georef import expected_face_in, graticule_frame, graticule_labels  # noqa: E402
from bsgx.plate import open_sheet  # noqa: E402
from bsgx.sources import text_files  # noqa: E402

IN = 72.0
LINE_AT = 0.5     # under this the decision model says a line found is not the section's
classify.ON.add("lines")
RATIO = re.compile(r"\b1\s?:\s?(\d{1,3}(?:[ ,.]?\d{3})+)\b")
INCH_MILE = re.compile(r"\b(?:1|one)\s+inch(?:es)?\s*(?:=|equals|to)\s*(?:about\s+)?(\d+(?:\.\d+)?|one|two|four)\s+miles?\b", re.I)
TOWNSHIP = re.compile(r"\bT\.?\s?(\d{1,2})\s?([NS])\.?(?=\W|$)")
RANGE = re.compile(r"\bR\.?\s?(\d{1,3})\s?([EW])\.?(?=\W|$)")
PLACE = re.compile(r"^(Creek|Cr\.?|Mountain|Mountains|Mtn\.?|Mt\.?|Peak|Butte|Gulch|Canyon|Ridge|Hill|Hills|Lake|River|"
                   r"Mine|Spring|Springs|Draw|Wash|Valley|Mesa|Point|Knob|Pass|Flat|Fork|Dome|Bench|Basin|Bay|"
                   r"Reservoir|Dam|Shaft|Tunnel|Station|Junction|Camp|Ranch)$", re.I)
WELL = re.compile(r"^(well|wells|hole|holes|DDH|drill|drilled|boring|borehole|shaft|adit|No\.|test|core)$", re.I)
SEC_PLSS = re.compile(r"\bsecs?\.\s?\d{1,2}.{0,40}?T\.\s?\d{1,2}\s?[NS]\.?,?\s*R\.\s?\d{1,3}\s?[EW]", re.S)
LATLONG = re.compile(r"\b(?:lat(?:itude)?\.?\s*\d{2}°|\d{2,3}°\s?\d{1,2}[′'’]\s?(?:\d{1,2}[″\"”])?\s?[NSWE]\b)")


def near_line(words, pts, dist_in: float) -> list[str]:
    """Words whose centers lie within `dist_in` inches of the polyline."""
    p = np.asarray(pts, float)
    out = []
    for w in words:
        c = np.array([(w[0] + w[2]) / 2, (w[1] + w[3]) / 2])
        d = min(_seg_dist(c, p[i], p[i + 1]) for i in range(len(p) - 1)) if len(p) > 1 else 1e9
        if d <= dist_in * IN:
            out.append(w[4])
    return out


def _seg_dist(c, a, b) -> float:
    ab = b - a
    t = 0.0 if not ab.any() else float(np.clip((c - a) @ ab / (ab @ ab), 0, 1))
    return float(np.hypot(*(a + t * ab - c)))


def phrases(words: list[str], keyword: re.Pattern) -> list[str]:
    """Each keyword with the word before it ("Cataract Creek", "DDH 3")."""
    out = []
    for i, w in enumerate(words):
        if keyword.match(w.strip(".,;:()")):
            out.append(" ".join(words[max(0, i - 1):i + 2]))
    return list(dict.fromkeys(out))


def report_facts(conn, nid: int, letters: set[str], cache: dict) -> dict:
    if nid in cache:
        return cache[nid]
    text, pages = "", 0
    for path, _url in text_files(conn, nid):
        try:
            doc = open_sheet(path)
        except Exception:   # noqa: BLE001 - a damaged download says nothing
            continue
        pages += len(doc)
        text += "\n".join(p.get_text("text") for p in doc)
    sec_mentions = {L: len(re.findall(rf"\b{L}\s?[-–—]\s?{L}\s?[′'’]", text)) for L in letters}
    cache[nid] = {"pages": pages, "chars": len(text), "letters": sec_mentions,
                  "plss": len(SEC_PLSS.findall(text)), "latlong": len(LATLONG.findall(text)),
                  "wells": len(re.findall(r"\b(?:well|drill hole|borehole|core hole)s?\b", text, re.I))}
    return cache[nid]


def cause(kind: dict | None, scale: int, printed: list[int], relaid: float, grat: int, plss: int) -> str:
    if (kind and kind["kind"] == "plan") or scale <= 12_000:
        return "plan"
    if (printed and all(abs(p / scale - 1) > 0.15 for p in printed)) or not 0.6 <= relaid <= 1.7:
        return "another scale"
    if grat >= 4:
        return "graticule labels"
    if plss >= 2:
        return "township and range only"
    return "no geographic labels"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ids", type=int, nargs="*")
    ap.add_argument("--sheet", help="write a picture of each plate with the lines found on it")
    args = ap.parse_args()
    conn = db.connect()
    q = "SELECT ngmdb_id, label, record_path FROM sections WHERE status = 'needs_trace'"
    rows = [r for r in conn.execute(q) if not args.ids or r[0] in args.ids]
    recs = []
    for nid, label, path in rows:
        try:
            rec = json.loads(Path(path).read_text())
        except (OSError, ValueError):
            continue
        if rec.get("unplaced_lines"):
            recs.append((nid, label, rec))
    if not recs:
        raise SystemExit("no section's record lists lines found on plates with no map face (recheck the maps)")
    plates_of, texts, causes, anchors, shots = {}, {}, collections.Counter(), collections.Counter(), []
    print(f"{len(recs)} section(s) with lines found only on plates with no map face, "
          f"on {len({r[0] for r in recs})} map(s)\n")
    for nid, label, rec in sorted(recs, key=lambda r: (r[0], r[1])):
        m = conn.execute("SELECT * FROM maps WHERE ngmdb_id = ?", (nid,)).fetchone()
        bounds = {k: m[k] for k in ("north", "south", "east", "west")}
        if nid not in plates_of:
            plates_of[nid] = load_plates(conn, nid, bounds, m["scale"], log=lambda *a: None)
        plates = {p.name: p for p in plates_of[nid]}
        ws, wn, h = expected_face_in(bounds, m["scale"])
        facts = report_facts(conn, nid, {label}, texts)
        # the section's own drawing: wells and named places along it
        own = next((p for p in plates_of[nid] if p.sha == rec["sheet_sha256"] and p.number == rec["page"]), None)
        fr = pymupdf.Rect(rec["section"].get("frame_pt") or (0, 0, 0, 0))
        sec_words = [w[4] for w in own.words if fr.contains(pymupdf.Point((w[0] + w[2]) / 2, (w[1] + w[3]) / 2))] \
            if own and not rec["plate"].get("rotation") else []
        sec_wells, sec_places = phrases(sec_words, WELL), phrases(sec_words, PLACE)
        seen = set()
        line_causes = []
        for ln in rec["unplaced_lines"]:
            if ln["plate"] in seen or ln["plate"] not in plates:
                continue
            seen.add(ln["plate"])
            pl = plates[ln["plate"]]
            kind = classify.plate_kind(pl.orig_page or pl.page, log=lambda *a: None)
            text = " ".join(w[4] for w in pl.words)
            printed = sorted({int(re.sub(r"\D", "", v)) for v in RATIO.findall(text)} - {0})
            printed = [p for p in printed if 1000 <= p <= 5_000_000]
            miles = INCH_MILE.findall(text)
            labels = graticule_labels(pl.words)
            gf = graticule_frame(pl.words, m["scale"], bounds, pl.page.rect)
            plss = len(set(TOWNSHIP.findall(text))) + len(set(RANGE.findall(text)))
            places = phrases(near_line(pl.words, ln["points"], 1.0), PLACE)
            relaid = pl.scale or 1.0     # the page's size against the paper plate (check.Plate.normalise)
            seen_line = classify.is_line(pl.page, ln["points"][0], ln["points"][-1], label, log=lambda *a: None)
            p_line = seen_line["p"] if seen_line else None
            c = "not its line" if p_line is not None and p_line < LINE_AT else \
                cause(kind, m["scale"], printed, relaid, len(labels), plss)
            line_causes.append(c)
            w_in, h_in = pl.page.rect.width / IN, pl.page.rect.height / IN
            print(f"{nid:>6} {label:2} {(m['series'] or '')[:28]:28} 1:{m['scale']:<9,} {ln['plate'][:26]:26} "
                  f"{(kind or {}).get('kind', '?'):8} {w_in:4.0f}x{h_in:<4.0f}in face {(ws + wn) / 2:4.1f}x{h:<4.1f}in "
                  f"re-laid {relaid:4.2f}  {c}")
            print(f"{'':10} printed scales {printed or '-'}{' ' + str(miles) if miles else ''}; "
                  f"{len(labels)} graticule label(s){' in a frame (page at %.2fx)' % gf['k'] if gf else ''}; "
                  f"{plss} township/range label(s); near the line: {', '.join(places[:6]) or '-'}; "
                  f"line by {ln['method'].split('+')[0]}, its line {p_line if p_line is None else round(p_line, 2)}"
                  + (f" ({seen_line['what']})" if seen_line else ""))
            if args.sheet:
                shots.append((nid, label, pl, ln["points"], c))
        print(f"{'':10} on the section: wells {', '.join(sec_wells[:5]) or '-'}; places {', '.join(sec_places[:5]) or '-'}")
        print(f"{'':10} the report: {facts['pages']} pages, {facts['chars']:,} characters; {label}-{label}′ named "
              f"{facts['letters'].get(label, 0)} times; {facts['plss']} township locations, {facts['latlong']} "
              f"latitudes/longitudes, wells or holes {facts['wells']} times\n")
        # a section's cause: that of the first line the decision model takes for its line, if any
        real = [c for c in line_causes if c != "not its line"]
        causes[real[0] if real else ("not its line" if line_causes else "plate not loaded")] += 1
        anchors["named features near its line"] += any(phrases(near_line(plates[x["plate"]].words, x["points"], 1.0), PLACE)
                                                     for x in rec["unplaced_lines"] if x["plate"] in plates)
        anchors["wells or holes on its drawing"] += bool(sec_wells)
        anchors["places named on its drawing"] += bool(sec_places)
        anchors["its letter named in the report"] += bool(facts["letters"].get(label))
        anchors["a report with township locations"] += facts["plss"] > 0
        anchors["a report with latitudes and longitudes"] += facts["latlong"] > 0
    print("cause (of the first line found that the decision model takes for its line; else 'not its line'):")
    for k, v in causes.most_common():
        print(f"  {v:4} {k}")
    print("what could stand in for a map face (sections with):")
    for k, v in anchors.most_common():
        print(f"  {v:4} {k}")
    if args.sheet and shots:
        sheet(shots, args.sheet)


def sheet(shots: list, path: str) -> None:
    import cv2
    tiles = []
    for nid, label, pl, pts, c in shots:
        page = pl.page
        z = 320 / max(page.rect.width, page.rect.height)
        pix = page.get_pixmap(matrix=pymupdf.Matrix(z, z), alpha=False)
        img = np.frombuffer(pix.samples, np.uint8).reshape(pix.height, pix.width, pix.n)[:, :, :3].copy()
        p = (np.asarray(pts) * z).astype(int)
        cv2.polylines(img, [p.reshape(-1, 1, 2)], False, (230, 0, 0), 3)
        tile = np.full((360, 330, 3), 255, np.uint8)
        tile[34:34 + img.shape[0], :img.shape[1]] = img[:326, :330]
        cv2.putText(tile, f"{nid} {label} {pl.name[:22]}", (3, 13), cv2.FONT_HERSHEY_SIMPLEX, 0.38, (180, 0, 0), 1)
        cv2.putText(tile, c, (3, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.38, (0, 110, 0), 1)
        tiles.append(tile)
    while len(tiles) % 5:
        tiles.append(np.full_like(tiles[0], 255))
    rows = [np.hstack(tiles[i:i + 5]) for i in range(0, len(tiles), 5)]
    out = Path(path)
    for i in range(0, len(rows), 4):
        name = out if len(rows) <= 4 else out.with_name(f"{out.stem}_{i // 4}{out.suffix}")
        cv2.imwrite(str(name), cv2.cvtColor(np.vstack(rows[i:i + 4]), cv2.COLOR_RGB2BGR))
        print(f"wrote {name}")


if __name__ == "__main__":
    main()
