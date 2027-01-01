"""What a release has in common with the one before (SPEC.md §9.1). A build makes every map; a file that says what the one
before it says is then that file, to the byte, so that nothing has to be fetched, sent or converted again for it. Three
things in a build's files are only about the build: its version and commit in the first data source's note, and two times in a
GeoPackage. All else counts, whatever made it differ: the records, an approval, a link to a vocabulary or this code."""

import json
import re
import shutil
import sqlite3
from pathlib import Path

BUILD = re.compile(r"(xsection-extractor release, xsection/[\w.\-]+, )xsection-extractor [\w.]+ \([^)]*\)")
TIMES = {"gpkg_contents": "last_change", "layer_styles": "update_time"}
NOTHING = (set(), False, set())      # what `keep_same` would say of a map that the release before lacks


def version_of(software: str) -> str:
    """0.6.1 of `xsection-extractor 0.6.1 (3412c14)`."""
    return re.search(r"\d+\.\d+\.\d+", software)[0]


def _record(path: Path) -> str:
    return BUILD.sub(r"\1", path.read_text())


def _same_bytes(a: Path, b: Path) -> bool:
    return a.stat().st_size == b.stat().st_size and a.read_bytes() == b.read_bytes()


def _same_tables(a: Path, b: Path) -> bool:
    one, two = (sqlite3.connect(f"file:{p}?mode=ro", uri=True) for p in (a, b))
    try:
        def tables(db):
            return db.execute("SELECT name, sql FROM sqlite_master ORDER BY name").fetchall()

        if tables(one) != tables(two):
            return False
        for (name,) in one.execute("SELECT name FROM sqlite_master WHERE type = 'table' ORDER BY name").fetchall():
            def rows(db):
                got = db.execute(f'SELECT * FROM "{name}"')
                kept = [i for i, d in enumerate(got.description) if d[0] != TIMES.get(name)]
                return [tuple(BUILD.sub(r"\1", r[i]) if isinstance(r[i], str) else r[i] for i in kept) for r in got]

            if rows(one) != rows(two):
                return False
        return True
    finally:
        one.close(), two.close()


def drawing(r: dict) -> tuple:
    """What a record draws and where it lies (SPEC.md §9.1, `LastDrawn`), without what any of it is called."""
    return ([r[k] for k in ("Line", "LengthMeters", "MapScale", "PrintedVerticalExaggeration", "VerticalDatum", "SectionFrame", "LandSurface", "Image")],
            [(b["MapUnitPolys_ID"], b["coordinates"]) for b in r["MapUnitPolys"]],
            [(c["ContactsAndFaults_ID"], c["Type"], c["IsConcealed"], c["FaultName"], c["coordinates"]) for c in r["ContactsAndFaults"]])


def same_drawing(new: Path, old: Path) -> bool:
    """Whether two records (their files) draw the same in the same place, on the same picture."""
    a, b = (p.parent.parent / "images" / f"{p.stem}.png" for p in (new, old))
    return (old.exists() and drawing(json.loads(new.read_text())) == drawing(json.loads(old.read_text()))
            and b.exists() and _same_bytes(a, b))


def keep_same(new: Path, old: Path) -> tuple[set[str], bool, set[str]]:
    """Puts the files of a map as an earlier release had it (`old`) in place of those just built (`new`) that say the same.
    Returns the file ids of the sections that are as they were, record and picture, whether the GeoPackage is, and the file
    ids of the sections whose drawing and place are, whatever they are called now."""
    same, drawn = set(), set()
    for rec in sorted((new / "sections").glob("*.json")):
        was = old / "sections" / rec.name
        if same_drawing(rec, was):
            drawn.add(rec.stem)
        if was.exists() and _record(rec) == _record(was):
            pictures = [Path("images") / f"{rec.stem}{ext}" for ext in (".png", ".pgw")]
            shutil.copy2(was, rec)
            if all((old / p).exists() and _same_bytes(new / p, old / p) for p in pictures):
                same.add(rec.stem)
    name = f"{new.name}.gpkg"
    whole = (old / name).exists() and _same_tables(new / name, old / name)
    if whole:
        shutil.copy2(old / name, new / name)
    return same, whole, drawn


def last_drawn(release: Path) -> dict[str, str]:
    """`LastDrawn` of each section of a release, from its catalog. One from before 0.6.4 doesn't say: then from `last_drawn.json`
    in its folder (tools/last_drawn.py), or else its `LastChanged`."""
    beside = release / "last_drawn.json"
    found = json.loads(beside.read_text()) if beside.exists() else {}
    return {p["SectionUID"]: p.get("LastDrawn") or found.get(p["SectionUID"]) or p["LastChanged"]
            for f in json.loads((release / "catalog.geojson").read_text())["features"] if "LastChanged" in (p := f["properties"])}


def since(catalog: list[dict], kept: dict[str, tuple[set[str], bool, set[str]]], before: Path, version: str, only: set[str] | None = None) -> dict:
    """Says of each section in the catalog which release last changed it (`LastChanged`) and its drawing (`LastDrawn`), and gives what
    the manifest says (`Since`). `kept` is what `keep_same` said of each map; `only` the maps built, where that isn't all."""
    manifest = json.loads((before / "manifest.json").read_text())
    earlier = version_of(manifest["SoftwareVersion"])
    was = {f["properties"]["SectionUID"]: f["properties"].get("LastChanged") or earlier
           for f in json.loads((before / "catalog.geojson").read_text())["features"]}
    was_drawn = last_drawn(before)
    changed, new, uids = [], [], set()
    for f in catalog:
        p = f["properties"]
        uid, source = p["SectionUID"], p["Record"].split("/")[0]
        uids.add(uid)
        same, _, drawn = kept.get(source, NOTHING)
        as_was = uid.replace(":", "-") in same
        p["LastChanged"] = was[uid] if as_was else version
        p["LastDrawn"] = was_drawn.get(uid, was[uid]) if uid.replace(":", "-") in drawn else version
        if not as_was:
            (changed if uid in was else new).append(uid)
    sources = {f["properties"]["Record"].split("/")[0] for f in catalog}
    return {"Release": earlier, "ReleaseDate": manifest["ReleaseDate"], "ChangedSections": sorted(changed), "NewSections": sorted(new),
            "GoneSections": sorted(u for u in was if u not in uids and (only is None or "-".join(u.split(":")[:2]) in only)),
            "ChangedSources": sorted(s for s in sources if not kept.get(s, NOTHING)[1])}
