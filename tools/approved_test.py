"""Hold a release built with approved parts against what the review page shows of them (src/bsgx/approved.py).

    cd ../bsg-cross-review && npm run sample:approvals -- RELEASE OUT 170     made-up approvals of a release's sections (--units: and units corrected)
    uv run python tools/approved_test.py OUT --before RELEASE [--same]        a build with them, compared section by section

Two readings of a section with its approved parts must be the same thing: the page's own (TypeScript, `withApproved`), kept by
the sampler, and the one `bsgx release` makes. `--same` says that RELEASE was built from the records as they are now, so
that every section must come out as the page shows it; without it the records have moved on, and what is compared is the
approved parts alone. Differences are areas and lengths on paper, in points. A unit struck for the whole map leaves its place
open, which `open` then says; where rock was read under it, that shows, and `rock` says it."""

import argparse
import json
import sys
import time
from collections import Counter, defaultdict
from multiprocessing import get_context
from pathlib import Path

import numpy as np
from shapely import STRtree, make_valid
from shapely.geometry import LineString, Polygon, box
from shapely.ops import unary_union

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from bsgx import db, release  # noqa: E402
from bsgx.approved import is_fault, is_outline  # noqa: E402


def _shape(rings):
    g = Polygon(rings[0], rings[1:])
    return g if g.is_valid else make_valid(g)


def _united(gs):
    return unary_union([g.buffer(0) for g in gs]) if gs else Polygon()


def _off(lines, others):
    """How much of some lines is more than a point from all of the others."""
    if not lines or not others:
        return sum(g.length for g in lines)
    tree, bands = STRtree(others), [g.buffer(1) for g in others]
    left = 0.0
    for g in lines:
        near = [bands[i] for i in tree.query(g.buffer(1))]
        left += g.difference(unary_union(near)).length if near else g.length
    return left


def compared(job: tuple) -> dict:
    """One section: what differs, in points, by name."""
    path, out, same, before = job
    want = json.loads(Path(path).read_text())
    uid, parts = want["uid"], want["parts"]
    out_, files = out, list(out.glob(f"{'-'.join(uid.split(':')[:2])}/sections/{uid.replace(':', '-')}.json"))
    if not files:
        return {"uid": uid, "way": want["way"], "gone": 1}
    got = json.loads(files[0].read_text())
    b, h, length = want["bounds"], want["heights"], got["LengthMeters"]
    placed = "placement" in parts
    # to points on paper, both: the page's places through the approved bounds and heights, the release's as they are
    k = length / (b["right"] - b["left"]) if placed else length / want["length_was"]     # (its line can be another since)
    pic = got["Image"]["extent"]
    from PIL import Image
    w, hh = Image.open(files[0].parents[1] / got["Image"]["file"]).size
    mx, mz = (pic["xMax"] - pic["xMin"]) / w * 150 / 72, (pic["yMax"] - pic["yMin"]) / hh * 150 / 72
    add, times, left = (h["add"], h["times"], b["left"]) if placed else (0.0, 1.0, 0.0)
    ours = lambda l: [(x / mx, z / mz) for x, z in l]                                       # noqa: E731
    theirs = lambda l: [((x - left) * k / mx, (z * times + add) / mz) for x, z in l]        # noqa: E731
    in_ = [(v - left) * k / mx for v in (0, want["length_was"])]      # bounds that were left as they were cut nothing off
    keep = box(0 if in_[0] < -3 else -1e9, (b["base"] * times + add) / mz if b["base"] > want["base_was"] else -1e9,
               length / mx if in_[1] > length / mx + 3 else 1e9, 1e9) if placed else box(-1e9, -1e9, 1e9, 1e9)
    out = {"uid": uid, "way": want["way"], "kept": int(bool(got["Review"]["KeptFromRelease"])), "status": got["QA"]["QAStatus"]}

    def rock(rows, units, to):
        none = {u["MapUnit"] for u in units if u["Name"] == "Unidentified unit"}
        by = defaultdict(list)
        for r in rows:
            by["?" if r["MapUnit"] in none else r["Label"] or r["MapUnit"]].append(_shape([to(q) for q in r["coordinates"] if len(q) > 2]).intersection(keep))
        return {u: _united(g) for u, g in by.items()}, sum(g.area for v in by.values() for g in v)

    here, sum_here = rock(got["MapUnitPolys"], got["DescriptionOfMapUnits"], ours)
    all_here = _united(list(here.values()))
    out["overlap"] = round(sum_here - all_here.area, 1)
    surface = LineString(ours(got["LandSurface"]["coordinates"]))
    # (where the surface is drawn again and the geology isn't approved, the page leaves the rock as it was)
    same = same and not ("the surface" in want["way"] and "geology" not in parts)
    if "geology" in parts or same:
        there, _ = rock(want["MapUnitPolys"], want["DescriptionOfMapUnits"], theirs)
        diff = {u: here.get(u, Polygon()).symmetric_difference(there.get(u, Polygon())).buffer(-0.4).area for u in here.keys() | there.keys()}
        out["rock"] = round(sum(diff.values()), 1)
        out["rock_share"] = round(sum(diff.values()) / max(all_here.area, 1), 4)
    if placed:
        s = np.array(theirs(want["LandSurface"]))
        s = s[(s[:, 0] > 0) & (s[:, 0] < length / mx)]
        o = np.array(surface.coords)
        out["surface"] = round(float(np.max(np.abs(np.interp(s[:, 0], o[:, 0], o[:, 1]) - s[:, 1]))), 2)
        g0, g1 = got["Line"]["coordinates"], want["line"]
        out["line_m"] = round(max(release.GEOD.inv(*g0[i], *g1[i])[2] for i in (0, -1)), 2)
    # rock over the surface, and none for six points under it: more of either than the release had
    def edge(rows, surface, to):
        s, rock = to(surface), _united([_shape([to(q) for q in r["coordinates"] if len(q) > 2]) for r in rows])
        sky = Polygon([*s, (s[-1][0], 1e5), (s[0][0], 1e5)]).buffer(0)
        under = Polygon([*s, *[(x, z - 6) for x, z in reversed(s)]]).buffer(0)
        return rock.intersection(sky).buffer(-0.5).area, under.difference(rock).buffer(-0.75).area
    was = json.loads((before / files[0].relative_to(out_)).read_text())
    own = [_shape([ours(q) for q in r["coordinates"] if len(q) > 2]) for r in was["MapUnitPolys"]]
    out["overlap"] = round(out["overlap"] - (sum(g.area for g in own) - _united(own).area), 1)
    over, open_ = edge(got["MapUnitPolys"], got["LandSurface"]["coordinates"], ours)
    over0, open0 = edge(was["MapUnitPolys"], was["LandSurface"]["coordinates"], theirs)
    out["over"], out["open"] = round(over - over0, 1), round(open_ - open0, 1)
    for name, of in (("faults", is_fault), ("contacts", lambda t: not is_fault(t) and not is_outline(t))):
        if not same and not ("faults" in parts and name == "faults"):
            continue
        a = [LineString(ours(r["coordinates"])).intersection(keep) for r in got["ContactsAndFaults"] if of(r["Type"]) and len(r["coordinates"]) > 1]
        a = [g for g in a if not g.is_empty]
        c = [LineString(theirs(r["coordinates"])).intersection(keep) for r in want["ContactsAndFaults"] if of(r["Type"]) and len(r["coordinates"]) > 1]
        c = [g for g in c if not g.is_empty]
        out[f"{name}_more"] = round(_off(a, c), 1)
        out[f"{name}_less"] = round(_off(c, a), 1)
        out[f"{name}_n"] = f"{len(a)}/{len(c)}"
    # how much of the surface has its line, beside what it had
    lined = lambda r: sum(np.ptp(np.array(l["coordinates"])[:, 0]) for l in r["ContactsAndFaults"] if l["Type"] == "topographic profile") / r["LengthMeters"]  # noqa: E731
    out["profile_less"] = round(float(lined(was) - lined(got)), 3)
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("out", type=Path)
    ap.add_argument("--before", type=Path, required=True)
    ap.add_argument("--same", action="store_true")
    ap.add_argument("--workers", type=int, default=5)
    ap.add_argument("--built", action="store_true", help="it is built already")
    args = ap.parse_args()
    ids = {int(p.stem) for p in (args.out / "approved").glob("*.json")}
    to = args.out / "built"
    if not args.built:
        said = []
        t = time.time()
        m = release.release(db.connect(), to, workers=args.workers, before=args.before, ids=ids, approvals=args.out / "approved", log=said.append)
        (args.out / "said.txt").write_text("\n".join(said))
        print(m["Sections"], "sections,", m["ApprovedParts"], "kept:", len(m["KeptSections"]), "held:", len(m["SkippedByReview"]), "renamed:", len(m["RenamedSections"]),
              f"({time.time() - t:.0f} s)")
        for k, why in Counter(m["KeptSections"].values()).items():
            print("  kept,", why, k)
    jobs = [(p, to, args.same, args.before) for p in sorted((args.out / "shown").glob("*.json"))]
    with get_context("spawn").Pool(args.workers) as pool:
        got = pool.map(compared, jobs, chunksize=4)
    (args.out / "compared.json").write_text(json.dumps(got, indent=1))
    limits = {"rock": 30, "surface": 1.0, "line_m": 1.0, "over": 60, "open": 60, "overlap": 30, "faults_more": 8, "faults_less": 8, "contacts_more": 20, "contacts_less": 20, "profile_less": 0.05}
    print(f"{len(got)} sections; beyond", limits)
    for r in got:
        off = {k: r[k] for k, v in limits.items() if r.get(k, 0) > v}
        if off or r.get("gone"):
            print(f"  {r['uid']}, {r['way']}{' (kept)' if r.get('kept') else ''}: {off or 'GONE'}")


if __name__ == "__main__":
    main()
