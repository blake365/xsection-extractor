"""Per-section quality numbers for a built release (see DATA_QUALITY.md).

    uv run python tools/release_quality.py ~/bsg-cross/release

Reads the JSON records (same content as the GeoPackages). Columns: QA status,
correlation, RMSE (m), best along-line offset (m), mean bias (m, section minus
3DEP); polygons, polygons under 0.02 in² of paper; % of polygon area with a
named unit, a symbol but no name, or unidentified; unidentified units; % of
area in interior gaps; boundary raggedness (polygon perimeter in paper inches
per square-root paper inch of area); faults; boundaries not distinguished as
contact or fault; polygons invalid as stored in the JSON; and how units were
assigned (% of area).

    uv run python tools/release_quality.py ~/bsg-cross/release --markdown

prints a per-section table, and

    uv run python tools/release_quality.py ~/bsg-cross/release --csv docs/quality/v0.4.0.csv

writes it as a file, a row to each section: DATA_QUALITY.md's is there.
"""

import collections
import csv
import glob
import json
import sys

from shapely import make_valid
from shapely.geometry import Polygon
from shapely.ops import unary_union


def section_row(r: dict) -> dict:
    scale = r["MapScale"]
    m_per_in = scale * 0.0254
    dmu = {d["MapUnit"]: d for d in r["DescriptionOfMapUnits"] if isinstance(d, dict)}
    raw = [(Polygon(p["coordinates"][0], p["coordinates"][1:]), p) for p in r["MapUnitPolys"]]
    invalid = sum(1 for g, _ in raw if not g.is_valid)
    polys = [(g if g.is_valid else make_valid(g), p) for g, p in raw]
    total = sum(g.area for g, _ in polys) or 1.0

    def share(pred):
        return 100 * sum(g.area for g, p in polys if pred(p)) / total

    unid = lambda p: p["MapUnit"].startswith("UNID")  # noqa: E731
    named = lambda p: not unid(p) and bool(dmu.get(p["MapUnit"], {}).get("Name"))  # noqa: E731
    how = collections.Counter()
    for g, p in polys:
        how[p["UnitAssignment"]] += 100 * g.area / total
    union = unary_union([g for g, _ in polys])
    # make_valid can leave a line or point beside the polygons; only polygons have gaps
    gaps = sum(Polygon(ring).area for part in getattr(union, "geoms", [union])
               for ring in getattr(part, "interiors", []))
    lines = collections.Counter(ln["Type"] for ln in r["ContactsAndFaults"])
    q = r["QA"]
    return {
        "section": r["SectionUID"], "method": r["Provenance"]["ExtractionMethod"], "qa": q["QAStatus"],
        "r": q["QACorrelation"], "rmse_m": q["QARmseMeters"], "offset_m": q["QAOffsetMeters"],
        "bias_m": q["QABiasMeters"], "polygons": len(polys),
        "small_polygons": sum(1 for g, _ in polys if g.area / m_per_in ** 2 < 0.02),
        "named_pct": share(named), "symbol_only_pct": share(lambda p: not unid(p) and not named(p)),
        "unidentified_pct": share(unid),
        "unidentified_units": len({p["MapUnit"] for _, p in polys if unid(p)}),
        "gap_pct": 100 * gaps / total,
        "raggedness": sum(g.length for g, _ in polys) / m_per_in / ((total / m_per_in ** 2) ** 0.5),
        "faults": sum(v for k, v in lines.items() if "fault" in k and "not distinguished" not in k),
        "undistinguished": lines.get("contact or fault, not distinguished", 0),
        "invalid_json_polygons": invalid,
        "assignment_pct": {k: round(v) for k, v in how.items()},
    }


def short_name(r: dict) -> str:
    """A section's name as DATA_QUALITY.md gives it: the folio's name, or the
    map's series number ("PP 413 A", "I-2088 B")."""
    import re

    credit, letter = r.get("Credit") or "", r["SectionUID"].split(":")[-1]
    folio = re.search(r", ([A-Z][\w .-]+?) folio,", credit)
    if folio:
        return f"{folio.group(1)} {letter}"
    series = credit.rsplit(", ", 1)[-1].strip()
    for long, brief in (("Professional Paper", "PP"), ("Scientific Investigations Map", "SIM"), ("Miscellaneous Investigations Series Map", ""),
                        ("Miscellaneous Geologic Investigations Map", ""), ("Coal Investigations Map", ""),
                        ("Open-File Report", ""), ("Geologic Map Series", ""),
                        ("Geologic Map - 7.5-minute quadrangle maps and mineral resource summary", "")):
        if series.startswith(long):
            rest = series[len(long):].strip()
            series = rest if brief and rest.startswith(brief) else (brief + " " + rest).strip()
            break
    return f"{series} {letter}"


def markdown(root: str) -> None:
    n = lambda v: f"{v:.0f}".replace("-", "−")  # noqa: E731
    print("| Section | QA | r | RMSE m | Offset m | Bias m | Polygons | Named % | Unidentified % (units) | Faults |")
    print("|---|---|---|---|---|---|---|---|---|---|")
    rows = [(short_name(r), section_row(r)) for r in (json.load(open(f)) for f in sorted(glob.glob(f"{root}/*/sections/*.json")))]
    for name, x in sorted(rows, key=lambda nx: nx[0]):
        print(f"| {name} | {x['qa']} | {x['r']:.3f} | {n(x['rmse_m'])} | {n(x['offset_m'])} | {n(x['bias_m'])} | "
              f"{x['polygons']} | {n(x['named_pct'])} | {n(x['unidentified_pct'])} ({x['unidentified_units']}) | {x['faults']} |")


def table(root: str, out: str) -> None:
    """The per-section table as a CSV file."""
    rows = []
    for f in sorted(glob.glob(f"{root}/*/sections/*.json")):
        r = json.load(open(f))
        x, q = section_row(r), r["QA"]
        rows.append([r["SectionUID"], short_name(r), q["QAStatus"], q["QAPlacementStatus"], q["QAGeologyStatus"], f"{x['r']:.3f}",
                     *(round(x[k]) for k in ("rmse_m", "offset_m", "bias_m")), x["polygons"], round(x["named_pct"]),
                     round(x["unidentified_pct"]), x["faults"], x["method"], r["Provenance"]["GeoreferenceMethod"]])
    with open(out, "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["SectionUID", "Section", "QA", "Placement", "Geology", "Correlation", "RMSE m", "Offset m", "Bias m", "Polygons",
                    "Named %", "Unidentified %", "Faults", "Extraction", "Line placed by"])
        w.writerows(sorted(rows, key=lambda r: r[1]))
    print(f"{len(rows)} sections in {out}")


def main(root: str) -> None:
    print(f"{'section':16} {'method':18} {'QA':6} {'r':>5} {'rmse':>5} {'off':>5} {'bias':>5} {'polys':>5} "
          f"{'small':>5} {'named':>5} {'symb':>4} {'unid':>4} {'unidU':>5} {'gap%':>4} {'rag':>5} {'flt':>3} "
          f"{'undist':>6} {'inval':>5}  assignment % of area")
    for f in sorted(glob.glob(f"{root}/*/sections/*.json")):
        x = section_row(json.load(open(f)))
        print(f"{x['section']:16} {x['method']:18} {x['qa']:6} {x['r']:5.3f} {x['rmse_m']:5.0f} {x['offset_m']:5.0f} "
              f"{x['bias_m']:5.0f} {x['polygons']:5d} {x['small_polygons']:5d} {x['named_pct']:5.0f} "
              f"{x['symbol_only_pct']:4.0f} {x['unidentified_pct']:4.0f} {x['unidentified_units']:5d} "
              f"{x['gap_pct']:4.1f} {x['raggedness']:5.1f} {x['faults']:3d} {x['undistinguished']:6d} "
              f"{x['invalid_json_polygons']:5d}  {x['assignment_pct']}")


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if "--csv" in sys.argv:
        table(args[0], args[1])
    else:
        (markdown if "--markdown" in sys.argv else main)(args[0] if args else "release")
