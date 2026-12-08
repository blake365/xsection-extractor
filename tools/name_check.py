"""Do the sections' unit names agree with their colours, and with the map?

    uv run python tools/name_check.py

Reads `name_check` from the records under ~/bsg-cross/out (`bsgx.namecheck`
writes it during `check`). Per pass or review section: how many legend
colours were known; the share of its named area whose fill is another
unit's legend colour and far from its own ("in another's colour"); for
framed sections, the share of the named surface the map speaks for and the
share of that where the map's unit is the polygon's; and the largest
disagreements, as "name>what the colour or the map says".

It is a list of names to look at, not of names that are wrong: the map
shows surficial deposits where a section shows bedrock, and legend colours
read from a scan can be off (folio legends are).
"""

import glob
import json
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from bsgx.config import HOME  # noqa: E402


def main() -> None:
    tally = defaultdict(lambda: defaultdict(float))
    rows = []
    for f in sorted(glob.glob(str(HOME / "out" / "*" / "*" / "*.json"))):
        d = json.loads(Path(f).read_text())
        q = d.get("qa") or {}
        if q.get("status") not in ("qa_pass", "qa_review") or not d.get("polygons"):
            continue
        folio = d["section"].get("surface_method") == "folio_strip"
        kind = "folio strips" if folio else "born-digital" if d["plate"]["kind"] == "vector" else "scans and mixed"
        nc = d.get("name_check")
        t = tally[kind]
        t["sections"] += 1
        if not nc:
            continue
        t["checked"] += 1
        mp = nc.get("map") or {}
        share = nc.get("contradicted_share")
        if share is not None:
            t["area"] += nc["checked_area"]
            t["against"] += nc["checked_area"] * share
            t["over 5%"] += share >= 0.05
        if mp.get("spoken"):
            t["map sections"] += 1
            t["spoken"] += mp["spoken"]
            t["agree"] += mp["spoken"] * mp["agree"]
        what = [f"{c['symbol']}>{c['colour_says']}" for c in nc.get("contradicted", [])[:3]]
        what_map = [f"{c['symbol']}>{c['map_says']}" for c in (mp.get("disagree") or [])[:3]]
        rows.append((share or 0.0, f"{d['map']['series'][-30:]} {d['label']}", kind, nc["legend_colours"], share,
                     mp.get("spoken"), mp.get("agree"), what, what_map))
    pct = lambda v: "" if v is None else f"{100 * v:.0f}%"  # noqa: E731
    print(f"{'Section':34} {'Kind':16} {'Colours':>7} {'In another’s colour':>20} {'Map speaks':>10} {'Agrees':>7}  Colour says; map says")
    for r in sorted(rows, key=lambda r: (-r[0], r[1])):
        print(f"{r[1]:34} {r[2]:16} {r[3]:>7} {pct(r[4]):>20} {pct(r[5]):>10} {pct(r[6]):>7}  "
              f"{', '.join(r[7])}{'; ' if r[7] and r[8] else ''}{('map: ' + ', '.join(r[8])) if r[8] else ''}")
    print()
    for kind, t in tally.items():
        line = f"{kind}: {t['checked']:.0f} of {t['sections']:.0f} sections have legend colours"
        if t["area"]:
            line += (f"; {100 * t['against'] / t['area']:.1f}% of their named area is in another unit's colour, "
                     f"{t['over 5%']:.0f} sections at 5% or more")
        if t["spoken"]:
            line += (f"; the map speaks for {100 * t['spoken'] / t['map sections']:.0f}% of the named surface "
                     f"({t['map sections']:.0f} sections) and agrees on {100 * t['agree'] / t['spoken']:.0f}% of that")
        print(line)


if __name__ == "__main__":
    main()
