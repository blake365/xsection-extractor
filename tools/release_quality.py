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
"""

import collections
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
    main(sys.argv[1] if len(sys.argv) > 1 else "release")
