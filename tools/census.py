"""Every map NGMDB lists, and which of them carry cross sections.

    uv run python tools/census.py crawl     # hours the first time; cached, so it resumes
    uv run python tools/census.py files     # what the USGS Publications Warehouse has for each USGS map (~1 h; resumes)
    uv run python tools/census.py report    # writes CENSUS.md and census/<state>.csv

`crawl` lists every map in NGMDB's MapView API, a year at a time, then asks
for the sheet listing of every map at 1:250,000 or more detailed (one small
request each, started 0.5 s apart). The sheet listing says what each
sheet holds ("geologic map, cross section, DMU") and which state it is in.
Everything lands in ~/bsg-cross/census.db, apart from the pipeline's database.

`files` asks the USGS Publications Warehouse's open API (pubs.usgs.gov) for
the record of every USGS map with a cross section and notes the files it
lists: plates, a document, or an index page with files on it. One small
request a map, 0.5 s apart. Where a document is all there is, its size is asked for
too (a scan of a map's envelope is under 1 MB). It says a file is listed,
not that the file is the plate with the section on it or a full scan of it:
`bsgx fetch` and `bsgx inspect` are what tell.

`report` counts the maps with cross sections by state, owner and series, and
writes one worklist per state.
"""

import collections
import concurrent.futures
import csv
import datetime
import json
import re
import sqlite3
import sys
import threading
import time
import urllib.parse

import httpx

from bsgx.config import CACHE_DIR, HOME, MAX_DETAIL_SCALE, REPO_ROOT, ensure_dirs
from bsgx import http
from bsgx.http import client, get_json
from bsgx.ngmdb import API, edition_key

# The fifty states and the territories, west to the date line.
BBOX = (-180, -15, -60, 72)
CENSUS_DIR = REPO_ROOT / "census"
CENSUS_DB = HOME / "census.db"
PAGE = 50          # the most NGMDB returns at once, whatever page_size asks for
FIRST_YEAR = 1800

SCHEMA = """
CREATE TABLE IF NOT EXISTS census (
    ngmdb_id   INTEGER PRIMARY KEY,
    title      TEXT, authors TEXT, publisher TEXT, series TEXT,
    year       INTEGER, scale INTEGER,
    north REAL, south REAL, east REAL, west REAL,
    has_gis    INTEGER,
    sheets     INTEGER,      -- sheets in the listing, NULL until asked
    maptypes   TEXT,         -- the sheets' content tags, joined
    has_xsec   INTEGER,
    states     TEXT,         -- "CO" or "CO,UT", from the sheet listing
    bed_surf   TEXT          -- "Bedrock", "Surficial" or both
);
CREATE TABLE IF NOT EXISTS years_done (year INTEGER PRIMARY KEY, maps INTEGER);
CREATE TABLE IF NOT EXISTS pubs (      -- what the USGS Publications Warehouse lists for a map (`files`)
    ngmdb_id   INTEGER PRIMARY KEY,
    index_id   TEXT,         -- the Warehouse's id of the record ("gq1532"), NULL where none was found
    matched    TEXT,         -- how the record was tied to the map: "ngmdb link", "title", "number only"
    status     TEXT,         -- "plate", "index page", "document", "no file", "no record"
    files      TEXT,         -- the files' URLs, a JSON list
    checked    TEXT,
    bytes      INTEGER       -- the size of the file where a document is all there is
);
"""


def _get(c: httpx.Client, url: str, refresh: bool = False) -> dict:
    """A cached GET that waits out a bad moment at the other end."""
    for attempt in range(5):
        try:
            return get_json(c, url, "ngmdb", refresh=refresh)
        except httpx.HTTPStatusError as e:
            code = e.response.status_code
            if code in (403, 429):
                raise SystemExit(f"NGMDB answered {code}; stopping. Run crawl again later, it resumes.")
            if code == 404:
                return {}
            wait = 30 * (attempt + 1)
        except (httpx.TransportError, json.JSONDecodeError):
            wait = 30 * (attempt + 1)
        print(f"  retry in {wait}s: {url}", flush=True)
        time.sleep(wait)
    raise SystemExit(f"gave up on {url}")


def _int(v):
    try:
        return int(v)
    except (TypeError, ValueError):
        return None


def _float(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def connect() -> sqlite3.Connection:
    ensure_dirs()
    conn = sqlite3.connect(CENSUS_DB)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    if "bytes" not in {r[1] for r in conn.execute("PRAGMA table_info(pubs)")}:   # a table made before sizes were kept
        conn.execute("ALTER TABLE pubs ADD COLUMN bytes INTEGER")
    return conn


def _rows(c: httpx.Client, bbox: tuple, year: int, depth: int = 0) -> dict[int, dict]:
    """Every map of one year in a box.

    The list comes sorted by scale, and maps of one scale come in a different
    order on every request, so paging through a long answer repeats some maps
    and skips others. An answer that fits one page is whole. A longer one is
    read again until as many different maps have turned up as NGMDB counts,
    or the box is cut in four."""
    w, s, e, n = bbox
    url = f"{API}?llb=[{w},{s}],[{e},{n}]&format=json&page_size={PAGE}&year={year}"
    first = _get(c, url)
    count = first.get("count") or 0
    found = {int(m["id"]): m for m in first.get("results", [])}
    if count <= PAGE or len(found) >= count:
        return found
    if count <= 4 * PAGE or depth >= 9:
        for _ in range(12 if depth < 9 else 40):
            nxt = first.get("next")
            while nxt:
                page = _get(c, nxt, refresh=True)
                found.update({int(m["id"]): m for m in page.get("results", [])})
                nxt = page.get("next")
            if len(found) >= count:
                return found
            first = _get(c, url, refresh=True)
            found.update({int(m["id"]): m for m in first.get("results", [])})
        if depth >= 9:
            print(f"  {year} {bbox}: {len(found)} of {count} after 40 readings", flush=True)
            return found
    mx, my = (w + e) / 2, (s + n) / 2
    for box in ((w, s, mx, my), (mx, s, e, my), (w, my, mx, n), (mx, my, e, n)):
        found.update(_rows(c, box, year, depth + 1))
    return found


def crawl() -> None:
    conn = connect()
    c = client()
    w, s, e, n = BBOX
    whole = _get(c, f"{API}?llb=[{w},{s}],[{e},{n}]&format=json&page_size=1", refresh=True).get("count")
    done = {r[0] for r in conn.execute("SELECT year FROM years_done")}
    for year in range(FIRST_YEAR, datetime.date.today().year + 2):
        if year in done:
            continue
        rows = _rows(c, BBOX, year)
        for m in rows.values():
            conn.execute(
                """INSERT INTO census (ngmdb_id, title, authors, publisher, series, year, scale,
                                       north, south, east, west, has_gis)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?)
                   ON CONFLICT(ngmdb_id) DO UPDATE SET
                     title=excluded.title, authors=excluded.authors, publisher=excluded.publisher,
                     series=excluded.series, year=excluded.year, scale=excluded.scale,
                     north=excluded.north, south=excluded.south, east=excluded.east,
                     west=excluded.west, has_gis=excluded.has_gis""",
                (int(m["id"]), m.get("title") or "", m.get("authors"), m.get("publisher"),
                 (m.get("series") or "").strip() or None, _int(m.get("year")), _int(m.get("scale")),
                 _float(m.get("north")), _float(m.get("south")), _float(m.get("east")),
                 _float(m.get("west")), _int(m.get("gis"))),
            )
        conn.execute("INSERT OR REPLACE INTO years_done (year, maps) VALUES (?, ?)", (year, len(rows)))
        conn.commit()
        if rows:
            print(f"{year}: {len(rows)}", flush=True)
    listed = conn.execute("SELECT count(*) FROM census").fetchone()[0]
    print(f"listed {listed}; NGMDB counts {whole}", flush=True)

    todo = [r[0] for r in conn.execute(
        "SELECT ngmdb_id FROM census WHERE sheets IS NULL AND scale > 0 AND scale <= ? ORDER BY ngmdb_id",
        (MAX_DETAIL_SCALE,))]
    print(f"{len(todo)} sheet listings to read", flush=True)

    # Three requests in flight at most, still started POLITE_DELAY apart.
    lock, wait = threading.Lock(), http._throttle

    def one_at_a_time():
        with lock:
            wait()
    http._throttle = one_at_a_time

    def listing(ngmdb_id: int):
        return ngmdb_id, _get(c, f"{API}{ngmdb_id}/?format=json").get("images", [])

    with concurrent.futures.ThreadPoolExecutor(3) as pool:
        for i, (ngmdb_id, images) in enumerate(pool.map(listing, todo), 1):
            types = "; ".join(t for t in (img.get("maptypes") or "" for img in images) if t)
            status = [st for img in images for st in (img.get("mapview_status") or [])]
            states = ",".join(sorted({st["state"] for st in status if st.get("state")}))
            bed = ",".join(sorted({st["bed_surf"] for st in status if st.get("bed_surf")}))
            conn.execute(
                "UPDATE census SET sheets=?, maptypes=?, has_xsec=?, states=?, bed_surf=? WHERE ngmdb_id=?",
                (len(images), types, int("cross section" in types), states, bed, ngmdb_id))
            if i % 200 == 0:
                conn.commit()
                print(f"sheet listings {i} of {len(todo)}", flush=True)
    conn.commit()
    print("done", flush=True)


# ---------------------------------------------------------------- report

STATES = {
    "AL": "Alabama", "AK": "Alaska", "AZ": "Arizona", "AR": "Arkansas", "CA": "California", "CO": "Colorado",
    "CT": "Connecticut", "DE": "Delaware", "DC": "District of Columbia", "FL": "Florida", "GA": "Georgia",
    "HI": "Hawaii", "ID": "Idaho", "IL": "Illinois", "IN": "Indiana", "IA": "Iowa", "KS": "Kansas",
    "KY": "Kentucky", "LA": "Louisiana", "ME": "Maine", "MD": "Maryland", "MA": "Massachusetts",
    "MI": "Michigan", "MN": "Minnesota", "MS": "Mississippi", "MO": "Missouri", "MT": "Montana",
    "NE": "Nebraska", "NV": "Nevada", "NH": "New Hampshire", "NJ": "New Jersey", "NM": "New Mexico",
    "NY": "New York", "NC": "North Carolina", "ND": "North Dakota", "OH": "Ohio", "OK": "Oklahoma",
    "OR": "Oregon", "PA": "Pennsylvania", "RI": "Rhode Island", "SC": "South Carolina", "SD": "South Dakota",
    "TN": "Tennessee", "TX": "Texas", "UT": "Utah", "VT": "Vermont", "VA": "Virginia", "WA": "Washington",
    "WV": "West Virginia", "WI": "Wisconsin", "WY": "Wyoming", "PR": "Puerto Rico",
    "VI": "U.S. Virgin Islands", "AS": "American Samoa", "GU": "Guam",
}

_USGS = re.compile(r"^(U\.? ?S\.? Geological Survey|Geological Survey \(U\.S\.\))", re.I)
_FEDERAL = re.compile(r"^(U\.? ?S\.? |United States |National |Bureau of Land Management|Tennessee Valley Authority)", re.I)
# A state's geological survey under whatever name it had that decade.
_STATE = re.compile(
    r"geological survey|geologic survey|geological and|bureau of (mines|geology|economic geology|topographic)"
    r"|division of (geolog|mines|mineral|water|earth)|department of (geology|natural resources|conservation"
    r"|environmental|mines|mineral)|office of geology|geological commission|state museum|state geologist"
    r"|conservation and survey division|geological & geophysical|environmental protection division"
    r"|water survey|geology and earth resources|mines and geology|geology and land survey"
    r"|water resources|water commission|state planning|department of resources", re.I)


_ACADEMIC = re.compile(r"universit|college|school of mines|institute of technology", re.I)
# State surveys that are part of a university.
_STATE_AT_UNIVERSITY = re.compile(r"bureau of economic geology|conservation and survey division", re.I)


def owner(publisher: str | None) -> str:
    p = (publisher or "").strip()
    if _USGS.search(p):
        return "USGS"
    if _FEDERAL.search(p):
        return "other federal"
    if _STATE_AT_UNIVERSITY.search(p):
        return "state survey"
    if _ACADEMIC.search(p):
        return "other"
    if _STATE.search(p):
        return "state survey"
    return "other"


def series_kind(series: str | None) -> str:
    """'Geologic Quadrangle Map GQ-595' -> 'Geologic Quadrangle Map'."""
    s = re.sub(r"\s+(?:[A-Z][A-Za-z]{0,3}[- ]?)?\d.*$", "", (series or "").strip())
    return s.strip(" ,;-") or "(no series)"


_STATE_NAMES = None
_NOT_A_STATE = (r"(?! Count(?:y|ies)\b| Parish\b| quadrangles?\b| 7\.5| 15| fault\b| Camp\b| METRO\b"
                r"| River\b| Plateau\b| Embayment\b| Basin\b| Springs\b| and [A-Z][a-z]+ Counties)")


def _states(row) -> list[str]:
    """The states a map is in: from its sheet listing, else from its title.
    NGMDB files the Dibblee Geological Foundation's maps (all of California)
    under "DGF"."""
    global _STATE_NAMES
    listed = [("CA" if s == "DGF" else s) for s in (row["states"] or "").split(",") if s]
    if listed:
        return sorted(set(listed))
    if _STATE_NAMES is None:
        _STATE_NAMES = sorted(((n, c) for c, n in STATES.items()), key=lambda nc: -len(nc[0]))
    title, found = row["title"] or "", []
    if re.search(r"Washington,? D\.? ?C|District of Columbia", title):
        found.append("DC")
        title = re.sub(r"Washington,? D\.? ?C\.?", " ", title)
    for name, code in _STATE_NAMES:
        # "Washington County, Maine", "the Mount Washington quadrangle" and "the Colorado River" name no state
        if re.search(rf"(?<!Mount )(?<!Mt\. )(?<!Lake )(?<!Fort )(?<!Port )\b{name}\b{_NOT_A_STATE}", title):
            found.append(code)
        title = title.replace(name, " ")   # "West Virginia" is not also Virginia
    return sorted(set(found)) or ["??"]


def _pipeline() -> dict:
    """What the pipeline has done with each map: its sheet's licence and its
    sections by QA status."""
    out: dict[int, dict] = {}
    for src in json.loads((REPO_ROOT / "sources" / "sheets.json").read_text()):
        out.setdefault(src["ngmdb_id"], {"licence": src["licence"], "sections": collections.Counter()})
    bsgx = HOME / "bsgx.db"
    if bsgx.exists():
        conn = sqlite3.connect(bsgx)
        for ngmdb_id, status, n in conn.execute("SELECT ngmdb_id, status, count(*) FROM sections GROUP BY 1, 2"):
            if ngmdb_id in out:
                out[ngmdb_id]["sections"][status] += n
    return out


def _table(head: list[str], rows: list[list]) -> str:
    def cell(v):
        return f"{v:,}" if isinstance(v, int) else str(v)
    lines = ["| " + " | ".join(head) + " |", "|" + "|".join("---" for _ in head) + "|"]
    lines += ["| " + " | ".join(cell(v) for v in r) + " |" for r in rows]
    return "\n".join(lines)


OWNERS = ["USGS", "state survey", "other federal", "other"]

# ---------------------------------------------------------------- the USGS Publications Warehouse

PUBS = "https://pubs.usgs.gov/pubs-services/publication"
# How NGMDB's series name starts, and how the Warehouse's id for that series starts.
_PUBS_PREFIX = [
    ("Geologic Quadrangle", "gq"), ("Open-File", "ofr"), ("Miscellaneous Investigations", "i"),
    ("Miscellaneous Geologic Investigations", "i"), ("Geologic Investigations", "i"),
    ("Miscellaneous Field Studies", "mf"), ("Mineral Investigations Field Studies", "mf"),
    ("Mineral Investigations Resources", "mr"), ("Geologic Atlas", "gf"),
    ("Scientific Investigations Report", "sir"), ("Scientific Investigations", "sim"),
    ("Water-Supply", "wsp"), ("Water-Resources", "wri"), ("Oil and Gas", "om"), ("Coal Investigations", "coal"),
    ("Hydrologic Investigations", "ha"), ("Professional Paper", "pp"), ("Bulletin", "b"), ("Circular", "cir"),
    ("Annual Report", "ar"), ("Trace Elements", "tei"),
]
SMALL_DOCUMENT = 1_000_000      # bytes; a scan of a map's envelope or pamphlet is under this
PUBS_STATUS = {"plate": "plate file listed", "index page": "files on its index page",
               "document": "a document only", "no file": "a record with no file", "no record": "no record found"}


def index_ids(series: str | None) -> list[str]:
    """The ids the Warehouse might file a map under, likeliest first:
    'Bulletin 1181-L' -> b1181L; 'Open-File Report OF-98-123A-B' -> ofr98123AB,
    ofr98123A, ofr98123; a report numbered by a four-digit year also by two."""
    s = (series or "").strip()
    prefix = next((p for name, p in _PUBS_PREFIX if s.startswith(name)), None)
    tail = re.search(r"\d[\dA-Za-z\- ]*$", s)
    if not prefix or not tail:
        return []
    digits = re.findall(r"\d+", tail.group(0))
    letters = [x.upper() for x in re.findall(r"[A-Za-z]+", tail.group(0))]
    numbers = ["".join(digits)]
    if len(digits) > 1 and len(digits[0]) == 4:
        numbers.append(digits[0][2:] + "".join(digits[1:]))
    out = []
    for n in numbers:
        out += [prefix + n + "".join(letters)] + ([prefix + n + letters[0]] if letters else []) + [prefix + n]
        if prefix == "ar":     # an annual report is filed by its parts
            out += [f"ar{n}_{k}" for k in range(1, 8)]
    return list(dict.fromkeys(out))


def _pubs_get(c: httpx.Client, url: str, name: str, text: bool = False):
    """A cached GET of the Warehouse; a 404 is cached as nothing found."""
    path = CACHE_DIR / "pubs" / name
    if path.exists():
        return path.read_text() if text else json.loads(path.read_text())
    for attempt in range(5):
        http._throttle()
        try:
            r = c.get(url)
        except httpx.TransportError:
            time.sleep(30 * (attempt + 1))
            continue
        if r.status_code in (403, 429):
            raise SystemExit(f"pubs.usgs.gov answered {r.status_code}; stopping. Run files again later, it resumes.")
        if r.status_code >= 500:
            time.sleep(30 * (attempt + 1))
            continue
        body = r.text if r.status_code == 200 else ("" if text else "{}")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(body)
        return body if text else json.loads(body)
    raise SystemExit(f"gave up on {url}")


def _words(title: str | None) -> set[str]:
    return set(re.findall(r"[a-z0-9]+", (title or "").lower())) - {"the", "of", "and", "in", "a", "map", "geologic"}


def _pubs_files(c: httpx.Client, rec: dict) -> tuple[str, list[str]]:
    """(status, file URLs) for a Warehouse record."""
    plates, docs, index = [], [], None
    for link in rec.get("links") or []:
        url, kind = link.get("url") or "", (link.get("type") or {}).get("text") or ""
        if "ngmdb.usgs.gov" in url or not url:
            continue
        if kind in ("Plate", "Sheet"):
            plates.append(url)
        elif kind == "Document":
            docs.append(url)
        elif kind == "Index Page":
            index = url
    if plates:
        return "plate", plates
    if index and "pubs.usgs.gov" in index:
        page = _pubs_get(c, index, "index-" + re.sub(r"[^A-Za-z0-9]+", "_", index)[-80:] + ".html", text=True)
        found = [urllib.parse.urljoin(index, h) for h in re.findall(r'href="([^"]+\.(?:pdf|zip))"', page, re.I)]
        found = list(dict.fromkeys(u for u in found if "pubs.usgs.gov" in u))
        if found:
            return "index page", found[:30]
    if docs:
        return "document", docs
    return "no file", []


def files(refresh: bool = False) -> None:
    conn = connect()
    c = client()
    maps = [m for m in conn.execute("SELECT * FROM census WHERE has_xsec = 1 ORDER BY ngmdb_id")
            if owner(m["publisher"]) == "USGS"]
    done = set() if refresh else {r[0] for r in conn.execute("SELECT ngmdb_id FROM pubs")}
    todo = [m for m in maps if m["ngmdb_id"] not in done]
    print(f"{len(maps)} USGS maps with sections, {len(todo)} to ask about", flush=True)
    for n, m in enumerate(todo, 1):
        best = None      # (rank, index id, how matched, record)
        for idx in index_ids(m["series"]):
            rec = _pubs_get(c, f"{PUBS}/{idx}", f"{idx}.json")
            if not rec.get("indexId"):
                continue
            linked = {int(x) for link in rec.get("links") or [] for x in re.findall(r"proddesc_(\d+)", link.get("url") or "")}
            ours, theirs = _words(m["title"]), _words(rec.get("title"))
            same_title = bool(ours) and len(ours & theirs) >= 0.6 * min(len(ours), len(theirs) or 1)
            if m["ngmdb_id"] in linked:
                best = (0, idx, "ngmdb link", rec)
                break
            if same_title and (best is None or best[0] > 1):
                best = (1, idx, "title", rec)
            elif best is None and not linked:
                best = (2, idx, "number only", rec)
        if best:
            status, urls = _pubs_files(c, best[3])
            row = (m["ngmdb_id"], best[1], best[2], status, json.dumps(urls))
        else:
            row = (m["ngmdb_id"], None, None, "no record", "[]")
        conn.execute("INSERT OR REPLACE INTO pubs (ngmdb_id, index_id, matched, status, files, checked) "
                     "VALUES (?,?,?,?,?,?)", row + (datetime.date.today().isoformat(),))
        if n % 25 == 0 or n == len(todo):
            conn.commit()
            print(f"  {n}/{len(todo)}", flush=True)
    conn.commit()
    # How big the file is where a document is all there is: an envelope scan is under 1 MB.
    lone = conn.execute("SELECT ngmdb_id, files FROM pubs WHERE status = 'document' AND bytes IS NULL").fetchall()
    for n, r in enumerate(lone, 1):
        http._throttle()
        try:
            size = int(c.head(json.loads(r["files"])[0]).headers.get("content-length") or 0)
        except (httpx.TransportError, ValueError):
            continue
        conn.execute("UPDATE pubs SET bytes = ? WHERE ngmdb_id = ?", (size, r["ngmdb_id"]))
        if n % 25 == 0 or n == len(lone):
            conn.commit()
            print(f"  sizes {n}/{len(lone)}", flush=True)
    conn.commit()
    for status, k in conn.execute("SELECT status, count(*) FROM pubs GROUP BY 1 ORDER BY 2 DESC"):
        print(f"  {k:5} {PUBS_STATUS[status]}")


def report() -> None:
    conn = connect()
    total = conn.execute("SELECT count(*) FROM census").fetchone()[0]
    detailed = conn.execute("SELECT count(*) FROM census WHERE scale > 0 AND scale <= ?", (MAX_DETAIL_SCALE,)).fetchone()[0]
    unread = conn.execute("SELECT count(*) FROM census WHERE scale > 0 AND scale <= ? AND sheets IS NULL",
                          (MAX_DETAIL_SCALE,)).fetchone()[0]
    maps = conn.execute("SELECT * FROM census WHERE has_xsec = 1 ORDER BY ngmdb_id").fetchall()
    pipeline = _pipeline()
    unavailable = {r["ngmdb_id"]: r for r in json.loads((REPO_ROOT / "sources" / "unavailable.json").read_text())}

    # newest edition of each quadrangle among the maps with sections
    newest: dict[str, sqlite3.Row] = {}
    for m in maps:
        k = edition_key(m["title"] or "")
        if k not in newest or (m["year"] or 0) > (newest[k]["year"] or 0):
            newest[k] = m
    newest_ids = {m["ngmdb_id"] for m in newest.values()}

    warehouse = {r["ngmdb_id"]: r for r in conn.execute("SELECT * FROM pubs")}

    def file_status(m) -> str:
        if m["ngmdb_id"] in pipeline:
            return "open file, in the pipeline"
        if m["ngmdb_id"] in unavailable:
            return "by hand: " + unavailable[m["ngmdb_id"]]["found"]
        if m["ngmdb_id"] in warehouse:
            r = warehouse[m["ngmdb_id"]]
            size = ""
            if r["status"] == "document" and r["bytes"] is not None:
                size = ", under 1 MB" if r["bytes"] < SMALL_DOCUMENT else f", {r['bytes'] / 1e6:.0f} MB"
            return ("pubs.usgs.gov: " + PUBS_STATUS[r["status"]] + size
                    + (", matched by its number only" if r["matched"] == "number only" else ""))
        return "not checked"

    def open_files(m) -> str:
        """The files the Warehouse lists for a map not yet in the pipeline."""
        if m["ngmdb_id"] in pipeline or m["ngmdb_id"] not in warehouse:
            return ""
        return " ".join(json.loads(warehouse[m["ngmdb_id"]]["files"])[:8])

    def listed(m) -> bool:
        """A USGS map outside the pipeline with a plate file to try."""
        r = warehouse.get(m["ngmdb_id"])
        return bool(r) and r["status"] in ("plate", "index page") and m["ngmdb_id"] not in pipeline \
            and m["ngmdb_id"] not in unavailable

    def licence(m) -> str:
        if m["ngmdb_id"] in pipeline:
            return pipeline[m["ngmdb_id"]]["licence"]
        return {"USGS": "public domain (USGS)", "other federal": "public domain (federal), to confirm"}.get(
            owner(m["publisher"]), "unverified")

    # ---- worklists, one per state
    CENSUS_DIR.mkdir(exist_ok=True)
    for old in CENSUS_DIR.glob("*.csv"):
        old.unlink()
    by_state: dict[str, list] = collections.defaultdict(list)
    for m in maps:
        for st in _states(m):
            by_state[st].append(m)
    head = ["state", "owner", "publisher", "series", "year", "scale", "title", "ngmdb_id", "bedrock_or_surficial",
            "sheets", "newest_edition", "file", "open_files", "licence", "pass", "review", "fail", "no_line",
            "ngmdb_page"]
    for st, rows in by_state.items():
        rows.sort(key=lambda m: (OWNERS.index(owner(m["publisher"])), m["publisher"] or "", m["series"] or "",
                                 m["year"] or 0, m["ngmdb_id"]))
        with open(CENSUS_DIR / f"{st if st != '??' else 'unplaced'}.csv", "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(head)
            for m in rows:
                sec = pipeline.get(m["ngmdb_id"], {}).get("sections", {})
                w.writerow([st, owner(m["publisher"]), m["publisher"], m["series"], m["year"], m["scale"], m["title"],
                            m["ngmdb_id"], m["bed_surf"], m["sheets"], int(m["ngmdb_id"] in newest_ids),
                            file_status(m), open_files(m), licence(m), sec.get("qa_pass", ""), sec.get("qa_review", ""),
                            sec.get("qa_fail", ""), sec.get("needs_trace", ""),
                            f"https://ngmdb.usgs.gov/Prodesc/proddesc_{m['ngmdb_id']}.htm"])

    # ---- the summary
    out = []
    w = out.append
    w("# Census: published maps with cross sections, by state\n")
    w("What there is to work through. Every map in NGMDB's MapView catalogue at 1:250,000 or more detailed\n"
      "whose sheet listing says it carries a cross section, counted by state, by who owns it and by series.\n"
      "`tools/census.py` makes this file and the worklists in `census/`; don't edit them by hand.\n")
    w("## How it was counted\n")
    w(f"- NGMDB's MapView API lists {total:,} maps for the fifty states and Puerto Rico. {detailed:,} are at\n"
      f"  1:{MAX_DETAIL_SCALE:,} or more detailed; coarser maps are regional compilations and are left out.\n"
      f"- Each detailed map's sheet listing was read for its content tags and its state. {len(maps):,} list a\n"
      "  cross section on at least one sheet."
      + (f" **{unread:,} sheet listings are still unread, so every count here is low.**" if unread else ""))
    w("- A map that covers two states counts in both, so the state rows add up to more than the total.\n"
      "- The tag comes from NGMDB's cataloguers and is nearly always right, but it says the map has a\n"
      "  section, not that a usable file of the plate is openly downloadable. See \"What we can get\" below.\n"
      "- Owner is the publisher: USGS; a state's geological survey under whatever name it had (and a few\n"
      "  other state agencies); another federal agency; or other (universities, societies, foundations).\n"
      "- State is from the sheet listing, or from the title where the listing has none.\n"
      f"- \"Quadrangles\" counts editions of one map once ({len(newest_ids):,} of the {len(maps):,}).\n")

    own = collections.Counter(owner(m["publisher"]) for m in maps)
    w("## By owner\n")
    w(_table(["Owner", "Maps with sections", "Since 2000", "At 1:24,000 or more detailed"],
             [[o, own[o], sum(1 for m in maps if owner(m["publisher"]) == o and (m["year"] or 0) >= 2000),
               sum(1 for m in maps if owner(m["publisher"]) == o and m["scale"] <= 24_000)] for o in OWNERS]
             + [["**All**", len(maps), sum(1 for m in maps if (m["year"] or 0) >= 2000),
                 sum(1 for m in maps if m["scale"] <= 24_000)]]))
    w("")

    w("## By state and owner\n")
    w("\"In pipeline\" is maps with a sheet in `sources/sheets.json`; \"by hand\" is maps we looked for and\n"
      "found no usable open file of; \"plate listed\" is USGS maps outside both for which the Publications\n"
      "Warehouse lists a plate file (see \"What we can get\"). The worklist has one row per map.\n")
    rows = []
    for st in sorted(by_state, key=lambda s: -len(by_state[s])):
        ms = by_state[st]
        c = collections.Counter(owner(m["publisher"]) for m in ms)
        name = STATES.get(st, "No state in the listing" if st == "??" else st)
        fn = f"census/{st if st != '??' else 'unplaced'}.csv"
        rows.append([f"[{name}]({fn})", c["USGS"], c["state survey"], c["other federal"] + c["other"], len(ms),
                     len({edition_key(m["title"] or "") for m in ms}),
                     sum(1 for m in ms if m["ngmdb_id"] in pipeline) or "",
                     sum(1 for m in ms if m["ngmdb_id"] in unavailable) or "",
                     sum(1 for m in ms if listed(m)) or ""])
    w(_table(["State", "USGS", "State survey", "Other", "Maps", "Quadrangles", "In pipeline", "By hand",
              "Plate listed"], rows))
    w("")

    w("## State surveys and other publishers\n")
    w("Each is a separate licence question. Publishers with ten or more maps with sections.\n")
    pubs = collections.defaultdict(list)
    for m in maps:
        if owner(m["publisher"]) != "USGS":
            pubs[m["publisher"] or "(none)"].append(m)
    rows = []
    for pname, ms in sorted(pubs.items(), key=lambda kv: -len(kv[1])):
        if len(ms) < 10:
            continue
        years = [m["year"] for m in ms if m["year"]]
        rows.append([pname, owner(pname), len(ms), sum(1 for m in ms if (m["year"] or 0) >= 2000),
                     f"{min(years)} to {max(years)}" if years else "",
                     sum(1 for m in ms if m["ngmdb_id"] in pipeline) or ""])
    w(_table(["Publisher", "Owner", "Maps with sections", "Since 2000", "Years", "In pipeline"], rows))
    small = sum(len(ms) for ms in pubs.values() if len(ms) < 10)
    w(f"\n{sum(1 for ms in pubs.values() if len(ms) < 10)} more publishers have fewer than ten each, {small:,} maps in all.\n")

    w("## USGS maps by series\n")
    kinds = collections.defaultdict(list)
    for m in maps:
        if owner(m["publisher"]) == "USGS":
            kinds[series_kind(m["series"])].append(m)
    rows = []
    for k, ms in sorted(kinds.items(), key=lambda kv: -len(kv[1])):
        if len(ms) < 10:
            continue
        years = [m["year"] for m in ms if m["year"]]
        rows.append([k, len(ms), f"{min(years)} to {max(years)}" if years else "",
                     sum(1 for m in ms if m["ngmdb_id"] in pipeline) or "",
                     sum(1 for m in ms if m["ngmdb_id"] in unavailable) or ""])
    w(_table(["Series", "Maps with sections", "Years", "In pipeline", "By hand"], rows))
    w("")

    w("## By decade, scale and kind\n")
    dec = collections.Counter(((m["year"] or 0) // 10 * 10) for m in maps)
    decs = sorted(d for d in dec if d)
    w(_table(["Decade", "USGS", "State survey", "Other", "All"],
             [[f"{d}s", *(sum(1 for m in maps if (m["year"] or 0) // 10 * 10 == d and owner(m["publisher"]) in grp)
                          for grp in (("USGS",), ("state survey",), ("other federal", "other"))), dec[d]]
              for d in decs]))
    w("")
    bands = [("1:24,000 or more detailed", 0, 24_000), ("to 1:62,500", 24_000, 62_500),
             ("to 1:100,000", 62_500, 100_000), ("to 1:250,000", 100_000, 250_000)]
    w(_table(["Scale", "Maps with sections"],
             [[name, sum(1 for m in maps if lo < m["scale"] <= hi)] for name, lo, hi in bands]))
    w("")
    kind = collections.Counter(m["bed_surf"] or "not said" for m in maps)
    w(_table(["Bedrock or surficial (NGMDB's word)", "Maps with sections"],
             [[k.replace(",", " and "), n] for k, n in kind.most_common()]))
    w("")

    w("## What we can get\n")
    n_in = sum(1 for m in maps if m["ngmdb_id"] in pipeline)
    usgs = [m for m in maps if owner(m["publisher"]) == "USGS"]
    asked = [m for m in usgs if m["ngmdb_id"] in warehouse]
    w(f"{n_in} of the {len(maps):,} maps are in the pipeline.\n")
    w("- **USGS.** Public domain. NGMDB has a full scan of nearly every map behind a download form that\n"
      "  this project does not automate; a person can fetch them. What can be fetched without a person is\n"
      "  what the Publications Warehouse (pubs.usgs.gov) holds, counted below.\n"
      "- **State surveys.** Most offer free downloads from their own sites. Their licences differ and are\n"
      "  not verified, so nothing from them is released yet. Their `file` column says `not checked`:\n"
      "  nobody has looked for an open download of those.\n")
    if asked:
        when = max(warehouse[m["ngmdb_id"]]["checked"] for m in asked)
        w("### What the Publications Warehouse lists for the USGS maps\n")
        w(f"`tools/census.py files` asked the Warehouse's open API for the record of {len(asked):,} of the\n"
          f"{len(usgs):,} USGS maps with sections (last on {when}). The `file` column of the worklists has the\n"
          "answer for each map and `open_files` the files' addresses.\n")
        by_hand = [warehouse[i] for i in unavailable if i in warehouse and warehouse[i]["status"] == "document"
                   and warehouse[i]["bytes"] is not None]
        w("- **Plate file listed**: the record lists one or more plates or sheets as PDFs.\n"
          "- **Files on its index page**: the record points at a page on pubs.usgs.gov that links PDFs or ZIPs\n"
          "  (maps since about 2000).\n"
          "- **A document only**: one PDF, and its size was asked for. Under 1 MB it is a scan of the map's\n"
          f"  envelope or pamphlet, not the map: all {sum(1 for r in by_hand if r['bytes'] < SMALL_DOCUMENT)} "
          "such files opened by hand were (`sources/unavailable.json`).\n"
          "  A larger one can hold the plates as pages, as Bulletins and Professional Papers often do, or be\n"
          f"  a pamphlet without its plates, as the {sum(1 for r in by_hand if r['bytes'] >= SMALL_DOCUMENT)} "
          "opened by hand were. None was opened here.\n"
          "- **A record with no file**, or **no record found** under the map's series number.\n")
        w("A listed file has not been opened. It may be a plate without the section, or a small scan.\n"
          "`bsgx fetch` and `bsgx inspect` are what tell, and a map counts as in the pipeline only after them.\n")
        order = ["plate", "index page", "document", "small document", "no file", "no record"]

        def bucket(m) -> str:
            r = warehouse[m["ngmdb_id"]]
            small = r["status"] == "document" and r["bytes"] is not None and r["bytes"] < SMALL_DOCUMENT
            return "small document" if small else r["status"]

        kinds = collections.defaultdict(collections.Counter)
        for m in asked:
            kinds[series_kind(m["series"])][bucket(m)] += 1
        rows, rest = [], collections.Counter()
        for k, cnt in sorted(kinds.items(), key=lambda kv: -sum(kv[1].values())):
            if sum(cnt.values()) >= 40:
                rows.append([k, sum(cnt.values())] + [cnt[o] or "" for o in order])
            else:
                rest.update(cnt)
        if rest:
            rows.append(["other series", sum(rest.values())] + [rest[o] or "" for o in order])
        tot = collections.Counter(bucket(m) for m in asked)
        rows.append(["**All**", len(asked)] + [tot[o] for o in order])
        w(_table(["Series", "Maps", "Plate file listed", "Files on its index page", "A document, 1 MB or more",
                  "A document under 1 MB", "Record, no file", "No record"], rows))
        w("")
        loose = sum(1 for m in asked if warehouse[m["ngmdb_id"]]["matched"] == "number only")
        w(f"{sum(1 for m in usgs if listed(m)):,} USGS maps outside the pipeline have a plate file or an index\n"
          f"page with files. {loose:,} records were matched by series number alone, with a title that differs\n"
          "from NGMDB's and no link back to it; the worklists say which.\n")
    w("### Maps to download by hand\n")
    w("Maps with cross sections that we looked for and found no usable open file of. Each has a full scan\n"
      "on its NGMDB page. Put the file in `~/bsg-cross/sheets/<ngmdb_id>/` and add it to `sources/sheets.json`.\n"
      "The list is `sources/unavailable.json`; it grows as states are worked through.\n")
    by_id = {m["ngmdb_id"]: m for m in conn.execute("SELECT * FROM census")}
    rows = []
    for i, u in sorted(unavailable.items(), key=lambda kv: ((by_id.get(kv[0]) or {"states": ""})["states"] or "", kv[1]["series"])):
        m = by_id.get(i)
        rows.append([(m["states"] if m else "") or "", u["series"], m["year"] if m else "",
                     (m["title"] if m else "")[:70], u["found"],
                     f"[{i}](https://ngmdb.usgs.gov/Prodesc/proddesc_{i}.htm)"])
    w(_table(["State", "Map", "Year", "Title", "What the open file is", "NGMDB"], rows))
    w("")
    (REPO_ROOT / "CENSUS.md").write_text("\n".join(out))
    print(f"{len(maps)} maps with sections in {len(by_state)} states; wrote CENSUS.md and {len(by_state)} worklists")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "crawl":
        crawl()
    elif cmd == "files":
        files(refresh="--refresh" in sys.argv)
    elif cmd == "report":
        report()
    else:
        raise SystemExit(__doc__)
