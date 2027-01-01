"""Step 5: does the extracted section agree with the ground?

The top edge of a cross section is the land surface along its line. Sampling
USGS 3DEP along the georeferenced trace and comparing profiles checks the trace
placement and both scales at once, with no person involved.

Hand-drafted profiles sit a millimeter or two off along the line, and on a canyon
wall that turns into hundreds of feet of vertical error. So the verdict allows a
small along-line offset and judges the fit at the best one; the raw numbers are
kept in the record too. Thresholds are provisional until the Glenwood pilot has
been reviewed by eye.
"""

import difflib
import itertools
import json
from collections import Counter
import math
import os
import re
import sqlite3
from dataclasses import asdict, dataclass, field, replace
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import httpx
import matplotlib
import numpy as np
import pymupdf
from scipy import ndimage
from shapely.affinity import scale as shapely_scale
from shapely.affinity import translate as shapely_translate
from shapely.ops import substring
from shapely.geometry import LineString, Point, Polygon
from shapely.geometry import box as shapely_box

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from . import dem, ground  # noqa: E402
from . import plate as plate_mod  # noqa: E402
from .config import OUT_DIR  # noqa: E402
from .dem import ground_of, sample_ft  # noqa: E402
from .folio import (_sea_row, find_strips, is_mirrored, legend_columns, no_strip, rectify, strip_ground,  # noqa: E402
                    strip_units)
from .folio import find_ruled_sections, place_ruled, ruled_datum_ft, set_ruled_datum  # noqa: E402
from .folio import beside, is_structure_sheet, own_quadrangle  # noqa: E402
from .labels import length_only_trace, line_first_trace, section_end_letters, straight_lines  # noqa: E402
from . import landgrid, lineends, linefind, scalebar, topomap  # noqa: E402
from .section import _vector_fills  # noqa: E402
from . import bodies, caches, classify, coords, course, drawing, folio, geology, ink, legendages, legendnames, mapmatch, maptext, namecheck, placed, review  # noqa: E402
from . import sectionsymbols, setaside, unitorder  # noqa: E402
from .vtrace import (FRAMES_CLOSER_DPI, FRAMES_DPI, bent_line, extend_line, line_coverage, margin_letters,  # noqa: E402
                     own_letters, pair_boxes, pair_ends, pair_lettered, section_frames, section_labels,
                     close_letter_line, far_letter, letter_pairs, vision_trace, REREAD)
from .lines import (annotate_faults, chain_faults, classify_faults, contacts_and_faults,  # noqa: E402
                    drop_motion_arrows, faults_in_body, merge_line_legends, read_line_legend,
                    section_strokes, seen_faults, vision_faults)
from . import vision as vision_mod  # noqa: E402
from .units import (attribute, canonical_symbol, colour_votes, decoded_words, pennsylvanian, read_legend,  # noqa: E402
                    printed_symbol, read_swatch_legend, read_symbol, read_text_legend, typed_symbol, unit_in_words,
                    unit_shaped)
from .regions import DPI as REGION_DPI  # noqa: E402
from .regions import below_drawing, label_regions, segment  # noqa: E402
from .wordnames import name_in_words, name_windows, with_their_symbols  # noqa: E402
from .georef import (GEOD_NAD83, PageToLonLat, detect_datum, expected_face_in, graticule_corners,  # noqa: E402
                     graticule_face, graticule_frame, graticule_points,
                     estimate_page_scale, graticule_fit, map_face, raster_face, snap_bounds, stroke_face,
                     STANDARD_SCALES,
                     to_nad83)
from .pdfgeom import PT_PER_IN as IN  # noqa: E402
from .pdfgeom import drawings as page_drawings  # noqa: E402
from .pdfgeom import DrawingsWhenAsked, text_blocks  # noqa: E402
from .raster import (LINE_ON_INK, TooLarge, bare_strip, colour_ends_below, content_face, drawn_below, lettered_line, level_line, lines_across,  # noqa: E402
                     merge_words, ocr_words, render)
from .section import (FT_PER_M, _numeric_words, _overlap, add_located, axis_from_dict, find_sections, find_trace, labels,  # noqa: E402
                      trace_label_pairs, trim_section)
from .software import software_version  # noqa: E402
from .sources import colour_managed, sheet_files, text_files  # noqa: E402
from .maptext import text_legend  # noqa: E402

# Tolerances are in millimeters on the map, so they scale with the map: a
# 2.5 mm drafting offset is 60 m at 1:24,000 and 312 m at 1:125,000.
PASS_MIN_CORR = 0.97           # at the best along-line offset; 0.9 for 1:100k and smaller
PASS_MIN_CORR_SMALL_SCALE = 0.90
PASS_MAX_OFFSET_MM = 2.5
PASS_MAX_RMSE_MM = 1.0         # ... or PASS_MAX_RMSE_RELIEF of the relief, whichever is larger
PASS_MAX_RMSE_RELIEF = 0.05
# Three allowances (Blake, 2026-12-25, after 390 reviews that missed one limit
# were looked at: HELD_SECTIONS.md). Each leaves the limits above as they are.
FLAT_MIN_CORR = 0.85           # on ground too flat for its shape to say more (LOW_RELIEF_IN), with
FLAT_SCATTER_MM = 0.5          # ... the heights this near the ground's once their constant is taken out,
FLAT_BIAS_MM = 1.0             # ... and the constant no more than this
LETTERED_ENDS = {"vision_labels", "vision_letters", "vision_close_letter", "bent_letters"}     # lines from a letter read to a letter read
# A fourth (Blake, 2026-12-26): on such ground the printed line is proof enough by itself.
PROVEN_ON_INK = 0.9            # its line is on ink this much of the way,
PROVEN_BY = {"stroke", "pixels", "vision_labels", "vision_letters", "vision_close_letter", "bent_letters"}     # ... from one of its letters to the other,
PROVEN_MOST_VE = 2.05          # ... and it is drawn no more than twice exaggerated: past that a millimeter of map is centimeters of drawing
# None of them where nearly any line would fit and the one the section is laid on isn't seen to be its own (2026-12-28).
FLAT_ON_INK = 0.7              # on that ground its line is on ink this much of the way at least
DRAWN_OFF_MM = 2.0             # drawn this far up or down against its own scale, on paper, all along
REVIEW_MIN_CORR = 0.85
REVIEW_MAX_OFFSET_MM = 10.0    # review sections fit within 8.8 mm (I-2088 C, r 0.995); the two beyond
                               # (11.7, 12.8 mm) were a line from letter positions and columnar sections
OFFSET_SEARCH_M = 800.0
REVIEW_MAX_BIAS_RELIEF = 1.0   # a constant offset larger than the ground's own relief along the line
                               # fails (Blake, 2026-12-14): reviews reached 4.1 times it (Folio 91 S2,
                               # 4,632 ft under 1,133 ft of relief); placement passes stay under 0.15
MIN_VERTICAL_EXAGGERATION = 0.6  # read flatter than this, a section's heights are misread: none is drawn
                               # squashed (OF-85-216 C at 0.5, 17,950 ft above the ground; PP 495-D M at
                               # 0.31); 9 of 759 placed records read so, 7 of them fails already
METRES_AS_FEET_VE = (3.1, 3.45)  # a section drawn true with its scale in meters, read in feet, reads 3.28
                               # times exaggerated: 13 of 1,561 placed records read 3.19 to 3.35 and sat
                               # 2,500 to 5,300 ft under the ground; 3 drawn so in feet (3.18 to 3.34) fit it
LEVEL_SHARE = 0.4              # a surface with less of the ground's rise and fall than this is not its surface, or its
                               # heights are misread (Blake, 2026-12-23): of some 1,300 passes and reviews ten had
                               # less, none rightly; the passes all 0.6 or more
LEVEL_MIN_MM = 1.0             # ... where that rise and fall is this high as drawn, and
LEVEL_MIN_FT = 50.0            # more than 3DEP's own error: flatter ground may be drawn level
QUAD_SCALES = {20_000, 24_000, 25_000}
SNAP_MAX_DEG = 0.0125          # NGMDB bounds further than this from the 7.5′ grid aren't a quadrangle's
                               # (quads: 0 to 0.008°; maps of other areas: 0.025° and up)
POOR_FACE_SIZE_ERROR = 0.006   # a face whose edges are this far from the length its corners give is
                               # checked against the labels a vision model reads (faces of passing
                               # sections: 0 to 0.54%; six maps with every section failing: 0.8% to 3.6%)


def _cumdist_m(lons, lats) -> np.ndarray:
    _, _, d = GEOD_NAD83.inv(lons[:-1], lats[:-1], lons[1:], lats[1:])
    return np.concatenate([[0.0], np.cumsum(d)])


def compare(t: np.ndarray, sec_ft: np.ndarray, dem_ft: np.ndarray, length_m: float) -> dict:
    ok = ~np.isnan(dem_ft) & ~np.isnan(sec_ft)
    diff = sec_ft[ok] - dem_ft[ok]
    out = {
        "n": int(ok.sum()),
        "rmse_ft": float(np.sqrt(np.mean(diff**2))),
        "bias_ft": float(np.mean(diff)),
        "mae_ft": float(np.mean(np.abs(diff))),
        "corr": float(np.corrcoef(sec_ft[ok], dem_ft[ok])[0, 1]),
        "dem_relief_ft": float(np.ptp(dem_ft[ok])),
    }
    # How far toward A′ the section's profile sits relative to the ground.
    best = (out["rmse_ft"], 0.0, out["corr"], out["bias_ft"])
    # ... and how much of the ground's rise and fall is drawn: its spread over the ground's
    spread = float(np.std(sec_ft[ok])) / max(float(np.std(dem_ft[ok])), 1.0)
    for shift_m in np.arange(-OFFSET_SEARCH_M, OFFSET_SEARCH_M + 1, 10.0):
        shifted = np.interp(t + shift_m / length_m, t, sec_ft, left=np.nan, right=np.nan)
        m = ok & ~np.isnan(shifted)
        if m.sum() < 0.8 * len(t):
            continue
        e = float(np.sqrt(np.mean((shifted[m] - dem_ft[m]) ** 2)))
        if e < best[0]:
            best = (e, float(shift_m), float(np.corrcoef(shifted[m], dem_ft[m])[0, 1]),
                    float(np.mean(shifted[m] - dem_ft[m])))
            spread = float(np.std(shifted[m])) / max(float(np.std(dem_ft[m])), 1.0)
    out["best_offset_m"] = best[1]
    out["rmse_at_best_offset_ft"] = best[0]
    out["corr_at_best_offset"] = best[2]
    out["relief_share"] = round(spread, 3)
    # How much of the misfit is the whole profile sitting high or low: a wrong
    # datum, sea level or tick reading shifts it without changing its shape.
    out["bias_at_best_offset_ft"] = best[3]
    out["rmse_unbiased_at_best_offset_ft"] = float(np.sqrt(max(0.0, best[0] ** 2 - best[3] ** 2)))
    return out


# Relief too small for correlation to mean much, on paper: 0.25 in is 500 ft at
# 1:24k and 2,600 ft at 1:125k. (An absolute 500 ft never applied to the folios:
# Asheville S6's 0.11 in of relief equals GMS-14 A's, which went to review.)
LOW_RELIEF_IN = 0.25
CLOSED_GAIN = 0.05             # share of a line drawing more to be named before its broken lines are kept closed


def _low_relief(m: dict, scale: int) -> bool:
    return m["dem_relief_ft"] < LOW_RELIEF_IN * scale / 12.0


DEM_CELL_M = 10.0          # the elevations stand this far apart, and the search along a line steps by it
DEM_ERROR_FT = 10.0        # and are this good (3 m, 95% of them)


def _limits(scale: int) -> tuple[float, float, float]:
    """(min correlation, max offset m, max RMSE ft floor) for a map scale:
    on a mine plan no tighter than the ground's elevations are good for (at
    1:1,321 2.5 mm of map is 3 m, a third of one of their cells)."""
    corr = PASS_MIN_CORR if scale < 100_000 else PASS_MIN_CORR_SMALL_SCALE
    offset_m = max(PASS_MAX_OFFSET_MM / 1000.0 * scale, DEM_CELL_M)
    return corr, offset_m, max(PASS_MAX_RMSE_MM * _mm_ft(scale), DEM_ERROR_FT)


def _mm_ft(scale: int) -> float:
    """A millimeter of map on the ground, in feet."""
    return scale / 304.8


def _but_for_a_constant(t, sec_ft, dem_ft, length_m: float, m: dict) -> dict:
    """How a section fits the ground with its mean height above it taken off.

    Along a slope a drawing pasted up a little high fits best some way uphill
    of where it lies: Folio 225's S5, 1.4 mm low on the paper, fitted 540 m
    along, and without that constant 40 m. How far along a section belongs is
    not known till its constant is off."""
    return compare(t, np.asarray(sec_ft) - m["bias_ft"], dem_ft, length_m)


STRAIGHT_FOR_BENT = "its printed line bends, and the line it is laid on is the straight one between its ends"


def proven_line(m: dict, method: str) -> bool:
    """Whether a section's line is its printed one by the map alone, whatever
    the ground says: found between both its letters and on ink nearly all the way."""
    return m.get("line_is") == "sure" and (m.get("line_on_ink") or 0) >= PROVEN_ON_INK and (method or "").split("+")[0] in PROVEN_BY


def traced_line(method: str | None, n_points: int, marked: bool) -> bool:
    """Whether a line's bends are only those of the dark pixels it was traced
    through: nothing drawn, read or followed says that it bends there."""
    how, *more = (method or "").split("+")
    return n_points > 2 and not marked and not {"followed", "lengthened"} & set(more) and \
        how.startswith(("vision_", "margin_letters", "pixels", "line_"))


def _line_unseen(m: dict, scale: int) -> str | None:
    """Why the map doesn't bear out the line of a section on ground too flat to
    do so, or None. Of 159 passes by an allowance on such ground (2026-12-28),
    12 were under 0.7 on ink: two on wrong lines, four a little off, the rest
    printed too faintly to tell or right. Of those with more, one was wrong:
    traced along a road (WSP 1000's B, 0.88 on ink)."""
    if not _low_relief(m, scale):
        return None
    if m.get("line_traced"):
        return "on ground this flat nearly any line fits, and this one was traced round bends its drawing doesn't mark"
    ink = m.get("line_on_ink")
    if ink is not None and ink < FLAT_ON_INK:
        return f"on ground this flat nearly any line fits, and only {100 * ink:.0f}% of this one is on the map's ink"
    return None


def allowed(m: dict, scale: int = 24_000, sure_line: bool = True, level: dict | None = None,
            proven: bool = False) -> dict | None:
    """Why a section that misses a limit passes all the same, or None:
    {"by": [...], "note": ...}. (Blake, 2026-12-25.)

    - `in_place`: it meets the limits where it lies; that it would fit a
      little better some mm along is no reason to hold it (72 of 120 held for
      their shift alone).
    - `flat`: under a quarter inch of relief on the map shape can't reach r
      0.97, drawn ever so well; its heights say it instead. Only on a line
      known by its letters (`sure_line`): on flat ground any line fits.
    - `drawn_off`: it follows the ground a constant up or down, as far as a
      drawing is pasted up or inked off its own scale; its ticks are read
      right (measured on 1,261 sections). The heights are left as drawn, and
      the constant is written down. `level` is its fit without the constant
      (`_but_for_a_constant`): within every limit then, it passes, though
      with it it would have been a fail for its place along a slope.
    - `on_line`: where relief is that small and `flat` doesn't do, a line that
      is `proven` (`proven_line`) needs only its heights to be the ground's
      where it lies, within the limit; neither shape nor the shift that would
      fit better says anything there (Blake, 2026-12-26). But where the shape
      does say something it is heard: one that reaches the limit for shape
      elsewhere along the line, or fits best at the end of the search, stays.

    None is given on such flat ground to a line the map doesn't bear out
    (`_line_unseen`).

    A fit is looked at where it is best along the line, within the limit for
    that, and where the section lies."""
    status = verdict(m, scale)
    corr_min, off_max, floor_ft = _limits(scale)
    most_ft = max(floor_ft, PASS_MAX_RMSE_RELIEF * m["dem_relief_ft"])
    flat, mm_ft = _low_relief(m, scale), _mm_ft(scale)
    off_ft = DRAWN_OFF_MM * mm_ft / max(m.get("vertical_exaggeration") or 1.0, 1.0)
    # most of its error the one constant, and that no more than a drawing is off by
    constant = level is not None and abs(m["bias_ft"]) <= off_ft and m["bias_ft"] ** 2 >= 0.5 * m["rmse_ft"] ** 2 and \
        verdict(level | {"vertical_exaggeration": m.get("vertical_exaggeration")}, scale) == "qa_pass"
    if status == "qa_pass" or (status == "qa_fail" and not (constant and sure_line and not _heights_wrong(m, scale)
                                                            and not _too_level(m, scale))) or _line_unseen(m, scale):
        return None
    fits = [("in_place", m["corr"], m["rmse_ft"], m["bias_ft"])]
    if abs(m["best_offset_m"]) <= off_max:
        fits.insert(0, (None, m["corr_at_best_offset"], m["rmse_at_best_offset_ft"], m["bias_at_best_offset_ft"]))
    best = None
    for where, corr, rmse, bias in fits:
        scatter = math.sqrt(max(0.0, rmse ** 2 - bias ** 2))
        by, notes = [], []
        if where:
            by.append("in_place")
            notes.append(f"it fits where it lies, {abs(m['best_offset_m']):.0f} m from where it would fit best")
        if not corr >= corr_min:
            if not (flat and sure_line and corr >= FLAT_MIN_CORR and scatter <= FLAT_SCATTER_MM * mm_ft
                    and abs(bias) <= FLAT_BIAS_MM * mm_ft):
                continue
            by.append("flat")
            notes.append(f"{m['dem_relief_ft']:.0f} ft of relief say little by their shape (r {corr:.3f}); its heights are the "
                         f"ground's to within {scatter:.0f} ft")
        elif rmse > most_ft:
            if where or scatter > most_ft or abs(bias) > off_ft:        # (one allowance for its place, not two)
                continue
            by.append("drawn_off")
            notes.append(f"it is drawn {abs(bias):.0f} ft {'above' if bias > 0 else 'below'} the ground all along "
                         f"({scatter:.0f} ft without that)")
        if best is None or len(by) < len(best["by"]):
            best = {"by": by, "note": "; ".join(notes)}
    if constant and (best is None or len(best["by"]) > 1 or status == "qa_fail"):
        best = {"by": ["drawn_off"], "note": f"it is drawn {abs(m['bias_ft']):.0f} ft {'above' if m['bias_ft'] > 0 else 'below'} the ground all "
                f"along; without that it lies within {abs(level['best_offset_m']):.0f} m of where it fits best "
                f"({level['rmse_at_best_offset_ft']:.0f} ft off)"}
    if best is None and proven and flat and status == "qa_review" and m["rmse_ft"] <= floor_ft and \
            m["corr_at_best_offset"] < corr_min and abs(m["best_offset_m"]) < OFFSET_SEARCH_M - 5 and \
            (m.get("vertical_exaggeration") or 1.0) <= PROVEN_MOST_VE:
        best = {"by": ["on_line"], "note": f"{m['dem_relief_ft']:.0f} ft of relief say little by their shape (r {m['corr']:.3f}); its line is the "
                f"printed one, between both its letters, and its heights there are the ground's to within {m['rmse_ft']:.0f} ft"}
    return best


def own_scale(face: dict | None) -> int | None:
    """The scale a plate's face says it is at, where what placed it showed one."""
    f = face or {}
    return (f.get("graticule_fit") or f.get("ground_fit") or f.get("land_fit") or f.get("topo_fit") or f.get("placement") or {}).get("scale")


def limits_scale(face: dict | None, map_scale: int) -> int:
    """The scale a section's limits are counted at, in mm of map: its line's
    plate's own, where that is not the map's. A publication's plates are at
    several (PP 107's plate 4 is 1:9,600, its map 1:62,500 in the catalog), and
    59 sections had limits several times too wide or too narrow (2026-12-25)."""
    own = own_scale(face)
    return int(own) if own and abs(own / map_scale - 1) > OTHER_SCALE_LENGTH else map_scale


def reasons(m: dict, scale: int = 24_000) -> list[str]:
    """Why a section isn't a clean pass, in words a reviewer can act on."""
    corr_min, off_max, rmse_floor = _limits(scale)
    out = [m["held"]] if m.get("held") else []
    if _heights_wrong(m, scale):
        out.append(_heights_wrong(m, scale))
    if _too_level(m, scale):
        out.append(_too_level(m, scale))
    if abs(m["best_offset_m"]) > off_max:
        out.append(f"profile fits best {m['best_offset_m']:+.0f} m along the line (limit ±{off_max:.0f})")
        if _misplaced(m, scale):
            out.append(_misplaced(m, scale))
    if m["corr_at_best_offset"] < corr_min:
        if _low_relief(m, scale):
            out.append(f"low relief ({m['dem_relief_ft']:.0f} ft): correlation is weak evidence here")
            if m["corr_at_best_offset"] < REVIEW_MIN_CORR and _no_evidence_on_flat_ground(m):
                out.append(_no_evidence_on_flat_ground(m))
        else:
            out.append(f"shape match r={m['corr_at_best_offset']:.3f} below {corr_min}")
    if m["rmse_at_best_offset_ft"] > max(rmse_floor, PASS_MAX_RMSE_RELIEF * m["dem_relief_ft"]):
        why = f"RMSE {m['rmse_at_best_offset_ft']:.0f} ft"
        bias = m.get("bias_at_best_offset_ft")
        if bias is not None and bias ** 2 >= 0.5 * m["rmse_at_best_offset_ft"] ** 2:
            # most of it is one constant offset: say so, it has different causes
            why += (f", mostly a constant offset: {abs(bias):.0f} ft {'above' if bias > 0 else 'below'} the ground "
                    f"({m['rmse_unbiased_at_best_offset_ft']:.0f} ft without it)")
        out.append(why)
    if out and _line_unseen(m, scale):
        out.append(_line_unseen(m, scale))
    return out


def verdict(m: dict, scale: int = 24_000) -> str:
    corr_min, off_max, rmse_floor = _limits(scale)
    if _heights_wrong(m, scale) or _too_level(m, scale):
        return "qa_fail"
    rmse_ok = m["rmse_at_best_offset_ft"] <= max(rmse_floor, PASS_MAX_RMSE_RELIEF * m["dem_relief_ft"])
    if m["corr_at_best_offset"] >= corr_min and rmse_ok and abs(m["best_offset_m"]) <= off_max:
        return "qa_pass"
    if _misplaced(m, scale):
        return "qa_fail"
    if m["corr_at_best_offset"] >= REVIEW_MIN_CORR or (_low_relief(m, scale) and rmse_ok and
                                                       not _no_evidence_on_flat_ground(m)):
        return "qa_review"
    return "qa_fail"


def _no_evidence_on_flat_ground(m: dict) -> str | None:
    """Why a section on ground too flat for correlation to count is no
    review either, or None. Its RMSE is "in limits" against 1 mm of map,
    which at 1:237,600 is 780 ft, more than such ground's relief: so a top
    flat at its frame's base 500 ft under the ground (WSP 1358 C) and a
    box (WSP 1749 A) were reviews. An error larger than the ground's own
    relief along the line, or a shape against the ground's (r below 0), is
    no evidence the section is in place (Blake, 2026-12-20: these only; a
    section following flat ground within 100 to 300 ft at r 0.2 to 0.5 can
    be right, PP 495-C L at 88 ft, and stays a review)."""
    if m["rmse_at_best_offset_ft"] > m["dem_relief_ft"]:
        return (f"RMSE {m['rmse_at_best_offset_ft']:.0f} ft, more than the ground's {m['dem_relief_ft']:.0f} ft "
                f"of relief along the line: on ground this flat, nothing says it is in place")
    if m["corr_at_best_offset"] < 0:
        return (f"shape match r={m['corr_at_best_offset']:.3f}, against the ground's shape: on ground this flat, "
                f"nothing says it is in place")
    return None


def _heights_wrong(m: dict, scale: int) -> str | None:
    """Why a section's heights are too far wrong to review, or None. Its shape
    can match the ground while its heights are read off the wrong tick or the
    wrong scale: a review held thousands of feet of error (Blake, 2026-12-14).
    A reviewer's height shift or scale on the review page can put it right.
    `vertical_exaggeration` is in `m` only where the drawing's scale is known
    (scanned and vector sections; a folio strip is drawn true)."""
    ve = m.get("vertical_exaggeration")
    if ve is not None and ve < MIN_VERTICAL_EXAGGERATION:
        return (f"drawn {ve:.2f} times exaggerated as read, flatter than any section is drawn: "
                f"its heights are misread")
    bias = m.get("bias_at_best_offset_ft")
    _, _, rmse_floor = _limits(scale)
    if bias is not None and abs(bias) > max(REVIEW_MAX_BIAS_RELIEF * m["dem_relief_ft"], rmse_floor):
        return (f"its heights sit {abs(bias):.0f} ft {'above' if bias > 0 else 'below'} the ground, more than "
                f"the ground's {m['dem_relief_ft']:.0f} ft of relief along the line: they are misread")
    return None


def _too_level(m: dict, scale: int) -> str | None:
    """Why a surface is too near level to be the ground's, or None. The
    correlation says nothing of size: a drawing's base line read as its
    surface matched a hillside at r 0.96 (Bulletin 1010's plate 6), and a
    scale misread can leave a third of the relief at r 0.94 (I-2803 A).
    Ground so flat that the drawing would hardly show it may be drawn level."""
    share = m.get("relief_share")
    drawn_mm = m["dem_relief_ft"] * 304.8 / scale * (m.get("vertical_exaggeration") or 1.0)
    if share is None or share >= LEVEL_SHARE or m["dem_relief_ft"] < LEVEL_MIN_FT or drawn_mm < LEVEL_MIN_MM:
        return None
    return (f"what was read as its surface has {share:.0%} of the ground's rise and fall along the line "
            f"({m['dem_relief_ft']:.0f} ft of relief): not its surface, or its heights are misread")


def _misplaced(m: dict, scale: int) -> str | None:
    """Why a section isn't placed well enough to review, or None. Its best
    fit is at the end of the along-line search, so the true one is further
    and isn't known; or it is over 10 mm of map along the line."""
    off = abs(m["best_offset_m"])
    # ... if the end of the search is a tenth better than where it was put. A
    # profile with no shape fits as well anywhere, and its "best" offset
    # wanders to the end (Passaic folio S1: 470 ft of relief in 30 km, RMSE
    # 282 ft in place and 264 at the end); that says nothing about its place.
    if off >= OFFSET_SEARCH_M - 5 and m["rmse_at_best_offset_ft"] <= 0.9 * m["rmse_ft"]:
        return f"fits best at the end of the ±{OFFSET_SEARCH_M:.0f} m search: how far along it belongs isn't known"
    limit = max(REVIEW_MAX_OFFSET_MM / 1000.0 * scale, REVIEW_MAX_OFFSET_MM / PASS_MAX_OFFSET_MM * DEM_CELL_M)
    if off > limit:
        return f"over {REVIEW_MAX_OFFSET_MM:.0f} mm of map along the line (review limit ±{limit:.0f} m)"
    return None


def _plot(path: Path, title: str, plate, sec: dict, fills, to_dz, d_km, dem_ft, sec_ft,
          metrics: dict) -> None:
    """The section as extracted, in real distance and elevation, under the 3DEP profile.

    Vector sections are redrawn from their polygons; others show the plate's own
    pixels stretched into the same coordinates, so the overlay is the review.
    """
    fig, ax = plt.subplots(figsize=(14, 4.8), dpi=130)
    if fills:
        for geom, rgb in fills:
            for poly in getattr(geom, "geoms", [geom]):
                if poly.geom_type != "Polygon":
                    continue
                xs, ys = poly.exterior.xy
                dx, dz = to_dz(np.asarray(xs), np.asarray(ys))
                ax.fill(dx, dz, color=rgb, linewidth=0.2, edgecolor=(0.3, 0.3, 0.3))
    elif "frame_pt" in sec:
        f = pymupdf.Rect(sec["frame_pt"])
        img = render(plate.page, 150, clip=f)
        x0, z1 = to_dz(np.array([f.x0]), np.array([f.y0]))
        x1, z0 = to_dz(np.array([f.x1]), np.array([f.y1]))
        ax.imshow(img, extent=[x0[0], x1[0], z0[0], z1[0]], aspect="auto", alpha=0.85)
    ax.plot(d_km, dem_ft, color="black", linewidth=1.2, label="3DEP ground surface")
    ax.plot(d_km, sec_ft, color="#d62728", linewidth=0.9, linestyle="--", label="section top (extracted)")
    ax.set_xlim(d_km[0], d_km[-1])
    lo = np.nanmin([np.nanmin(dem_ft), np.nanmin(sec_ft)])
    hi = np.nanmax([np.nanmax(dem_ft), np.nanmax(sec_ft)])
    ax.set_ylim(min(lo - 0.35 * (hi - lo), ax.get_ylim()[0] if fills else lo - 0.35 * (hi - lo)),
                hi + 0.15 * (hi - lo))
    ax.set_xlabel("distance along the section line (km)")
    ax.set_ylabel("elevation (ft)")
    ax.set_title(f"{title}   raw: r={metrics['corr']:.3f}, RMSE {metrics['rmse_ft']:.0f} ft   "
                 f"at {metrics['best_offset_m']:+.0f} m along-line offset: "
                 f"r={metrics['corr_at_best_offset']:.3f}, RMSE {metrics['rmse_at_best_offset_ft']:.0f} ft",
                 fontsize=9)
    ax.legend(loc="lower right", fontsize=8)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


RATIO_WORD = re.compile(r"1\s?:\s?\d")


def _whole_ratios(words: list) -> list:
    """OCR words without the ratios it gives a second time, cut short: "1:2" beside "1:24", read surer than it and
    so kept in its place, made "1:24 000" the 1:2,000 at which PP 555's sections were looked for."""
    ratios = [w for w in words if RATIO_WORD.match(w[4])]
    cut = {id(w) for w in ratios if any(len(v[4]) > len(w[4]) and v[4].startswith(w[4]) and v[5] >= CUT_RATIO_CONF and
                                        abs(v[0] - w[0]) < 2 and abs(v[1] - w[1]) < 3 for v in ratios)}
    return [w for w in words if id(w) not in cut] if cut else words


CUT_RATIO_CONF = 60.0       # the longer reading is one Tesseract is this sure of


@dataclass
class Plate:
    pdf: Path
    sha: str
    member: str | None
    page: pymupdf.Page
    prof: dict
    words: list
    drawings: list | None
    ocr: bool = False
    used_labels: set = field(default_factory=set)
    scale: float = 1.0                 # page points per real point
    orig_page: pymupdf.Page | None = None
    _doc: pymupdf.Document | None = None
    rotation: int = 0                  # a copy of a plate turned this many degrees (sections drawn up the page)
    src_number: int | None = None      # the sheet page a rotated copy was made from
    parent: "Plate | None" = None      # the plate as printed, for a rotated copy
    graticule: dict | None = None      # page scale and extent from its own lat/lon labels
    located: list | None = None        # section drawings a vision model boxed on it (vtrace.section_frames)
    sorted: dict | None = None         # what the decision model says the plate is (classify.plate_kind)
    topo_face: list | str = "not asked"      # where an old topographic map puts it (_by_topo)

    def to_printed(self, x: float, y: float) -> tuple[float, float]:
        """A point on this (rotated) copy, on the plate as printed. Measured:
        show_pdf_page(rotate=90) puts printed (x, y) at (y, W - x); 270 at (H - y, x)."""
        if not self.rotation:
            return x, y
        W, H = self.parent.page.rect.width, self.parent.page.rect.height
        return (W - y, x) if self.rotation == 90 else (y, H - x)

    def rect_to_printed(self, r) -> list[float]:
        xs, ys = zip(*(self.to_printed(x, y) for x, y in ((r[0], r[1]), (r[2], r[1]), (r[2], r[3]), (r[0], r[3]))))
        return [min(xs), min(ys), max(xs), max(ys)]

    @property
    def number(self) -> int:
        """The page in the sheet file (not in a re-laid or rotated copy)."""
        return self.src_number if self.src_number is not None else (self.orig_page or self.page).number

    @property
    def name(self) -> str:
        return f"{self.member or self.pdf.name} p{self.number + 1}" + (f" rotated {self.rotation}°" if self.rotation else "")

    @property
    def key(self) -> str:
        """The plate as read here, for what is kept of it while it is checked
        (`vtrace.section_labels`): a turned copy's letters are not the plate's."""
        return f"{self.sha}:p{self.number}:k{self.scale:.4f}" + (f":rot{self.rotation}" if self.rotation else "")

    def add_ocr(self, keep_both: bool = False) -> None:
        """Merge Tesseract words in. OCR runs on the original page (cached).

        On a shrunken scan it runs at 300 dpi of *paper*, i.e. upsampled: small
        tick labels are a dozen pixels tall at page resolution, too small for
        Tesseract.
        """
        if not self.ocr:
            src = self.orig_page or self.page
            k = self.scale
            dpi = min(700, int(round(300 / k))) if k < 0.9 else 300
            words = [(w[0] / k, w[1] / k, w[2] / k, w[3] / k, w[4], w[5]) for w in _whole_ratios(ocr_words(src, self.sha, dpi))]
            self.words = merge_words(self.words, words,
                                     keep_both=keep_both or self.prof.get("text_layer") == "ocr")
            self.ocr = True

    def add_digits(self) -> None:
        """A digits-only OCR pass: elevation ticks the general pass misread."""
        from .labels import ocr_region
        src = self.orig_page or self.page
        k = self.scale
        dpi = min(600, int(round(400 / k)))
        words = []
        step = 9 * IN * k  # tile the page in 9 paper-inch squares
        y = src.rect.y0
        while y < src.rect.y1:
            x = src.rect.x0
            while x < src.rect.x1:
                tile = pymupdf.Rect(x, y, x + step + 0.5 * IN, y + step + 0.5 * IN)
                words += ocr_region(src, tile, dpi=dpi, whitelist="0123456789,'’′SEALV")
                x += step
            y += step
        words = [(w[0] / k, w[1] / k, w[2] / k, w[3] / k, w[4], w[5]) for w in words]
        self.words = merge_words(self.words, words, keep_both=True)

    def redo_ocr(self) -> None:
        """Drop OCR words and read the page again (after the scale is known)."""
        self.words = [w for w in self.words if len(w) <= 5 or w[5] >= 100]
        self.ocr = False
        self.add_ocr()

    def normalise(self, k: float) -> None:
        """Re-lay the page at real size, so every inch-based threshold holds.
        Again on a re-laid page, it starts over from the sheet's page."""
        src = self.orig_page or self.page
        f = self.scale / k   # words are in the current page's points
        doc, page = _relaid_page(src, k)
        self.words = [(w[0] * f, w[1] * f, w[2] * f, w[3] * f) + tuple(w[4:]) for w in self.words]
        self.drawings = page_drawings(page) if self.drawings is not None else None
        self.orig_page, self.page, self._doc, self.scale = src, page, doc, k
        self.prof = self.prof | {"page_scale": round(k, 4)}

    def kept(self) -> dict:
        """The plate as read, without its open page, to be kept (placed.py)."""
        return {k: v for k, v in self.__dict__.items() if k not in ("pdf", "page", "orig_page", "_doc", "drawings")} | {
            "_kept": {"page": (self.orig_page or self.page).number, "relaid": self.orig_page is not None,
                      "drawings": self.drawings is not None}}

    def reopen(self, paths: dict, docs: dict) -> None:
        """The page of a plate that was kept, laid out as it was. `paths`: the
        map's files by (sha256, member); `docs`: those open already."""
        if "_kept" not in self.__dict__:
            return      # done, as the plate another was turned from
        was = self.__dict__.pop("_kept")
        self.pdf, self.orig_page, self._doc = paths[self.sha, self.member], None, None
        if self.parent is not None:
            self.parent.reopen(paths, docs)
            self._doc, self.page = _turned_page(self.parent.page, self.rotation)
        else:
            if (self.sha, self.member) not in docs:
                docs[self.sha, self.member] = plate_mod.open_sheet(self.pdf)
            self.page = docs[self.sha, self.member][was["page"]]
            if was["relaid"]:
                self.orig_page = self.page
                self._doc, self.page = _relaid_page(self.orig_page, self.scale)
        self.drawings = DrawingsWhenAsked(self.page) if was["drawings"] else None


def _relaid_page(src: pymupdf.Page, k: float) -> tuple[pymupdf.Document, pymupdf.Page]:
    """A sheet's page laid out at 1/k its size, and the document that holds it."""
    doc = pymupdf.open()
    page = doc.new_page(width=src.rect.width / k, height=src.rect.height / k)
    page.show_pdf_page(page.rect, src.parent, src.number)
    return doc, page


def _turned_page(src: pymupdf.Page, deg: int) -> tuple[pymupdf.Document, pymupdf.Page]:
    """A page turned a quarter turn, and the document that holds it."""
    doc = pymupdf.open()
    page = doc.new_page(width=src.rect.height, height=src.rect.width)
    page.show_pdf_page(page.rect, src.parent, src.number, rotate=deg)
    return doc, page


def _same_line(p, q, tol: float = 0.15 * IN) -> bool:
    """Two straight lines (end, end) that are one drawn line found twice:
    the shorter's ends on the longer's course, and most of it alongside."""
    (a, b), (c, d) = sorted((p, q), key=lambda l: -np.hypot(*(np.subtract(l[1], l[0]))))
    a, b, c, d = (np.asarray(v, float) for v in (a, b, c, d))
    u = (b - a) / np.hypot(*(b - a))
    off = [abs(u[0] * (v - a)[1] - u[1] * (v - a)[0]) for v in (c, d)]
    t = sorted(float(u @ (v - a)) for v in (c, d))
    overlap = min(t[1], np.hypot(*(b - a))) - max(t[0], 0.0)
    return max(off) < tol and overlap > 0.5 * (t[1] - t[0])


def clef_line(pl: Plate, length_pt: float, letter: str, exclude: list, log=print) -> tuple[list, dict] | None:
    """The straight line of the section's length on a plate that the decision
    model is sure is its line (classify.is_line), when no other line of that
    length is near as sure: (points, evidence) or None."""
    cands = straight_lines(pl.page, length_pt, exclude=exclude, tol=classify.LINE_TOL)[:classify.LINE_MAX]
    answers = classify.are_lines(pl.page, [(a, b) for a, b, _ in cands], letter, log)
    scored = [(r["p"], (list(map(float, a)), list(map(float, b))), length, r)
              for (a, b, length), r in zip(cands, answers) if r]
    scored.sort(key=lambda x: -x[0])
    if not scored or scored[0][0] < classify.LINE_AT:
        return None
    best = scored[0]
    rivals = [x for x in scored[1:] if x[0] >= best[0] - classify.LINE_MARGIN and not _same_line(best[1], x[1])]
    if rivals:
        log(f"  {letter}: {len(rivals) + 1} lines of its length on {pl.name} the decision model calls its line "
            f"({', '.join(f'{x[0]:.2f}' for x in [best] + rivals)}); none taken")
        return None
    return [best[1][0], best[1][1]], {"p": best[0], "what": best[3]["what"], "candidates": len(scored),
                                      "next": round(scored[1][0], 3) if len(scored) > 1 else None,
                                      "length_vs_section": round(best[2] / length_pt, 3), "reader": best[3]["reader"]}


def _none_drawn(pl: Plate) -> bool:
    """The decision model is sure no section is drawn on the plate."""
    return bool(pl.sorted) and pl.sorted["drawn"] < classify.PLATE_NOT_DRAWN_AT


def _no_map(pl: Plate) -> bool:
    """The decision model is sure the plate is no map (classify.plate_kind)."""
    return bool(pl.sorted) and pl.sorted["probabilities"].get("map", 1.0) < classify.PLATE_NOT_MAP_AT


def rotated_plate(pl: Plate, deg: int) -> Plate:
    """A copy of a plate turned `deg` degrees, for sections drawn running up the
    page (UGS quads print long sections that way). Its coordinates are those of
    the turned page; records carry the rotation so publish can rebuild it."""
    doc, page = _turned_page(pl.page, deg)
    words = [tuple(w[:5]) for w in page.get_text("words")]
    rp = Plate(pl.pdf, pl.sha, pl.member, page, pl.prof | {"rotation": deg}, words,
               DrawingsWhenAsked(page) if pl.drawings is not None else None, scale=pl.scale,
               rotation=deg, src_number=pl.number, parent=pl)
    rp._doc = doc
    if pl.prof["kind"] != "vector":
        # OCR the turned page: text that ran up the page now reads across.
        key = f"{pl.sha}:p{pl.number}:rot{deg}:k{pl.scale:.4f}"
        rp.words = merge_words(words, ocr_words(page, key, 300), keep_both=pl.prof.get("text_layer") == "ocr")
        rp.ocr = True
    return rp


def _way_up(copies: list["Plate"], boxes: list[dict]) -> "Plate | None":
    """Of a plate's two turned copies, the one on which the drawings boxed
    running up the page (`boxes`, as printed) look to be the right way up:
    the one whose text there reads. On a scan, OCR finds words on that copy
    and few on the one that holds them upside down; a text layer says which
    way its lines run. The sheet's other text can read the other way
    (OF-2001-226, OF-49-38), so this is only which to try first."""
    def on(tp: "Plate", b: dict) -> pymupdf.Rect:
        W, H = tp.parent.page.rect.width, tp.parent.page.rect.height
        x0, y0, x1, y1 = b["rect"]
        r = pymupdf.Rect(y0, W - x1, y1, W - x0) if tp.rotation == 90 else pymupdf.Rect(H - y1, x0, H - y0, x1)
        return r + (-0.7 * IN, -0.15 * IN, 0.7 * IN, 0.15 * IN)     # its scales are at its ends

    def reads(tp: "Plate") -> int:
        rects = [on(tp, b) for b in boxes]
        if tp.prof["kind"] == "vector":
            return sum(upright(tp.page, r) for r in rects)
        return sum(1 for w in tp.words if len(w[4]) >= 3 and w[4].isalnum()
                   and any(r.contains(pymupdf.Point((w[0] + w[2]) / 2, (w[1] + w[3]) / 2)) for r in rects))

    return max(copies, key=reads, default=None)


def upright(page: pymupdf.Page, frame: pymupdf.Rect) -> bool:
    """Whether the text-layer lines in a frame mostly read left to right. A
    rotated copy turned the wrong way holds the other copy's sections upside
    down, and their number columns can still fit an axis."""
    fwd = back = 0
    for b in text_blocks(page, clip=frame):
        for ln in b.get("lines", []):
            dx = ln.get("dir", (1, 0))[0]
            fwd += dx > 0.9
            back += dx < -0.9
    return fwd >= back


def _text_scale_hint(words: list) -> float | None:
    """Rough page scale from OCR word heights (full-size scans read about 5.8 pt)."""
    hs = [w[3] - w[1] for w in words if len(w) > 5 and w[5] < 100 and len(w[4]) >= 3 and w[4].isalpha()]
    return float(np.median(hs)) / 5.8 if len(hs) >= 50 else None


OWN_SCALE_VE = 0.04
ROUND_VE = (1, 2, 3, 4, 5, 10, 20)      # how many times exaggerated sections are drawn


def load_plates(conn: sqlite3.Connection, ngmdb_id: int, bounds: dict | None = None,
                scale: int | None = None, log=print) -> list[Plate]:
    """Every plate of a map, with words; scans re-laid at real size when shrunk.

    A scan wrapped in a smaller (or larger) page than the paper plate is found by
    looking for the map face at the size it must be, across scale factors.
    """
    plates = []
    files = sheet_files(conn, ngmdb_id)
    unmanaged = not colour_managed(ngmdb_id)
    if unmanaged:
        log("its sheets are drawn without color management (sources/sheets.json)")
    for pdf, sha, member in files:
        doc = plate_mod.open_sheet(pdf)
        for pno in plate_mod.plate_pages(doc):
            page = doc[pno]
            prof = plate_mod.profile(page) | ({"colour_management": "off"} if unmanaged else {})
            pl = Plate(pdf, sha, member, page, prof, [tuple(w[:5]) for w in page.get_text("words")],
                       page_drawings(page) if prof["kind"] != "raster" else None)
            if prof["kind"] != "vector":
                pl.add_ocr()
                # Only scans get wrapped in a page of the wrong size. A drawn
                # page (vector paths, no image) is at its authored size, and the
                # search would find a face-sized box in its section frames: UGS
                # M-180's section plate was enlarged 1.27× that way (VE 1.27
                # instead of 1.00, every section 800 m off).
                gf = graticule_frame(pl.words, scale, bounds, page.rect) if bounds and scale and \
                    prof["image_cover"] >= 0.5 else None
                if gf:
                    # The plate's own lat/lon labels fix its scale; NGMDB's bounds
                    # can be the publication's, not the plate's (I-2088).
                    if abs(gf["k"] - 1) > 0.08:
                        log(f"{pl.name}: graticule labels put the page at {gf['k']:.2f}× the paper plate; "
                            "re-laid at real size")
                        pl.normalise(gf["k"])
                        if gf["k"] < 0.9:
                            pl.redo_ocr()
                    pl.graticule = graticule_frame(pl.words, scale, bounds, pl.page.rect) or gf
                    plates.append(pl)
                    continue
                if bounds and scale and prof["image_cover"] >= 0.5:
                    ws, wn, h = expected_face_in(bounds, scale)
                    expected = ((ws + wn) / 2 * IN, h * IN)
                    # Most PDFs are at true size; only search when the face isn't
                    # where it should be at scale 1.
                    if raster_face(page, expected) or content_face(page, expected):
                        plates.append(pl)
                        continue
                    hint = _text_scale_hint(pl.words)
                    # The size of the type bounds the search: at 0.6-1.5x the hint,
                    # plates with type of ordinary size and no quadrangle on them
                    # (mine plans, an inset map, a map of a strip of country) were
                    # "found" at 0.51-0.78 and re-laid (seven Death Valley plates).
                    # Type size is within 30% of the truth on every plate so far.
                    lo, hi = ((0.75 * hint, 1.3 * hint) if hint else (0.25, 1.3))
                    est = estimate_page_scale(page, expected, max(0.2, lo), min(1.5, hi), hint=hint)
                    if est and est[1].get("method") == "content_edges" and hint and 0.8 <= hint <= 1.25:
                        # Type of ordinary size, and no neatline at another size,
                        # only content that stops somewhere: a map of an irregular
                        # area (OF-64-108's strip, whose NGMDB bounds are taller
                        # than its sheet) at its real size, not a shrunken quad.
                        est = None
                    if est and abs(est[0] - 1) > 0.08:
                        log(f"{pl.name}: page is {est[0]:.2f}× the paper plate; re-laid at real size")
                        pl.normalise(est[0])
                        if est[0] < 0.9:
                            pl.redo_ocr()
                    # Small graticule labels are often legible only in the finer
                    # OCR a re-lay brings; they overrule the face-size estimate.
                    gf = graticule_frame(pl.words, scale, bounds, pl.page.rect)
                    if gf:
                        if abs(gf["k"] - 1) > 0.08:
                            k = pl.scale * gf["k"]
                            log(f"{pl.name}: graticule labels put the page at {k:.2f}× the paper plate; " +
                                ("re-laid at real size" if abs(k - 1) > 0.02 else "back at its printed size"))
                            pl.normalise(k)
                            gf = graticule_frame(pl.words, scale, bounds, pl.page.rect) or gf
                        pl.graticule = gf
                if bounds and scale and prof["image_cover"] >= 0.5 and pl.graticule is None:
                    # Labels Tesseract can't read (small, faint corner labels):
                    # ask the vision model, on the sheet's own page.
                    from .vtrace import graticule_words
                    src = pl.orig_page or pl.page
                    vw = graticule_words(src)
                    gf = graticule_frame(vw, scale, bounds, src.rect) if vw else None
                    if gf:
                        if abs(gf["k"] / pl.scale - 1) > 0.08:
                            log(f"{pl.name}: graticule labels (vision) put the page at {gf['k']:.2f}× the "
                                f"paper plate, not {pl.scale:.2f}; re-laid at real size")
                            pl.normalise(gf["k"])
                        f = 1.0 / pl.scale
                        pl.words = pl.words + [(w[0] * f, w[1] * f, w[2] * f, w[3] * f, w[4]) for w in vw]
                        pl.graticule = graticule_frame(pl.words, scale, bounds, pl.page.rect) or gf
            plates.append(pl)
    return plates


SAME_PICTURE = 0.85      # how alike two scans of one sheet are at 20 dpi; see _same_sheet


def _same_sheet(a: Plate, b: Plate) -> bool:
    """Whether two plates are one sheet in two files: pages of one size with
    the same words in their text layers. Over every map so far, files of one
    sheet share 99% of their words or more (print and screen copies, a copy
    with georeferencing in it), and the nearest two different sheets of one
    size share 84% (SIR 2007-5046's plates 1 and 2). A scan has no words of
    its own to compare, so two scans are compared as pictures: I-2108's and
    OF-90-312's plates and the previews published beside them correlate at 0.96,
    and the nearest two different sheets of one size on any map at 0.65 (2026-12-26)."""
    if a.sha == b.sha:
        return False
    ra, rb = a.page.rect, b.page.rect
    if abs(ra.width / rb.width - 1) > 0.01 or abs(ra.height / rb.height - 1) > 0.01:
        return False
    if a.ocr and b.ocr:
        x, y = (render(q.page, 20).astype(float).mean(axis=2) for q in (a, b))
        h, w = min(x.shape[0], y.shape[0]), min(x.shape[1], y.shape[1])
        x, y = x[:h, :w].ravel(), y[:h, :w].ravel()
        return x.std() > 0 and y.std() > 0 and float(np.corrcoef(x, y)[0, 1]) >= SAME_PICTURE
    if a.ocr or b.ocr or a.drawings is None or b.drawings is None:
        return False
    wa, wb = Counter(w[4] for w in a.words), Counter(w[4] for w in b.words)
    na, nb = sum(wa.values()), sum(wb.values())
    return min(na, nb) >= 50 and sum((wa & wb).values()) >= 0.97 * max(na, nb)


_RANK = {"qa_pass": 0, "qa_review": 1, "qa_fail": 2, "needs_trace": 3}


def _reading_rank(placement: str, rmse_ft: float | None) -> tuple:
    """Which of two readings of a section is kept, the smaller first: by the
    3DEP check, a pass before a review before a fail before no line, and the
    smaller RMSE between two alike."""
    return _RANK.get(placement, 9), rmse_ft if rmse_ft is not None else 1e9


def _placement(row) -> str:
    """A section row's 3DEP verdict, without its geology's grade."""
    if row["status"] in ("qa_pass", "qa_review"):
        try:
            return json.loads(Path(row["record_path"]).read_text())["qa"].get("placement", row["status"])
        except (OSError, ValueError, KeyError):
            pass
    return row["status"]


def _lines_told_apart(row) -> bool:
    """Whether a section row's contacts and faults were read from the plate's
    own lines, and so told apart."""
    try:
        lines = json.loads(Path(row["record_path"]).read_text()).get("contacts_and_faults") or []
    except (OSError, ValueError):
        return False
    return any(ln.get("Type") == "contact" for ln in lines)


def _one_record_a_sheet(conn: sqlite3.Connection, ngmdb_id: int, plates: list, records: list, log) -> list:
    """A sheet that comes in two files is read from both, and each of its
    sections kept once: the reading the ground likes better.

    SIM-3413's sheet and its georeferenced copy gave eight records for four
    sections, and both of each pair would have gone to a release under one
    letter. Which file reads better can't be told beforehand: taking the one
    with more linework kept the worse copy of SIM-3413 and lost SIM-3379 its
    three passes, whose lines are found on the other file. So both are read
    and the 3DEP check chooses, a pass before a review before a fail before
    no line. Between two alike, the one whose contacts and faults were told
    apart is kept, and then the smaller RMSE: SIM-3413's other copy has no
    lines at all, and its B fit the ground 35 ft better with none of its ten
    faults."""
    for k, a in enumerate(plates):
        for b in plates[k + 1:]:
            if not _same_sheet(a, b):
                continue
            by: dict[str, list] = {}
            for r in conn.execute("SELECT * FROM sections WHERE ngmdb_id = ? AND sha256 IN (?, ?)",
                                  (ngmdb_id, a.sha, b.sha)).fetchall():
                by.setdefault(r["label"], []).append(r)
            for label, rows in by.items():
                if len({r["sha256"] for r in rows}) < 2:
                    continue
                def order(r):
                    verdict, rmse = _reading_rank(_placement(r), r["rmse_ft"])
                    return verdict, not _lines_told_apart(r), rmse

                rows.sort(key=order)
                for r in rows[1:]:
                    for f in (Path(r["record_path"]), Path(r["record_path"]).with_suffix(".png")):
                        f.unlink(missing_ok=True)
                    conn.execute("DELETE FROM sections WHERE ngmdb_id = ? AND sha256 = ? AND label = ?",
                                 (ngmdb_id, r["sha256"], label))
                    records = [x for x in records if not (x["sheet_sha256"] == r["sha256"] and x["label"] == label)]
                kept = a if rows[0]["sha256"] == a.sha else b
                log(f"  {label}: read on {a.name} and on {b.name}, two files of one sheet; kept from {kept.name} "
                    f"({rows[0]['status']})")
            conn.commit()
    return records


def _face(pl: Plate, bounds: dict, scale: int, exclude: list, inside: list | None = None) -> dict | None:
    """The map face on a plate, by the first method whose face holds the trace.

    Legend panels and other boxed areas can match the face's size; the face is
    the one the section line actually runs across.
    """
    ws, wn, h = expected_face_in(bounds, scale)
    expected = ((ws + wn) / 2 * IN, h * IN)
    finders = []
    if pl.drawings:
        finders.append(lambda: (lambda f: f if f.get("method") == "edge_fit" else None)(
            map_face(pl.page, exclude=exclude, expected_pt=expected)))
        finders.append(lambda: stroke_face(pl.page, expected, exclude))
    finders.append(lambda: raster_face(pl.page, expected))
    finders.append(lambda: content_face(pl.page, expected))
    face = None
    for find in finders:
        try:
            cand = find()
        except TooLarge as e:
            # a plate re-laid at several times its page (raster.TooLarge): no
            # face from its pixels, and the plate's labels are still to try
            print(f"  {pl.name}: {e} is too large to render; no map face looked for in its pixels")
            continue
        if not cand:
            continue
        quad = Polygon([cand["corners_pt"][k] for k in ("tl", "tr", "br", "bl")]).buffer(0.5 * IN)
        if inside and not all(quad.contains(Point(p)) for p in inside):
            continue
        face = cand
        break
    if face is None:
        return None
    return _with_size_check(face, bounds, scale)


_RATIO = re.compile(r"\b1\s?:\s?(\d{1,3}(?:[ ,.]?\d{3})+)\b")


def printed_scales(pl: Plate) -> list[int]:
    """The scales a plate prints ("1:48,000", "SCALE 1:62 500")."""
    printed = {int(re.sub(r"\D", "", v)) for v in _RATIO.findall(" ".join(w[4] for w in pl.words))}
    return sorted(p for p in printed if 1000 <= p <= 5_000_000)


def _label_face(pl: Plate, bounds: dict, scale: int, vision: bool = True, holds: list | None = None) -> dict | None:
    """A face fitted to the plate's latitude and longitude labels
    (`georef.graticule_fit`): the labels its own words give, and on a scan,
    if those don't make a fit that holds `holds` (the section's line) and
    `vision` allows, the ones a vision model reads as well. At the map's
    scale or another the plate prints or is likely at (the standard ones)."""
    printed = printed_scales(pl)
    face = graticule_fit(pl.words, scale, bounds, holds=holds, scales=STANDARD_SCALES, printed=printed)
    if (not face or not face["graticule_fit"]["holds"]) and vision and pl.prof["kind"] != "vector":
        from .vtrace import graticule_words
        src = pl.orig_page or pl.page
        f = 1.0 / pl.scale
        seen = [(w[0] * f, w[1] * f, w[2] * f, w[3] * f, w[4]) for w in graticule_words(src)]
        both = graticule_fit(pl.words + seen, scale, bounds, holds=holds, scales=STANDARD_SCALES,
                             printed=printed) if seen else None
        if both and (not face or both["graticule_fit"]["holds"]):
            face = both
            face["source"] += " (vision model)"
    if not face:
        return None
    ll = face["corners_lonlat"]
    box = {"west": ll["tl"][0], "east": ll["tr"][0], "north": ll["tl"][1], "south": ll["bl"][1]}
    return _with_size_check(face, box, face["graticule_fit"].get("scale", scale))


def _holds_line(face: dict, pt) -> bool:
    """A label fit's face takes in a point: within the longitudes and
    latitudes its labels span, give or take half an inch (as
    `georef._graticule_fit` judges its `holds`)."""
    used = [lab for lab in face["graticule_fit"]["labels"] if lab["used"]]
    lons = sorted({lab["lon"] for lab in used if "lon" in lab})
    lats = sorted({lab["lat"] for lab in used if "lat" in lab})
    reach = face["graticule_fit"].get("reach", 0.0)     # coords.py's: how far past its labels a map goes on
    if len(lons) < 2 or len(lats) < 2:
        return True
    c, ll = face["corners_pt"], face["corners_lonlat"]
    to_ll = PageToLonLat(c, None, ll)
    lon, lat = (float(v[0]) for v in to_ll(np.array([pt[0]]), np.array([pt[1]])))
    per_pt_lon = abs(ll["tr"][0] - ll["tl"][0]) / max(1.0, math.hypot(c["tr"][0] - c["tl"][0], c["tr"][1] - c["tl"][1]))
    per_pt_lat = abs(ll["tl"][1] - ll["bl"][1]) / max(1.0, math.hypot(c["bl"][0] - c["tl"][0], c["bl"][1] - c["tl"][1]))
    past_lon = max(0.5 * IN * per_pt_lon, reach * (lons[-1] - lons[0]))
    past_lat = max(0.5 * IN * per_pt_lat, reach * (lats[-1] - lats[0]))
    return lons[0] - past_lon <= lon <= lons[-1] + past_lon and lats[0] - past_lat <= lat <= lats[-1] + past_lat


def _edge_scale_error(face: dict, bounds: dict, scale: int) -> float:
    """How far the face's edges are from the lengths its corners' lon/lat
    give at the map's scale: the largest of the four, as a fraction. Against
    the corners the face carries (moved by graticule labels, say), else the
    bounds'."""
    ll = face.get("corners_lonlat") or {
        "tl": (bounds["west"], bounds["north"]), "tr": (bounds["east"], bounds["north"]),
        "br": (bounds["east"], bounds["south"]), "bl": (bounds["west"], bounds["south"])}
    cn = face["corners_pt"]
    worst = 0.0
    for a, b in (("tl", "tr"), ("bl", "br"), ("tl", "bl"), ("tr", "br")):
        ground_in = GEOD_NAD83.inv(ll[a][0], ll[a][1], ll[b][0], ll[b][1])[2] / scale / 0.0254
        page_in = math.hypot(cn[a][0] - cn[b][0], cn[a][1] - cn[b][1]) / IN
        worst = max(worst, abs(page_in / ground_in - 1))
    return worst


def _axes_in(sec: dict, unit: str) -> dict:
    """A section's axes as its record keeps them once its scale is read in
    the other unit (`unit`, by the ground): the left one, and the right one
    where it is the same scale as read, so that the review page draws it as
    checked and finds the same slant between the two."""
    out = {"axis": sec["axis"] | {"unit": unit}}
    right = sec.get("axis_right")
    if right and right.get("unit") == sec["axis"].get("unit") and \
            abs(axis_from_dict(right).ft_per_pt / axis_from_dict(sec["axis"]).ft_per_pt - 1) <= 0.02:
        out["axis_right"] = right | {"unit": unit}
    return out


SLANT_SEEN = 0.06         # the slant believed of a drawing whose scales were read each at its own end of it (drawing.py): OF-64-108's E, 2.7%


def _datum_slant_ft(sec: dict, length_pt: float) -> float:
    """How much higher the section's right-hand scale reads than its left one
    at the same height on the page, in feet: 0 with one scale, or two that
    aren't the same scale.

    A section sits on its sheet at a slant when it was pasted up so, or the
    sheet was scanned askew, and one height on the page is then two
    elevations at its two ends. OF-90-25's A-A′ is 0.9° off level: its scales
    are 1,029 ft apart, the ground agrees with each at its own end, and read
    from the left one alone the section climbed 1,000 ft above the ground
    along its 19 km. Elevation is read from the left scale plus this, in
    proportion to the way along. The two must agree on feet per point within
    2%, and the slant be under 2.5% (1.4°): more is two different scales. Two
    scales under 0.1 in apart are level, as far as their ticks can be read
    (I-2201's are 0.03 in apart, and its sections fit a little worse slanted)."""
    ax = axis_from_dict(sec["axis"])
    diff = _scales_apart_ft(sec, (ax.y_top + ax.y_bottom) / 2, length_pt)
    return diff if abs(diff) / ax.ft_per_pt >= 0.1 * IN else 0.0


def _scales_apart_ft(sec: dict, y: float, length_pt: float) -> float:
    """How much higher the right-hand scale reads than the left at a height
    on the page, in feet; 0 where they aren't one scale."""
    if not sec.get("axis_right"):
        return 0.0
    ax, rax = axis_from_dict(sec["axis"]), axis_from_dict(sec["axis_right"])
    diff = float(rax.elev_ft(y)) - float(ax.elev_ft(y))
    if abs(rax.ft_per_pt / ax.ft_per_pt - 1) > 0.02 or abs(diff) / ax.ft_per_pt > \
            (SLANT_SEEN if (sec.get("seen_again") or {}).get("heights") == "vision model" else 0.025) * length_pt:
        return 0.0
    return diff


SLANT_LEAST_PT = 1.5        # two scales nearer than this are level
SLANT_MOST = 0.025          # of the drawing's width: more is no slant
SLANT_SIZES = 0.10          # two scales this far apart in feet to a point are not one
SLANT_NEARER = 0.9          # a slant not taken before the ground is asked is taken where it leaves this much of the error, or less
LEVEL_ON_INK = 0.8          # a line ruled across the drawing is on ink this much of the way
LEVEL_LEAST_PT = 1.0
END_NUMBERS_PT = (75.0, 12.0)   # a scale's numbers stand this near a drawing's end, outside it and inside
END_NUMBERS_AGREE_PT = 2.0
END_NUMBER_NEARER = 0.6     # by one number alone at an end: this much of the error left, or less


def _end_numbers(words: list, ax, x0: float, x1: float) -> list[tuple[float, int] | None]:
    """How far below the height the scale read (`ax`) gives them the numbers
    of a scale stand at a drawing's left end and at its right, in points, and
    how many different numbers say so: too few or too ill read, at one of
    them, to be read as a scale. None where there are none."""
    most, out = SLANT_MOST * (x1 - x0) + END_NUMBERS_AGREE_PT, []
    b = ax.b
    for x, lo, hi in ((x0, -END_NUMBERS_PT[0], END_NUMBERS_PT[1]), (x1, -END_NUMBERS_PT[1], END_NUMBERS_PT[0])):
        off = []
        for w, v in _numeric_words(words):
            y = (w[1] + w[3]) / 2
            if lo < (w[0] + w[2]) / 2 - x < hi and abs(y - (v - ax.a) / b) <= most and \
                    ax.y_top - most <= y <= ax.y_bottom + most:
                off.append((y - (v - ax.a) / b, v))
        best = max(([(o, v) for o, v in off if abs(o - c) <= END_NUMBERS_AGREE_PT] for c, _ in off),
                   key=lambda g: len({v for _, v in g}), default=[])
        out.append((float(np.median([o for o, _ in best])), len({v for _, v in best})) if best else None)
    return out


def _slants(pl: "Plate", s: dict) -> list[tuple[float, str, float, float]]:
    """How far off level a drawing may lie on its sheet, by what is printed
    on it, as feet its heights gain from its left end to its right:
    by its two scales, though they stand under a tenth of an inch apart or are
    not quite of a size (a tick read 2 points off makes them differ by 3%),
    by a line ruled right across it (`raster.level_line`), and where one scale
    was read by the numbers at its other end (`_end_numbers`). With each, how
    much higher its left end lies than the scale read has it (not 0 where that
    scale is the right-hand one), and how much of the error it may leave to be
    taken. The ground picks (`_slanted`).

    Of 476 drawings with one scale read, 61 have numbers at both ends that lie
    off level; the ground takes 7 by two numbers or more, 9 by one
    (4470's A: 5,000 at its left end stands 37 points off the right-hand
    scale; RMSE 758 ft, and 92 with it; 2026-12-26).

    On 1,220 drawings the ruled line's slant is the two scales' (r 0.95, a
    median 1 point apart), and of 142 with one scale read 70 are nearer the
    ground with it. Of 286 whose slant was taken by their scales, 5 would be
    nearer level (2026-12-25)."""
    ax, (x0, x1) = axis_from_dict(s["axis"]), s["extent_x_pt"]
    most = SLANT_MOST * (x1 - x0)
    out = []
    if s.get("axis_right"):         # (in meters at one end and feet at the other: both are read in feet here)
        rax = axis_from_dict(s["axis_right"])
        # (at their middle, and at the height the surface has: not quite of a size, they differ)
        for y in ((ax.y_top + ax.y_bottom) / 2, float(np.median(np.array(s["surface_pt"], dtype=float)[:, 1]))):
            diff = float(rax.elev_ft(y)) - float(ax.elev_ft(y))
            if abs(rax.ft_per_pt / ax.ft_per_pt - 1) <= SLANT_SIZES and SLANT_LEAST_PT <= abs(diff / ax.ft_per_pt) <= most:
                out.append((diff, "its right-hand scale", 0.0, SLANT_NEARER))
    ends = _end_numbers(pl.words, ax, x0, x1) if not s.get("axis_right") else [None, None]
    if None not in ends and SLANT_LEAST_PT <= abs(ends[1][0] - ends[0][0]) <= most:
        out.append(((ends[1][0] - ends[0][0]) * ax.ft_per_pt, "the numbers at both its ends", ends[0][0] * ax.ft_per_pt,
                    SLANT_NEARER if min(ends[0][1], ends[1][1]) >= 2 else END_NUMBER_NEARER))
    if "_lean" not in s:
        frame = pymupdf.Rect(s["frame_pt"])
        s["_lean"] = level_line(pl.page, pymupdf.Rect(x0 + 2, min(frame.y0, ax.y_top), x1 - 2, max(frame.y1, ax.y_bottom) + 8))
    if s["_lean"] and s["_lean"][2] >= LEVEL_ON_INK and LEVEL_LEAST_PT <= abs(s["_lean"][1] - s["_lean"][0]) <= most:
        ft = (s["_lean"][1] - s["_lean"][0]) * abs(ax.ft_per_pt)
        out.append((ft, "a line ruled across it", 0.0, SLANT_NEARER))
        if not s.get("axis_right") and (ax.x0 + ax.x1) / 2 > (x0 + x1) / 2:
            out.append((ft, "a line ruled across it", -ft, SLANT_NEARER))     # the scale read is its right-hand one
    return out


def _slanted(pl: "Plate", t, sec_ft, dem_ft, length_m: float, s: dict, had_ft: float, turned: bool,
             metrics: dict) -> tuple[float, dict, str, float] | None:
    """The slant of `_slants` with which a section is clearly nearer the
    ground than with the one it has (`had_ft`): (feet, the comparison with
    it, what it is by, how much higher its left end lies), or None."""
    way = 1 - t if turned else t
    best = None
    for ft, by, left_ft, nearer in _slants(pl, s):
        got = compare(t, sec_ft + left_ft + (ft - had_ft) * way, dem_ft, length_m)
        if got["rmse_at_best_offset_ft"] <= nearer * metrics["rmse_at_best_offset_ft"] and \
                got["corr_at_best_offset"] >= metrics["corr_at_best_offset"] - 0.002 and \
                (best is None or got["rmse_at_best_offset_ft"] < best[1]["rmse_at_best_offset_ft"]):
            best = ft, got, by, left_ft
    return best


PART_OF_LINE = (0.85, 0.99)    # a drawing this share of its line's length may cover part of it
PART_OF_LINE_STEP_M = 10.0
PART_OF_LINE_TIE = (0.005, 1.05)   # at its own length a drawing may fit this much worse than stretched
                                   # (r lower by, RMSE times) and still be laid at its own length


def _part_of_line(t: np.ndarray, drawn_ft: np.ndarray, dem_ft: np.ndarray, length_m: float,
                  section_m: float, undirected: bool, whole: dict, least: float = PART_OF_LINE[0]) -> tuple | None:
    """Whether a drawing shorter than the line found for it covers part of
    that line, not all of it: (which part, from, to, r, r over the whole line)
    with from and to as shares of the line, or None.

    A drawing is laid along the whole of its line, stretched to fit. SIM-3151
    C is 28.9 km on a line of 30.8 km: stretched, its ridges fall 0.5 to
    1.1 km past the ground's, more the further along (r 0.981 at the end of
    the 800 m search); at its own length from the line's start they fall on
    them. A line drawn between two letters runs past both ends of the
    drawing (I-2088 C: 14.5 km for a drawing of 14.1, which sits 280 m in),
    so the drawing is slid along the line at its own length, both ways round
    when the direction isn't known, against the ground already sampled along
    the line. The place that fits best is taken if it fits no worse than
    the whole line, each at its best along-line offset: the drawing's scale
    is printed and the line's ends are a reading, so a tie goes to the
    scale (PP 287 A: r 0.974 stretched and 0.973 at its own length, which
    needs no offset where stretched needed +120 m). A drawing that fits
    worse at its own length stays stretched (Oteen E: r 0.991 against
    0.983), and so does one that fits nowhere: a tie between two bad fits
    says nothing (Bulletin 908 A: r 0.01 against 0.05). A surface read
    short of the letters over its drawing (`line_span_pt`) can be a smaller
    share of its line (`least`)."""
    share = section_m / length_m
    if not least <= share < PART_OF_LINE[1]:
        return None
    spare = 1.0 - share
    starts = np.append(np.arange(0.0, spare, PART_OF_LINE_STEP_M / length_m), spare)
    best = None
    for start in starts:
        ground = np.interp(start + t * share, t, dem_ft)
        for sec in ((drawn_ft, drawn_ft[::-1]) if undirected else (drawn_ft,)):
            ok = ~np.isnan(ground) & ~np.isnan(sec)
            if ok.sum() < 0.8 * len(t):
                continue
            e = float(np.sqrt(np.mean((sec[ok] - ground[ok]) ** 2)))
            if best is None or e < best[0]:
                best = (e, float(start), sec, ground)
    if best is None:
        return None
    _, start, sec, ground = best
    got = compare(t, sec, ground, section_m)
    if got["corr_at_best_offset"] < REVIEW_MIN_CORR:
        return None
    if got["corr_at_best_offset"] < whole["corr_at_best_offset"] - PART_OF_LINE_TIE[0] or \
            got["rmse_at_best_offset_ft"] > PART_OF_LINE_TIE[1] * whole["rmse_at_best_offset_ft"]:
        return None
    edge = 1.5 * PART_OF_LINE_STEP_M / length_m
    name = "start" if start <= edge else "end" if start >= spare - edge else "middle"
    return name, start, start + share, got["corr_at_best_offset"], whole["corr_at_best_offset"]


def _place_plate(tpl: Plate, tpts: list, mid: list, bounds: dict, scale: int, exclude: list, turned_copies: list,
                 log) -> dict | None:
    """Where a plate lies on the ground, for a line found on it: its map face
    with the longitude and latitude of its corners, or None. `tpts` is the
    line in page points and `mid` its middle, which the face must hold;
    `exclude` the drawings on the plate; `turned_copies` the plates as turned
    for sections drawn up the page."""
    face_bounds = bounds
    face = _face(tpl, bounds, scale, exclude, inside=[mid])
    if not face and tpl.graticule:
        # The face at the size its labeled extremes give (I-2088's
        # bounds are the publication's, a third larger than its map).
        face_bounds = tpl.graticule["bounds"]
        face = _face(tpl, face_bounds, scale, exclude, inside=[mid])
        if face:
            log(f"  {tpl.name}: map face found at the size of its graticule labels")
    if not face and not tpl.rotation:
        tf = _turned_face(tpl, [p for p in turned_copies if p.parent is tpl], bounds, scale, mid)
        if tf:
            log(f"  {tpl.name}: map face found with the sheet turned {tf['turned']}° "
                f"(the map is printed across it)")
            face = tf
    if tpl.graticule and face_bounds is bounds:
        # Where the labels put the bounds' corners: if the face found is
        # elsewhere (Bat Cave's content rectangle took in the section
        # under the map), the labels' face replaces it.
        gface = graticule_face(tpl.page, tpl.graticule, bounds, scale)
        if gface:
            off = max(math.hypot(gface["corners_pt"][c][0] - face["corners_pt"][c][0],
                                 gface["corners_pt"][c][1] - face["corners_pt"][c][1])
                      for c in ("tl", "tr", "br", "bl")) if face else None
            holds = Polygon([gface["corners_pt"][c] for c in ("tl", "tr", "br", "bl")]).buffer(
                0.5 * IN).contains(Point(mid))
            if holds and (off is None or off > 0.25 * IN):
                log(f"  {tpl.name}: map face from its graticule labels" +
                    (f" ({off / IN:.1f} in from the face found)" if off is not None else ""))
                face = _with_size_check(gface, bounds, scale)
    grat = graticule_corners(tpl.words, face["corners_pt"], face_bounds, scale) if face else None
    if grat:
        face |= grat
        moved = max(abs(a - b) for k, (lo, la) in grat["corners_lonlat"].items()
                    for a, b in zip((lo, la), (bounds["west" if k in ("tl", "bl") else "east"],
                                               bounds["north" if k in ("tl", "tr") else "south"])))
        log(f"  {tpl.name}: corners from graticule labels on the {', '.join(grat['graticule']['edges_fitted'])} "
            f"edge(s); up to {moved * 60:.1f}′ from the bounds")
    elif face and face_bounds is not bounds:
        # no edge with two labels: the labeled extremes are the corners
        face["corners_lonlat"] = {
            "tl": [face_bounds["west"], face_bounds["north"]], "tr": [face_bounds["east"], face_bounds["north"]],
            "br": [face_bounds["east"], face_bounds["south"]], "bl": [face_bounds["west"], face_bounds["south"]]}
    if face and not grat:
        # Labeled outline corners (a park's stepped boundary): if they
        # disagree with the face by over 0.1 in, they georeference it.
        cp = graticule_points(tpl.page, tpl.words, bounds, scale)
        if cp:
            t0 = PageToLonLat(face["corners_pt"], face_bounds, face.get("corners_lonlat"))
            used = [q for q in cp["points"] if q["used"]]
            lo0, la0 = t0(np.array([q["pt"][0] for q in used]), np.array([q["pt"][1] for q in used]))
            off_m = max(GEOD_NAD83.inv(a, b, q["lonlat"][0], q["lonlat"][1])[2]
                        for a, b, q in zip(lo0, la0, used))
            if off_m > 0.1 * scale * 0.0254:
                def aff(x, y, cp=cp):
                    return [cp["lon"][0] + cp["lon"][1] * x + cp["lon"][2] * y,
                            cp["lat"][0] + cp["lat"][1] * x + cp["lat"][2] * y]
                face["corners_lonlat"] = {c: aff(*face["corners_pt"][c])
                                                for c in ("tl", "tr", "br", "bl")}
                face["graticule_points"] = cp
                log(f"  {tpl.name}: georeferenced from {len(used)} labeled outline corners "
                    f"(RMS {cp['rms_pt']} pt); the face put them up to {off_m:.0f} m off")
    # The plate's latitude and longitude labels, wherever they are
    # printed, against the face: its own words' labels always; on a
    # scan with no face, or one of the wrong size, the labels a vision
    # model reads too. They georeference the plate where there is no
    # face, and in place of a face of the wrong size if their fit is
    # nearer the map's scale than the face is. A neatline face of the
    # right size is better than they are (label centers are 2-3 pt
    # from their ticks): in its place they cost Map 180 three passes.
    size_err = _edge_scale_error(face, face_bounds, scale) if face else None
    # A face that is only where the page's content ends, of the
    # size the bounds call for, is no evidence the bounds are
    # right: PP 349-B's map runs 0.05° north of NGMDB's bounds,
    # and its "face", 0.57% off, stopped 3.5 in short of the
    # neatline. Such a face is checked against the labels too,
    # unless labels along its edges have already set its corners
    # (Map 180's has, on three edges, and is the better of the two).
    weak = bool(face) and face.get("method") == "content_edges" and not grat and \
        "graticule_points" not in face
    gfit = _label_face(tpl, bounds, scale, holds=[mid],
                       vision=size_err is None or size_err > POOR_FACE_SIZE_ERROR or weak)
    if gfit and Polygon([gfit["corners_pt"][c] for c in ("tl", "tr", "br", "bl")]).buffer(
            0.5 * IN).contains(Point(mid)):
        g = gfit["graticule_fit"]
        what = (f"{gfit['source']} (RMS {g['rms_pt']} pt, page at {g['k']:.3f}×, "
                f"turned {g['turn_deg']:+.2f}°)")
        if not face:
            log(f"  {tpl.name}: georeferenced from {what}")
            face = gfit
        else:
            xs, ys = np.array([q[0] for q in tpts]), np.array([q[1] for q in tpts])
            lo1, la1 = PageToLonLat(face["corners_pt"], face_bounds, face.get("corners_lonlat"))(xs, ys)
            lo2, la2 = PageToLonLat(gfit["corners_pt"], bounds, gfit["corners_lonlat"])(xs, ys)
            apart_m = max(GEOD_NAD83.inv(a1, b1, a2, b2)[2] for a1, b1, a2, b2 in zip(lo1, la1, lo2, la2))
            if apart_m > 0.1 * scale * 0.0254:
                # How near the map's scale the labels put the page, as the
                # face's size error is: a fit at another scale puts it that
                # far off it. PP 594-M's labels, at 1:125,000 and 0.996×,
                # put its 1:62,500 page at 0.5× and replaced a face 0.2%
                # off, its lines 25 km away (2026-12-14).
                k_map = g["k"] * scale / g.get("scale", scale)
                better = (size_err > POOR_FACE_SIZE_ERROR or weak) and \
                    abs(k_map - 1) < max(size_err, POOR_FACE_SIZE_ERROR)
                log(f"  {tpl.name}: {what} put the line up to {apart_m:.0f} m from where the face found "
                    f"({100 * size_err:.1f}% off its size) does; " +
                    ("georeferenced from the labels" if better else "face kept"))
                if better:
                    face = gfit
    return _by_coordinates(tpl, face, tpts, bounds, scale, log)


def _by_coordinates(pl: Plate, face: dict | None, line: list, bounds: dict, scale: int, log,
                    hold: bool = True) -> dict | None:
    """A plate's face judged by the latitudes and longitudes printed on it
    (`coords.py`): the face where they agree with it or say too little, else
    the placement they give, at the map's scale or another. Without a face,
    that placement if they are enough for one. `line` are the page points the
    two are compared along, and with `hold` its middle is to be among the
    labels (a plate can carry two maps).

    A scan's labels are also read by the vision model unless a longitude and a
    latitude its OCR read agree with the face already."""
    mid = list(LineString(line).interpolate(0.5, normalized=True).coords[0]) if hold else None
    printed = printed_scales(pl)
    obs = coords.readings(pl.words, bounds)
    size = (pl.page.rect.width, pl.page.rect.height)
    fit = coords.fit(obs, bounds, scale, printed, pl.scale, mid, size)
    lon, lat = coords.support(face, obs, bounds, scale) if face else (0.0, 0.0)
    doubted = not face or min(lon, lat) < 1 or (fit and coords.outweighs(face, fit, obs, bounds, line, scale))
    seen: list = []
    if doubted and pl.prof["kind"] != "vector":
        from .vtrace import graticule_words
        f = 1.0 / pl.scale
        seen = [(w[0] * f, w[1] * f, w[2] * f, w[3] * f, w[4]) for w in graticule_words(pl.orig_page or pl.page)]
        if seen:
            obs = coords.readings(pl.words, bounds, seen)
            fit = coords.fit(obs, bounds, scale, printed, pl.scale, mid, size, coords.minutes(seen))
            lon, lat = coords.support(face, obs, bounds, scale) if face else (0.0, 0.0)
    if not fit and lon + lat < 1:
        # The catalog's bounds can be another map's: map 20751's are two
        # degrees south of it. Labels a degree or more outside them are taken where
        # enough of them agree (`coords._trusted`).
        far = coords.readings(pl.words, bounds, seen, anywhere=True)
        fit = coords.fit(far, bounds, scale, printed, pl.scale, mid) if len(far) > len(obs) else None
        obs = far if fit else obs
    if not fit or (face and not coords.outweighs(face, fit, obs, bounds, line, scale)):
        return face
    put = coords.as_face(fit, pl.page, bounds)
    if seen:
        put["source"] += " (vision model)"
    g = put["graticule_fit"]
    what = f"{put['source']}" + ("" if fit["own"] else f", the plate at 1:{int(fit['scale']):,}") + \
        f" (RMS {g['rms_pt']} pt, page at {g['k']:.3f}×, turned {g['turn_deg']:+.2f}°)"
    if face:
        east, north = coords.apart_mm(face, fit, bounds, line, scale)
        agree = "none of them agrees with" if lon + lat == 0 else "fewer of them agree with"
        log(f"  {pl.name}: the coordinates printed put it {math.hypot(east, north):.0f} mm from its map face "
            f"({face['method']}), which {agree}; georeferenced from {what}")
    else:
        log(f"  {pl.name}: georeferenced from {what}")
    if "size_check" in put:         # (a map printed at an angle)
        return put
    ll = put["corners_lonlat"]
    box = {"west": ll["tl"][0], "east": ll["tr"][0], "north": ll["tl"][1], "south": ll["bl"][1]}
    return _with_size_check(put, box, int(fit["scale"]))


LAND_SCALES = [v for v in coords.GUESSED_SCALES if 4_800 <= v <= 250_000]


def _by_land_grid(c: httpx.Client, pl: Plate, face: dict | None, line: list, bounds: dict, scale: int, log) -> dict | None:
    """A plate's face judged by the townships and sections printed on it
    (`landgrid.py`): the place they give, where they place it and it had none
    or one with nothing printed to bear it out, and the two are apart. Asked
    only of a plate whose words show townships, and whose face is the edge of
    its content or of the wrong size with no latitude and longitude read on
    its side."""
    if pl.rotation or not landgrid.shows_townships(pl.words):
        return face
    if face:
        borne = min(coords.support(face, coords.readings(pl.words, bounds), bounds, scale))
        size = (face.get("size_check") or {}).get("max_size_error")
        if borne >= 1 or face.get("method") in ("graticule_fit", "reviewer_placement") or face.get("graticule") or face.get("graticule_points") or (
                face.get("method") != "content_edges" and size is not None and size <= POOR_FACE_SIZE_ERROR):
            return face
    from .vtrace import land_words
    f = 1.0 / pl.scale
    seen = [(x * f, y * f, what, text) for x, y, what, text in land_words(pl.orig_page or pl.page)]
    m_per_pt = scale * 0.0254 / IN
    try:
        grid = landgrid.Grid(c, bounds, (pl.page.rect.width * m_per_pt, pl.page.rect.height * m_per_pt))
    except (httpx.HTTPError, RuntimeError) as e:
        log(f"  {pl.name}: BLM's land grid could not be had ({type(e).__name__}); not placed by it")
        return face
    known = [float(scale)] + [float(v) for v in printed_scales(pl) if 4_800 <= v <= 500_000 and v != scale]
    got = landgrid.by_pairs(grid, pl.words, seen, known, tuple(_middle(line)))
    for scales in (known, [float(v) for v in LAND_SCALES if v not in known]) if not got else ():
        got = landgrid.fit(pl.page, pl.words, grid, scales, seen, bounds)
        if got and landgrid.trusted(got):
            break
    if not got or not landgrid.trusted(got):
        if got:
            log(f"  {pl.name}: the land grid does not place it ({got['numbers']} section numbers, {got['labels']} township labels "
                f"and {got['lines']} miles of line agree)")
        return face
    if abs(got["scale"] / scale - 1) < 0.03:
        got["scale"] = scale        # 1:125,000 for a map at 1:126,720: the page is fitted, and that is its shrinkage
    put = landgrid.as_face(got, pl.page, grid, pl.words, seen)
    if got["scale"] == scale:
        del put["land_fit"]["scale"]        # (said only of a plate at another than the map's: `own_scale`)
    what = f"{put['source']} (RMS {got['rms_mm']} mm" + ("" if got["scale"] == scale else f", the plate at 1:{int(got['scale']):,}") + ")"
    if face:
        pts = np.array(line, float)
        a = to_nad83(*PageToLonLat(face["corners_pt"], bounds, face.get("corners_lonlat"))(pts[:, 0], pts[:, 1]), 4267)
        b = PageToLonLat(put["corners_pt"], bounds, put["corners_lonlat"])(pts[:, 0], pts[:, 1])
        apart = max(GEOD_NAD83.inv(*q)[2] for q in zip(a[0], a[1], b[0], b[1])) / scale * 1000
        if apart <= coords.APART_MM:
            return face
        log(f"  {pl.name}: the townships printed put it {apart:.0f} mm from its map face ({face['method']}); placed by {what}")
    else:
        log(f"  {pl.name}: placed by {what}")
    return put


TOPO_APART_MM = 2.5     # nearer than this a topographic map only bears a plate's face out: as much as a pass may be off


def _by_topo(c: httpx.Client, pl: Plate, points: list, bounds: dict, year: int | None, scale: int, log) -> dict | None:
    """The place an old topographic map gives the map of a plate that holds
    most of these points, the middles of lines (`topomap.py`), as a face, or None. Asked once a plate."""
    if pl.topo_face == "not asked":
        put, scales = [], [float(scale)] + [float(v) for v in printed_scales(pl) if 4_800 <= v <= 500_000 and v != scale]
        try:
            got = topomap.fit(c, pl.page, bounds, year, scales)
        except (httpx.HTTPError, OSError) as e:
            got = []
            log(f"  {pl.name}: the old topographic maps could not be had ({type(e).__name__}); not placed by them")
        for g in got:
            if not topomap.trusted(g):
                continue
            put.append(topomap.as_face(g, pl.page))
            f = put[-1]["topo_fit"]
            if abs(f["scale"] / scale - 1) < 0.03:      # the page is fitted: that is its shrinkage
                del f["scale"]                          # (said only of a plate at another than the map's: `own_scale`)
            else:
                f["scale"] = next((v for v in STANDARD_SCALES if abs(f["scale"] / v - 1) < 0.015), f["scale"])
        pl.topo_face = put
    held = [(sum(topomap.holds({"box": f["box_px"]}, *q) for q in points), f) for f in pl.topo_face]
    most = max((n for n, _ in held), default=0)
    return next((f for n, f in held if n == most), None) if most else None


def _middle(points: list) -> list[float]:
    q = LineString(points).interpolate(0.5, normalized=True)
    return [q.x, q.y]


def _apart_mm(face: dict, epsg: int, other: dict, points: list, bounds: dict, scale: int) -> float:
    """How far apart two faces of a plate (the second on NAD83) put points of it, at most, in mm of map."""
    pts = np.array(points, float)
    a = to_nad83(*PageToLonLat(face["corners_pt"], bounds, face.get("corners_lonlat"))(pts[:, 0], pts[:, 1]), epsg)
    b = PageToLonLat(other["corners_pt"], bounds, other["corners_lonlat"])(pts[:, 0], pts[:, 1])
    return max(GEOD_NAD83.inv(*q)[2] for q in zip(a[0], a[1], b[0], b[1])) / (own_scale(other) or scale) * 1000


def _topo_said(face: dict) -> str:
    f = face["topo_fit"]
    return f"{face['source']} (RMS {f['rms_mm']} mm" + (f", the plate at 1:{f['scale']:,}" if f.get("scale") else "") + ")"


def _with_size_check(face: dict, bounds: dict, scale: int) -> dict:
    """The face with its measured size against the size its bounds give."""
    ws, wn, h = expected_face_in(bounds, scale)
    cn = face["corners_pt"]
    measured = {"width_south": (cn["br"][0] - cn["bl"][0]) / IN,
                "width_north": (cn["tr"][0] - cn["tl"][0]) / IN,
                "height": (cn["bl"][1] - cn["tl"][1]) / IN}
    expect = {"width_south": ws, "width_north": wn, "height": h}
    face["size_check"] = {"measured_in": measured, "expected_in": expect,
                          "max_size_error": max(abs(measured[k] / expect[k] - 1) for k in expect)}
    return face


def _resolve_letter(sec: dict, plates: list[Plate], taken: set[str]) -> str | None:
    """A section found from its axes alone: the one letter with a map-face trace left over."""
    if sec["label"] != "?":
        return sec["label"]
    free = {l.letter for pl in plates for l in labels(pl.words)} - taken
    free = {L for L in free if any(trace_label_pairs(labels(pl.words), L) for pl in plates)}
    return free.pop() if len(free) == 1 else None


UNPLACEABLE_SCALE = 12_000   # plans of deposits, mines and damsites: this scale and larger


def _unplaceable(conn: sqlite3.Connection, ngmdb_id: int, m, plates_tried: list[str], n_plates: int, log) -> str:
    """A map that cannot be georeferenced is skipped, and says why (Blake,
    2026-12-10): its sections are not kept as sections with no line.

    That is a publication of plans at 1:12,000 or larger (a mine, a deposit,
    a damsite) whose section lines were found, each on a plate with no
    neatline of the size the publication's bounds call for and no latitude
    and longitude to fit: WSP 1550's four damsite plans gave 28 sections with
    no line, Bulletin 1027-C's dolomite deposit five. At smaller scales a
    plate with no face is a failure to look into, and its sections stay."""
    n = 0
    for (path,) in conn.execute("SELECT record_path FROM sections WHERE ngmdb_id = ?", (ngmdb_id,)).fetchall():
        for f in (Path(path), Path(path).with_suffix(".png")):
            f.unlink(missing_ok=True)
        n += 1
    conn.execute("DELETE FROM sections WHERE ngmdb_id = ?", (ngmdb_id,))
    note = (f"cannot be georeferenced: at 1:{m['scale']:,}, section lines were found on {len(plates_tried)} of its "
            f"{n_plates} plate(s) ({', '.join(plates_tried)}) and none has a map face or latitude and longitude "
            f"labels that fit; {n} section(s) found and not kept")
    log(f"skipped: {note}")
    return note


# Lines with nothing to say they are the section's but their length, or two
# letters OCR read: kept only where the ground says so. Over three states a
# line laid by its length passed once and was a review three times in 61, and
# a line between OCR letters failed 31 times in 31; the fails were sections
# with a wrong line, where "no line" is the truth and tells a reviewer so.
# From one letter read by the vision model, a line of the section's length
# was wrong for 71 of 153 sections, along the map's own edge for 23 of them;
# from both letters for about 49 of 800 (2026-12-22).
WEAK_LINES = {"line_length": "the one straight line of its length on the map",
              "line_window": "a straight line of its length that stops at both ends",
              "margin_letters": "a line from its one letter read to a margin letter",
              "labels": "a straight line between two letters read by OCR",
              "clef_line": "the straight line of its length the decision model took for its line",
              "one_letter": "a line of its length from the one letter of it read",
              "bent_letter": "a line bent at its drawing's bend marks from one letter read"}
GROUND_PAST_M = 3000.0      # the least past the catalog's bounds that a sheet is looked for by the ground (_by_the_ground)
GROUND_ALONE_MM = 10.0      # on the map: one section moves a sheet no less than this from where its face puts it,
GROUND_MOVED_MM = 2.0       # ... and several no less than this
GROUND_WORSE = 1.25         # a section that fits where the sheet lies now may be this much further off where the others put it
WEAK_LINE_R = 0.9     # a review on such a line needs this shape match where it fits best
EDGE_PT = 4.0         # a line this near one side of its map's face all the way is most often the neat line itself
OTHER_SCALE_LENGTH = 0.15   # on a plate placed at another scale, a line this far off the section's length is not taken ...
OTHER_SCALE_VE = 0.10       # ... unless the section, read at the plate's scale, is its length and this near unexaggerated


def _vision_method(ev: dict) -> str:
    """The trace method of a line from letters a vision model read on a map
    (vtrace.vision_trace): traced between them or the letters themselves its
    ends, and with its X and X′ told apart or the prime missed at one end."""
    kind = "letters" if ev.get("letters_only") else "labels"
    return f"vision_same_{kind}" if ev.get("same_prime") else f"vision_{kind}"


# What a section's search for a line keeps on it, and its other readings: not for a section looked at afresh
_WORKING_KEYS = ("_windows", "_windows_only", "_whys", "_one_letter", "_neat_line", "_surface_asked", "_drawn_tried",
                 "_surfaces_on", "_whole", "_straight", "_bent_over", "window_lines", "_elsewhere", "_second", "_from", "_moved")


SEE_AGAIN = os.environ.get("BSGX_SEE_AGAIN") != "off"
SEEN_AGAIN_MOST = 24    # drawings of one map read again: a sheet of thirty wrongly framed ones is another trouble
# What was read of a drawing and goes with that reading
_NOT_SEEN_AGAIN = ("_surface_read", "surface_bridged", "surface_tidied", "_surface_shown", "surface_drawn", "surface_words", "line_span_pt",
                   "letter_ratio", "drawing_letters", "drawing_reversed", "slant_by", "end_label_boxes", "line_to", "scale_read")


AXIS_BESIDE = (0.12, 60.0)      # a scale of heights stands this near its drawing: a share of its width, points, the larger


def _off_drawing(axis: dict, frame_pt) -> bool:
    """Whether a scale of heights stands too far beside a drawing to be its own."""
    x0, _, x1, _ = frame_pt
    return max(x0 - axis["x1"], axis["x0"] - x1) > max(AXIS_BESIDE[0] * (x1 - x0), AXIS_BESIDE[1])


def _heights_seen(s: dict, new: dict) -> list[dict]:
    """The scales of heights to try with a drawing read again: the one it had, where that stands by the drawing and
    the model reads the same; both, the model's first, where they differ."""
    had = {"axis": s["axis"], "axis_right": s.get("axis_right"), "from": "as read"}
    # (a frame that held two drawings has the other one's scale at its far end: I-2175's E, read with D's, 656 ft low)
    if had["axis_right"] and _off_drawing(had["axis"], new["frame_pt"]) and not _off_drawing(had["axis_right"], new["frame_pt"]):
        had |= {"axis": had["axis_right"], "axis_right": None}
    if not new["axis"]:
        return [had]
    a, b = axis_from_dict(had["axis"]), axis_from_dict(new["axis"])
    seen = {"axis": new["axis"], "axis_right": new["axis_right"], "from": "vision model"}
    mid = (new["frame_pt"][1] + new["frame_pt"][3]) / 2
    ft = lambda ax: float(ax.elev_ft(mid))      # noqa: E731
    per = abs(float(b.elev_ft(mid + 1)) - ft(b))
    if per and abs(ft(a) - ft(b)) / per < 0.04 * IN and abs(abs(float(a.elev_ft(mid + 1)) - ft(a)) / per - 1) < 0.02 and \
            (not new["axis_right"] or abs(ft(axis_from_dict(new["axis_right"])) - ft(b)) / per < 0.1 * IN):
        return [had]
    return [seen, had]


BARS_TRIED = 2      # the nearest bar scales a section not placed is tried at


def _drop_windows(s: dict) -> None:
    """The window search's working keys, not for a record (its tries are, as `window_lines`)."""
    for k in ("_windows", "_windows_only", "_whys", "_one_letter", "_neat_line", "letter_ratio", "_surface_asked",
              "_drawn_tried", "_second", "_from", "_other_surface", "_surfaces_on", "_lean", "_moved"):
        s.pop(k, None)


def _along_edge(pts: list, face: dict | None) -> bool:
    """Whether a line runs along one side of its map's face. Some sections'
    lines do (PP 594-M's A and PP 855's A and G pass there), but of 34 lines so
    found 27 failed (2026-12-22), so the ground must take it (`_placements`)."""
    c = (face or {}).get("corners_pt")
    if not c:
        return False
    q = [np.array(c[k], float) for k in ("tl", "tr", "br", "bl")]
    xy = np.array(pts, float)
    for a, b in zip(q, q[1:] + q[:1]):
        u = (b - a) / (np.linalg.norm(b - a) or 1.0)
        if np.abs((xy[:, 0] - a[0]) * u[1] - (xy[:, 1] - a[1]) * u[0]).max() <= EDGE_PT:
            return True
    return False


GRATICULE_MM = 2.5      # of map: a line this near a parallel or meridian that maps rule may lie along it, as well as a map is placed


def _on_graticule(lon, lat, scale: int) -> bool:
    """Whether a line lies along a parallel or meridian of the kind ruled
    across maps, every 2.5 minutes, on its map's own datum. Sections do lie so
    (PP 594-M's and PP 855's), but so does the wrong ink: WSP 969's D was laid
    on the parallel 42°05′, 6 mm from its own line."""
    m_deg = 111_000.0
    for v, m in ((np.asarray(lat, float), m_deg), (np.asarray(lon, float), m_deg * math.cos(math.radians(float(np.mean(lat)))))):
        ruled = round(float(v.mean()) * 24.0) / 24.0
        if np.abs(v - ruled).max() * m <= GRATICULE_MM / 1000.0 * scale:
            return True
    return False


SAME_RATIO = 0.04      # sections of one sheet whose letters stand this near one share of their widths apart are at one scale
OWN_SCALE_LEAST = 3     # this many of them say so without the heights'


def _letter_scales(plates: list, found: list, no_maps: set, map_scale: int, log) -> None:
    """The scale sections are drawn at where it is not their map's, from how
    far apart their letters stand on it (`s["letter_ratio"]`: by plate, that
    distance over the drawing's width).

    A sheet's sections are drawn at one scale, so their letters stand at one
    share of their widths apart: PP 486-H's five wells sections at a fifth, WSP
    1410's thirteen at half. Three or more at one share, and more than stand
    their own widths apart, say so. So does one section whose share makes it
    drawn true, its heights unexaggerated (PP 495-C's 0.37 and 0.18, heights
    2.6 and 5.3 times the map's). Not where a scale is printed for them."""
    maps = [p for p in plates if id(p) not in no_maps and p.prof["kind"] != "vector" and not p.rotation]
    for sheet in dict.fromkeys(id(p.parent if p.rotation else p) for p, _ in found):
        secs = [(p, s) for p, s in found if id(p.parent if p.rotation else p) == sheet and s.get("label") not in (None, "?")
                and not s.get("printed_scale") and s.get("axis") and s.get("extent_x_pt")]
        for cand in maps if secs else []:
            shares: list[tuple] = []        # (section, letters' distance over its width)
            for _, s in secs:
                width = s.get("line_span_pt") or (s["extent_x_pt"][1] - s["extent_x_pt"][0])
                for d in letter_pairs(cand.page, f"{cand.sha}:p{cand.number}:k{cand.scale:.4f}", s["label"],
                                      s.get("line_to"), printed_frames(found, cand)):
                    shares.append((s, d / width))

            def at(k):
                return {id(s): s for s, v in shares if abs(v / k - 1) <= SAME_RATIO}
            own = at(1.0)
            best = max((k for _, k in shares if abs(k - 1) > 0.1 and 0.02 <= k <= 20), key=lambda k: len(at(k)), default=None)
            if best and len(at(best)) >= OWN_SCALE_LEAST and len(at(best)) > len(own):
                ks = [v for _, v in shares if abs(v / best - 1) <= SAME_RATIO]
                k = float(np.median(ks))
                log(f"  the letters of {', '.join(sorted(s['label'] for s in at(best).values()))} stand {k:.2f} of their "
                    f"drawings' widths apart on {cand.name}: drawn at 1:{map_scale * k:,.0f} there where the map is at "
                    f"1:{map_scale:,}")
                for _, s in secs:       # the sheet's others too: a bent line's letters stand nearer
                    if id(s) not in own:
                        s.setdefault("letter_ratio", {})[id(cand)] = k
            for s, v in shares:
                if id(s) in own or id(cand) in s.get("letter_ratio", {}) or not 0.02 <= v <= 20 or abs(v - 1) <= 0.1:
                    continue
                per_pt = abs(axis_from_dict(s["axis"]).ft_per_pt)
                true = map_scale / IN / 12.0 / per_pt if per_pt else 0      # how much its heights are exaggerated at the map's scale
                if true and abs(true * v - 1) <= SAME_RATIO:
                    log(f"  {s['label']}: its letters stand {v:.2f} of its drawing's width apart on {cand.name}, which "
                        f"makes it drawn true: at 1:{map_scale * v:,.0f} there where the map is at 1:{map_scale:,}")
                    s.setdefault("letter_ratio", {})[id(cand)] = v


def no_maps_of(plates: list, placed_map: dict | None) -> set:
    """The plates the decision model calls no map, but for one a reviewer placed."""
    return {id(o) for o in plates if _no_map(o) and not (review.placed_plate(placed_map, o.name))}


def _found_line(cand: "Plate", hit: tuple, letter: str, partner: str | None, log) -> tuple:
    """A line the vision tracer found, as a trace. One found from a single
    letter has the other looked for close up at its far end: read there, it
    is a line between its letters; if not, a weak one (WEAK_LINES)."""
    ev = hit[1]
    pts = [list(c) for c in LineString(hit[0]).simplify(1.0).coords]
    if not ev.get("anchored"):
        return cand, pts, _vision_method(ev), ev
    far = far_letter(cand.page, pts, tuple(ev["labels"][0]), letter, partner)
    if not far:
        return cand, pts, "one_letter", ev
    log(f"  {letter}: a line of its length from its one letter read on {cand.name}; the other read close up at its far end")
    ev["read_close"] = [round(far["x"], 1), round(far["y"], 1)]
    ev["directed"] = bool(partner) or far["prime"] != (ev["anchored"] == "prime")
    return cand, pts, "vision_close_letter", ev


def _lettered_surface(pl: "Plate", s: dict, ask: bool, log) -> dict | None:
    """A section with its land surface along the line lettered SURFACE, where
    its drawing has one below the surface read; else None.

    Maps of folded rock color it above the ground too, as it was before it
    wore away, and draw the ground as a thin line through the color. The
    surface read is then the top of the color, thousands of feet up: 28 of
    the 34 placed sections of ten maps of New England and New Jersey failed
    for it (2026-12-22). The word marks the line (`raster.lettered_line`).
    With `ask`, or where OCR reads the word at all, the vision model says
    where it is printed. What is under the line is the section. The surface
    read before is kept beside it (`_other_surface`): the word can stand by a
    contact as well, and the ground picks (`_nearer_surface`)."""
    frame, (x0, x1) = pymupdf.Rect(s["frame_pt"]), s["extent_x_pt"]
    boxes = [tuple(w[:4]) for w in pl.words
             if w[4].strip(".,:;()").upper() == "SURFACE" and sum(ch.isupper() for ch in w[4]) >= 4]
    boxes = [b for b in boxes if x0 <= (b[0] + b[2]) / 2 <= x1 and frame.y0 <= (b[1] + b[3]) / 2 <= frame.y1]
    if not boxes and not ask:
        return None
    if vision_mod.available():
        from .vtrace import surface_words
        for b in surface_words(pl.page, frame):
            if not any(math.hypot((a[0] + a[2] - b[0] - b[2]) / 2, (a[1] + a[3] - b[1] - b[3]) / 2) < 0.4 * IN for a in boxes):
                boxes.append(b)
    if not boxes:
        return None
    got = lettered_line(pl.page, frame, boxes, x0, x1, s["surface_pt"])
    if not got or got[2] < LINE_ON_INK:
        log(f"  {s.get('label')}: SURFACE is printed on its drawing, but no line across it was followed there"
            + (f" ({got[2]:.2f} on ink)" if got else ""))
        return None
    xs, ys, on = got
    top = np.array(s["surface_pt"], float)
    under = np.interp(top[:, 0], xs, ys) - top[:, 1]
    if np.median(under) < 0.05 * IN:
        return None      # the surface read is that line
    surface = [[float(x), float(np.interp(x, xs, ys))] for x in top[:, 0]]
    new = s | {"surface_pt": surface, "surface_line": True, "surface_words": len(boxes)}
    if s.get("_fills"):
        new |= _fills_under(s, surface)
    else:
        # Its base is the lowest tick read, and such a scale counts up again
        # under sea level, where its ticks go unread: GQ-1773's A stopped at
        # 1,560 ft on a drawing that goes to 3,300 ft under the sea, and
        # little but its hills was left under the line.
        base = s.get("base_y_pt", s["axis"]["y_bottom"])
        ends = colour_ends_below(pl.page, surface)
        if ends and ends > base + 0.1 * IN:
            log(f"  {s.get('label')}: its color goes on {(ends - base) / IN:.1f} in under the lowest height read; read to there")
            new |= {"base_y_pt": ends, "frame_pt": [frame.x0, frame.y0, frame.x1, max(frame.y1, ends + 0.1 * IN)]}
    log(f"  {s.get('label')}: its land surface is the line lettered SURFACE ({len(boxes)} time(s), {on:.2f} on ink), "
        f"{float(np.median(under)) / IN:.1f} in below the top of its color")
    return new | {"_other_surface": {k: s[k] for k in _SURFACE_KEYS if k in s}}


# What a section's surface is read as, and what goes with it
_SURFACE_KEYS = ("surface_pt", "surface_line", "surface_words", "base_y_pt", "frame_pt", "_fills")
OTHER_NEARER = 0.8        # the other of its two surfaces is taken where it leaves this much of the error, or less


def _as_read(s: dict) -> None:
    """A section's surface as it was read, before what the ground along one
    line took off it (jumps, labels, end lines): along another line, or none,
    that says nothing (PP 416's F and O lost their passes to it)."""
    if "_surface_read" in s:
        s["surface_pt"] = s.pop("_surface_read")
        for k in ("surface_bridged", "surface_tidied", "_surface_shown"):
            s.pop(k, None)


def _nearer_surface(s: dict, line: tuple, t, dem_ft: list, length_m: list, elev_ft, metrics: dict, undirected: bool,
                    log) -> bool:
    """Whether the other of a section's two surfaces, the line lettered
    SURFACE and what was read without it, is nearer the ground along `line`;
    it then takes the other's place, and the section is to be checked again.

    The line lettered SURFACE was taken before the ground was asked, and on
    SIM-3491's B, read right (r 1.000), the word stands over a contact 2 in
    down; C-27's A and C-41's A fell from a pass by it too (2026-12-24).
    `dem_ft` and `length_m` are the ground along the line, and along all of
    the line where only a part was taken. Neither surface is tried on one
    line twice."""
    other = s.get("_other_surface")
    was = bool(s.get("surface_line"))
    if not other or (not was, line) in (tried := s.get("_surfaces_on", frozenset()) | {(was, line)}):
        return False
    s["_surfaces_on"] = tried
    pts = np.array(other["surface_pt"], dtype=float)
    x0, x1 = s["extent_x_pt"]
    at = np.interp(t, (pts[:, 0] - x0) / (x1 - x0), elev_ft(pts[:, 0], pts[:, 1]))
    fits = [compare(t, h, z, far) for z, far in zip(dem_ft, length_m) for h in ((at, at[::-1]) if undirected else (at,))]
    best = min(fits, key=lambda f: np.nan_to_num(f["rmse_at_best_offset_ft"], nan=np.inf))
    if not best["rmse_at_best_offset_ft"] < OTHER_NEARER * metrics["rmse_at_best_offset_ft"]:
        return False
    log(f"  {s.get('label')}: " + ("what was read as its land surface is" if was else "the line lettered SURFACE is") +
        f" nearer the ground than " + ("the line lettered SURFACE" if was else "what was read") +
        f" (RMSE {metrics['rmse_at_best_offset_ft']:.0f} ft to {best['rmse_at_best_offset_ft']:.0f}, r "
        f"{best['corr_at_best_offset']:.3f}): taken in its place")
    s["_other_surface"] = {k: s[k] for k in _SURFACE_KEYS if k in s}
    for k in _SURFACE_KEYS + ("surface_bridged",):
        s.pop(k, None)
    s.update(other)
    return True


DRAWN_NEARER = 0.6        # another drawn line is the surface where it leaves this much of the error, or less,
DRAWN_R = 0.9             # ... and its shape is the ground's by this much, no less than what was read


def _drawn_surface(pl: "Plate", s: dict, t, dem_ft, length_m: float, metrics: dict, undirected: bool, turned: bool,
                   slant_ft: float, scale: int, log) -> dict | None:
    """A section with its land surface along another line drawn right across
    it, where the surface read is not the ground's and that line is; else None.

    What was read as the surface can be the frame's top rule, the drawing
    above, the base line, a buried horizon, a fold in the paper, a label's
    leader or rock drawn above the ground: 89 sections failed for it with
    nothing else known wrong that the ground could show. The few lines that
    run right across the drawing are found by their ink alone
    (`raster.lines_across`), and the ground picks between them. Of those 89 it
    took one for 28; of 122 whose line or map was wrong, none it shouldn't
    (2026-12-23)."""
    ax = axis_from_dict(s["axis"])
    frame, (x0, x1) = pymupdf.Rect(s["frame_pt"]), s["extent_x_pt"]
    lo, hi = float(np.nanmin(dem_ft)), float(np.nanmax(dem_ft))
    room = max(hi - lo, 100.0)
    # as high as the ground could be drawn, half an inch out of the frame at most, and down to its base
    zero = float(ax.elev_ft(0.0))
    per_pt = float(ax.elev_ft(1.0)) - zero
    y0 = min(max((hi + room - zero) / per_pt, frame.y0 - 0.5 * IN, 0.0), ax.y_top)
    y1 = max(min((lo - room - zero) / per_pt, frame.y1 + 0.15 * IN), min(ax.y_bottom, y0 + 4 * IN))
    best = None
    for n, (xs, ys, on) in enumerate(lines_across(pl.page, pymupdf.Rect(x0 + 1, y0, x1 - 1, y1) & pl.page.rect), start=1):
        at = np.interp(t, (xs - x0) / (x1 - x0), ax.elev_ft(ys)) + slant_ft * t
        for back in ((False, True) if undirected else (turned,)):
            got = compare(t, at[::-1] if back else at, dem_ft, length_m)
            if best is None or got["rmse_at_best_offset_ft"] < best[0]["rmse_at_best_offset_ft"]:
                best = got, n, xs, ys, on
    if best is None:
        return None
    got, n, xs, ys, on = best
    was = metrics["rmse_at_best_offset_ft"]
    if got["rmse_at_best_offset_ft"] > DRAWN_NEARER * was or abs(got["best_offset_m"]) >= OFFSET_SEARCH_M - 5 or \
            not got["corr_at_best_offset"] >= max(DRAWN_R, np.nan_to_num(metrics["corr_at_best_offset"])) or \
            verdict(got | {"vertical_exaggeration": None}, scale) == "qa_fail":
        return None
    log(f"  {s.get('label')}: another line drawn across it is its land surface ({on:.2f} on ink): RMSE {was:.0f} ft with what was "
        f"read, {got['rmse_at_best_offset_ft']:.0f} with it (r {got['corr_at_best_offset']:.3f})")
    top = np.arange(x0, x1 + 1, 2.0)
    surface = [[float(x), float(np.interp(x, xs, ys))] for x in top]
    high = min(q[1] for q in surface)
    new = {"surface_pt": surface, "surface_line": True, "surface_drawn": {"on_ink": round(on, 3), "rmse_as_read_ft": round(was, 1)},
           "frame_pt": [frame.x0, min(frame.y0, high - 2), frame.x1, frame.y1]}
    return new | _fills_under(s, surface)


def _fills_under(s: dict, surface: list) -> dict:
    """A vector section's fills with what is above its land surface cut off."""
    if not s.get("_fills"):
        return {}
    frame, (x0, x1) = pymupdf.Rect(s["frame_pt"]), s["extent_x_pt"]
    ground = Polygon([(x0 - 1, frame.y1 + 2 * frame.height), (x0 - 1, surface[0][1])] + [tuple(q) for q in surface] +
                     [(x1 + 1, surface[-1][1]), (x1 + 1, frame.y1 + 2 * frame.height)]).buffer(0)
    cut = [(g.intersection(ground), col) for g, col in s["_fills"]]
    return {"_fills": [(g, col) for g, col in cut if not g.is_empty and g.area > 0.5]}


JUMP_SLOPE = 0.8          # rise over run on the ground: steeper than this out and back is a jump
JUMP_LEAST = 0.04         # of the surface's range of height, and
JUMP_LEAST_FT = 60.0
JUMP_WIDE = 0.14          # of the section's length, the most that is taken out at once


def _without_jumps(heights_ft: np.ndarray, length_m: float, high_ft: float | None = None,
                   steep: float = JUMP_SLOPE) -> tuple[np.ndarray, list[tuple[float, float]]]:
    """A surface with its spikes and pits bridged: (heights, the parts taken
    out, as shares of its length).

    A label read as ground, a fold in the paper, the top of a fault drawn
    into the air, a dip to a bed below: the surface leaves the ground and
    comes back at slopes the ground hasn't, to about the height it left.
    Canyon walls do that too, so the caller takes it only where the ground
    says it is nearer (`_placements`)."""
    h = np.array(heights_ft, float)
    n, ok = len(h), np.isfinite(h)
    if ok.sum() < 50 or length_m <= 0:
        return h, []
    h = np.interp(np.arange(n), np.nonzero(ok)[0], h[ok])
    run_ft = 3 * length_m / (n - 1) * FT_PER_M
    least = high_ft or max(JUMP_LEAST * float(np.percentile(h, 97) - np.percentile(h, 3)), JUMP_LEAST_FT)
    out: list[tuple[float, float]] = []
    for _ in range(12):
        rise = h[3:] - h[:-3]
        jumps = np.nonzero((np.abs(rise) / run_ft > steep) & (np.abs(rise) > least))[0]
        best = None
        for a in jumps:
            for b in jumps[(jumps > a + 1) & (jumps <= a + JUMP_WIDE * n)]:
                size = min(abs(rise[a]), abs(rise[b]))
                if rise[a] * rise[b] < 0 and abs(h[b + 3] - h[a]) <= 0.4 * size and \
                        (best is None or (size, a - b) > best[0]):
                    best = ((size, a - b), int(a), int(b + 3))
        if best is None:
            break
        _, lo, hi = best
        h[lo:hi + 1] = np.linspace(h[lo], h[hi], hi - lo + 1)
        out.append((lo / (n - 1), hi / (n - 1)))
    h[~ok] = np.nan
    return h, out


TIDY_END = 0.012          # of a surface at each end: where it runs up or down the drawing's end line
TIDY_HIGH_MM = 0.4        # on paper: a bump lower than this is left
TIDY_WIDE_MM = 6.0        # of map: a label's width; what stands up over less than this may be one
TIDY_SLOPE = 0.5          # rise over run on the ground of a jump, where it is higher than TIDY_HIGH_MM
TIDY_NEARER = 0.95
TIDY_CLIMB_NEARER = 0.85   # of the error, for an end left out
TIDY_END_NEARER = 0.9     # of the error where the section lies, for its ends alone
TIDY_CLIMB = 0.1          # of a surface at an end: as far in as it may have climbed a label or the end line, and stayed up
TIDY_MOST = 0.2           # of the surface: with more of it changed it would be another


def _tidied(t, heights_ft: np.ndarray, dem_ft, length_m: float, turned: bool, metrics: dict, scale: int, ve: float) -> tuple | None:
    """A surface without what is lettered or drawn on it, where the ground is
    nearer without: (heights, the comparison with them, what was taken off), or
    None.

    At its ends it can follow the drawing's end line up or down for the last
    sample or two; between them it climbs a unit's symbol, a name, a well's
    log or a fault's arrow and comes down again. `_without_jumps` takes out
    what is steeper and higher than any ground; a symbol 2 mm high over 5 mm of
    map is neither. Of 390 reviews that missed one limit, 144 had a surface that
    climbs labels and 30 one that follows an end line (HELD_SECTIONS.md). A
    hill does the same, so the ground must say it is not there."""
    h, n = np.array(heights_ft, float), len(heights_ft)
    ok = np.isfinite(h)
    if ok.sum() < 50 or length_m <= 0:
        return None
    h = np.interp(np.arange(n), np.nonzero(ok)[0], h[ok])
    high = TIDY_HIGH_MM * scale / 304.8 / max(ve, 0.6)
    ends, k = h.copy(), max(2, int(TIDY_END * n))
    for a in (ends, ends[::-1]):
        if np.abs(a[:k] - a[k]).max() > high:
            step = np.nonzero(np.abs(np.diff(a[:k + 1])) > high / 2)[0]     # as far in as the end line is followed
            to = int(step[-1]) + 1 if len(step) else k
            a[:to] = a[to]
    # Or it climbs a label by the end, or the end line, and does not come down before the drawing stops (PP 152's P,
    # 670 ft up for its first 4%): what is beyond the step is not read. Only a climb: where it falls below the
    # ground at an end, the drawing does (OF-88-699's E, by a mine; PP 495-D's L).
    # Where it is at the ground's height again further out, the stretch between alone is left out (PP 349-A's D climbs
    # the words over a fault zone 5% from its end, and comes back to a hill).
    climbed, run_ft = h.copy(), 3 * length_m / (n - 1) * FT_PER_M
    over = h - (dem_ft[::-1] if turned else dem_ft)
    over = over - np.nanmedian(over)
    for a, out, off in ((h, climbed, over), (h[::-1], climbed[::-1], over[::-1])):
        k = int(TIDY_CLIMB * n)
        drop = a[:k] - a[3:k + 3]
        at = np.nonzero((drop > 2 * high) & (drop / run_ft > TIDY_SLOPE))[0]
        if len(at) and np.median(a[:at[-1] + 1]) > a[at[-1] + 3] + high:
            to = at[-1] + 3
            near = np.cumsum(np.abs(off[:to]) <= high) / np.arange(1, to + 1)      # of what is further out than each sample
            back = np.nonzero(near[2:] >= 0.6)[0]
            left = slice(int(back[-1]) + 3 if len(back) else 0, to)
            if left.start < to and np.nanmean(off[left] > high) >= 0.8:     # (a hill by the end, at the ground's height, is a hill)
                out[left] = np.nan
    wide = max(3, int(round(TIDY_WIDE_MM * scale / 1000.0 / (length_m / (n - 1)))))

    def lowered(a):
        low = ndimage.grey_opening(a, wide, mode="nearest")
        return np.where(a - low > high, low, a)

    def bridged(a):
        return _without_jumps(a, length_m, high, TIDY_SLOPE)[0]
    best = None
    for what, a in (("its ends", ends), ("bumps", lowered(h)), ("its ends and bumps", lowered(ends)),
                    ("jumps", bridged(h)), ("its ends and jumps", bridged(ends))):
        moved = np.abs(a - h) > high / 4
        if not moved.any() or moved.mean() > TIDY_MOST:
            continue
        got = compare(t, a[::-1] if turned else a, dem_ft, length_m)
        if best is None or got["rmse_at_best_offset_ft"] < best[1]["rmse_at_best_offset_ft"]:
            best = a, got, {"what": what, "share": round(float(moved.mean()), 3)}
    if np.isnan(climbed).any() and np.isnan(climbed).mean() <= TIDY_MOST and verdict(metrics | {"vertical_exaggeration": ve}, scale) != "qa_pass":
        # what is left out can't be wrong any more: so it must be much of the error, and more so than any other mend
        got = compare(t, climbed[::-1] if turned else climbed, dem_ft, length_m)
        if got["rmse_ft"] <= TIDY_CLIMB_NEARER * metrics["rmse_ft"] and got["corr"] >= metrics["corr"] and \
                got["rmse_at_best_offset_ft"] <= TIDY_CLIMB_NEARER * min(metrics["rmse_at_best_offset_ft"],
                                                                        best[1]["rmse_at_best_offset_ft"] if best else math.inf):
            best = climbed, got, {"what": "a climb at its end", "share": round(float(np.isnan(climbed).mean()), 3)}
    if not best or best[1]["rmse_at_best_offset_ft"] > TIDY_NEARER * metrics["rmse_at_best_offset_ft"] or \
            not best[1]["corr_at_best_offset"] >= metrics["corr_at_best_offset"]:
        # One sample that falls to the frame at an end (184 sections, most of them on vector plates: I-2634's C
        # by 31,000 ft) is off the ground's end once the section is slid along, and so is not in that error; where it lies it is.
        got = compare(t, ends[::-1] if turned else ends, dem_ft, length_m)
        if not np.array_equal(ends, h) and got["rmse_ft"] <= TIDY_END_NEARER * metrics["rmse_ft"] and \
                got["rmse_at_best_offset_ft"] <= 1.02 * metrics["rmse_at_best_offset_ft"]:
            best = ends, got, {"what": "its ends", "share": round(float((np.abs(ends - h) > high / 4).mean()), 3)}
        else:
            return None
    a = best[0].copy()
    a[~ok] = np.nan
    return a, best[1], best[2]


STRAIGHT_BETTER_R = 0.01


def _follows_other_ink(pts: list, tmethod: str, ev: dict | None, length_pt: float, s: dict) -> bool:
    """Whether a line followed through bends between a section's letters may be
    other ink: its drawing marks no bend, and the letters stand as far apart
    as the section is long, as they do only on a straight line (a letter
    stands at its line's end or a little past it). Of 89 such lines 27 had
    followed something else; the ground tells which (PP 349-B's A: r 0.76 as
    followed, 0.89 straight; PP 416's O: 0.96 and 0.49)."""
    labels = ev.get("labels") or [] if isinstance(ev, dict) else []      # (a stroke's evidence is a number)
    if len(pts) <= 2 or s.get("bends") or s.get("line_followed") or len(labels) != 2 or not length_pt or \
            not tmethod.startswith(("vision_labels", "vision_same_labels")):
        return False
    return 0.95 <= math.dist(*labels) / length_pt <= 1.08


def _scale_by_coordinates(pl: "Plate", bounds: dict, scale: int) -> int | None:
    """The scale a plate's printed latitudes and longitudes put it at, where
    they show one (PP 349-D's plate 3 prints two scales, its own 1:24,000 and
    another map's)."""
    f = coords.fit(coords.readings(pl.words, bounds), bounds, scale, printed_scales(pl), pl.scale)
    return int(f["scale"]) if f and not f["own"] and coords.shows_scale(f) else None


USUAL_VE = (1.0, 1.25, 1.5, 2.0, 2.5, 3.0, 4.0, 5.0, 8.0, 10.0, 20.0)      # what sections are drawn exaggerated by


def _usual_ve(ve: float) -> bool:
    return any(abs(ve / u - 1) < 0.04 for u in USUAL_VE)


def _undirected(s: dict, tmethod: str, ev: dict | None) -> bool:
    """Whether a line's first end isn't known to be its drawing's left one."""
    return tmethod.startswith(("line_length", "line_window", "clef_line", "one_letter", "vision_same", "by_eye")) or \
        (tmethod.startswith("vision_close") and not (ev or {}).get("directed")) or s.get("label_source") != "labels"


def _on_base(feet: np.ndarray) -> tuple[int, int]:
    """Which part of a surface read is not its drawing's base line: a drawing
    narrower than its frame has the surface step down to the base at an end,
    and run along it to the side (MF-136's A and D). (first, last + 1)"""
    low, high = float(feet.min()), float(feet.max())
    base = feet < low + 0.05 * (high - low)
    first, last = 0, len(feet)
    if base.all() or high - low < 200:
        return first, last
    inside = np.flatnonzero(~base)
    near = max(1, len(feet) // 50)
    step = low + 0.4 * (high - low)
    if inside[0] > near and feet[min(inside[0] + near, len(feet) - 1)] > step:
        first = int(inside[0]) + near
    if len(feet) - 1 - inside[-1] > near and feet[max(inside[-1] - near, 0)] > step:
        last = int(inside[-1]) + 1 - near
    return (first, last) if last - first > 0.4 * len(feet) else (0, len(feet))


def _ground_line(key, s: dict, points: list, lift: tuple, both: bool, length_m: float,
                 whole: bool = False) -> "ground.Line | None":
    """A section's surface along a line on a page, for ground.py: without the
    narrow jumps no ground has, and (but for its `whole` line) without what
    of it is the drawing's base."""
    ax, surf = axis_from_dict(s["axis"]), np.array(s["surface_pt"], dtype=float)
    x0, x1 = s["extent_x_pt"]
    order = np.argsort(surf[:, 0], kind="stable")
    t = (surf[order, 0] - x0) / (x1 - x0)
    feet = (ax.elev_ft(surf[order, 1]) + _datum_slant_ft(s, x1 - x0) * t) * lift[0] + lift[1]
    if len(t) < 2 or math.dist(points[0], points[-1]) <= 0:
        return None
    whole_pt = LineString(points).length
    even = np.linspace(0.0, 1.0, 400)
    feet, _ = _without_jumps(np.interp(even, t, feet), length_m)
    a, b = (0, len(feet)) if whole else _on_base(feet)
    if (a, b) != (0, len(feet)):
        points = [list(q) for q in substring(LineString(points), even[a], even[b - 1], normalized=True).coords]
        even, feet = (even[a:b] - even[a]) / (even[b - 1] - even[a]), feet[a:b]
    ln = ground.Line(key, points, even, feet, both)
    ln.whole_pt = whole_pt
    return ln


def _by_the_ground(c: httpx.Client, tpl: Plate, tried: list[dict], face: dict | None, bounds: dict, scale: int,
                   log) -> dict | None:
    """Where a plate lies, by the land surfaces of the sections whose lines
    are on it (ground.py): asked when every section has been checked, where
    most of those on the plate fail. `tried` has each section with its line
    there ("s", "letter", "points", "method", "evidence"), and its error in
    feet where it is a pass or a review as the plate lies now ("good");
    `face` is where it was put before, if it was. More must agree on the
    place than are good now, those among them and hardly worse for it:
    SIM-3440's C, 19 ft off where its map lies, would have been 103 off where
    A and B, their drawings shifted along their lines, had it.

    The plate's scale is the map's, one it prints, the one its coordinates
    were read at, or one at which a drawing is true (its heights and
    distances at one scale). Two sections or more that agree place a plate
    whatever put it elsewhere. One alone does only where its line runs between
    its letters and no coordinates place the plate: and what is laid down by
    its own surface can't then be passed by it (`_placements` holds it at
    review)."""
    lines, true = [], {}
    for o in tried:
        s = o["s"]
        # (at the map's scale, or drawn true if that is longer: too short a line makes real slopes jumps)
        width = s["extent_x_pt"][1] - s["extent_x_pt"][0]
        length_m = width * max(scale * 0.0254 / IN, abs(axis_from_dict(s["axis"]).ft_per_pt) / FT_PER_M)
        ln = _ground_line(len(lines), s, o["points"], o["lift"], _undirected(s, o["method"], o["evidence"]), length_m)
        if ln is None:
            continue
        ln.of = o
        ax, (x0, x1) = axis_from_dict(s["axis"]), s["extent_x_pt"]
        # meters on the ground to a point of the plate if the drawing is true; and if it is at the plate's scale
        ln.true, ln.same = abs(ax.ft_per_pt) / FT_PER_M * (x1 - x0) / ln.whole_pt, (x1 - x0) / ln.whole_pt
        lines.append(ln)
    if not lines:
        return None
    was = (face or {}).get("graticule_fit") or {}
    scales: list[float] = []
    # (those the most drawings are true at first: Bulletin 1010's plates have lines of four mines' sections)
    true = [ln.true * IN / 0.0254 for ln in lines if ln.true]
    true.sort(key=lambda v: -sum(abs(u / v - 1) < 0.12 for u in true))
    for v in [scale, was.get("scale"), plate_scale(tpl)] + true:
        if v and all(abs(v / u - 1) > 0.12 for u in scales) and len(scales) < 6:
            scales.append(float(v))
    west, south, east, north = (bounds[k] for k in ("west", "south", "east", "north"))
    k = dem.M_PER_DEG * math.cos(math.radians((south + north) / 2))
    past_x, past_y = max(0.15 * (east - west), GROUND_PAST_M / k), max(0.15 * (north - south), GROUND_PAST_M / dem.M_PER_DEG)
    west, east, south, north = west - past_x, east + past_x, south - past_y, north + past_y
    wide, high = (east - west) * k, (north - south) * dem.M_PER_DEG
    best = None
    # upright first; then, for three sections or more, turned any way: a mine
    # plan is printed along its ore body (Bulletin 1010's, at 44 degrees)
    for lay, cells in ((ground.sheet, ground.CELLS_MOST), (ground.turned_sheet, 900)):
        for v in scales:
            m_per_pt = v * 0.0254 / IN
            # drawn true there, or as long as its line and no lower than true: sections are exaggerated, never squashed
            use = [ln for ln in lines if abs(ln.true / m_per_pt - 1) < 0.12 or
                   (abs(ln.same - 1) < 0.12 and ln.true < 1.12 * m_per_pt)]
            if not use:
                continue
            cell = max(10.0, max(wide, high) / cells, min(min(ln.length_pt for ln in use) * m_per_pt / 60, 90.0))
            got = dem.grid_ft(c, west, south, east, north, cell)
            hit = got and lay(*got, use, m_per_pt, v / 1000.0)
            if hit and (best is None or (len(hit["keys"]), hit["nse"]) > (len(best[1]["keys"]), best[1]["nse"])):
                best = (v, hit)
        if best:
            break
    if not best:
        return None
    v, hit = best
    agree = [ln.of for ln in lines if ln.key in hit["keys"]]
    alone = len(agree) == 1
    good = [o for o in tried if o.get("good")]
    if good:
        left = {ln.of["letter"]: math.sqrt(max(0.0, 1 - e) * float(np.var(ln.feet))) for ln, e in
                ((next(q for q in lines if q.key == k), e) for k, e in zip(hit["keys"], hit["each"]))}
        if len(agree) <= len(good) or any(left.get(o["letter"], math.inf) > GROUND_WORSE * o["good"] for o in good):
            return None
    if alone and (was or (face or {}).get("graticule") or (face or {}).get("graticule_points") or
                  not _between_letters(agree[0]["method"], agree[0]["evidence"])):
        return None
    letters = ", ".join(sorted(o["letter"] for o in agree))
    r = tpl.page.rect
    corners = {"tl": [r.x0, r.y0], "tr": [r.x1, r.y0], "br": [r.x1, r.y1], "bl": [r.x0, r.y1]}
    co, si = (f(math.radians(hit["turn"])) for f in (math.cos, math.sin))
    m_per_pt = v * 0.0254 / IN * hit["stretch"]

    def at(x, y):
        dx, dy = (x - hit["about"][0]) * m_per_pt, (y - hit["about"][1]) * m_per_pt
        return [float(west + (hit["x"] + dx * co - dy * si) / k), float(north - (hit["y"] + dx * si + dy * co) / dem.M_PER_DEG)]
    new = {"method": "ground_fit", "corners_pt": corners, "corners_lonlat": {n: at(*q) for n, q in corners.items()},
           "source": f"where the land surface{'' if alone else 's'} of section{'' if alone else 's'} {letters} "
                     f"fit{'s' if alone else ''} the ground",
           "size_check": {"max_size_error": round(abs(hit["stretch"] - 1), 4)},
           "ground_fit": {"sections": sorted(o["letter"] for o in agree), "of": len(tried), "scale": round(v),
                          "explained": round(hit["nse"], 3), "next_best": hit["gap"], "turn_deg": round(hit["turn"], 2),
                          "stretch": round(hit["stretch"], 4)}}
    moved = ""
    if face:
        mid = [np.array([q]) for q in LineString(agree[0]["points"]).interpolate(0.5, normalized=True).coords[0]]
        a = PageToLonLat(face["corners_pt"], bounds, face.get("corners_lonlat"))(*mid)
        b = PageToLonLat(corners, bounds, new["corners_lonlat"])(*mid)
        off = GEOD_NAD83.inv(float(a[0][0]), float(a[1][0]), float(b[0][0]), float(b[1][0]))[2]
        new["ground_fit"]["moved_m"] = round(off)
        moved = f", {off / 1000:.1f} km from where its {face['method']} put it"
        if off < (GROUND_ALONE_MM if alone else GROUND_MOVED_MM) * v / 1000.0:
            return None         # it lies there already; what is wrong with its sections is something else
    turned = f", turned {hit['turn']:+.0f}°" if abs(hit["turn"]) > 3 else ""
    log(f"{tpl.name}: placed by the ground at 1:{v:,.0f}{turned}{moved}: the surface{'' if alone else 's'} of {letters} "
        f"{'is' if alone else 'are'} explained {hit['nse']:.0%} there, and the next best place leaves {1 / max(hit['gap'], 1e-3):.1f} times as much over")
    return new


COURSE_ENDS_IN = 1.5            # a letter further than this from its line's end is not where the line is followed to
COURSE_NEARER = 0.9             # a line as followed is taken where its error is this share of the one's before
COURSE_WITHIN = 2.5             # of the places its ends may be, those nearly as likely as the likeliest are tried
COURSE_LEAST = 1.0
COURSE_ON_INK = (0.25, 0.6)     # and at least this much on ink: where the model is sure of it, and where it isn't
COURSE_SURE = 0.5
COURSE_PASS_INK = 0.5           # a pass's line less on ink than this is followed too
COURSE_BENT_INK = 0.8           # and one that bends as its dark pixels were traced, less on ink than this: 14 passes had
                                # such a line, most with a detour or an end that is not the printed one's, at r up to 0.997
COURSE_CERTAIN = (0.8, 0.95, 0.5, 1.5)  # sure, on ink; the line before on no more ink than this, and its ends' likelihood: then
                                         # the line followed is the printed one, and is taken though the ground be no nearer
COURSE_NO_WORSE = 1.25          # (in place of one that strayed from its ink: more of it on ink, and the ground not much further)
COURSE_BORNE_OUT = (4.0, 5.0)   # its ends' places so likely that the ground need not gain along the line, or only not lose


def _on_ink(page: pymupdf.Page, points, method: str) -> tuple[float, float]:
    """(How much of a line is on its map's ink, how much it should be.)"""
    traced = len(points) > 2 and not method.startswith(("bent_letters", "stroke")) and "+followed" not in method
    return float(course.fitted(page, points, shift_in=0.03)[1]), COURSE_BENT_INK if traced else COURSE_PASS_INK


def _course_asked(page: pymupdf.Page, letter: str, got: dict, marks: list) -> tuple[list, list[dict]]:
    """The questions that follow a placed section's printed line on its map
    (course.py): (where its letters are, or its ends; the questions)."""
    pts = [np.asarray(p, float) for p in got["points"]]
    ends = [pts[0], pts[-1]]
    ev = got["line"]["evidence"]
    read = ev.get("labels") or [] if isinstance(ev, dict) else []
    if len(read) == 2:
        a, b = (np.asarray(p, float) for p in read)
        if math.dist(a, ends[0]) + math.dist(b, ends[1]) > math.dist(b, ends[0]) + math.dist(a, ends[1]):
            a, b = b, a
        ends = [p if math.dist(p, e) <= COURSE_ENDS_IN * IN else e for p, e in zip((a, b), ends)]
    if math.dist(*ends) < 0.3 * IN:
        return ends, []
    s = got["line"]["s"]
    first, last = letter, s.get("line_to") or letter + "′"
    if _runs_back(s):
        first, last = last, first
    want = LineString(got["points"]).length * got["ratio"]
    return ends, course.asked(page, ends[0], ends[1], first, last, marks, want / math.dist(*ends))


LONGER_LEAST = 1.08         # a drawing this many times its line's length or more has a line that is too short,
LONGER_NEARER = 0.7         # ... and one of its own length is taken for it where it leaves this much of the error, or less,
LONGER_R = 0.9              # ... and the ground has the drawing's shape along it,
UNCUT_R = 0.85              # ... or this much of it where that line is the one between its own two letters


def _lengthened(c: httpx.Client, got: dict, bounds: dict, n_samples: int) -> dict | None:
    """A line as long as its drawing in place of one that is too short:
    {"points", "how", "said"}, or None.

    Three are tried and no more, and the ground must bear one out: the line
    between its letters as found, where it was cut at what was taken for the
    map's edge and its whole length is the drawing's; and the line carried
    straight on past one end or the other. A section goes on past its map's
    edge where the next map has the rest of its line (13521's D, 1.47 times
    its line: r 0.40, and 0.98 to its own length), and past a letter
    that stands at a bend or was another's (PP 1471's A). Of 94 such sections
    on 2026-12-26 some ten fit so; most of the rest lie on maps placed wrong."""
    if got["ratio"] < LONGER_LEAST:
        return None
    face, had, t = got["face"], got["metrics"], np.linspace(0.0, 1.0, n_samples)
    to_ll = PageToLonLat(face["corners_pt"], bounds, face.get("corners_lonlat"))
    used, found = np.asarray(got["points"], float), np.asarray(got["line"]["points"], float)
    want, whole = LineString(used).length * got["ratio"], LineString(found).length
    line, options = used, []
    if whole > 1.02 * LineString(used).length:      # it was cut (or part of it taken)
        # (the way the line in use runs)
        line = found if np.hypot(*(found[0] - used[0])) + np.hypot(*(found[-1] - used[-1])) <= \
            np.hypot(*(found[0] - used[-1])) + np.hypot(*(found[-1] - used[0])) else found[::-1]
        if abs(whole / want - 1) <= 0.05:
            options.append(("uncut", line))
    more = want - whole
    if more >= (LONGER_LEAST - 1) * whole:
        def on(a, b):
            return b + (b - a) / np.hypot(*(b - a)) * more
        options += [("lengthened", np.vstack([on(line[1], line[0]), line])), ("lengthened", np.vstack([line, on(line[-2], line[-1])]))]
    best, grades = None, ("qa_fail", "qa_review", "qa_pass")
    for how, pts in options:
        cum = np.concatenate([[0.0], np.cumsum(np.hypot(*np.diff(pts, axis=0).T))])
        lon, lat, _ = to_nad83(*to_ll(np.interp(t * cum[-1], cum, pts[:, 0]), np.interp(t * cum[-1], cum, pts[:, 1])), got["epsg"])
        m = compare(t, got["feet"], sample_ft(c, lon, lat), float(_cumdist_m(lon, lat)[-1]))
        m["vertical_exaggeration"] = had.get("vertical_exaggeration")
        if m["corr_at_best_offset"] >= (UNCUT_R if how == "uncut" else LONGER_R) and m["rmse_ft"] <= LONGER_NEARER * had["rmse_ft"] and \
                grades.index(verdict(m, got["scale"])) >= max(1, grades.index(got["strict"])) and \
                (best is None or m["rmse_ft"] < best[2]["rmse_ft"]):
            best = how, pts, m
    if not best:
        return None
    how, pts, m = best
    return {"points": pts.tolist(), "how": how,
            "said": f"its drawing is {got['ratio']:.2f} times its line's length; " +
                    ("not cut at the map's edge" if how == "uncut" else "carried straight on to its drawing's length") +
                    f" the line is nearer the ground: r {had['corr_at_best_offset']:.3f} to {m['corr_at_best_offset']:.3f}, RMSE "
                    f"{had['rmse_ft']:.0f} ft to {m['rmse_ft']:.0f}, best {had['best_offset_m']:+.0f} m along to {m['best_offset_m']:+.0f}"}


def _course(c: httpx.Client, page: pymupdf.Page, got: dict, ends: list, replies: list[dict], bounds: dict, n_samples: int) -> dict | None:
    """A section's printed line as the vision model followed it, where the ink
    and the drawing's length bear it out and the ground agrees with it clearly
    better than with the line it had: {"points", "said", "record"}, or None.

    The model says where the line bends and about where it ends; which of the
    likely places each end is at (`course.settled`: where the ink stops, the
    map's edge, across from its letter) the ground picks."""
    if not replies:
        return None
    face, t = got["face"], np.linspace(0.0, 1.0, n_samples)
    to_ll = PageToLonLat(face["corners_pt"], bounds, face.get("corners_lonlat"))
    want = LineString(got["points"]).length * got["ratio"]
    ring = [face["corners_pt"][k] for k in ("tl", "tr", "br", "bl")] if face.get("method") != "graticule_fit" else None
    _, ink_before, _ = course.fitted(page, got["points"], shift_in=0.03)

    def fit(pts):
        xy = np.asarray(pts, float)
        cum = np.concatenate([[0.0], np.cumsum(np.hypot(*np.diff(xy, axis=0).T))])
        lon, lat, _ = to_nad83(*to_ll(np.interp(t * cum[-1], cum, xy[:, 0]), np.interp(t * cum[-1], cum, xy[:, 1])), got["epsg"])
        return compare(t, got["feet"], sample_ft(c, lon, lat), float(_cumdist_m(lon, lat)[-1]))
    options = []
    for r in replies:
        pts, ink, _ = course.fitted(page, r["points"], ([ends[0], got["points"][0]], [ends[1], got["points"][-1]]))
        if ink < COURSE_ON_INK[r["sure"] < COURSE_SURE] or ink < ink_before - 0.1:
            continue
        options += [o | {"ink": ink, "reply": r} for o in course.settled(page, pts, want, r["points"], ends, got["points"], ring)]
    likeliest = max((o["score"] for o in options), default=0.0)
    options = [o | {"fit": fit(o["points"])} for o in options if o["score"] >= max(likeliest - COURSE_WITHIN, COURSE_LEAST)]
    if not options:
        return None
    new, had, certain = min(options, key=lambda o: o["fit"]["rmse_ft"]), got["metrics"], False
    m = new["fit"]
    where, along = (m[k] / max(had[k], 1e-9) for k in ("rmse_ft", "rmse_at_best_offset_ft"))
    fair, strong = COURSE_BORNE_OUT
    if m["corr"] < had["corr"] - 0.002 or not (
            along <= COURSE_NEARER or
            # the same line with its ends elsewhere: nearer where it lies, no nearer slid along
            (where <= COURSE_NEARER and along <= (1.15 if new["score"] >= fair else 1.02)) or
            (new["score"] >= strong and new["ink"] >= 0.9 and where <= 1.0 and along <= 1.1)):
        # The ground agrees by chance with a line that is not the printed one on level ground (Bulletin 1175's X, straight
        # where its line bends: r 0.97, and 0.95 along the bent one, all of it on ink)
        # nor can it tell two lines a few millimeters apart (PP 322's C: r 0.995 along a line with a detour in it).
        sure, on, off, likely = COURSE_CERTAIN
        enough = _on_ink(page, got["points"], got["line"]["method"])[1]
        strayed = len(got["points"]) > 2 and ink_before < enough      # traced, and known not to be the printed line
        printed = [o for o in options if o["reply"]["sure"] >= sure and o["score"] >= likely and abs(o["length"] - 1) <= 0.03 and
                   (o["ink"] >= on and ink_before <= off or
                    strayed and o["ink"] >= ink_before + 0.05 and o["fit"]["rmse_ft"] <= COURSE_NO_WORSE * had["rmse_ft"])]
        if not printed:
            return None
        new, certain = max(printed, key=lambda o: o["score"]), True
        m = new["fit"]
    bends = len(new["points"]) - 2
    record = {"reader": vision_mod.READER, "sure": new["reply"]["sure"], "seen": new["reply"]["seen"], "bends": bends,
              "on_ink": round(new["ink"], 2), "on_ink_before": round(ink_before, 2), "length_vs_section": round(new["length"], 3),
              "ends_from": list(new["ends"]), "trace_before_pt": [[round(float(v), 1) for v in p] for p in got["points"]],
              "rmse_before_ft": round(had["rmse_ft"], 1), "rmse_ft": round(m["rmse_ft"], 1)}
    said = (f"its printed line followed on the map ({'straight' if not bends else f'{bends} bend(s)'}, {new['ink']:.2f} on ink, the line "
            f"before {ink_before:.2f}) is {'taken, though no nearer the ground' if certain else 'nearer the ground'}: RMSE {had['rmse_ft']:.0f} ft to {m['rmse_ft']:.0f}, best "
            f"{had['best_offset_m']:+.0f} m along to {m['best_offset_m']:+.0f}")
    return {"points": new["points"], "said": said, "record": record, "certain": certain}


def _moved_sheet(c: httpx.Client, name: str, reads: list[tuple], face: dict, bounds: dict, epsg: int, datum_note: str,
                 log, hit: dict | None = None) -> dict | None:
    """A sheet's face moved to where the sections on it agree it lies
    (`ground.shared_shift`), its corners on NAD83; None where they don't, or
    it lies there. `reads`: (letter, {"lon", "lat" on NAD83, "feet" along them,
    "scale"}), as they lie now.

    Where the sheet names no datum and was taken to be on NAD27, that it is on
    NAD83 is a shift there is a reason for, and further than others at large
    scales: I-2662 and I-2608 (1:2,000, Grand Canyon) lay 70 m off by it,
    SIM-3528 (2024) 96 m, and of 159 plates of 1950 to 1995 whose ground tells,
    3 fit better so and 63 worse (2026-12-25).

    `hit`: the shift, where it is known (a folio's from all its sheets, `_folio_together`)."""
    if len(reads) < 2 and not hit:
        return None
    lon0, lat0 = (float(np.mean([g[v].mean() for _, g in reads])) for v in ("lon", "lat"))
    k = dem.M_PER_DEG * math.cos(math.radians(lat0))
    map_mm = reads[0][1]["scale"] / 1000.0
    known = []
    if epsg == 4267 and datum_note.startswith("not stated"):
        on83 = to_nad83(np.array([lon0]), np.array([lat0]), 4267)
        known.append(((lon0 - float(on83[0][0])) * k, (float(on83[1][0]) - lat0) * dem.M_PER_DEG))
    reach = max([ground.SHIFT_FAR_MM * map_mm] + [max(abs(v) for v in q) for q in known]) + 60.0
    lines = []
    for letter, g in reads if not hit else ():
        pick = np.flatnonzero(np.isfinite(g["feet"]))
        pick = pick[::max(1, len(pick) // 130)]
        lon, lat = np.asarray(g["lon"])[pick], np.asarray(g["lat"])[pick]
        if len(pick) < 20:
            continue
        w, e = float(lon.min()) - reach / k, float(lon.max()) + reach / k
        so, no = float(lat.min()) - reach / dem.M_PER_DEG, float(lat.max()) + reach / dem.M_PER_DEG
        cell = max(10.0, 0.4 * map_mm, max((e - w) * k, (no - so) * dem.M_PER_DEG) / 1500)
        got = dem.grid_ft(c, w, so, e, no, cell)
        if not got:
            return None
        z, dx, dy = got
        if not np.isfinite(z).any():
            continue
        z = np.where(np.isfinite(z), z, float(np.nanmedian(z)))
        east, south = (w - lon0) * k, (lat0 - no) * dem.M_PER_DEG

        def at(q, z=z, dx=dx, dy=dy, east=east, south=south):
            return ndimage.map_coordinates(z, [(q[:, 1] - south) / dy - 0.5, (q[:, 0] - east) / dx - 0.5], order=1, mode="nearest")
        lines.append((letter, np.c_[(lon - lon0) * k, (lat0 - lat) * dem.M_PER_DEG], np.asarray(g["feet"], float)[pick], at))
    hit = hit or ground.shared_shift(lines, map_mm, known)
    if not hit:
        return None
    ll = face.get("corners_lonlat") or {"tl": (bounds["west"], bounds["north"]), "tr": (bounds["east"], bounds["north"]),
                                        "br": (bounds["east"], bounds["south"]), "bl": (bounds["west"], bounds["south"])}
    corners = {}
    for n, (lo, la) in ll.items():
        x, y, _ = to_nad83(np.array([float(lo)]), np.array([float(la)]), epsg)
        corners[n] = [float(x[0]) + hit["east_m"] / k, float(y[0]) - hit["south_m"] / dem.M_PER_DEG]
    east, north = hit["east_m"], -hit["south_m"]
    off = math.hypot(east, north)
    where = f"{abs(east):.0f} m {'east' if east >= 0 else 'west'} and {abs(north):.0f} m {'north' if north >= 0 else 'south'}"
    datum = hit["known"] is not None
    note = ("not stated; taken to be on NAD83, as the ground along its sections says" if datum else
            f"map moved {where} to where its sections fit the ground, which is on NAD83 (its own datum: {datum_note})")
    log(f"{name}: its sections {', '.join(sorted(hit['agree']))} agree that it lies {off:.0f} m off ({off / map_mm:.1f} mm): moved {where}"
        + (", which is what NAD27 was taken to be from NAD83" if datum else ""))
    return face | {"corners_lonlat": corners, "moved_by_sections": {
        "east_m": round(east, 1), "north_m": round(north, 1), "map_mm": round(off / map_mm, 1), "sections": sorted(hit["agree"]),
        "against": sorted(hit["against"]), "of": hit.get("of") or len(lines), "as_datum": "NAD83" if datum else None, "note": note}}


GROUND_LINE_NSE = 0.85      # a place on a map a section's surface fits this well is looked at for its line ...
GROUND_LINE_RELIEF_FT = 60.0    # a surface as flat as this fits anywhere
GROUND_LINE_R = 0.93        # ... and the line drawn there is one that fits the ground's shape by this much


def _line_by_the_ground(c: httpx.Client, tpl: Plate, face: dict, epsg: int, bounds: dict, s: dict, letter: str, lift: tuple,
                        sec_scale: float, exclude: list, taken: list, log) -> tuple | None:
    """A section's line on a map that lies right, where none was found or the
    one found doesn't fit: of the places where the ground is its surface
    (ground.lines_like), the first that has a straight line drawn along it
    (linefind.line_near) with the section's letter at both its ends. As a
    line found by its length (`line_window`), which the ground is asked of
    again. `taken`: lines on this map that are other sections'."""
    to_ll = PageToLonLat(face["corners_pt"], bounds, face.get("corners_lonlat"))
    quad = [np.array(face["corners_pt"][k], float) for k in ("tl", "tr", "br", "bl")]
    share = np.linspace(0, 1, 5)
    at = np.array([(1 - v) * ((1 - u) * quad[0] + u * quad[1]) + v * ((1 - u) * quad[3] + u * quad[2]) for u in share for v in share])
    lon, lat, _ = to_nad83(*to_ll(at[:, 0], at[:, 1]), epsg)
    south, north, k = float(lat.min()), float(lat.max()), dem.M_PER_DEG * math.cos(math.radians(float(lat.min() + lat.max()) / 2))
    west, east = float(lon.min()), float(lon.max())
    # meters east and south of the corner, from page points
    fit = np.linalg.lstsq(np.c_[np.ones(len(at)), at], np.c_[(lon - west) * k, (north - lat) * dem.M_PER_DEG], rcond=None)[0]
    m_per_pt = math.sqrt(abs(np.linalg.det(fit[1:])))
    x0, x1 = s["extent_x_pt"]
    length_m = (x1 - x0) / IN * 0.0254 * sec_scale
    length_pt = length_m / m_per_pt
    if not 1.0 * IN <= length_pt <= math.dist(quad[0], quad[2]):
        return None
    got = dem.grid_ft(c, west, south, east, north, max(10.0, length_m / 45, max((east - west) * k, (north - south) * dem.M_PER_DEG) / 900))
    ln = _ground_line(0, s, [[0.0, 0.0], [length_pt, 0.0]], lift, False, length_m, whole=True) if got else None
    if ln is None or np.ptp(ln.feet) < GROUND_LINE_RELIEF_FT:
        return None
    page_scale = m_per_pt * IN / 0.0254
    seen: list = []
    for place in ground.lines_like(*got, ln, m_per_pt, page_scale / 1000):
        if place["nse"] < GROUND_LINE_NSE:
            break
        ends = [np.linalg.solve(fit[1:].T, e - fit[0]) for e in place["ends"]]
        if not all(Polygon(quad).buffer(0.3 * IN).contains(Point(e)) for e in ends):
            continue
        hit = linefind.line_near(tpl.page, ends, length_pt, exclude)
        if not hit or any(_same_line(hit["ends"], o) for o in seen + taken):
            continue
        seen.append(hit["ends"])
        a, b = (np.array(e) for e in hit["ends"])
        lo, la, _ = to_nad83(*to_ll(*(a[:, None] + (b - a)[:, None] * np.linspace(0, 1, 200))), epsg)
        z = sample_ft(c, lo, la)
        m = compare(np.linspace(0, 1, 200), np.interp(np.linspace(0, 1, 200), ln.t, ln.feet), z, length_m)
        if m["corr_at_best_offset"] < GROUND_LINE_R:
            continue
        ev = {"score": hit["score"], "cover": hit["cover"], "tried": len(seen), "length_vs_section": round(hit["length_pt"] / length_pt, 3),
              "ends": [[round(v, 1) for v in e] for e in hit["ends"]], "by_ground": round(place["nse"], 3)}
        there = _window_lettered(tpl, ev, letter, s.get("line_to"), both=True)
        log(f"  {letter}: the ground fits its surface ({place['nse']:.2f}) along a line drawn on {tpl.name} ({hit['cover']:.2f} on ink); "
            f"at its ends {', '.join(ev['letters_at_ends'][0]) or 'no letter'} and {', '.join(ev['letters_at_ends'][1]) or 'no letter'}"
            + (": taken as its line" if there else ""))
        if there:
            return tpl, [list(e) for e in hit["ends"]], "line_window", ev
    return None


def _between_letters(tmethod: str, ev: dict | None) -> bool:
    """Whether a line runs between both the section's letters, as far apart as the section is long."""
    if tmethod.startswith("by_eye"):        # read off the plate from the one to the other (lineends.py)
        return not (ev or {}).get("bends")
    if tmethod.split("+")[0] not in ("vision_labels", "vision_letters", "vision_close_letter", "bent_letters"):
        return False
    r = ev.get("length_vs_section") if isinstance(ev, dict) else None
    return r is None or 0.93 <= r <= 1.1


def _window_line(s: dict, printed: list, Lp_of, found: list, barred: frozenset, letter: str, log) -> tuple | None:
    """The next straight line of the section's length that stops at both
    ends (linefind.window_lines), as a trace (plate, points, method,
    evidence), or None where none is left. The best `linefind.TRIED` of
    them over the map plates are found once a section, and offered to the
    ground one after another (`_try_next_window`): a line known by its
    length alone, kept only where the ground says so (WEAK_LINES).

    Not for a section whose drawing marks bends (BEND IN SECTION): its line
    is not straight, and a straight line of its length from its first
    letter passed the ground and the letter read as I-2683's B (2026-12-17)."""
    if s.get("bends") or s.get("bends_tried"):
        return None
    if "_windows" not in s:
        got = []
        for cand in printed:
            if _no_map(cand):
                continue
            for w in linefind.window_lines(cand.page, Lp_of(cand), printed_frames(found, cand), n=linefind.TRIED):
                got.append((w["score"], cand, w))
        got.sort(key=lambda g: -g[0])
        s["_windows"] = [(cand, w) for _, cand, w in got[:linefind.TRIED]]
        s["window_lines"] = []
        if s["_windows"]:
            scores = ", ".join(f"{w['score']:.2f}" for _, w in s["_windows"])
            log(f"  {letter}: {len(s['_windows'])} straight line(s) of its length that stop at both ends, "
                f"to be tried against the ground (scores {scores})")
    s["_windows"] = [(c, w) for c, w in s["_windows"] if id(c) not in barred]
    if not s["_windows"]:
        return None
    cand, w = s["_windows"].pop(0)
    k = len(s["window_lines"]) + 1
    s["window_lines"].append({"plate": cand.name, "points": [[round(x, 1), round(y, 1)] for x, y in w["ends"]],
                              "score": w["score"], "cover": w["cover"]})
    log(f"  {letter}: line {k} of its length that stops at both ends, on {cand.name} "
        f"(score {w['score']:.2f}, {w['cover']:.2f} on ink)")
    return cand, [list(e) for e in w["ends"]], "line_window", {
        "score": w["score"], "cover": w["cover"], "tried": k, "length_vs_section": round(w["length_pt"] / Lp_of(cand), 3),
        "ends": [[round(x, 1), round(y, 1)] for x, y in w["ends"]]}


WINDOW_LETTER_HALF_IN = 0.6   # the square read close up round each end of a window line, this far either side
WINDOW_LETTER_OFF_IN = 0.35   # a letter this near the line, across it (vtrace.CLOSE_OFF_IN) ...
WINDOW_LETTER_ALONG_IN = (-0.6, 0.9)   # ... and from this far inside its end to this far past it


def _window_lettered(pl: "Plate", ev: dict, letter: str, partner: str | None, both: bool = False) -> bool:
    """Whether the section's letter (or its partner on a map lettered in
    pairs) is read close up at either end of a window line the ground has
    accepted (vtrace.letters_close, the vision model asked openly what
    single letters it sees). Each end is read twice, as it is and turned so
    that the line runs level, with a prompt that says a letter may be small,
    italic or turned (vtrace.CLOSE_TURNED_PROMPT): Bulletin 804's E and F
    are printed along their line, and one reading as it is read neither
    (2026-12-17). The letters read at each end, either way, go into the
    evidence (`letters_at_ends`).

    The ground alone lets wrong lines in: in the trial of 2026-12-17 a
    township line on flat ground in Wyoming passed as PP 495-C's G (r 0.93
    on 400 m of relief over 60 km), and a straight line from B to a point
    on no line as I-2683's bent B. Lines found by length alone have no word
    on them; a letter at an end is one. Lines the ground itself points out
    want `both`: of 83 wrong ones that fit it and lie on ink, 9 had the
    letter at one end and none at both, where 20 of 35 right ones had it
    (2026-12-23)."""
    from .vtrace import CLOSE_TURNED_PROMPT, letters_close

    want = {letter} | ({partner} if partner else set())
    a, b = (np.asarray(e, float) for e in ev["ends"])
    L = float(np.hypot(*(b - a)))
    u = (b - a) / max(L, 1e-9)
    th = math.degrees(math.atan2(u[1], u[0]))
    seen = []
    for end, sign in ((a, -1.0), (b, 1.0)):
        got = []
        for level, tag in ((None, "window letters"), (th, "window letters level")):
            for lb in letters_close(pl.page, (float(end[0]), float(end[1])), WINDOW_LETTER_HALF_IN,
                                    prompt=CLOSE_TURNED_PROMPT, tag=tag, level_deg=level):
                v = np.array([lb["x"], lb["y"]]) - end
                off, along = abs(float(u[0] * v[1] - u[1] * v[0])), sign * float(u @ v)
                read = lb["letter"] + ("′" if lb["prime"] else "")
                if off <= WINDOW_LETTER_OFF_IN * IN and read not in got and \
                        WINDOW_LETTER_ALONG_IN[0] * IN <= along <= WINDOW_LETTER_ALONG_IN[1] * IN:
                    got.append(read)
        seen.append(got)
        if both and not any(t.rstrip("′") in want for t in got):
            break
    ev["letters_at_ends"] = seen + [[]] * (2 - len(seen))
    there = [any(t.rstrip("′") in want for t in end) for end in ev["letters_at_ends"]]
    return all(there) if both else any(there)


def _try_next_window(s: dict, tmethod: str, why: str, metrics: dict | None) -> bool:
    """After a line was turned down: whether a straight line of its length
    that stops at both ends is still to be tried (`_window_line`). The
    reasons each line was turned down are kept for the record."""
    s.setdefault("_whys", []).append(why)
    if tmethod.startswith("line_window") and s.get("window_lines") and metrics:
        s["window_lines"][-1]["fit_r"] = round(float(metrics["corr_at_best_offset"]), 3)
    if not linefind.ON or s.get("bends") or s.get("bends_tried"):
        return False
    if "_windows" in s and not s["_windows"]:
        return False
    s["_windows_only"] = True
    return True


def _record_untraced(conn: sqlite3.Connection, ngmdb_id: int, m, pl: "Plate", s: dict, why: str | None = None,
                     unplaced: list | None = None) -> None:
    """Keep a section whose line we couldn't place, so review can place it by
    hand. `why` is the reason, for the record; `unplaced`, the lines found on
    plates with no map face round them (plate, points, method), where they
    were found and what found them."""
    s.pop("_fills", None)
    out_dir = OUT_DIR / str(ngmdb_id) / pl.sha[:16]
    out_dir.mkdir(parents=True, exist_ok=True)
    rec_path = out_dir / f"{s['label']}.json"
    rec_path.write_text(json.dumps({
        "ngmdb_id": ngmdb_id, "sheet_sha256": pl.sha, "sheet_member": pl.member,
        "map": {"title": m["title"], "series": m["series"], "year": m["year"], "scale": m["scale"]},
        "label": s["label"], "page": pl.number, "plate": pl.prof | {"ocr": pl.ocr, "rotation": pl.rotation},
        "software": software_version(),
        "section": s, "qa": {"status": "needs_trace"} | ({"reasons": [why]} if why else {}),
    } | ({"unplaced_lines": unplaced} if unplaced else {}), indent=1))
    conn.execute(
        """INSERT OR REPLACE INTO sections
           (ngmdb_id, sha256, label, page, record_path, status, rmse_ft, corr, updated_at)
           VALUES (?,?,?,?,?,?,NULL,NULL, datetime('now'))""",
        (ngmdb_id, pl.sha, s["label"], pl.number, str(rec_path), "needs_trace"),
    )
    conn.commit()


OWN_LINES_LEAST = 3         # sections on lines of their own length that must agree to move a map which those laid along part of theirs do not
HEIGHTS_DOUBLED_R = 0.9     # a strip is taken for one drawn with its heights doubled where its shape is the ground's by this
AS_LONG = 0.8       # a strip's own reading that another is held against covers this much of the other's length


def _folio_strips(c, ngmdb_id: int, m, pl: "Plate", bounds: dict, n_samples: int, log,
                  fixes: list | None = None, ruled: tuple | None = None, pool: list | None = None, shift: dict | None = None):
    """A folio structure-section sheet: every strip is a section with its own
    line. Each as it is placed, for `_named_strip`.

    `ruled`: the sheet's sections and frame where they are ruled drawings in
    the map's frame and not strips on a map (`folio.find_ruled_sections`).
    `pool`: where its strips as they lie are put, if they don't say themselves
    that it lies off; `shift`: that it does, by all the folio's sheets (`_folio_together`)."""
    if ruled:
        strips, corners = ruled
        face = _with_size_check({"method": "ruled_frame", "source": "the section sheet's own neatline",
                                 "corners_pt": corners}, bounds, m["scale"])
        log(f"{pl.name}: folio structure sheet, {len(strips)} ruled section(s), base at "
            f"{strips[0]['datum_ft']:,.0f} ft")
    else:
        face = _face(pl, bounds, m["scale"], exclude=[])
        # the coordinates printed at the sheet's corners against it, over the whole of it
        r = pl.page.rect
        whole = [face["corners_pt"][k] for k in ("tl", "br", "tr", "bl")] if face else [[r.x0, r.y0], [r.x1, r.y1]]
        face = _by_coordinates(pl, face, whole, bounds, m["scale"], log, hold=False)
        if not face:
            log(f"{pl.name}: folio structure sheet, but no map face found")
            return
        strips = find_strips(pl.page, own_quadrangle(face, bounds, m["scale"]), m["scale"])
        tried = sum(1 for x in strips if x["sea_level_from"] in ("sheet_depth_tried", "sheet_level_tried", "datum_label"))
        log(f"{pl.name}: folio structure sheet, {len({x['group'] for x in strips})} strip(s)"
            + (f", {tried} reading(s) with sea level elsewhere tried" if tried else ""))
    to_ll = PageToLonLat(face["corners_pt"], bounds, face.get("corners_lonlat"))
    def evaluate(s: dict) -> tuple:
        # a ruled section's line on the map is not the rule it is drawn under
        p0, p1 = (np.array(q) for q in s.get("line_pt") or s["trace_pt"])
        t = np.linspace(0.0, 1.0, n_samples)
        px, py = p0[0] + t * (p1[0] - p0[0]), p0[1] + t * (p1[1] - p0[1])
        lon_src, lat_src = to_ll(px, py)
        lon, lat, xform = to_nad83(lon_src, lat_src, 4267)
        # a reviewer's corrections to this strip (review.py)
        fix = review.corrections(review.find(fixes or [], ngmdb_id, pl.sha, pl.number,
                                             review.place(s | {"surface_method": "folio_strip"}), None, pl.member))
        if fix.get("line_lonlat"):
            lon, lat = review.along(fix["line_lonlat"], t)
            xform = None
        dist_m = _cumdist_m(lon, lat)
        length_m = float(dist_m[-1])
        dem_ft = sample_ft(c, lon, lat)
        sec_ft = np.interp(t, np.array(s["profile_t"]), np.array(s["profile_ft"]))
        sec_ft = sec_ft * fix.get("vertical_scale", 1.0) + fix.get("shift_ft", 0.0)
        metrics = compare(t, sec_ft, dem_ft, length_m)
        if s.get("height_scale"):
            metrics["vertical_exaggeration"] = m["scale"] / s["height_scale"]
        return s, lon, lat, xform, dist_m, length_m, dem_ft, sec_ft, metrics, verdict(metrics, m["scale"])
    evaluated = [evaluate(s) for s in strips]

    # Keep the best reading of each strip (see find_strips: one strip can be read twice).
    weight = {"qa_pass": 1.0, "qa_review": 0.6, "qa_fail": 0.0}
    best: dict[int, tuple] = {}
    # A reading with its sea level elsewhere (folio._other_readings) counts
    # only where it fits clearly better than the strip as read: under half
    # its error. Port Orford S4 went from 2,756 ft to 400, Butte S3 from 5,340
    # to 33; a second chance at the search alone made Folio 24 S5 a pass
    # at 615 ft against 625.
    other = ("sheet_depth_tried", "sheet_level_tried", "datum_label", "base_tried")
    # (As read over as much of its length: a piece of a strip fits by chance
    # what the whole does not, and Folio 70 S2, 14 in long, kept a sea level
    # 1,440 ft off its lettered one for a piece of 1.7 in.)
    own = [e for e in evaluated if e[0].get("sea_level_from") not in other and not e[0].get("side_tried")]

    def own_rmse(e: tuple) -> float:
        return min((o[8]["rmse_at_best_offset_ft"] for o in own if o[0]["group"] == e[0]["group"] and o[5] >= AS_LONG * e[5]), default=np.inf)
    # Sea level at the drawing's base (folio._other_readings) has nothing
    # printed for it, so it counts only where it also puts the drawing on
    # the ground, its constant offset within 1 mm of map: it put Philipsburg
    # S1 and the Little Belt Mountains' S8 1,700 and 1,800 ft off, clearly
    # better than as read and as wrong; the strips it mends sit 45 to 377 ft
    # off at 1:125,000 and 354 at 1:250,000.
    floor_ft = _limits(m["scale"])[2]
    # So does a strip read from its other side (folio.find_strips, where the
    # first reading is upside down), and one with its sea level at the depth
    # lettered on the sheet's others, which must put it on the ground too.
    evaluated = [e for e in evaluated if (e[0].get("sea_level_from") not in other and not e[0].get("side_tried"))
                 or (e[8]["rmse_at_best_offset_ft"] < 0.5 * own_rmse(e) and
                     (e[0]["sea_level_from"] not in ("base_tried", "sheet_level_tried") or abs(e[8]["bias_at_best_offset_ft"]) <= floor_ft))]
    for e in evaluated:
        g = e[0]["group"]
        # A crossing strip can split one strip's sky band into partial readings.
        # Keep the reading with the most usable length: a passing piece doesn't
        # beat a full-length reading that only needs review. Fails go last.
        # Readings of one length (a strip with its sea level elsewhere,
        # folio._other_readings) go by how well they fit.
        # One the vision model sees to be no strip, or upside down, goes behind
        # every other (Folio 225 lost a strip to its longer reading so).
        def key(e):
            return (not no_strip(e[0], e[9], e[8]["corr_at_best_offset"]), weight[e[9]] > 0, weight[e[9]] * e[5], e[5],
                    -e[8]["rmse_at_best_offset_ft"])
        if g not in best or key(e) > key(best[g]):
            best[g] = e
    # A strip that fails all the same has its land surface read again by the vision model, its heights counted from
    # each level lettered along it: one drawn in patterns has no body to stop the scan (Folios 194, 199 and 207).
    # It takes the other's place where the ground says so as it does for a sea level elsewhere, and puts it on the ground.
    if not ruled and SEE_AGAIN and drawing.available():
        found: dict[int, list] = {}
        for g in [g for g in best if best[g][9] == "qa_fail"]:
            again = [evaluate(s) for s in folio.read_again(pl.page, [e[0] for e in own if e[0]["group"] == g], strips, m["scale"])]
            found[g] = [e for e in again if e[9] != "qa_fail" and abs(e[8]["bias_at_best_offset_ft"]) <= floor_ft and
                        e[8]["rmse_at_best_offset_ft"] < 0.5 * best[g][8]["rmse_at_best_offset_ft"] and
                        e[8]["corr_at_best_offset"] >= (HEIGHTS_DOUBLED_R if e[0].get("height_scale") else folio.NO_STRIP_R)]
        # heights drawn doubled are the sheet's: two strips at least must say so, and more than say they are true
        doubled = {g for g, es in found.items() if es and min(es, key=lambda e: e[8]["rmse_at_best_offset_ft"])[0].get("height_scale")}
        doubled = doubled if len(doubled) >= 2 and len(doubled) > sum(1 for g, es in found.items() if es and g not in doubled) else set()
        for g, again in found.items():
            again = [e for e in again if bool(e[0].get("height_scale")) == bool(doubled)]
            if again:
                had, best[g] = best[g], min(again, key=lambda e: e[8]["rmse_at_best_offset_ft"])
                log(f"  a strip of {best[g][5] / 1000:.1f} km: its drawing read again by the vision model, on {best[g][0]['datum_ft']:,.0f} ft"
                    f"{', its heights drawn doubled' if doubled else ''} "
                    f"(RMSE {had[8]['rmse_at_best_offset_ft']:.0f} ft to {best[g][8]['rmse_at_best_offset_ft']:.0f})")
    # One that still fails is read once more from its cut edge to a set depth, its levels read there: between the ends of
    # its whole strip where those were read off the sheet by eye (sources/line_ends.json), for its first reading had a
    # piece of it, or its lower edge; else along its own line. Where another reading of that whole strip is no fail, the
    # piece is only a piece, and is not kept. It is taken by the same rule, or where it is much longer and lies nearer.
    pieces: set[int] = set()
    known = [e["course_pt"] or e["ends_pt"] for (sha, _), e in lineends.of_map(ngmdb_id).items() if pl.sha.startswith(sha)]
    if not ruled and SEE_AGAIN and drawing.available():
        doubled = any(e[0].get("height_scale") for e in best.values())
        for g in [g for g in best if best[g][9] == "qa_fail"]:
            ends = folio.given_ends(best[g][0], known)
            if ends and any(best[h][9] != "qa_fail" and folio.on_line(best[h][0], ends) for h in best if h != g):
                log(f"  a strip of {best[g][5] / 1000:.1f} km that fails is a piece of one read better: dropped")
                pieces.add(g)
                continue
            again = [evaluate(s) for s in folio.read_again(
                pl.page, [folio.between_ends(pl.page, best[g][0], ends or best[g][0]["trace_pt"])], strips, m["scale"])]
            had = best[g][8]["rmse_at_best_offset_ft"]
            again = [e for e in again if e[9] != "qa_fail" and bool(e[0].get("height_scale")) == doubled and
                     abs(e[8]["bias_at_best_offset_ft"]) <= floor_ft and e[8]["corr_at_best_offset"] >= folio.NO_STRIP_R and
                     (e[8]["rmse_at_best_offset_ft"] < 0.5 * had or
                      e[9] == "qa_pass" and e[8]["corr_at_best_offset"] >= HEIGHTS_DOUBLED_R or e[5] >= 1.5 * best[g][5] and e[8]["rmse_at_best_offset_ft"] < had)]
            if again:
                best[g] = min(again, key=lambda e: e[8]["rmse_at_best_offset_ft"])
                log(f"  a strip of {best[g][5] / 1000:.1f} km: read again {'between its ends as read by eye' if ends else 'to a set depth'}, on {best[g][0]['datum_ft']:,.0f} ft "
                    f"(RMSE {had:.0f} ft to {best[g][8]['rmse_at_best_offset_ft']:.0f})")
    # One strip read twice, from its two edges: the better reading.
    if not ruled:
        kept: list[int] = []
        for g in sorted(best, key=lambda g: key(best[g]), reverse=True):
            (kept.append(g) if not any(beside(best[g][0], best[h][0]) for h in kept) else
             log(f"  a strip read again beside its own line ({best[g][5] / 1000:.1f} km of it): dropped"))
        # nor is a strip that fails with its line inside the drawing of one that doesn't: a piece of that one, read from under its sky
        inside = [g for g in kept if best[g][9] == "qa_fail" and any(
            best[h][9] != "qa_fail" and (at := folio.strip_place(best[h][0], *np.mean(best[g][0]["trace_pt"], axis=0))) and at[1] > 0.1
            for h in kept if h != g)]
        if inside:
            log(f"  {len(inside)} piece(s) of a strip read inside another's drawing: dropped")
        best = {g: best[g] for g in kept if g not in inside}
    # The strips as they are kept: what is lettered on their surfaces taken off, and the sheet moved where they agree on it.
    def tidied(e: tuple) -> tuple:
        s, lon, lat, xform, dist_m, length_m, dem_ft, sec_ft, metrics, status = e
        fix = review.corrections(review.find(fixes or [], ngmdb_id, pl.sha, pl.number,
                                             review.place(s | {"surface_method": "folio_strip"}), None, pl.member))
        t = np.linspace(0.0, 1.0, n_samples)
        got = _tidied(t, sec_ft, dem_ft, length_m, False, metrics, m["scale"], 1.0) \
            if status != "qa_fail" and not (fix.get("line_lonlat") or fix.get("vertical_scale") or fix.get("shift_ft")) else None
        if not got:
            return e
        log(f"  a strip of {length_m / 1000:.1f} km: {got[2]['what']} taken off the surface read, {got[2]['share']:.0%} of it "
            f"(RMSE {metrics['rmse_at_best_offset_ft']:.0f} ft to {got[1]['rmse_at_best_offset_ft']:.0f})")
        s["_profile_shown"] = s["profile_ft"]
        s["profile_ft"] = (np.array(s["profile_ft"], float) + np.interp(
            s["profile_t"], t, np.interp(t, t[np.isfinite(got[0])], got[0][np.isfinite(got[0])]) - np.nan_to_num(sec_ft)
            if np.isnan(got[0]).any() and not np.isnan(sec_ft).any() else np.nan_to_num(got[0] - sec_ft))).tolist()
        s["surface_tidied"] = got[2]
        return (*e[:7], got[0], got[1], verdict(got[1], m["scale"]))
    best = {g: tidied(e) for g, e in best.items()}
    order = [g for g in sorted(best) if g not in pieces and not no_strip(best[g][0], best[g][9], best[g][8]["corr_at_best_offset"])]
    own_lines = [g for g in order if best[g][3] is not None]        # (not one whose line a reviewer drew)
    moved = _moved_sheet(c, pl.name, [(f"S{sorted(best).index(g) + 1}", {
        "lon": best[g][1], "lat": best[g][2], "feet": best[g][7], "scale": m["scale"]}) for g in own_lines], face, bounds, 4267, "folio", log, shift)
    if not moved and pool is not None:
        pool += [(pl, f"S{sorted(best).index(g) + 1}", {"lon": best[g][1], "lat": best[g][2], "feet": best[g][7], "scale": m["scale"]}) for g in own_lines]
    if moved:
        by = moved["moved_by_sections"]
        for g in own_lines:
            s, lon, lat, xform, dist_m, length_m, dem_ft, sec_ft, metrics, status = best[g]
            lon = lon + by["east_m"] / (dem.M_PER_DEG * np.cos(np.radians(lat)))
            lat = lat + by["north_m"] / dem.M_PER_DEG
            at = sample_ft(c, lon, lat)
            there = compare(np.linspace(0.0, 1.0, n_samples), sec_ft, at, length_m)
            best[g] = (s | {"_sheet": moved}, lon, lat, xform, dist_m, length_m, at, sec_ft, there, verdict(there, m["scale"]))
    readings = {g: sum(1 for e in evaluated if e[0]["group"] == g) for g in best}
    for i, g in enumerate(sorted(best), start=1):
        s, lon, lat, xform, dist_m, length_m, dem_ft, sec_ft, metrics, status = best[g]
        if g in pieces:
            continue                                            # (nor do they lose them by this)
        if why := no_strip(s, status, metrics["corr_at_best_offset"]):
            log(f"  S{i}: {why}, not a section; dropped")       # the others keep their numbers
            continue
        s["readings"] = readings[g]
        if s.get("height_scale"):
            metrics = metrics | {"vertical_exaggeration": m["scale"] / s["height_scale"]}
        t = np.linspace(0.0, 1.0, n_samples)
        allow = allowed(metrics, m["scale"], level=_but_for_a_constant(t, sec_ft, dem_ft, length_m, metrics))
        if allow:
            log(f"  S{i}: passes all the same: {allow['note']}")
            metrics, status = metrics | {"allowed": allow}, "qa_pass"
        yield {"pl": pl, "s": s, "label": s.get("letter") or f"S{i}", "face": s.pop("_sheet", face), "ruled": bool(ruled), "transform": xform,
               "ends_lonlat": [[round(float(a), 6), round(float(b), 6)] for a, b in zip(lon[[0, -1]], lat[[0, -1]])],
               "length_m": length_m, "dist_m": dist_m, "dem_ft": dem_ft, "sec_ft": sec_ft, "metrics": metrics, "status": status,
               "ground": ground_of(c, lon, lat)}


def _folio_together(c: httpx.Client, pool: list[tuple], bounds: dict, log) -> dict | None:
    """The shift the strips of a folio's sheets agree on together, where no sheet's own said it
    (`ground.shared_shift`), or None: maps of one survey, on one base. The Nevada City folio's three
    sheets, two to five strips each, lie 240 m off: five of the seven strips that tell say so and none against."""
    if len({id(pl) for pl, *_ in pool}) < 2:
        return None
    face = {"corners_lonlat": {"tl": (bounds["west"], bounds["north"])}}
    got = _moved_sheet(c, "the folio's sheets together", [(f"{pl.name.split('_')[0]} {k}", g) for pl, k, g in pool], face, bounds, 4267, "folio", log)
    if not got:
        return None
    by = got["moved_by_sections"]
    return {"east_m": by["east_m"], "south_m": -by["north_m"], "agree": by["sections"], "against": by["against"], "known": None, "of": by["of"]}


def _named_strip(conn: sqlite3.Connection, ngmdb_id: int, m, bounds: dict, snap: float, p: dict, legend: list[dict],
                 faults_on_legend: bool, fixes: list | None, log) -> dict:
    """The record of a folio's strip placed on the ground (`_folio_strips`)."""
    pl, s, label, face, length_m = (p[k] for k in ("pl", "s", "label", "face", "length_m"))
    dist_m, dem_ft, sec_ft, metrics, status = (p[k] for k in ("dist_m", "dem_ft", "sec_ft", "metrics", "status"))
    fix = review.corrections(review.find(fixes or [], ngmdb_id, pl.sha, pl.number,
                                         review.place(s | {"surface_method": "folio_strip"}), None, pl.member))
    out_dir = OUT_DIR / str(ngmdb_id) / pl.sha[:16]
    out_dir.mkdir(parents=True, exist_ok=True)
    known = {e["symbol"] for e in legend}

    def canon(text: str) -> str | None:
        t = text.strip()
        if t in known:
            return t
        sym = canonical_symbol(t, known, strict=bool(known))
        if sym or known:
            return sym
        # no legend: anything symbol-shaped, including the Archean AR ligature
        return t if re.fullmatch(r"(AR|[A-ZꞒ])[a-z]{0,4}", t) else None

    vs, shift = fix.get("vertical_scale", 1.0), fix.get("shift_ft", 0.0)
    if fix:
        log(f"  {label}: corrected by a reviewer (" + ", ".join(
            ([f"line of {len(fix['line_lonlat'])} points"] if fix.get("line_lonlat") else []) +
            ([f"heights ×{vs:g}, {shift:+.0f} ft"] if (vs, shift) != (1.0, 0.0) else []) +
            ([f"{len(fix['names'])} name(s)"] if fix.get("names") else [])) + ")")
    heights = s.get("height_scale") or m["scale"]       # what a strip's heights are drawn at: its map's, or twice that
    su = strip_units(pl.page, s, heights, length_m, known, canon, legend, trace=status != "qa_fail")
    s.pop("bodies", None)
    if su.get("traced"):
        su["attribution"], legend = _traced_names(su["regions"], su["traced"], su["attribution"], legend, s, label, log)
    su["attribution"] = unitorder.dropped(su["attribution"], [r["geom"] for r in su["regions"]],
                                          {e["symbol"]: e for e in reversed(legend)}, 1, unitorder.LEAST_IN / 12 * m["scale"],
                                          lambda said: log(f"  {label}: {said}"))
    names_applied = None
    if fix.get("names") and su["regions"]:
        su["attribution"], keep, names_applied = _reviewer_names(
            log, label, fix["names"], [r["geom"] for r in su["regions"]], su["attribution"], known,
            strip_ground(s, heights, length_m))
        su["regions"] = [su["regions"][k] for k in keep]
        su["attribution"], spread = review.spread_names([r.get("rgb") for r in su["regions"]],
                                                        su["attribution"], exact=False)
        if spread:
            log(f"  {label}: {spread} more polygon(s) named by the color of one a reviewer named")
    read_ft = list(s["profile_ft"])
    if (vs, shift) != (1.0, 0.0):
        # the strip's regions are in (meters along, feet): lift them with its surface
        for r in su["regions"]:
            r["geom"] = shapely_translate(shapely_scale(r["geom"], 1.0, vs, origin=(0, 0)), 0.0, shift)
        s["profile_ft"] = (np.array(s["profile_ft"]) * vs + shift).tolist()
    fills = [(r["geom"], r["rgb"]) for r in su["regions"]]
    polygons = _polygon_records(fills, su["attribution"], lambda x, y: (np.asarray(x), np.asarray(y)))
    if s.get("bodies"):
        legend = _with_listed([pl], [(r["geom"], a and a["symbol"]) for r, a in zip(su["regions"], su["attribution"])], legend, [], _LISTED.setdefault(
            (ngmdb_id, pl.sha, pl.number), {}), label, log)
    units_used = _units_used(su["attribution"], legend)
    map_match = mapmatch.strip(pl.page, s, read_ft, polygons, length_m, m["scale"])
    if map_match:
        log(f"  {label}: the map outside its line matches the strip best {map_match['best_offset_m']:+.0f} m along "
            f"(clearness {map_match['clearness']:.2f})")
    name_check = namecheck.check(polygons, legend)
    _log_name_check(log, label, name_check)
    # GeMS lines in isotropic meters; strips carry no stroke data, so shared
    # edges can't be told apart as contacts or faults.
    ft = 0.3048
    polys_m = [shapely_scale(r["geom"], 1.0, ft, origin=(0, 0)) for r in su["regions"]]
    surface_m = LineString(np.c_[np.array(s["profile_t"]) * length_m, np.array(s["profile_ft"]) * ft])
    faults = []
    if faults_on_legend and su["regions"]:
        dpi_v = 300
        mirror = is_mirrored(s["trace_pt"][0], s["trace_pt"][1], s["sealevel_pt"][0])
        img_v = rectify(pl.page, s, dpi_v, mirror=mirror)
        hv, wv = img_v.shape[:2]
        sea = _sea_row(s, hv)

        def to_m(x, y):
            t_ = x / (wv - 1)
            return ((1 - t_) if mirror else t_) * length_m, ((sea - y) / dpi_v * heights / 12.0 * vs + shift) * ft

        faults = vision_faults(img_v, dpi_v, to_m, vision_mod.READER, rock=(0, 0, wv, hv))   # a strip is cut to its drawing
        if faults:
            log(f"  {label}: {len(faults)} fault(s) by vision model")
    cf = contacts_and_faults(polys_m, surface_m, faults, 0.015 * m["scale"] * 0.0254, distinguished=False)
    line_recs = _line_records(cf, lambda x, y: (np.asarray(x), np.asarray(y) / ft))
    named = sum(1 for a in su["attribution"] if a and a["symbol"])
    log(f"  {label}: {len(fills)} region(s), {len(su['labels'])} label(s), {named} named")
    _plot(out_dir / f"{label}.png", f"{m['series']} strip {label}", pl, s, fills,
          lambda x, y: (np.asarray(x) / 1000.0, np.asarray(y)), dist_m / 1000.0, dem_ft, sec_ft, metrics)
    record = {
        "ngmdb_id": ngmdb_id, "sheet_sha256": pl.sha, "sheet_member": pl.member,
        "map": {"title": m["title"], "series": m["series"], "year": m["year"], "scale": m["scale"]},
        "label": label, "page": pl.number, "plate": pl.prof | {"ocr": pl.ocr, "rotation": pl.rotation},
        "bounds": bounds, "bounds_snap_deg": snap,
        "datum": {"epsg": 4269, "note": face["moved_by_sections"]["note"], "transform": p["transform"]} if face.get("moved_by_sections") else
        {"epsg": 4267, "note": "folio; assumed NAD27-equivalent", "transform": p["transform"]},
        "map_face": face | {"plate": pl.name},
        "section": {k: v for k, v in s.items() if k not in ("profile_t", "profile_ft", "_profile_shown")},
        "trace": {"plate": pl.name,
                  "method": ("folio_ruled" if p["ruled"] else "folio_strip") + ("+reviewer" if fix.get("line_lonlat") else "") +
                  ("+map_moved_by_dem" if face.get("moved_by_sections") and not fix.get("line_lonlat") else ""),
                  "score": None, "trace_pt": s["trace_pt"],
                  "lonlat_nad83": p["ends_lonlat"],
                  "length_m": length_m} | ({"line_lonlat_nad83": fix["line_lonlat"]} if fix.get("line_lonlat") else {}),
        "scales": {"section_length_vs_trace": 1.0, "vertical_exaggeration": m["scale"] / heights} |
                  ({"reviewer": {"line": bool(fix.get("line_lonlat")), "vertical_scale": vs, "shift_ft": shift}}
                   if fix else {}),
        "qa": metrics | {"status": status, "reasons": [] if metrics.get("allowed") else
                         reasons(metrics, metrics.get("limits_scale") or m["scale"])},
        "map_match": map_match,
        "name_check": name_check,
        "polygons": polygons,
        "contacts_and_faults": line_recs,
        "units": units_used,
        "legend": _legend_record(legend),
        "strip_labels": {"reader": su["label_reader"], "labels": su["labels"]},
        "ground": p["ground"],
        "software": software_version(),
        "profile": {"distance_m": dist_m.round(1).tolist(), "dem_ft": np.round(dem_ft, 1).tolist(),
                    "section_ft": [None if v != v else round(float(v), 1) for v in sec_ft]},
    }
    if names_applied:
        record["reviewer_names"] = names_applied
    if fix.get("shapes"):     # not on folio strips yet (SPEC.md §10.5)
        log(f"  {label}: a reviewer's line edits are not made on folio strips yet")
        record["reviewer_shapes"] = {"ops": fix["shapes"], "missed": list(range(len(fix["shapes"])))}
    status = _graded(log, label, record, fixes)
    rec_path = out_dir / f"{label}.json"
    rec_path.write_text(json.dumps(record, indent=1))
    conn.execute(
        """INSERT OR REPLACE INTO sections
           (ngmdb_id, sha256, label, page, record_path, status, rmse_ft, corr, updated_at)
           VALUES (?,?,?,?,?,?,?,?, datetime('now'))""",
        (ngmdb_id, pl.sha, label, pl.number, str(rec_path), status, metrics["rmse_ft"], metrics["corr"]),
    )
    conn.commit()
    return record


def _graded(log, label: str, record: dict, fixes: list | None) -> str:
    """The section's status: its 3DEP verdict (`qa.placement`) with its
    geology's grade (`geology.grade`, with a reviewer's word on it)."""
    record["qa"]["placement"] = record["qa"]["status"]
    record["qa"]["placement_reasons"] = record["qa"]["reasons"]
    standing = review.geology_standing(review.find_for(fixes or [], record), record)
    status = geology.regrade(record, standing)
    g = record["qa"]["geology"]
    log(f"  {label}: geology {g['status']}, {100 * g['named_share']:.0f}% named"
        + (f" ({'; '.join(g['reasons'])})" if g["reasons"] else "")
        + (f"; placement {record['qa']['placement'][3:]}, so {status[3:]}" if status != record["qa"]["placement"] else ""))
    return status


def _log_name_check(log, label: str, nc: dict | None) -> None:
    if not nc:
        return
    said = []
    if nc.get("contradicted_share"):
        said.append(f"{100 * nc['contradicted_share']:.0f}% of its named area is in another unit's legend color")
    mp = nc.get("map")
    if mp and mp.get("spoken"):
        said.append(f"the map speaks for {100 * mp['spoken']:.0f}% of its named surface and agrees on "
                    f"{100 * mp['agree']:.0f}% of that")
    if said:
        log(f"  {label}: names: " + "; ".join(said))


def _units_used(attribution: list, legend: list[dict]) -> dict[str, dict]:
    """The legend entries of the symbols a section's polygons carry (bare symbols
    for ones the legend lacks)."""
    by_symbol = {e["symbol"]: e for e in legend}
    order = {e["symbol"]: i for i, e in enumerate(legend)}   # legend order, as read
    used: dict[str, dict] = {}
    for a in attribution:
        if a and a["symbol"] in by_symbol:
            e = by_symbol[a["symbol"]]
            used[a["symbol"]] = {k: e.get(k) for k in ("symbol", "name", "age", "description", "fill")} | \
                {"legend_index": order[a["symbol"]], "legend_source": e.get("source")} | \
                {k: e[k] for k in ("age_unlike",) if k in e}
        elif a and a["symbol"]:
            used.setdefault(a["symbol"], {"symbol": a["symbol"], "name": None, "age": None,
                                          "description": None, "fill": None, "legend_index": None,
                                          "legend_source": None})
    return used


def _legend_record(*legends: list[dict]) -> list[dict]:
    """The whole legend a section's polygons were named from, in the order
    read (the first of two entries for one symbol): what a reviewer picks a
    polygon's unit from."""
    out, seen = [], set()
    for e in (e for legend in legends for e in legend or []):
        if e.get("symbol") and e["symbol"] not in seen:
            seen.add(e["symbol"])
            out.append({k: e.get(k) for k in ("symbol", "name", "age", "description", "fill", "source")}
                       | {k: e[k] for k in ("read_as", "read", "age_unlike") if k in e})
    return out


POINT_OFF_IN = 0.25      # how far a traced bed may lie from where it is printed, and a reviewer's point in it still be its


def _names_in_their_beds(geoms: list, attribution: list, names: list[dict], where) -> list[dict]:
    """A reviewer's points, moved into the traced beds they are of. A
    point names the polygon under it, and the reviewer set it on the drawing: where a thin
    bed was traced a little off its place, the point falls in the thick one
    beside it (Bulletin 1042-A B: Ppr and Pps went to the Dinwoody and the
    Wells). Where the body under a point carries another unit's symbol, read off
    the drawing, and one of the point's own unit lies close by, the
    point is that one's, which has its name. On framed sections, whose points are in inches of the page."""
    from .units import keyboard

    if where is not None or not any((a or {}).get("how") == "traced_label" for a in attribution):
        return names
    out = []
    for n in names:
        pt = Point(*map(float, n["at"]))
        under = [k for k, g in enumerate(geoms) if g.contains(pt)]
        k = min(under, key=lambda k: geoms[k].area, default=None)
        a = attribution[k] if k is not None else None
        own = n.get("symbol") and [j for j, b in enumerate(attribution) if b and b.get("symbol") and
                                   keyboard(b["symbol"]) == keyboard(n["symbol"]) and geoms[j].distance(pt) < POINT_OFF_IN * IN]
        if a and a.get("how") == "traced_label" and own and k not in own:
            j = min(own, key=lambda j: geoms[j].distance(pt))
            at = geoms[j].representative_point()
            n = n | {"at": [round(at.x, 1), round(at.y, 1)]}
        out.append(n)
    return out


def _reviewer_names(log, label: str, names: list[dict], geoms: list, attribution: list, known: set[str],
                    where=None):
    """A reviewer's names put on the polygons (review.name_polygons): the
    attribution, which polygons to keep, and what to say of it in the record.
    A symbol typed as a keyboard gives it takes the legend's spelling
    (units.typed_symbol), or for a unit the legend lacks the map's way of
    printing its ages (units.printed_symbol: pCb as pꞒb), unless the
    reviewer kept it as typed."""
    spelt = {}
    for n in names:
        sym = n.get("symbol")
        if sym and not n.get("as_typed") and sym not in known and \
                (to := typed_symbol(sym, known) or printed_symbol(sym, known)) != sym:
            spelt[sym] = to
    if spelt:
        log(f"  {label}: reviewer's symbols in the legend's spelling: "
            + ", ".join(f"{a} as {b}" for a, b in sorted(spelt.items())))
    given = [n | {"symbol": spelt[n["symbol"]]} if n.get("symbol") in spelt else n for n in names]
    given = _names_in_their_beds(geoms, attribution, given, where)
    attribution, drop, missed = review.name_polygons(geoms, attribution, given, where)
    keep = [k for k in range(len(geoms)) if k not in set(drop)]
    log(f"  {label}: {len(names) - len(missed)} of {len(names)} reviewer's name(s) put on a polygon"
        + (f", {len(drop)} struck as not rock" if drop else "")
        + (f"; {len(missed)} fell in no polygon" if missed else ""))
    return [attribution[k] for k in keep], keep, {"points": names, "missed": missed} | (
        {"spelt": spelt} if spelt else {})


LABEL_BESIDE_IN = 0.5       # how far from its bed a label printed in the next one may be


def _traced_names(regs: list[dict], units: list[dict], labelled: list, legend: list[dict], sec: dict, letter: str, log,
                  points: list | None = None) -> tuple[list, list[dict]]:
    """The names of a section's traced bodies (bodies.py) and its legend with
    the units it names in words added. A body takes the name the model gives
    it where it is sure (`bodies.is_sure`) or its tint bears the name out
    (`bodies.by_tint`), else the label our own reading puts well inside it (`labelled`), else none. `points` are the labels read on the
    section (Point, symbol): those of other units inside a body are kept with it for the
    geology's grade, as label_regions does."""
    from .regions import _printed_inside

    legend, given = list(legend), {}
    for text in dict.fromkeys(u["unit"] for u in units if u["unit"]):
        sym = bodies.symbol_of(text, legend)
        how = None
        if sym is None and bodies.in_words(text):
            e = unit_in_words(text, None, legend, vision_mod.READER)
            if not any(e is x for x in legend):
                legend.append(e)
            sym, how = e["symbol"], "printed_name"
        given[text] = (sym, how)
    borne_out = bodies.by_tint(regs, [given.get(u["unit"], (None, None))[0] for u in units], units)
    out = []
    for i, (u, own) in enumerate(zip(units, labelled)):
        sym, how = given.get(u["unit"], (None, None))
        if sym and (bodies.is_sure(u) or i in borne_out):
            out.append({"symbol": sym, "how": how or ("traced_label" if u["how"] == "label" else "traced_look")})
        elif own and own.get("symbol") and own.get("how") == "label" and own.get("inside"):
            out.append({"symbol": own["symbol"], "how": "label", "inside": True})
        else:
            out.append({"symbol": None, "how": "unmatched"})
    owners: dict[int, list] = {}
    for pt, sym in points or []:
        # a thin bed's label is printed beside it, in the thick one: the bed is traced, and the label is its own
        if any(o["symbol"] == sym and r["geom"].distance(pt) < LABEL_BESIDE_IN * IN for r, o in zip(regs, out)):
            here = min((i for i, r in enumerate(regs) if r["geom"].contains(pt)), key=lambda i: regs[i]["geom"].area, default=None)
            if here is None or out[here]["symbol"] != sym:
                continue
        inside = [i for i, r in enumerate(regs) if r["geom"].contains(pt)]
        if inside:
            owners.setdefault(min(inside, key=lambda i: regs[i]["geom"].area), []).append((pt, sym))
    for i, hits in owners.items():
        others = _printed_inside([h for h in hits if h[1] != out[i]["symbol"]]) if out[i]["symbol"] else {}
        if others:
            out[i] |= {"other_labels": others, "own_labels": sum(_printed_inside([h for h in hits if h[1] == out[i]["symbol"]]).values())}
    if any(a["how"] == "printed_name" for a in out):
        sec["name_reader"] = f"vision:{vision_mod.READER}"
    sec["bodies"] = {"reader": f"vision:{vision_mod.READER}", "traced": len(regs),
                     "unsure": sum(1 for i, u in enumerate(units) if not bodies.is_sure(u) and i not in borne_out)}
    log(f"  {letter}: {len(regs)} bodies traced by {vision_mod.READER}, {sum(1 for a in out if a['symbol'])} named")
    used = {a["symbol"] for a in out}
    return out, [e for e in legend if not (e.get("source") or "").endswith("named in words on the section") or e["symbol"] in used]


_LISTED: dict = {}      # what a folio's structure sheet lists, by sheet: its strips are named one at a time
LISTED_MIN = 0.02        # share of a section in symbols its legend lacks from which the plates' lists of units are asked


def _with_listed(plates: list, polygons: list, legend: list[dict], own: list[dict], cache: dict, letter: str, log) -> list[dict]:
    """The legend with the units a section's polygons are named for and it
    lacks, where the map's plates list them (bodies.listed_units, read once a
    map). `polygons` are (shape, symbol)."""
    known = {e["symbol"] for e in [*legend, *own]}
    lacking: dict[str, float] = {}
    for g, sym in polygons:
        if sym and sym not in known:
            lacking[sym] = lacking.get(sym, 0.0) + g.area
    if sum(lacking.values()) < LISTED_MIN * sum(g.area for g, _ in polygons):
        return legend
    if "listed" not in cache:
        seen, pages = set(), []
        for p in plates:
            if not p.rotation and (p.sha, p.member, p.number) not in seen:
                seen.add((p.sha, p.member, p.number))
                pages.append(p.page)
        cache["listed"] = bodies.listed_units(pages)
        log(f"legend: {len(cache['listed'])} unit(s) on the plates' lists, read by {vision_mod.READER} for symbols the legend lacks")
    listed = cache["listed"]
    added = []
    for sym in sorted(lacking):
        s = bodies.symbol_of(sym, list(listed.values())) if listed else None
        if s in listed:
            added.append(listed[s] | {"symbol": sym, "source": listed[s]["source"] + "; asked for by a section's label"})
    log(f"  {letter}: {len(lacking)} symbol(s) the legend lacks; {len(added)} on the plates' lists"
        + (f" ({', '.join(e['symbol'] for e in added)})" if added else ""))
    return legend + added


def _names_seen(pl: "Plate", sec: dict, fills: list, attribution: list, own: list[dict], legend: list[dict], letter: str,
                log, as_filled: list, origin: list[int]) -> tuple[list, list, list[dict]]:
    """A vector section's fills and names with a vision model's reading of them
    (bodies.name_areas): where it is sure and says another unit, that is the
    polygon's name; what it is sure is no rock (a white shape under the drawing)
    is left out; and small polygons it was not asked about go with the large ones of
    their own fill where those all changed alike, and with the nearest of them where
    all changed and not alike: none is left with a name that every large one lost.

    It is asked about the plate's shapes as they are filled, `as_filled`, of which `fills` are those at `origin`: with the
    labels' boxes and the ink left out beforehand the pictures were others, and of 130 sections asked again so about ten
    had bodies named otherwise, right ones made wrong among them."""
    sec.pop("bodies", None)
    seen = bodies.of_fills(pl.page, sec, as_filled, own)
    if seen is None:
        return fills, attribution, legend
    seen = [seen[k] for k in origin]
    legend, new, drop = list(legend), list(attribution), set()
    said: dict[tuple, list] = {}       # by fill: what each large one was, is, and which it is
    changed = 0
    for i, (r, (_, rgb)) in enumerate(zip(seen, fills)):
        if r is None:
            continue
        was = (attribution[i] or {}).get("symbol")
        name = was
        if r["sure"] >= bodies.SURE_AREA:
            if not r["rock"]:
                drop.add(i)
                continue
            sym, how = bodies.symbol_of(r["unit"], own), None
            if sym is None and bodies.in_words(r["unit"]):
                e = unit_in_words(r["unit"], None, [*own, *legend], vision_mod.READER)
                if not any(e is x for x in [*own, *legend]):
                    legend.append(e)
                sym, how = e["symbol"], "printed_name"
            if sym and sym != was:
                name = sym
                new[i] = {"symbol": sym, "how": how or ("traced_label" if r["how"] in ("inside", "leader", "above") else "traced_look")}
                changed += 1
        said.setdefault(tuple(rgb or ()), []).append((was, name, i))
    for i, (r, (_, rgb)) in enumerate(zip(seen, fills)):
        pairs = said.get(tuple(rgb or ()))
        if r is None and pairs and i not in drop:
            was = (attribution[i] or {}).get("symbol")
            to = [(b, k) for a, b, k in pairs if a == was]
            if to and was not in {b for b, _ in to}:
                b = min(to, key=lambda t: fills[t[1]][0].distance(fills[i][0]))[0]
                if b:
                    new[i] = {"symbol": b, "how": "section_colour"}
    if any(a and a["how"] == "printed_name" for a in new):
        sec["name_reader"] = f"vision:{vision_mod.READER}"
    asked = sum(1 for r in seen if r)
    sec["bodies"] = {"reader": f"vision:{vision_mod.READER}", "named": asked, "changed": changed, "not_rock": len(drop)}
    log(f"  {letter}: {asked} of {len(fills)} polygon(s) named by {vision_mod.READER}: {changed} name(s) changed"
        + (f", {len(drop)} left out as no rock" if drop else ""))
    keep = [i for i in range(len(fills)) if i not in drop]
    return [fills[i] for i in keep], [new[i] for i in keep], legend


def _polygon_records(fills: list, attribution: list, to_m_ft) -> list[dict]:
    """Polygon records, exterior in (meters along the line, feet); `to_m_ft`
    maps the fills' coordinate arrays to those."""
    out = []
    for (geom, rgb), a in zip(fills, attribution):
        for poly in getattr(geom, "geoms", [geom]):
            if poly.geom_type != "Polygon":
                continue
            xs, ys = poly.exterior.xy
            d, z = to_m_ft(xs, ys)
            out.append({"fill_rgb": rgb,
                        "symbol": a["symbol"] if a else None,
                        "symbol_how": a["how"] if a else None,
                        "exterior": [[round(float(a_), 1), round(float(b), 1)] for a_, b in zip(d, z)]}
                       | ({k: a[k] for k in ("other_labels", "own_labels") if k in a} if a and a.get("other_labels") else {}))
    return out


def _named_and_undivided(regs: list[dict], attribution: list, legend: list[dict]) -> tuple[float, float]:
    """The shares of a section named (a symbol, with the legend's name or
    not) and in polygons that hold another unit's labels, as geology.shares
    measures them."""
    sh = geology.shares({"units": _units_used(attribution, legend),
                         "polygons": _polygon_records([(r["geom"], r["rgb"]) for r in regs], attribution,
                                                      lambda x, y: (np.asarray(x), np.asarray(y)))})
    return sh["named"] + sh["unlisted"], sh["undivided"]


def _line_records(lines: list[dict], to_m_ft) -> list[dict]:
    """GeMS line records, coordinates in (meters along the line, feet)."""
    out = []
    for ln in lines:
        g = ln["geom"].simplify(0.3, preserve_topology=False) if ln["geom"].length > 1 else ln["geom"]
        xs, ys = g.xy
        d, z = to_m_ft(xs, ys)
        out.append({k: v for k, v in ln.items() if k != "geom"} |
                   {"coordinates": [[round(float(a), 1), round(float(b), 1)] for a, b in zip(d, z)]})
    return out


def _faults_on_legend(plates: list, cache: dict) -> bool:
    """Whether the map's legend has a fault symbol: a vector line legend entry,
    or the word in a plate's text (text layer or OCR)."""
    if "faults_on_legend" not in cache:
        found = bool(_map_line_legend(plates, cache)["faults"]) or any(
            re.search(r"\bfaults?\b", w[4], re.I) for p in plates for w in p.words)
        cache["faults_on_legend"] = found
    return cache["faults_on_legend"]


def printed_frames(found: list, plate: "Plate") -> list:
    """Frames of the sections on a plate as printed, including those found on
    its rotated copies (mapped back)."""
    out = []
    for p2, x in found:
        if p2 is plate:
            out.append(pymupdf.Rect(x["frame_pt"]))
        elif p2.rotation and p2.parent is plate:
            out.append(pymupdf.Rect(p2.rect_to_printed(x["frame_pt"])))
    return out


def _turned_face(pl: "Plate", copies: list, bounds: dict, scale: int, mid) -> dict | None:
    """The map face of a sheet that prints its map turned across it
    (OF-2000-376's 30 x 60 minute map lies along a 31 x 49 in sheet, its
    title running up the side), found on the plate's turned copy
    (`rotated_plate`, made for the section search) and put back on the plate
    as printed, its corners keeping their compass points. Only where the
    face the map's bounds call for lies the other way to the sheet and fits
    it turned; of the two turnings, the one whose words read (more of them
    are words), since the other holds the map upside down."""
    ws, wn, hh = expected_face_in(bounds, scale)
    fw, fh = max(ws, wn), hh
    W, H = pl.page.rect.width / IN, pl.page.rect.height / IN
    if (fw > fh) == (W > H) or fw > 1.02 * H or fh > 1.02 * W:
        return None

    def reads(p) -> int:
        return sum(1 for w in p.words if len(w[4]) >= 4 and w[4].isalpha())

    for tp in sorted((p for p in copies if p.rotation in (90, 270)), key=reads, reverse=True)[:1]:
        Wp, Hp = pl.page.rect.width, pl.page.rect.height
        inside = (mid[1], Wp - mid[0]) if tp.rotation == 90 else (Hp - mid[1], mid[0])   # printed -> turned
        f = _face(tp, bounds, scale, [], inside=[inside])
        # Of the right size, as a face of the map is: on Bulletins 1126, 1147-F
        # and 955-F's plans and detail maps, turned, a rectangle of dark pixels
        # 2.8% to 3.9% off it was found, and lines on it failed. Roseburg's,
        # found by its strokes, is 0.45% off.
        if f and _edge_scale_error(f, bounds, scale) <= POOR_FACE_SIZE_ERROR:
            return f | {"corners_pt": {c: list(tp.to_printed(*f["corners_pt"][c])) for c in f["corners_pt"]},
                        "turned": tp.rotation}
    return None


def _on_edge(corners: dict, side: str, pos: float) -> np.ndarray:
    """The point on one edge of a map face at `pos` (y on a side edge, x on the
    top or bottom), along the edge between its corners."""
    a, b = {"left": ("tl", "bl"), "right": ("tr", "br"), "top": ("tl", "tr"), "bottom": ("bl", "br")}[side]
    p, q = np.array(corners[a], dtype=float), np.array(corners[b], dtype=float)
    i = 1 if side in ("left", "right") else 0
    f = 0.0 if q[i] == p[i] else min(1.0, max(0.0, (pos - p[i]) / (q[i] - p[i])))
    return p + f * (q - p)


def _nearest_edge_point(corners: dict, pt) -> np.ndarray:
    ring = [np.array(corners[c], dtype=float) for c in ("tl", "tr", "br", "bl", "tl")]
    x = np.array(pt, dtype=float)
    best = None
    for p, q in zip(ring, ring[1:]):
        f = float(np.clip(np.dot(x - p, q - p) / max(np.dot(q - p, q - p), 1e-9), 0, 1))
        c = p + f * (q - p)
        if best is None or np.hypot(*(x - c)) < np.hypot(*(x - best)):
            best = c
    return best


def _margin_trace(pl: "Plate", letter: str, partner: str | None, Lp: float, exclude: list, face_of,
                  cache: dict) -> tuple[list, dict] | None:
    """A line run from edge to edge of a map, lettered in its margins (PP 855:
    A to G down the left, A′ to G′ down the right). The letter prompt passes
    over margin letters beside the township labels as "grid letters", so one
    end is read and not the other (`vtrace.section_labels`); the folio margin
    reader (`vtrace.margin_letters`) reads them. Only where one end of this
    letter was read on the plate: then the other end is the margin letter of
    the same name the section's length from it (within 10%), on the face's
    edge. The 3DEP check confirms the line (`WEAK_LINES`). `face_of` gives
    the plate's map face, looked for only when one end was read."""
    if Lp <= 0:
        return None
    from .vtrace import section_labels

    own = [r + (-0.4 * IN, -0.7 * IN, 0.4 * IN, 0) for r in exclude]
    labs = [lb for lb in section_labels(pl.page, f"{pl.sha}:p{pl.number}:k{pl.scale:.4f}")
            if lb["letter"] in (letter, partner) and not any(r.contains(pymupdf.Point(lb["x"], lb["y"])) for r in own)]
    un = [lb for lb in labs if (lb["letter"] == letter if partner else not lb["prime"])]
    pr = [lb for lb in labs if (lb["letter"] == partner if partner else lb["prime"])]
    if bool(un) == bool(pr):
        return None
    face = face_of()
    if not face:
        return None
    if id(pl) not in cache:
        cache[id(pl)] = margin_letters(pl.page, face["corners_pt"])
    marks = [_on_edge(face["corners_pt"], side, pos) for side, got in cache[id(pl)].items()
             for name, pos in got if name in (letter, partner)]
    best = None
    for lb in un or pr:
        q = _nearest_edge_point(face["corners_pt"], (lb["x"], lb["y"]))
        for e in marks:
            ratio = float(np.hypot(*(e - q))) / Lp
            if 0.9 <= ratio <= 1.1 and (best is None or abs(ratio - 1) < abs(best[2] - 1)):
                best = (q, e, ratio, lb)
    if best is None:
        return None
    q, e, ratio, lb = best
    a, b = (q, e) if un else (e, q)       # from the unprimed end
    return ([a.tolist(), b.tolist()],
            {"length_vs_section": round(ratio, 3), "read": [round(lb["x"], 1), round(lb["y"], 1)]})


def _map_line_legend(plates: list, cache: dict) -> dict:
    """Line symbols from every vector plate of the map, read once."""
    if "lines" not in cache:
        cache["lines"] = merge_line_legends([read_line_legend(p.page) for p in plates if p.drawings is not None])
    return cache["lines"]


def _folio_legend(plates: list, bounds: dict, scale: int, log) -> tuple[list[dict], bool]:
    """A folio's legend: the columns beside the areal-geology sheet's map face,
    read by a vision model (the swatch symbols are pixels in old type). Also
    whether it has a fault symbol: no fault symbol, no faults to look for
    (Pisgah's legend has none, and a model asked anyway finds some)."""
    from . import vision

    entries: dict[str, dict] = {}
    has_faults = False
    for p in plates:
        if is_structure_sheet(p.words, p.member, "folio"):
            continue
        face = _face(p, bounds, scale, exclude=[])
        if not face:
            continue
        for col in legend_columns(p.page, face["corners_pt"]):
            for e in vision.legend_entries(col) or []:
                entries.setdefault(e["symbol"], e)
            has_faults = has_faults or bool(vision.legend_has_faults(col))
    log(f"folio legend: {len(entries)} unit(s)" + (f" via vision ({vision.READER})"
                                                   if entries else "") +
        f", {sum(1 for e in entries.values() if e.get('fill'))} with swatch colors")
    for e in entries.values():
        if e.get("symbol_first_read"):
            log(f"  {e['name']}: symbol {e['symbol_first_read']} re-read as {e['symbol']}")
    log(f"folio legend {'has' if has_faults else 'has no'} fault symbol")
    return list(entries.values()), has_faults


OWN_TRIM = 0.07      # a drawing's letters this share of its width inside its surface's end: the frame holds more
OWN_BEYOND = 0.07    # ... this share outside it: the surface was read short of its line
OWN_KEEP = 0.4       # a part kept between its letters is at least this share of what was read


def _own_letters(pl: "Plate", secs: list[dict], log) -> list[dict]:
    """The plate's sections, each with what the letters over its drawing say
    of it, as a vision model reads them (vtrace.own_letters): those the
    plate's words did not give as a pair at its ends (`label_source`
    "labels"), on a plate as printed.

    Three things are read off them before the section's line is looked for
    (the 2026-12-15 eye pass found 156 of 176 unplaced lines printed, 35 of
    them missed for these): its letter, where the one it had came from its
    scales or a neighbor (PP 292's "A" is B–B′, its plate-2 "E" A–A′); the
    second letter of a pair-lettered drawing (Bulletin 803's F to G); and
    how much of what was read is the drawing. A frame can hold two drawings
    (WSP 1697's D: C, C′, D, D′ along it) or one that runs on past the end
    of its line on this map (I-2540-A's C and D, to C″ and D″ on another
    sheet): the section is cut to the part between its letters. And a
    surface read short of the drawing (PP 238's M, its M′ an inch past the
    end) has its line looked for at the length its letters give
    (`line_span_pt`).

    A letter another section on the plate keeps is not taken: where the two
    frames are one drawing this one is a second reading of it, and goes."""
    def asked(s: dict) -> bool:
        # (on a turned copy, those boxed there: what its words gave alone was read well before any was. I-1524's D, its
        # D″ read as a second D′, was cut at that letter and lost its line)
        return s["label_source"] != "labels" and (not pl.rotation or s["label"] == "?" or "located" in s["label_source"])

    if (pl.rotation and not pl.located) or not vision_mod.available() or not any(map(asked, secs)):
        return secs
    labs = section_labels(pl.page, pl.key)
    if not labs:
        return secs
    got = {}
    for s in secs:
        if asked(s):
            g = own_letters(labs, pymupdf.Rect(s["frame_pt"]), tuple(s["extent_x_pt"]),
                            None if s["label"] == "?" else s["label"], s["axis"]["y_top"])
            if g:
                got[id(s)] = g
                s["drawing_letters"] = {"read": g["read"]}

    def final(s):
        g = got.get(id(s))
        return g["letter"] if g and g["letter"] else s["label"]

    out = []
    for s in secs:
        g = got.get(id(s))
        if not g or not g["letter"]:
            out.append(s)
            continue
        X = g["letter"]
        if X != s["label"]:
            # another section that is X, by its own letters or with none read
            twins = [o for o in secs if o is not s and final(o) == X]
            if any(min(_overlap(pymupdf.Rect(o["frame_pt"]), pymupdf.Rect(s["frame_pt"]))) >= 0.5 for o in twins):
                log(f"  {pl.name}: the drawing read as {s['label']} has {X} at its ends ({g['read']}): "
                    f"a second reading of {X}; dropped")
                continue
            if twins:
                log(f"  {pl.name}: the drawing read as {s['label']} has {X} at its ends ({g['read']}), "
                    f"which another section on the plate is; left as {s['label']}")
                out.append(s)
                continue
            log(f"  {pl.name}: the drawing read as {s['label']} has {X} at its ends ({g['read']}); read as {X}")
            s["drawing_letters"]["was"] = s["label"]
            s["label"], s["label_source"] = X, s["label_source"] + "+own_letters"
        s["drawing_reversed"] = g["reversed"]
        if g["to"] and not s.get("line_to"):
            s["line_to"] = g["to"]
            log(f"  {pl.name}: {X}'s drawing runs from {X} to {g['to']} (a pair-lettered section)")
        a, b = g["span"]
        e0, e1 = s["extent_x_pt"]
        W = e1 - e0
        left = a if a - e0 > OWN_TRIM * W else e0
        right = b if e1 - b > OWN_TRIM * W else e1
        if (left, right) != (e0, e1) and right - left >= max(OWN_KEEP * W, 1.0 * IN):
            cut = trim_section(s, left, right)
            if cut:
                log(f"  {pl.name}: {X}'s letters stand {(left - e0) / IN:.1f} in and {(e1 - right) / IN:.1f} in inside "
                    f"the ends of what was read as it ({g['read']}); cut to the part between them")
                cut["drawing_letters"] = dict(s["drawing_letters"], cut_to_pt=[round(left, 1), round(right, 1)])
                # The cut is the letters' word, and a letter can be another's:
                # I-2201's A read A′ at 0.65 and at 1.00, the first the map's
                # own A′, at the end of the line on the face just above the
                # drawing. Where the cut doesn't place, the whole is checked
                # too, and the better kept (check_map).
                whole = dict(s, drawing_letters=dict(s["drawing_letters"], cut_tried_pt=[round(left, 1), round(right, 1)]))
                s.clear()
                s.update(cut)
                s["_whole"] = whole
                e0, e1 = s["extent_x_pt"]
                W = e1 - e0
        if (e0 - a > OWN_BEYOND * W or b - e1 > OWN_BEYOND * W) and b - a > W:
            s["line_span_pt"] = b - a
            s["drawing_letters"]["span_pt"] = [round(a, 1), round(b, 1)]
            log(f"  {pl.name}: {X}'s letters stand {(b - a) / W:.2f}× the width of its surface as read apart; "
                f"its line is looked for at their length")
        out.append(s)
    return out


def _seen_labels(pl: "Plate", sec: dict, cache: dict, pointed: bool = False) -> list:
    """What a vision model reads as unit labels on a section's frame, as
    (x, y, text) in page points; [] without a backend. Marks the section as
    read that way."""
    key = ("seen", id(pl), tuple(sec["frame_pt"]), pointed)
    if key not in cache:
        frame = pymupdf.Rect(sec["frame_pt"])
        dpi = 150
        seen = vision_mod.section_labels(render(pl.page, dpi, clip=frame), pointed=pointed)
        k = 72.0 / dpi
        cache[key] = [(frame.x0 + g["x"] * k, frame.y0 + g["y"] * k, g["text"]) for g in seen or []]
    if cache[key]:
        sec["label_reader"] = f"tesseract and vision:{vision_mod.READER}"
    return cache[key]


def _named_in_words(pl: "Plate", sec: dict, regs: list[dict], attribution: list, legend: list[dict], labels: list,
                    letter: str, log) -> tuple[list[dict], list, list[dict]]:
    """A scanned section's regions, names and legend, with the rock that is
    named on the drawing in words and by no symbol named by them ("Jurassic
    rocks, undivided" on the uncolored sheet under I-2108 C's beds). Asked of
    a vision model only where OCR reads such a word in a region without a
    name; Tesseract gives a name's lines in any order. A symbol printed with a
    name ("Cretaceous Dakota Sandstone (Kd)") that the legend lacks is a unit
    from here on, and the other `labels` of it (Point, symbol) name its rock."""
    frame = pymupdf.Rect(sec["frame_pt"])
    windows = name_windows(regs, attribution, pl.words, frame)
    k = 72.0 / REGION_DPI
    read = [(Point(b.x0 + g["x"] * k, b.y0 + g["y"] * k), g) for b in windows
            for g in vision_mod.rock_names(render(pl.page, REGION_DPI, clip=b)) or []]
    if not read:
        return regs, attribution, legend
    units, names = list(legend), []
    for pt, g in read:
        e = unit_in_words(g["name"], g["symbol"], units, vision_mod.READER)
        if not any(u is e for u in units):
            units.append(e)
        names.append((pt, e["symbol"], g["name"]))
    attribution, names = with_their_symbols(attribution, names, labels, units[len(legend):])
    regs, attribution = name_in_words(regs, attribution, names, render(pl.page, REGION_DPI, clip=frame), frame, pl.words)
    given = sorted({a["symbol"] for a in attribution if a and a.get("how") == "printed_name"})
    if given:
        sec["name_reader"] = f"vision:{vision_mod.READER}"
        log(f"  {letter}: rock named in words on the drawing: {'; '.join(given)}")
    used = {a.get("symbol") for a in attribution if a}
    return regs, attribution, legend + [e for e in units[len(legend):] if e["symbol"] in used]


def _printed_labels(pl: "Plate", sec: dict, cache: dict) -> list | None:
    """Unit labels on a section whose plate has no text layer, as word tuples:
    the OCR words, and what a vision model reads on the section's frame
    (Tesseract can't read the Triassic ligature, so UGS M-180's "TR" polygons
    had no label). Both count only where they match a legend symbol."""
    if pl.prof.get("text_layer") != "none":
        return None
    return [w for w in pl.words if len(w) > 5] + \
        [(x - 3, y - 3, x + 3, y + 3, text, 99.0) for x, y, text in _seen_labels(pl, sec, cache)]


def _word_lines(words: list) -> list[dict]:
    """Group words into text lines (for scans, where there's no line structure)."""
    rows: list[list] = []
    first = 0   # rows before this began too far up the page for this word or any after it
    for w in sorted(words, key=lambda w: ((w[1] + w[3]) / 2, w[0])):
        yc = (w[1] + w[3]) / 2
        # Words come down the page and so do the rows they begin: only the
        # last few rows can be at a word's height. Trying every row for every
        # word was 1.3 billion comparisons on the core set.
        while first < len(rows) and not abs(rows[first][0][0] - yc) < 0.04 * IN:
            first += 1
        for row in rows[first:]:
            if abs(row[0][0] - yc) < 0.04 * IN and 0 <= w[0] - row[-1][1][2] < 0.25 * IN:
                row.append((yc, w))
                break
        else:
            rows.append([(yc, w)])
    out = []
    for row in rows:
        ws = [w for _, w in row]
        out.append({"bbox": pymupdf.Rect(min(w[0] for w in ws), min(w[1] for w in ws),
                                         max(w[2] for w in ws), max(w[3] for w in ws)),
                    "text": " ".join(w[4] for w in ws), "bold": False})
    return out


REDUCED_RE = re.compile(r"reduced\s+(?:to\s+)?1\s*:\s*(\d{1,3}(?:[,.]\d{3})+|\d{4,7})", re.I)


def printed_section_scale(page: pymupdf.Page, words: list, sec: dict, ocr: bool) -> int | None:
    """The scale printed under a section drawn at another scale than its map
    (UGS M-169 B: "This cross-section reduced to 1:37,500", on a 1:24,000
    quad). Looked for from the section's top to an inch below its deeper axis.
    Such notes are set small: on a scan the strip under the section is read
    again at 400 dpi (the page pass at 300 dpi read "to ... scales equal.")."""
    from .labels import ocr_region

    f = pymupdf.Rect(sec["frame_pt"])
    base = max(a["y_bottom"] for a in (sec["axis"], sec.get("axis_right")) if a)
    near = [w for w in words if f.x0 - IN <= (w[0] + w[2]) / 2 <= f.x1 + IN and f.y0 <= (w[1] + w[3]) / 2 <= base + IN]
    readings = [near]
    if ocr:
        readings.append(lambda: ocr_region(page, pymupdf.Rect(f.x0 - 0.5 * IN, base, f.x1 + 0.75 * IN, base + 0.75 * IN),
                                           dpi=400))
    for ws in readings:
        for ln in _word_lines(ws() if callable(ws) else ws):
            hit = REDUCED_RE.search(ln["text"])
            if hit:
                scale = int(re.sub(r"[,.]", "", hit.group(1)))
                if 5_000 <= scale <= 1_000_000:
                    return scale
    return None


def _runs_back(s: dict) -> bool:
    """Whether a drawing runs from its primed letter to its unprimed one,
    left to right (A′ to A): by its own letters as read (_own_letters), else
    by its end labels."""
    if "drawing_reversed" in s:
        return bool(s["drawing_reversed"])
    b = s.get("end_label_boxes") or []
    return len(b) == 2 and b[0][0] > b[1][0]


BEND_RE = re.compile(r"^bend", re.I)
SECTION_RE = re.compile(r"^sect", re.I)
BEND_PART_RE = re.compile(r"^(?:in|1n|ln|ben\w*|\w*nd)$", re.I)
CROSSING_RE = re.compile(r"^[A-Z][-—–]+[A-Z]")


def bend_marks(page: pymupdf.Page, words: list, sec: dict, ocr: bool) -> list[float]:
    """Where a section's line bends, as shares of the drawing's width: its
    "BEND IN SECTION" marks. They stand over the ground at each bend, set
    sideways up the page (Bulletin 1181-B, WSP 1997, PP 444), which the
    page's OCR, upright, never reads: on a scan the band over the drawing
    is read again turned both ways, 8 in at a time. "SECTION" alone is
    another line crossing (WSP 1997's "SECTION E-E′"), not a bend."""
    from .labels import ocr_region

    f = pymupdf.Rect(sec["frame_pt"])
    e0, e1 = sec["extent_x_pt"]
    top = min(q[1] for q in sec["surface_pt"]) if sec.get("surface_pt") else f.y0 + 0.3 * IN
    band = pymupdf.Rect(e0 - 0.2 * IN, top - 1.3 * IN, e1 + 0.2 * IN, top + 0.4 * IN) & page.rect
    if band.is_empty:
        return []
    read = [w for w in words if band.contains(pymupdf.Point((w[0] + w[2]) / 2, (w[1] + w[3]) / 2))]
    if ocr:
        x = band.x0
        while x < band.x1:
            piece = pymupdf.Rect(x, band.y0, min(band.x1, x + 8 * IN), band.y1)
            for turn in (90, 270):
                read += ocr_region(page, piece, dpi=400, turn=turn)
            x += 7.5 * IN
    hits = [w for w in read if BEND_RE.match(w[4])]
    # BEND misread, SECTION read: a bend where IN or what is left of BEND
    # stands in its column (OF-94-591's "nd in section", GQ-1729's "BENQ
    # SECTION IN"), not where another line's letters do (PP 444's "SECTION
    # E-E′" where C crosses E).
    for w in read:
        if SECTION_RE.match(w[4]):
            xc = (w[0] + w[2]) / 2
            col = [v[4] for v in read if v is not w and abs((v[0] + v[2]) / 2 - xc) < 0.12 * IN
                   and abs(v[1] - w[1]) < 1.5 * IN]
            if any(BEND_PART_RE.match(t) for t in col) and not any(CROSSING_RE.match(t) for t in col):
                hits.append(w)
    # one mark's words, and its readings turned each way, within 0.15 in
    xs: list[float] = []
    for x in sorted((w[0] + w[2]) / 2 for w in hits):
        if not (xs and x - xs[-1] < 0.15 * IN):
            xs.append(x)
    return [round((x - e0) / (e1 - e0), 4) for x in xs if 0.03 < (x - e0) / (e1 - e0) < 0.97]


SCALE_WORD_RE = re.compile(r"\bscale\s*(?:of\s+)?1\s*:\s*(\d{1,3}(?:[ ,.]?\d{3})+)\b", re.I)
TIMES_MAP_RE = re.compile(r"\b(twice|two times|three times|four times|half)\s+(?:the\s+)?scale\s+of\s+(?:the\s+)?map",
                          re.I)
TIMES = {"twice": 2.0, "two times": 2.0, "three times": 3.0, "four times": 4.0, "half": 0.5}


def plate_scale(pl: "Plate") -> int | None:
    """The one scale a plate prints after the word (SCALE 1:24 000), if it
    prints one: a plate of a publication can be at another scale than the
    publication (PP 349-D's plate 3 is the Kinzel Springs quadrangle at
    1:24,000 in a 1:62,500 paper). Several, or none, say nothing."""
    found = set()
    # the words after each SCALE along its row, up to 2 in on: titles are set
    # spaced out (PP 349-D's "SCALE   1:48 000", too far apart to be one line)
    rows = []
    for w in pl.words:
        if w[4].strip(".:").lower() == "scale":
            yc = (w[1] + w[3]) / 2
            after = sorted((v for v in pl.words if w[0] <= v[0] <= w[2] + 2.0 * IN
                            and abs((v[1] + v[3]) / 2 - yc) <= 0.05 * IN), key=lambda v: v[0])
            rows.append({"text": " ".join(v[4] for v in after)})
    for ln in _word_lines(pl.words) + rows:
        for v in SCALE_WORD_RE.findall(ln["text"]):
            n = int(re.sub(r"\D", "", v))
            if 1000 <= n <= 5_000_000:
                found.add(n)
    distinct = [n for n in sorted(found) if not any(o < n and n / o - 1 < 0.02 for o in found)]
    return distinct[0] if len(distinct) == 1 else None


def sheet_section_scale(pl: "Plate", map_scale: int) -> int | None:
    """The scale a plate says its sections are drawn at, where no note by
    a section says so (`printed_section_scale`): "TWICE SCALE OF MAP"
    anywhere on it (Bulletin 713), or the one scale a sheet of sections
    prints (PP 349-D's plate 4, "SCALE 1:48 000", in a 1:62,500 paper), as
    the decision model sorts plates (classify.plate_kind)."""
    for ln in _word_lines(pl.words):
        hit = TIMES_MAP_RE.search(ln["text"])
        if hit:
            return int(round(map_scale / TIMES[hit.group(1).lower()]))
    if (pl.sorted or {}).get("kind") == "sections":
        return plate_scale(pl)
    return None


def _fixed_legend(entries: list[dict], cache: dict) -> list[dict]:
    """A plate's legend as read, with the reviewer's corrections to the map's
    legend (review.legend_with; `legend_fix` in the cache). A plate with no
    legend of its own stays without one: the map's stands in for it."""
    return review.legend_with(entries, cache.get("legend_fix") or [], add=bool(entries))


def _map_legend(plates: list, found: list, cache: dict) -> list[dict]:
    """Every legend entry on any plate of the map (a section and its legend
    can be on different plates), with a reviewer's corrections. With none on
    any plate, the units its text describes (maptext.py), where it has one."""
    if "map" not in cache:
        merged: dict[str, dict] = {}
        for p in plates:
            if id(p) not in cache:
                frames = [pymupdf.Rect(x["frame_pt"]) for p2, x in found if p2 is p]
                cache[id(p)] = read_legend(p.page, frames) if p.drawings is not None else []
                if not cache[id(p)] and p.prof.get("text_layer") == "none":
                    # Type that isn't text. Swatches drawn as boxes (UGS M-180):
                    # the boxes from the PDF; on a scan, from its pixels. What is
                    # printed at them is read by a vision model.
                    if p.drawings is not None:
                        cache[id(p)] = read_swatch_legend(p.page, p.words, frames)
                    if not cache[id(p)]:
                        cache[id(p)] = read_swatch_legend(p.page, p.words, frames, pixels=True, fine=p.scale < 0.9)
                cache[id(p)] = _fixed_legend(cache[id(p)], cache)
            entries = list(cache[id(p)])
            if not entries:
                # no swatches found: read the legend from text (layer or OCR)
                entries = read_text_legend(_word_lines(p.words))
            for e in entries:
                prev = merged.get(e["symbol"])
                if prev is None:
                    merged[e["symbol"]] = e
                elif (prev["fill"] is None and e["fill"] is not None) or \
                        (bool(prev["fill"] is None) == bool(e["fill"] is None)
                         and len(e["description"] or "") > len(prev["description"] or "")):
                    # the entry with a swatch color; between two alike, the fuller description
                    merged[e["symbol"]] = e
        if not merged and cache.get("texts"):
            # no plate has a legend: the units are described in the map's text
            for e in text_legend(cache["texts"], cache.get("log") or print):
                merged.setdefault(e["symbol"], e)
        if not merged:
            # nor its text: the columns under a scanned plate's legend headings
            for e in _headed_legend(plates, cache.get("log") or print):
                merged.setdefault(e["symbol"], e)
        cache["map"] = review.legend_with(list(merged.values()), cache.get("legend_fix") or [])
    return cache["map"]


LEGEND_HEADINGS = ("EXPLANATION", "DESCRIPTION", "CORRELATION", "LEGEND")


def _legend_headings(words: list) -> list[tuple]:
    """The headings a legend is printed under, as (x0, y0, x1, y1, heading):
    words in capitals, one or two letters misread or lost (EXPLANATIO on PP
    668, KPLANATION, PLANATION), and headings set letter by letter across the
    legend, E X P L A N A T I O N (PP 292, PP 510, Bulletin 1042-C), which OCR
    reads as letters or not at all: five of them, one after another in the
    word and each where its place in the word puts it."""
    out = []
    for w in words:
        text = re.sub(r"[^A-Za-z]", "", str(w[4]))
        if len(text) < 6 or not text.isupper():
            continue
        best = max(LEGEND_HEADINGS, key=lambda h: difflib.SequenceMatcher(None, text, h).ratio())
        if text == best or (len(text) >= 8 and difflib.SequenceMatcher(None, text, best).ratio() >= 0.83):
            out.append((w[0], w[1], w[2], w[3], best))
    letters = [w for w in words if re.fullmatch(r"[A-Z]", str(w[4]).strip(".:,")) and w[3] - w[1] > 3]
    taken: list = []
    for first in sorted(letters, key=lambda w: w[0]):
        if any(first is t for t in taken):
            continue
        h, y = first[3] - first[1], (first[1] + first[3]) / 2
        line = sorted((w for w in letters if abs((w[1] + w[3]) / 2 - y) < 0.6 * h and 0.6 < (w[3] - w[1]) / max(h, 1) < 1.6
                       and first[0] <= w[0] < first[0] + 60 * h), key=lambda w: w[0])
        for head in LEGEND_HEADINGS[:3]:
            run = _spelled(line, head, h) if len(line) >= 5 else None
            if run:
                step, x0, got = run
                out.append((x0, first[1], x0 + step * (len(head) - 1) + h, first[3], head))
                taken += got
                break
    return out


def _spelled(line: list, head: str, h: float) -> tuple | None:
    """(pitch, x of the first letter, the words) of a heading spelled letter by
    letter among single letters on one line, five of its letters or more, evenly
    set; the first of `line` is one of them."""
    x = [(w[0] + w[2]) / 2 for w in line]
    text = [str(w[4]).strip(".:,") for w in line]
    best = None
    for i in (i for i, c in enumerate(head) if c == text[0]):
        for b in range(1, len(line)):
            for j in (j for j, c in enumerate(head) if c == text[b] and j > i):
                step = (x[b] - x[0]) / (j - i)
                if not 1.2 * h < step < 7 * h:
                    continue
                got = {}
                for w, at, c in zip(line, x, text):
                    k = round((at - x[0]) / step) + i
                    if 0 <= k < len(head) and head[k] == c and abs(at - x[0] - (k - i) * step) < 0.25 * step:
                        got.setdefault(k, w)
                if len(got) >= 5 and (best is None or len(got) > len(best[2])):
                    best = (step, x[0] - i * step - h / 2, list(got.values()))
    return best


def _headed_legend(plates: list, log) -> list[dict]:
    """A scanned map's legend where nothing else gave one (no swatch boxes
    found, no legend in its text layer or OCR, none in its pamphlet): the
    column under each EXPLANATION, DESCRIPTION or CORRELATION (of map units)
    heading the plate's OCR reads in capitals (`_legend_headings`), 6 in wide
    and 20 in long at a time, read by a vision model as a folio's legend columns are
    (`vision.legend_entries`). Small boxes beside their names, a chart of
    units joined by lines, or names with no boxes at all are not boxes
    `raster.swatch_boxes` takes: 18 maps whose sections place as passes
    had no legend, 19 of their 27 sections with printed symbols on 75% of
    their area or more (C-90, C-95, Bulletin 793, I-330, 2026-12-20)."""
    from . import vision

    entries: dict[str, dict] = {}
    heads = 0
    for p in plates:
        if p.prof.get("kind") not in ("raster", "mixed"):
            continue
        done: list = []
        # A description of map units first, and always: a CORRELATION chart
        # above it in its column (OF-85-277) reads only the start of it.
        for w in sorted(_legend_headings(p.words), key=lambda w: (w[4] != "DESCRIPTION", w[1], w[0])):
            cx = (w[0] + w[2]) / 2
            dmu = w[4] == "DESCRIPTION"
            rect = pymupdf.Rect(cx - 3 * IN, w[1] - 0.1 * IN, cx + 3 * IN, w[1] + 20 * IN) & p.page.rect
            if rect.is_empty or any(d.contains(pymupdf.Point(cx, w[1])) for d in done):
                continue        # under a heading already read
            done.append(rect)
            heads += 1
            if dmu:
                got = _dmu_columns(p, w)
            else:
                got = _explanation_columns(p, rect, done)
            if sum(e.get("fill") is not None for e in got) >= 3 and all(geology._paper(e["fill"]) for e in got if e.get("fill")):
                # a plate printed without colors says nothing of the unit's color on another (Bulletin 1151's plate 5)
                got = [e | {"fill": None} for e in got]
            for e in got:
                e = e | {"symbol": pennsylvanian(e["symbol"], e.get("age"))}
                prev = entries.get(e["symbol"])
                if prev is None or (not prev.get("name") and e.get("name")) or \
                        (e.get("name") and e.get("fill") and not prev.get("fill")):
                    entries[e["symbol"]] = e | {"source": f"vision:{vision.READER} (under {w[4]})"}
    if heads:
        named = sum(1 for e in entries.values() if e.get("name"))
        log(f"legend: read under {heads} heading(s) by vision ({vision.READER}): "
            f"{len(entries)} unit(s), {named} named")
    return list(entries.values())


EXPLANATION_STEP = 5.5 * IN      # from one 6 in column of an explanation to the next


def _explanation_columns(p, rect, done: list) -> list[dict]:
    """Units listed in the column under an EXPLANATION heading, down the page
    20 in at a time and in the columns beside it to the right and the left, as
    long as they add any: the heading stands over the middle of a legend two
    or three columns wide (Bulletin 1137, whose 11 missing units were in the
    others), and one column can run 40 in (PP 415, PP 276)."""
    from . import vision

    out: dict[str, dict] = {}

    def read(col) -> int:
        added = 0
        while True:
            clip = col & p.page.rect
            if clip.is_empty or clip.width < 1 * IN or clip.height < 1 * IN:
                return added
            try:
                got = vision.legend_entries(render(p.page, 200, clip=clip)) or []
            except TooLarge:
                got = []
            # further down than the first piece only what has a name: below the legend stand labels of drawings
            new = [e for e in got if e["symbol"] not in out and (col.y0 == rect.y0 or e.get("name"))]
            if not new:
                return added
            for e in new:
                out[e["symbol"]] = e
            added += len(new)
            done.append(clip)
            col = pymupdf.Rect(col.x0, col.y1 - 0.5 * IN, col.x1, col.y1 + 19.5 * IN)

    if read(pymupdf.Rect(rect)):
        for way in (1, -1):
            col = rect + (way * EXPLANATION_STEP, 0, way * EXPLANATION_STEP, 0)
            while read(col):
                col = col + (way * EXPLANATION_STEP, 0, way * EXPLANATION_STEP, 0)
    return list(out.values())


def _more_units(plates: list, cache: dict) -> dict[str, dict]:
    """The units the map's text describes, and those its scanned plates list
    under a legend heading, by symbol: what a legend read in part can be
    completed from (`_completed_legend`). Read once a map, and only when a
    section's labels ask."""
    if "more" not in cache:
        log = cache.get("log") or print
        more: dict[str, dict] = {}
        for e in (text_legend(cache["texts"], log) if cache.get("texts") else []) + _headed_legend(plates, log):
            if e.get("name"):
                more.setdefault(e["symbol"], e)
        cache["more"] = more
    return cache["more"]


def _completed_legend(labels: list[str], legend: list[dict], plates: list, cache: dict, letter: str,
                      strict: bool) -> list[dict]:
    """The map's legend with the units a section's labels show and it lacks,
    where the map's text describes them or a plate lists them under a legend
    heading. One source gave the legend, and the others were not looked at:
    swatch boxes that hold two or three units (Bulletin 1137) or stand on
    another plate (Bulletin 1151) are not read as boxes, and Tesseract read 6
    of the 30 units OF-81-658 describes. Labels a vision model read on 148 of
    206 scanned sections placed as passes, and held by their geology, were of
    units their legends lacked (2026-12-21).

    A unit is added only where a label names it and the text or the plate
    lists it: two readings of two places. Of a legend read from OCR words
    alone, what the fuller reading does not bear out is dropped where that
    has more units: its "symbols" are words that begin a line (OF-81-658's
    TALUS, KANOSH, LEHMAN)."""
    known = {e["symbol"] for e in legend}
    asked = {text for text in labels if not read_symbol(text, known, strict=strict) and unit_shaped(text)}
    if not asked:
        return legend
    more = _more_units(plates, cache)
    log = cache.get("log") or print
    found = {}
    for text in sorted(asked):
        s = read_symbol(text, set(more))
        if s in more:
            found[s] = more[s]
        elif text.startswith("IP") and len(text) > 3 and (e := more.get(text[1:])) and not e.get("age"):
            # a Pennsylvanian glyph read as a plain P, with no age beside it to say so (Bulletin 1153's Pwl)
            found[text] = e | {"symbol": text}
    found = {s: e for s, e in found.items() if s not in known}
    still = {text for text in asked if read_symbol(text, set(more)) not in more and text not in found} - cache.setdefault("looked_for", set())
    if still and cache.get("texts"):        # a text with no heading over its units: the pages that print these symbols
        cache["looked_for"] |= still
        for e in maptext.units_named(cache["texts"], still, log):
            if e["symbol"] not in known:
                found[e["symbol"]] = more[e["symbol"]] = e
    unborne = [e["symbol"] for e in legend if not e.get("source") and e.get("fill") is None and e["symbol"] not in more] \
        if len(more) > len(legend) and all(p.prof.get("text_layer") == "none" for p in plates) else []
    if not found and not unborne:
        return legend
    legend = [e for e in legend if e["symbol"] not in unborne] + \
        [e | {"source": f"{e.get('source') or 'vision'}; asked for by a section's label"} for e in found.values()]
    cache["map"] = review.legend_with(legend, cache.get("legend_fix") or [])
    log(f"  {letter}: its labels name {len(asked)} unit(s) the legend lacks; {len(found)} added from the map's text or "
        f"the plate's explanation" + (f" ({', '.join(sorted(found))})" if found else "")
        + (f"; dropped, words read as symbols: {', '.join(unborne)}" if unborne else ""))
    return cache["map"]


def _dmu_columns(p, head) -> list[dict]:
    """Units described under a DESCRIPTION (of map units) heading on a
    scanned plate: the column below it and each column to its right, 6.5 in
    wide on 6 in steps, read in pieces 10 in tall at full size by a vision
    model as a page of a map's text is (`vision.dmu_entries`), until the
    page's edge or a column with no unit. OF-85-277's runs on over two more
    columns after its heading, and the first alone gave its 14 Quaternary
    units, not the Tertiary ones its sections are labeled with."""
    from . import vision

    out: list[dict] = []
    page = p.page.rect
    x0 = (head[0] + head[2]) / 2 - 3.25 * IN
    y0 = head[1] - 0.1 * IN
    while x0 < page.x1 - 1 * IN:
        col = pymupdf.Rect(x0, y0, x0 + 6.5 * IN, page.y1) & page
        found = 0
        y = col.y0
        while y < col.y1 - 0.5 * IN:
            piece = pymupdf.Rect(col.x0, y, col.x1, min(col.y1, y + 10 * IN))
            try:
                got = vision.dmu_entries(render(p.page, 200, clip=piece)) or []
            except TooLarge:
                got = []
            out += got
            found += len(got)
            y += 9.5 * IN
        if not found:
            break
        x0 += 6 * IN
        y0 = page.y0        # the columns after the first run from the top
    return out


def _placements(*args):
    """What `_readings` finds, each section once: as it was last read, when
    all of its map have been. A section is read again where its sheet is
    placed or moved by the others (`by_ground`, `moved_together`), and what
    is named after it goes by what was named before: the legend grows by what
    each section's labels lack, so one named twice asked its bodies again of a
    legend that had grown since."""
    last: dict[tuple, tuple] = {}
    for what, got in _readings(*args):
        if what == "mislettered":
            last.pop((got["pl"].sha, got["letter"]), None)
        elif what in ("section", "untraced"):
            key = (got["pl"].sha, got.get("letter") or got["s"]["label"])
            if not got.get("same_place"):       # (one read again for its line or its sheet alone keeps its turn)
                last.pop(key, None)
            last[key] = (what, got)
        else:
            if what == "end":
                yield from last.values()
            yield what, got


def _readings(conn: sqlite3.Connection, c: httpx.Client, ngmdb_id: int, m, bounds: dict, snap: float, n_samples: int,
              only: str | None, fixes: list[dict], placed_map: dict | None, log):
    """A map's sections found on its plates and placed on the ground, one at a
    time as they are, as (what, values):

    - `plates`, first: the plates as read, and the sections found on them;
    - `strip`: a folio's strip and its place (`_folio_strips`);
    - `section`: one with a line, its fit to the ground and its verdict;
    - `untraced`: one without, and why;
    - `end`: what a map with no sections is skipped or noted for.

    What is in a section, its polygons, their names and its faults, is read
    from these after (`check_map`), and nothing here may depend on it, nor it
    on more than these say: a map can be named again from what was placed
    before (placed.py)."""
    plates = load_plates(conn, ngmdb_id, bounds, m["scale"], log=log)
    found: list[tuple[Plate, dict]] = []
    # Every plate is also read turned both ways: sections drawn running up the
    # page are found only there. The copies are for finding sections; maps,
    # legends and traces are always read on the plates as printed.
    is_folio = "folio" in (m["series"] or "").lower()
    # What each plate is, where a decision model is set up (classify.py): no
    # section is boxed by the vision model on one with none drawn, and no
    # section's line is looked for on one that is no map (columns, logs,
    # sheets of sections, diagrams, text). Records carry it (`plate.sorted`).
    if not is_folio:
        for pl in plates:
            pl.sorted = classify.plate_kind(pl.orig_page or pl.page, log)
            if pl.sorted:
                pl.prof = pl.prof | {"sorted": pl.sorted}
                log(f"{pl.name}: {pl.sorted['kind']} ({pl.sorted['probabilities'].get(pl.sorted['kind'], 0):.2f}; "
                    f"map {pl.sorted['probabilities'].get('map', 0):.2f}), a section drawn "
                    f"{pl.sorted['drawn']:.2f} ({pl.sorted['reader']})")
    turned = [] if is_folio else [rotated_plate(pl, d) for pl in plates for d in (90, 270)]
    turned_copies = list(turned)     # `turned` is reused as a flag in the section loop
    # A map NGMDB lists with a section, on which none is found, is looked at
    # again at twice the size (SIM 3073: one section an inch high on a sheet
    # 44 in wide, passed over at 45 dpi).
    not_sections: list[str] = []   # frames the decision model says are no section
    # Sections lettered A–B, C–D: each drawing named by its first letter, its
    # line run to the second (vtrace.pair_boxes).
    pairs = not is_folio and any(pair_lettered(pl.words) for pl in plates)
    if pairs:
        log("sections lettered by pairs of letters (A-B), not A-A′")
    # The plates with drawings that run up the page: how many are still to be found on a turned copy, and which to try first.
    up_the_page: dict[int, dict] = {}

    def in_turn():
        """The turned copies, once the plates have been looked at."""
        yield from sorted(turned, key=lambda p: (next(i for i, o in enumerate(plates) if o is p.parent),
                                                 id(p.parent) in up_the_page and up_the_page[id(p.parent)]["first"] is not p))

    for closer in (False, True):
        if closer:
            log("no section found on any plate; looking again at twice the size")
        for pl in itertools.chain(plates, in_turn()):
            if not is_folio and not pl.rotation and _none_drawn(pl):
                if not closer:
                    log(f"{pl.name}: no section drawn on it, by the decision model; not boxed by the vision model")
            elif not is_folio:
                dpi = FRAMES_CLOSER_DPI if closer else FRAMES_DPI
                if not pl.rotation:
                    # the section drawings a vision model sees on the plate as printed
                    pl.located = section_frames(pl.page, dpi)
                    sideways = section_frames(pl.page, dpi, sideways=True)
                    if sideways:
                        up_the_page[id(pl)] = {"left": len(sideways), "first": _way_up([p for p in turned if p.parent is pl], sideways)}
                        log(f"{pl.name}: {len(sideways)} drawing(s) up the page ({', '.join(b['letter'] or '?' for b in sideways)}); "
                            f"looked for on it turned, {up_the_page[id(pl)]['first'].rotation}° first")
                elif up_the_page.get(id(pl.parent), {"left": 0})["left"] > 0:
                    # and where it saw some that run up the page, on its turned copies: on the second those the first
                    # didn't give (drawings upside down give none: their heights would rise down the page)
                    pl.located = section_frames(pl.page, dpi)
                if pairs and pl.located:
                    was = len(pl.located)
                    pl.located = pair_boxes(pl.page, pl.key, pl.located)
                    named = [f"{b['letter']}-{b['to']}" for b in pl.located if b.get("to")]
                    if named or len(pl.located) != was:
                        log(f"  {pl.name}: drawings read as {', '.join(named) or 'none paired'}"
                            + (f"; {was - len(pl.located)} box(es) of one drawing joined" if len(pl.located) != was else ""))
            secs = find_sections(pl.page, pl.words, pl.drawings)
            if pl.rotation:
                secs = [s for s in secs if upright(pl.page, pymupdf.Rect(s["frame_pt"]))]
            if not secs and not pl.ocr and not pl.rotation:
                # Nothing from the text layer; it may be garbled (fonts without a
                # Unicode map), so keep both readings rather than letting it win.
                pl.add_ocr(keep_both=True)
                secs = find_sections(pl.page, pl.words, pl.drawings)
            if not secs and pl.prof["kind"] != "vector" and not pl.rotation and \
                    not is_structure_sheet(pl.words, pl.member, m["series"]):
                pl.add_digits()
                secs = find_sections(pl.page, pl.words, pl.drawings)
            if pl.located:
                # after every reading of the plate's own words, so those stand
                secs = add_located(pl.page, pl.words, pl.drawings, secs, pl.located)
            if pl.rotation and id(pl.parent) in up_the_page:
                up_the_page[id(pl.parent)]["left"] -= len(secs)
            for s in secs:
                # Letters OCR missed: look again right above the section's ends.
                if s["label"] == "?" or len(s["end_label_boxes"]) < 2:
                    fr = pymupdf.Rect(s["frame_pt"])
                    ends = pymupdf.Rect(s["extent_x_pt"][0], fr.y0, s["extent_x_pt"][1], fr.y1)
                    u, p = section_end_letters(pl.page, ends, s["axis"]["y_top"])
                    # a letter the vision model read on the drawing stands; this
                    # read then only says where the letters are
                    if (u or p) and (s["label"] == "?" or (u or p).letter == s["label"]):
                        s["label"] = (u or p).letter
                        s["label_source"] += "+targeted"
                        s["end_label_boxes"] = [[l.x0, l.y0, l.x1, l.y1] for l in (u, p) if l]
            # The letters over each drawing, as a vision model reads them: its
            # letter, its pair's second letter, and its part of the frame.
            secs = _own_letters(pl, secs, log)
            if pairs:
                # a section the plate's words gave, on a pair-lettered map: its
                # two letters, from those read at its ends
                for s in secs:
                    if s.get("line_to") or s["label"] == "?":
                        continue
                    got = pair_ends(pl.page, pl.key,
                                    pymupdf.Rect(s["frame_pt"]), s["label"])
                    if got:
                        if got[0] != s["label"]:
                            log(f"  {pl.name}: the section read as {s['label']} is {got[0]}-{got[1]}")
                        s["label"], s["line_to"] = got
            # One section to a letter on a plate. A located drawing that ends up with
            # the letter of a section the plate's own words gave (the targeted read
            # above can give it one) is that section seen again in a rough box, and
            # its record would overwrite the good one (OF-97-04 A).
            own_letters = {s["label"] for s in secs if not s["label_source"].startswith("located")} - {"?"}
            kept = []
            for s in secs:
                if s["label_source"].startswith("located") and s["label"] != "?" and \
                        (s["label"] in own_letters or any(o["label"] == s["label"] for o in kept)):
                    log(f"  {pl.name}: a located drawing read as a second {s['label']}; dropped")
                    continue
                kept.append(s)
            secs = kept
            # A frame that is not a section at all (a piece of the map face, a
            # scale bar under the explanation), where a decision model is set up
            # (classify.py): dropped before its line is looked for, and what the
            # model called each kept one goes in its record.
            kept = []
            for s in secs:
                fig = classify.is_section(pl.page, pymupdf.Rect(s["frame_pt"]), log)
                if fig and not fig["section"]:
                    log(f"  {pl.name}: the frame found as {s['label']} is not a section "
                        f"({fig['what']} {fig['probabilities'].get(fig['what'], 0):.2f}, {fig['reader']}); dropped")
                    not_sections.append(f"{s['label']} on {pl.name} ({fig['what']})")
                    continue
                if fig:
                    s["figure"] = fig
                kept.append(s)
            secs = kept
            sheet_scale = sheet_section_scale(pl, m["scale"]) if secs else None
            for s in secs:
                by_it = printed_section_scale(pl.page, pl.words, s, ocr=pl.prof["kind"] != "vector")
                ps = by_it or sheet_scale
                if ps and abs(ps / m["scale"] - 1) > 0.02:
                    s["printed_scale"] = ps
                    if not by_it:
                        s["scale_by"] = "sheet"
                pl.used_labels.update(tuple(b) for b in s["end_label_boxes"])
                if pl.rotation:
                    # the section's own letters and frame, where they are on the plate
                    # as printed: not to be taken for a line on the map there
                    pl.parent.used_labels.update(tuple(pl.rect_to_printed(b)) for b in s["end_label_boxes"])
                found.append((pl, s))
            if secs or not pl.rotation:
                log(f"{pl.name}: {pl.prof['kind']}, {len(secs)} section(s)"
                    f"{' ' + ', '.join(s['label'] + '/' + s['surface_method'] for s in secs) if secs else ''}")
        if found or is_folio or not vision_mod.available():
            break
    taken = {s["label"] for _, s in found if s["label"] != "?"}
    if only:
        found = [(pl, s) for pl, s in found if s["label"] == only]
    yield "plates", {"plates": plates, "found": found}
    folio_sheets = [pl for pl in plates if is_structure_sheet(pl.words, pl.member, m["series"])]
    if folio_sheets:
        # Sheets of ruled sections in the map's frame (the Tenmile special
        # folio): read by their rules, with the base height the sheets print,
        # by the reading most of their sections give.
        ws, wn, hh = expected_face_in(bounds, m["scale"])
        ruled = {id(pl): find_ruled_sections(pl.page, m["scale"], ((ws + wn) / 2, hh)) for pl in folio_sheets}
        datums = [d for pl in folio_sheets if ruled[id(pl)] for s in ruled[id(pl)][0]
                  if (d := ruled_datum_ft(pl.page, s)) is not None]
        marks, map_face = {}, None
        if any(ruled.values()):
            # where the lines run: the letters in the margins of the folio's map
            for mp in plates:
                if mp in folio_sheets or not (map_face := _face(mp, bounds, m["scale"], exclude=[])):
                    continue
                marks = margin_letters(mp.page, map_face["corners_pt"])
                if any(marks.values()):
                    break
        strips: dict[int, tuple] = {}
        for pl in folio_sheets:
            if ruled[id(pl)] and not datums:
                log(f"{pl.name}: {len(ruled[id(pl)][0])} ruled section(s), but no base height read; not checked")
                continue
            if ruled[id(pl)]:
                if not map_face or not place_ruled(ruled[id(pl)][0], ruled[id(pl)][1], marks, map_face["corners_pt"]):
                    log(f"{pl.name}: {len(ruled[id(pl)][0])} ruled section(s), but the map's margin letters "
                        f"don't number them; not checked")
                    continue
                set_ruled_datum(ruled[id(pl)][0], max(set(datums), key=datums.count), m["scale"])
            pool: list[tuple] = []
            strips[id(pl)] = (list(_folio_strips(c, ngmdb_id, m, pl, bounds, n_samples, log, fixes, ruled[id(pl)], None if ruled[id(pl)] else pool)), pool)
        shift = _folio_together(c, [q for _, pool in strips.values() for q in pool], bounds, log)
        for pl in folio_sheets:
            if id(pl) not in strips:
                continue
            got, pool = strips[id(pl)]
            if shift and pool:
                got = _folio_strips(c, ngmdb_id, m, pl, bounds, n_samples, log, fixes, ruled[id(pl)], None, shift)
            for strip in got:
                # (strips are numbered as they are found: only one that still fails is the one looked at)
                if strip["status"] == "qa_fail" and (why := setaside.of_map(ngmdb_id).get((pl.sha[:16], strip["label"]))):
                    log(f"  {strip['label']}: set aside ({why}; sources/set_aside_sections.json)")
                    continue
                yield "strip", strip

    faces: dict[int, dict | None] = {}
    margins: dict[int, dict] = {}     # margin letters read per plate (_margin_trace)
    faceless: set[str] = set()     # plates a section's line was found on, with no map face round it
    for pl, s in found:       # in place: a kept placement knows a section by its place in `found` (placed.py)
        s.update(_lettered_surface(pl, s, False, log) or {})
    _letter_scales(plates, found, no_maps_of(plates, placed_map), m["scale"], log)
    # Each section, and with it the plates its line is not to be looked for on
    # again: a line found on another plate with no map face around it sends the
    # section back here to look elsewhere.
    aside = setaside.of_map(ngmdb_id)
    queue = []
    for pl, s in found:
        if why := aside.get((pl.sha[:16], s["label"])):
            log(f"  {s['label']}: set aside ({why}; sources/set_aside_sections.json)")
        else:
            queue.append((pl, s, frozenset()))
    # the map's section letters, for a plate read again closer (named in its prompt)
    map_letters = sorted({t["label"] for _, t in found if t.get("label")} |
                         {t["line_to"] for _, t in found if t.get("line_to")})
    unplaced: dict[int, list] = {}     # id(section) -> lines found on plates with no map face round them
    no_maps = no_maps_of(plates, placed_map)
    if no_maps and found:
        log(f"lines not looked for on {len(no_maps)} plate(s) the decision model calls no map: "
            + ", ".join(f"{o.name} ({o.sorted['kind']})" for o in plates if id(o) in no_maps))
    # The best reading kept so far of each letter on each sheet (a record is
    # one to a letter a sheet): a later one takes its place only if better
    # (_reading_rank). OF-2014-1063 reads two drawings as A on its sheet 1;
    # the second, a fail, was kept over the first, a pass, because it came
    # later.
    kept_readings: dict[tuple, tuple] = {}
    said = {"qa_pass": "pass", "qa_review": "review", "qa_fail": "fail", "needs_trace": "no line"}

    def keeps(pl, label: str, placement: str, rmse_ft: float | None) -> bool:
        new = _reading_rank(placement, rmse_ft)
        old = kept_readings.get((pl.sha, label))
        if old and old[0] <= new:
            log(f"  {label}: a reading of {label} on this sheet is kept already ({said[old[1]]}"
                + (f", RMSE {old[0][1]:.0f} ft" if old[0][1] < 1e9 else "") + f"); this one ({said[placement]}"
                + (f", RMSE {rmse_ft:.0f} ft" if rmse_ft is not None else "") + ") is not")
            return False
        kept_readings[(pl.sha, label)] = (new, placement)
        return True

    # A line on a map is one section's, the first placed on it as a pass or a
    # review: (plate, letter, its ends, sheet, plate name). Another section of
    # the letter, from another sheet, that finds it looks elsewhere. Bulletin
    # 1153's sections drawn at 1:48,000 (its plate 4) found, at twice their
    # length on the 1:24,000 map (plate 1), the lines of its sections at
    # 1:24,000 (plate 2), and failed there; theirs are on the 1:48,000 map.
    lines_taken: list[tuple] = []

    def settled(pl, s: dict, placement: str, later: list) -> None:
        """A section's last reading made: one that doesn't place as a pass or
        a review sends on its other readings to be checked next, the better
        kept (`keeps`): the line found before a bent one the ground failed,
        and the whole of a frame cut at its letters (_own_letters)."""
        if placement in ("qa_pass", "qa_review"):
            return
        for what, other, barred in reversed([x for x in later if x[1] is not None]):
            if what == "elsewhere":
                if not other.get("_from"):          # first the ground is asked (by_ground)
                    for_others[(pl.sha, s["label"])] = (pl, other, barred)
                    continue
            if what == "whole":
                other.update({k: s[k] for k in ("figure", "printed_scale") if k in s})
                log(f"  {s['label']}: cut at its letters, it is {'a fail' if placement == 'qa_fail' else 'without a line'}; "
                    f"the whole of what was read as it is checked too")
            queue.insert(0, (pl, other, barred))

    def later_of(s: dict) -> list:
        """A section's other readings, to check if this one doesn't place (settled)."""
        straight, barred = s.pop("_straight", (None, frozenset()))
        other, less = s.pop("_elsewhere", (None, frozenset()))
        return [("straight", straight, barred), ("whole", s.pop("_whole", None), frozenset()), ("elsewhere", other, less)]

    def try_elsewhere(pl, s: dict, tpl, method: str, evidence, barred: frozenset) -> None:
        """A section that doesn't fit along the line found for it on another
        plate, or on its own by less than both its letters: looked for again
        without that plate, once this reading is settled. A paper's sets of
        sections repeat their letters (PP 152 has five from A), and the first
        plate with a line is not always theirs. What is found there is taken
        only where the ground confirms it as it does a weak line, for it is a
        second try."""
        if tpl is (pl.parent if pl.rotation else pl) and _between_letters(method, evidence):
            return
        again = {k: v for k, v in s.items() if k not in _WORKING_KEYS}
        # (its letters read closer on every plate again only where they have been already)
        s["_elsewhere"] = (again | {"_second": "reread" if "+reread" in method else "as read", "_from": bool(s.get("_second"))},
                           barred | {id(tpl)})

    for_others: dict[tuple, tuple] = {}       # (sheet, letter) -> what to look for on the other plates, after by_ground

    def on_other_plates() -> bool:
        """The sections still not placed, to be looked for on the plates not tried."""
        for key, (pl, s, barred) in for_others.items():
            if key in unplaced_ones:
                log(f"  {s['label']}: looked for on the other plates too")
                queue.append((pl, s, barred))
        for_others.clear()
        return bool(queue)

    def untraced(pl, s: dict, why: str, lines: list | None = None):
        _as_read(s)
        later = later_of(s)
        if s.get("_second"):        # what was found on the first plate stands
            settled(pl, s, "needs_trace", later)
            return
        still_open(pl, s)
        if keeps(pl, s["label"], "needs_trace", None):
            s.pop("_bent_over", None)
            _drop_windows(s)
            yield "untraced", {"pl": pl, "s": s, "why": why, "lines": lines}
        settled(pl, s, "needs_trace", later)

    # Lines tried and what came of them, for the ground to place a plate by when
    # all sections have been checked (_by_the_ground): once, for the plates on
    # which none, or fewer than half, is a pass or a review.
    def by_points(plate: Plate) -> bool:
        """Whether a plate was placed by hand, by points on it (`review.placement_face`): it stays where that puts it."""
        return review.placed_plate(placed_map, plate.name) is not None

    tried: dict[int, dict] = {}         # id(plate) -> {"plate", "face", "lines": {(sheet, letter): ...},
                                        #               "good": {(sheet, letter): its error, ft}}
    by_ground_done = False

    def by_ground() -> bool:
        """The plates the ground places, their sections back in the queue with the lines found there."""
        nonlocal by_ground_done
        if by_ground_done:
            return False
        by_ground_done = True
        for t in tried.values():
            if by_points(t["plate"]):
                continue
            good = len(t["good"])
            if not t["lines"] or (good and len(t["lines"]) - good < max(2, good + 1)):
                continue
            # Where it is told by the topographic map it was drawn on, that is its place, whatever the ground makes of its sections.
            topo = None
            if not good:
                topo = t["face"] if (t["face"] or {}).get("topo_fit") else _by_topo(
                    c, t["plate"], [_middle(o["points"]) for o in t["lines"].values()], bounds, m["year"], m["scale"], log)
                if topo and topo is not t["face"] and t["face"]:
                    apart = _apart_mm(t["face"], datum_of(t["plate"], t["face"])[0], topo, [
                        p for o in t["lines"].values() if topomap.holds({"box": topo["box_px"]}, *_middle(o["points"])) for p in o["points"]],
                                      bounds, m["scale"])
                    log(f"  {t['plate'].name}: by {_topo_said(topo)} it lies {apart:.0f} mm from its map face ({t['face']['method']})")
                    if apart <= TOPO_APART_MM:
                        continue        # it lies right: its sections fail for another reason
                if topo is t["face"] and topo:
                    continue
            face = topo or _by_the_ground(c, t["plate"], [o | {"good": t["good"].get(k)} for k, o in t["lines"].items()], t["face"],
                                  bounds, m["scale"], log)
            if face:
                faces[(id(t["plate"]), "ground")] = face
                for o in t["lines"].values():
                    if topo and not topomap.holds({"box": topo["box_px"]}, *_middle(o["points"])):
                        continue        # on another map of the sheet
                    again = {k: v for k, v in o["s"].items() if k not in _WORKING_KEYS}
                    again["_given"] = (t["plate"], o["points"], o["method"], o["evidence"], face)
                    queue.append((o["pl"], again, frozenset()))
        # And on the plates that lie right, by the sections placed on them, the
        # lines of those that were not (_line_by_the_ground).
        if vision_mod.available():
            for (sha, letter), (pl, s) in unplaced_ones.items():
                fix = review.corrections(review.find(fixes, ngmdb_id, pl.sha, pl.number, review.place(s), letter, pl.member))
                if fix.get("line_lonlat") or s.get("bends") or s.get("bends_tried") or not s.get("axis"):
                    continue
                for t in tried.values():
                    if not t["good"] or not t["face"] or any(o[0] == id(t["plate"]) and o[1] == letter for o in lines_taken):
                        continue
                    own = own_scale(t["face"]) or m["scale"]
                    hit = _line_by_the_ground(c, t["plate"], t["face"], datum_of(t["plate"], t["face"])[0], bounds, s, letter,
                                              (fix.get("vertical_scale", 1.0), fix.get("shift_ft", 0.0)),
                                              s.get("printed_scale") or own,
                                              printed_frames(found, t["plate"]), [o[2] for o in lines_taken if o[0] == id(t["plate"])], log)
                    if hit:
                        queue.append((pl, s | {"_given": (*hit, t["face"])}, frozenset()))
                        break
        return bool(queue)

    kept_on: dict[tuple, int] = {}      # (sheet, letter) -> id(the plate its kept reading's line is on)
    laid_by_topo: set[tuple] = set()     # (sheet, letter) laid where another section's question put its plate

    def with_their_plate() -> bool:
        """The sections left on a plate as it was taken to lie, where an old
        topographic map, asked for another of its sections, puts it elsewhere: back in
        the queue with their lines, there. I-514-A's G was laid right by one, and F, on
        the same sheet, stayed 60 km off as a review (2026-12-26)."""
        for tid, t in tried.items():
            if by_points(t["plate"]) or not t["plate"].topo_face or t["plate"].topo_face == "not asked":
                continue
            for key, got in t.get("reads", {}).items():
                if kept_on.get(key) != tid or key in laid_by_topo or {"topo_fit", "land_fit"} & set(got["face"]):
                    continue
                laid_by_topo.add(key)
                o = got["line"]
                topo = _by_topo(c, t["plate"], [_middle(o["points"])], bounds, m["year"], m["scale"], log)
                apart = _apart_mm(got["face"], got["epsg"], topo, got["points"], bounds, m["scale"]) if topo else 0.0
                if apart <= 2 * TOPO_APART_MM:
                    continue
                log(f"  {key[1]}: by {_topo_said(topo)} its map lies {apart:.0f} mm from where it is taken to; laid there")
                again = {k: v for k, v in o["s"].items() if k not in _WORKING_KEYS}
                again |= {"_given": (t["plate"], o["points"], o["method"], o["evidence"], topo), "_moved": "printed"}
                queue.append((o["pl"], again, frozenset()))
        return bool(queue)

    by_sections_done = False

    def moved_together() -> bool:
        """The sheets whose sections agree that they lie a little off
        (`_moved_sheet`), their sections back in the queue with the lines they had."""
        nonlocal by_sections_done
        if by_sections_done:
            return False
        by_sections_done = True
        for tid, t in tried.items():
            if by_points(t["plate"]):
                continue
            groups: dict[int, list] = {}
            for key, got in t.get("reads", {}).items():
                if kept_on.get(key) == tid and not got["face"].get("ground_fit"):
                    groups.setdefault(id(got["face"]), []).append((key, got))
            for group in groups.values():
                asked = [(k[1], g) for k, g in group]
                face = _moved_sheet(c, t["plate"].name, asked, group[0][1]["face"], bounds, *datum_of(t["plate"], group[0][1]["face"]), log)
                # One laid along part of a longer line, where it fits the ground, has made up for the map's error by
                # that and speaks against moving it: the others are asked without it too, and believed where three
                # at least agree and none is against (Bulletin 787, 183 m off, but for its F and G. Of 167 plates with
                # such sections it is the only one; two that agree would have moved eight others, by up to 730 m).
                own = [(v, g) for v, g in asked if "_part_by_dem" not in g["method"]]
                if not face and OWN_LINES_LEAST <= len(own) < len(asked):
                    said: list[str] = []
                    face = _moved_sheet(c, t["plate"].name, own, group[0][1]["face"], bounds, *datum_of(t["plate"], group[0][1]["face"]), said.append)
                    by = face["moved_by_sections"] if face else {}
                    if len(set(by.get("sections", ()))) < OWN_LINES_LEAST or by["against"]:
                        face = None
                    for line in said if face else ():
                        log(line)
                for key, _ in group if face else ():
                    o = t["reads"][key]["line"]
                    again = {k: v for k, v in o["s"].items() if k not in _WORKING_KEYS}
                    again |= {"_given": (t["plate"], o["points"], o["method"], o["evidence"], face), "_moved": True}
                    queue.append((o["pl"], again, frozenset()))
        return bool(queue)

    followed_on: set[tuple] = set()     # (sheet, letter, id(face)) whose line has been followed on the map

    def followed() -> bool:
        """The sections that are not a pass by their numbers alone, those whose
        drawing says that its line bends where ours is straight, and those whose
        line is hardly on ink: their printed lines followed on the map (course.py), and back in the queue
        with what was found where the ground agrees with it better."""
        if not vision_mod.available():
            return False
        jobs = []
        for tid, t in tried.items():
            for key, got in t.get("reads", {}).items():
                if by_points(t["plate"]) or kept_on.get(key) != tid or (*key, id(got["face"])) in followed_on:
                    continue
                marks = got["line"]["s"].get("bends") or got["line"]["s"].get("bends_tried") or []
                followed_on.add((*key, id(got["face"])))
                if got["strict"] == "qa_pass" and not (marks and len(got["points"]) == 2):
                    ink, enough = _on_ink(t["plate"].page, got["points"], got["line"]["method"])
                    if ink >= enough:
                        continue
                jobs.append((t["plate"], key, got, *_course_asked(t["plate"].page, key[1], got, marks)))
        if not jobs:
            return False
        with ThreadPoolExecutor(6) as pool:
            replies = [[pool.submit(course.answered, q) for q in qs] for *_, qs in jobs]
            replies = [[r for f in fs if (r := f.result())] for fs in replies]
        for (plate, key, got, ends, _), said in zip(jobs, replies):
            new = _course(c, plate.page, got, ends, said, bounds, n_samples)
            if not new:
                continue
            log(f"  {key[1]}: {new['said']}")
            o = got["line"]
            again = {k: v for k, v in o["s"].items() if k not in _WORKING_KEYS}
            method = o["method"] if "+followed" in o["method"] else f"{o['method']}+followed"
            again |= {"_given": (plate, new["points"], method, o["evidence"], got["face"]), "_moved": "printed" if new["certain"] else True,
                      "line_followed": new["record"]}
            queue.append((o["pl"], again, frozenset()))
        return bool(queue)

    lengthened_on: set[tuple] = set()       # (sheet, letter, id(face)) whose line has been tried at its drawing's length

    def longer() -> bool:
        """The sections that don't pass and whose drawings are longer than their
        lines, back in the queue where a line of their own length fits (`_lengthened`)."""
        for tid, t in tried.items():
            for key, got in list(t.get("reads", {}).items()):
                if by_points(t["plate"]) or kept_on.get(key) != tid or (*key, id(got["face"])) in lengthened_on or got["strict"] == "qa_pass":
                    continue
                lengthened_on.add((*key, id(got["face"])))
                new = _lengthened(c, got, bounds, n_samples)
                if not new:
                    continue
                log(f"  {key[1]}: {new['said']}")
                o = got["line"]
                again = {k: v for k, v in o["s"].items() if k not in _WORKING_KEYS}
                again |= {"_given": (t["plate"], new["points"], f"{o['method']}+{new['how']}", o["evidence"], got["face"]), "_moved": True}
                queue.append((o["pl"], again, frozenset()))
        return bool(queue)

    by_eye_round = 0

    def by_eye() -> bool:
        """The sections still not placed whose printed line's ends were read off
        the plate by eye (`lineends.py`), back in the queue with the line between them:
        with their drawings as first read, and those that leaves with them as read
        again (`seen_again`). One after the other: of two that both fail on the line
        as it is only the nearer is carried on to its length (PP 152's T)."""
        nonlocal by_eye_round
        while by_eye_round < 2:
            by_eye_round += 1
            if by_eye_on(by_eye_round == 2):
                return True
        return False

    def by_eye_on(seen: bool) -> bool:
        for (sha, letter), e in lineends.of_map(ngmdb_id).items():
            named = e["letters"] or [letter, None]      # (the letters its drawing has, where it was read under another's)
            key = next((k for k in unplaced_ones if k[0].startswith(sha) and k[1] in (letter, named[0])), None)
            if key and named[0] != key[1] and kept_readings.get((key[0], named[0]), (0, ""))[1] in ("qa_pass", "qa_review"):
                continue
            tpl = next((o for o in plates if not o.rotation and lineends.stem(o.name) == lineends.stem(e["plate"]) and o.name.endswith(" p1")), None)
            if not key or not tpl:
                continue
            open_now = [(pl, s) for pl, s in readings.get(key, {}).values() if s.get("axis") and bool(s.get("seen_again")) == seen and not review.corrections(
                review.find(fixes, ngmdb_id, pl.sha, pl.number, review.place(s), key[1], pl.member)).get("line_lonlat")]
            if not open_now:
                continue
            pts = [[x / tpl.scale, y / tpl.scale] for x, y in e["course_pt"] or e["ends_pt"]]
            t = tried.setdefault(id(tpl), {"plate": tpl, "face": None, "lines": {}, "good": {}})
            face = review.placement_face(review.placed_plate(placed_map, tpl.name), tpl.page.rect) if by_points(tpl) else t["face"]
            if not face or (face.get("method") == "graticule_fit" and not _holds_line(face, _middle(pts))):
                face = _place_plate(tpl, pts, _middle(pts), bounds, m["scale"], printed_frames(found, tpl), turned_copies, log)
                face = _by_land_grid(c, tpl, face, pts, bounds, m["scale"], log) or \
                    _by_topo(c, tpl, [_middle(pts)], bounds, m["year"], m["scale"], log)
            if not face:
                log(f"  {key[1]}: the ends of its line were read by eye on {tpl.name}, which nothing places")
                continue
            log(f"  {key[1]}: the line {'as followed' if e['course_pt'] else 'between its ends as read'} by eye on {tpl.name} is tried"
                + (f"; its drawing is {named[0]} to {named[1]}" if e["letters"] else ""))
            if named[0] != key[1]:
                mislettered[(key[0], named[0])] = key[1]
            # what was tried on the line it had is to be tried on this one
            for done in (followed_on, lengthened_on, laid_by_topo):
                done -= {k for k in done if k[:2] == key}
            for pl, s in open_now:
                again = {k: v for k, v in s.items() if k not in _WORKING_KEYS}
                again["_given"] = (tpl, pts, "by_eye", {"ends_read": "eye", "bends": bool(e["bends"]) and not e["course_pt"]}, face)
                if e["letters"]:
                    again["label"], again["line_to"] = named
                queue.append((pl, again, frozenset()))
        return bool(queue)

    seen_again_done = False
    mislettered: dict[tuple, str] = {}      # (sheet, the letter its drawing has) -> the letter it had been read with

    def seen_again() -> bool:
        """The sections still not placed, their drawings read again by the vision model
        (`drawing.py`: where they begin and end, their letters, land surface and heights),
        back in the queue: on the line each had, and with its line looked for afresh. The
        ground says which reading is kept."""
        nonlocal seen_again_done
        if seen_again_done or not SEE_AGAIN or not drawing.available():
            return False
        seen_again_done = True
        jobs = []
        for key in list(unplaced_ones):
            if kept_readings.get(key, (0, ""))[1] in ("qa_pass", "qa_review"):
                continue        # (a second drawing read as a letter that has been placed)
            for pl, s in list(readings.get(key, {}).values()):
                if s.get("axis") and s.get("frame_pt") and not s.get("printed_scale") and not review.corrections(
                        review.find(fixes, ngmdb_id, pl.sha, pl.number, review.place(s), key[1], pl.member)):
                    jobs.append((key, pl, s))
        jobs = jobs[:SEEN_AGAIN_MOST]
        if not jobs:
            return False
        with ThreadPoolExecutor(3) as pool:
            got = list(pool.map(lambda j: drawing.read(j[1].page, j[2]["frame_pt"], j[0][1]), jobs))
        for (key, pl, s), new in zip(jobs, got):
            if not new:
                continue
            letter = new["letter"] or key[1]
            if letter != key[1]:
                if (pl.sha, letter) in kept_readings and kept_readings[(pl.sha, letter)][1] in ("qa_pass", "qa_review") or \
                        (pl.sha[:16], letter) in aside:
                    continue
                mislettered[(pl.sha, letter)] = key[1]
            log(f"  {key[1]}: its drawing read again by the vision model: {new['said']}")
            for k, axes in enumerate(_heights_seen(s, new)):
                again = {k: v for k, v in s.items() if k not in _WORKING_KEYS and k not in _NOT_SEEN_AGAIN}
                again |= {"label": letter, "frame_pt": new["frame_pt"], "extent_x_pt": new["extent_x_pt"],
                          "surface_pt": new["surface_pt"], "surface_method": "vector" if s.get("_fills") else "pixels/vision", "surface_line": True, "base_y_pt": new["base_y_pt"],
                          "seen_again": {k: new[k] for k in ("letters", "ink", "sure")} | {"heights": axes["from"]},
                          "axis": axes["axis"], "axis_right": axes["axis_right"]}
                if new.get("line_to"):
                    again["line_to"] = new["line_to"]
                if s.get("_fills"):     # its shapes: all in the drawing as it is now, and none beside it or under its foot (GMS-13's E, F under it)
                    f = pymupdf.Rect(new["frame_pt"])
                    here = Polygon([(f.x0 - 2, f.y0 - IN), (f.x1 + 2, f.y0 - IN), (f.x1 + 2, f.y1 + 3), (f.x0 - 2, f.y1 + 3)])
                    shapes = _vector_fills(pl.drawings, f) if pl.drawings else s["_fills"]
                    cut = [(g.intersection(here), col) for g, col in shapes]
                    again["_fills"] = [(g, col) for g, col in cut if not g.is_empty and g.area > 0.5]
                    again |= _fills_under(again, new["surface_pt"])
                if letter == key[1]:
                    for t in tried.values():
                        o = t.get("reads", {}).get(key)
                        if o and kept_on.get(key) == id(t["plate"]):
                            queue.append((pl, again | {"_given": (t["plate"], o["line"]["points"], o["line"]["method"], o["line"]["evidence"],
                                                                  o["face"]), "_if_open": True}, frozenset()))
                queue.append((pl, again | {"_if_open": True}, frozenset()))
            for done in (followed_on, lengthened_on, laid_by_topo):
                done -= {k for k in done if k[:2] == key}
        return bool(queue)

    by_bar_done = False

    def by_bar() -> bool:
        """The sections still not placed that have a graphic scale by them that is
        not their map's (`scalebar.py`), back in the queue as drawn at it:
        WSP 1695's, at 1:12,000 by the bar beside them, under maps at 1:31,680."""
        nonlocal by_bar_done
        if by_bar_done:
            return False
        by_bar_done = True
        bars: dict[int, list] = {}
        for key in list(unplaced_ones):
            for pl, s in list(readings.get(key, {}).values()):
                if s.get("printed_scale") or not s.get("axis") or not s.get("frame_pt") or review.corrections(
                        review.find(fixes, ngmdb_id, pl.sha, pl.number, review.place(s), key[1], pl.member)).get("line_lonlat"):
                    continue
                if id(pl) not in bars:
                    bars[id(pl)] = scalebar.page_bars(pl.page, pl.words, pl.prof["kind"] != "vector")
                scales = scalebar.for_drawing(bars[id(pl)], s["frame_pt"], m["scale"], STANDARD_SCALES)
                if len(scales) > 1:     # one of them can be the bar of the map on the same sheet
                    its_map = _scale_by_coordinates(pl.parent if pl.rotation else pl, bounds, m["scale"])
                    scales = [v for v in scales if not its_map or abs(v / its_map - 1) > SAME_RATIO]
                for scale in scales[:BARS_TRIED]:
                    log(f"  {key[1]}: a bar scale by its drawing makes it 1:{scale:,}, not the map's 1:{m['scale']:,}; tried so")
                    again = {k: v for k, v in s.items() if k not in _WORKING_KEYS and k != "letter_ratio"}
                    queue.append((pl, again | {"printed_scale": scale, "scale_by": "bar"}, frozenset()))
            if queue:
                for done in (followed_on, lengthened_on, laid_by_topo):
                    done -= {k for k in done if k[:2] == key}
        return bool(queue)

    readings: dict[tuple, dict] = {}            # (sheet, letter) -> each reading of it that was not placed: (plate, section)
    unplaced_ones: dict[tuple, tuple] = {}      # (sheet, letter) -> (plate, the section): those not a pass or a review

    def still_open(pl, s: dict) -> None:
        unplaced_ones[(pl.sha, s["label"])] = (pl, {k: v for k, v in s.items() if k not in _WORKING_KEYS})
        # (a sheet can give two readings of one letter: each is kept, by where its drawing is)
        readings.setdefault((pl.sha, s["label"]), {})[
            (s.get("printed_scale"), (s.get("seen_again") or {}).get("heights"), *(round(v / 20) for v in s.get("extent_x_pt") or s["frame_pt"]))] = \
            unplaced_ones[(pl.sha, s["label"])]

    def datum_of(tpl, face: dict | None = None) -> tuple:
        if face and face.get("land_fit"):
            return 4269, "placed by BLM's land grid, on NAD83"
        if face and face.get("topo_fit"):
            return 4269, "placed by USGS topographic maps, on NAD83"
        if face and face.get("method") == "reviewer_placement":
            by_ai = (face.get("placement") or {}).get("made_by") == "ai"
            return 4269, f"map placed by {'an AI assistant' if by_ai else 'a reviewer'} on a NAD83 base map"
        epsg, note = detect_datum(" ".join(w[4] for w in tpl.words))
        return (epsg, note) if epsg else (4267, "not stated; assumed NAD27 (USGS topo bases before the 1990s)")

    while queue or longer() or followed() or by_ground() or with_their_plate() or on_other_plates() or moved_together() or seen_again() or by_bar() or by_eye():
        pl, s, barred = queue.pop(0)
        letter = _resolve_letter(s, plates, taken)
        if not letter:
            log(f"  section on {pl.name} has no letter and no unclaimed trace; skipped")
            continue
        if why := aside.get((pl.sha[:16], letter)):      # (one whose letter was not known until now)
            log(f"  {letter}: set aside ({why}; sources/set_aside_sections.json)")
            continue
        s["label"] = letter
        if s.pop("_if_open", False) and kept_readings.get((pl.sha, letter), (0, ""))[1] in ("qa_pass", "qa_review"):
            continue        # (another of the readings it was given has been placed)
        trace = fallback = None
        line_found = None      # (plate, its ends) as found, before any part of it is taken
        # The section's length on the map, in points: its paper length, unless
        # it says it is drawn at another scale than the map.
        sec_scale = s.get("printed_scale") or m["scale"]
        # Where the letters over its drawing stand further apart than the
        # surface read (_own_letters), their distance.
        width = s.get("line_span_pt") or (s["extent_x_pt"][1] - s["extent_x_pt"][0])
        Lp = width * sec_scale / m["scale"]
        if sec_scale != m["scale"]:
            log(f"  {letter}: drawn at 1:{sec_scale:,} ({'by a bar scale' if s.get('scale_by') == 'bar' else 'printed with it'}), not the map's 1:{m['scale']:,}")
        plate_scales: dict[int, int] = {}

        def Lp_of(cand, s=s, width=width, sec_scale=sec_scale, Lp=Lp, plate_scales=plate_scales):
            """The section's length on a plate: at the one scale the plate
            prints, for a section whose own scale is printed (PP 349-D's
            sections at 1:48,000 have their lines on its plate 3 at 1:24,000,
            twice their length); else at the map's."""
            k = s.get("letter_ratio", {}).get(id(cand))
            if k:
                return width * k
            if not s.get("printed_scale"):
                return Lp
            if id(cand) not in plate_scales:
                o = cand.parent if cand.rotation else cand
                plate_scales[id(cand)] = plate_scale(o) or _scale_by_coordinates(o, bounds, m["scale"]) or m["scale"]
            return width * sec_scale / plate_scales[id(cand)]
        # A reviewer's corrections to this drawing (review.py): a line drawn on
        # a map replaces the search for one, and the map face with it.
        fix = review.corrections(review.find(fixes, ngmdb_id, pl.sha, pl.number, review.place(s), letter, pl.member))
        placed = fix.get("line_lonlat")
        # A reviewer's height: a factor on elevations about sea level, then feet added.
        lift = (fix.get("vertical_scale", 1.0), fix.get("shift_ft", 0.0))
        given = s.pop("_given", None)       # its line on a plate the ground has placed since (by_ground), or as followed there
        same_place = s.pop("_moved", False)
        _as_read(s)
        s.pop("slant_by", None)
        # plates on which the line from its one letter read has been turned down
        one_no = s.get("_one_letter", frozenset())
        if placed:
            by_ai = fix.get("line_made_by") == "ai"
            who = "an AI assistant" if by_ai else "a reviewer"
            log(f"  {letter}: line placed by {who} ({len(placed)} points)")
            tpl, tpts, tmethod, tscore = None, None, "reviewer+by_ai" if by_ai else "reviewer", None
            face = {"method": "reviewer", "source": f"line placed by {who}", "size_check": {"max_size_error": 0.0}}
            epsg, datum_note = 4269, f"line placed by {who} on a NAD83 map"
        elif given:
            tpl, tpts, tmethod, tscore, face = given
            line_found = (tpl, (list(tpts[0]), list(tpts[-1])))
            line_as = {"pl": pl, "s": dict(s), "points": [list(q) for q in tpts], "method": tmethod, "evidence": tscore}
            to_ll = PageToLonLat(face["corners_pt"], bounds, face.get("corners_lonlat"))
            epsg, datum_note = datum_of(tpl, face)
            if face.get("land_fit") and "map_by_land_grid" not in tmethod:
                tmethod = f"{tmethod}+map_by_land_grid"
            if face.get("topo_fit") and "map_by_topo" not in tmethod:
                tmethod = f"{tmethod}+map_by_topo"
            if face.get("method") == "reviewer_placement" and "map_placed" not in tmethod:
                tmethod = f"{tmethod}+map_placed" + ("_by_ai" if (face.get("placement") or {}).get("made_by") == "ai" else "")
            if face.get("ground_fit"):
                tmethod = f"{tmethod}+map_by_dem"
                line_m = LineString(tpts).length / IN * 0.0254 * face["ground_fit"]["scale"]
                true = abs(axis_from_dict(s["axis"]).ft_per_pt) * 12 * IN       # the scale at which it is drawn true
                if abs((s["extent_x_pt"][1] - s["extent_x_pt"][0]) / IN * 0.0254 * true / line_m - 1) < 0.12:
                    # A mine's sections can be drawn larger or smaller than the plan their lines are on
                    # (Bulletin 1010's Argentena: at 1:1,210, the plan at 1:847)
                    sec_scale = round(true)
                    if abs(true / face["ground_fit"]["scale"] - 1) > 0.02:
                        log(f"  {letter}: drawn true at 1:{sec_scale:,}, which makes it as long as its line on the plate at "
                            f"1:{face['ground_fit']['scale']:,}")
                elif s.get("letter_ratio", {}).get(id(tpl)):
                    sec_scale = round(face["ground_fit"]["scale"] * s["letter_ratio"][id(tpl)])
                    s["scale_by_letters"] = sec_scale
                epsg, datum_note = 4269, "map placed by the heights of the ground, which are on NAD83"
            elif face.get("moved_by_sections"):
                tmethod = f"{tmethod}+map_moved_by_dem"
                epsg, datum_note = 4269, face["moved_by_sections"]["note"]
        else:
            # The section's own plate first, by every method that finds a drawn
            # line, and only then the map's other plates: a paper's second plate
            # can hold another map with a section of the same letter (PP 413's
            # plate 2 has its own A-A′, which took plate 1's A).
            own = pl.parent if pl.rotation else pl
            # Of the other plates, not one that has a section of this letter of
            # its own: its line of that letter is that section's (Bulletin 1131's
            # plate 4 is a mine plan with its own A and B, and each plate's A was
            # laid on the other's line; PP 489 letters three plates from A). Nor
            # one already tried and found to have no map around the line.
            others = [o for o in plates if o is not own and id(o) not in barred and id(o) not in no_maps and not any(
                (p.parent if p.rotation else p) is o and t is not s and t.get("label") == letter for p, t in found)]
            first = [own] if id(own) not in barred else []
            # Back here after a line was turned down by the ground, with
            # straight lines of its length that stop at both ends still to try
            # (linefind.py): those, and not every method again.
            windows_only = s.get("_windows_only", False)
            for printed in (() if windows_only else (first, others)):
                for cand in printed:
                    pts, method, score = find_trace(cand.page, cand.words, cand.drawings, letter,
                                                    cand.used_labels, expected_len_pt=Lp_of(cand))
                    if method == "pixels" and id(cand) in s.get("_neat_line", ()):
                        continue
                    if pts and method != "labels":
                        trace = (cand, pts, method, score)
                        break
                    if pts and fallback is None:
                        fallback = (cand, pts, method, score)
                Lt = Lp_of(trace[0]) if trace else Lp
                if trace and trace[2].startswith("pixels") and Lt > 0 and len(trace[1]) == 2 and \
                        LineString(trace[1]).length < 0.95 * Lt:
                    # A straight dark-pixel line shorter than its section may stop
                    # short of a stretch it can't see: follow its ink on outward.
                    ext = extend_line(trace[0].page, trace[1], Lt - LineString(trace[1]).length)
                    if LineString(ext).length > LineString(trace[1]).length + 0.1 * IN:
                        log(f"  {letter}: pixel trace followed on from "
                            f"{LineString(trace[1]).length / Lt:.2f}× to {LineString(ext).length / Lt:.2f}× the section")
                        trace = (trace[0], ext, trace[2] + "+extended", trace[3])
                if trace and trace[2].startswith("pixels") and Lt > 0:
                    # A dark-pixel line between OCR letters that's far from the
                    # section's length is suspect (GMS-13 D: 0.78). If the vision-read
                    # letters give a line of the right length, it wins.
                    r0 = LineString(trace[1]).length / Lt
                    if not 0.8 <= r0 <= 1.25:
                        for cand in printed:
                            hit = vision_trace(cand.page, f"{cand.sha}:p{cand.number}:k{cand.scale:.4f}", letter,
                                               Lp_of(cand),
                                               exclude=printed_frames(found, cand), partner=s.get("line_to"),
                                               one_letter=False)
                            ratio = hit[1]["length_vs_section"] if hit else None
                            if ratio is not None and 0.9 <= ratio <= 1.1:
                                log(f"  {letter}: pixel trace {r0:.2f}× the section's length; "
                                    f"vision-read letters give {ratio:.2f}×")
                                pts = [list(c) for c in LineString(hit[0]).simplify(1.0).coords]
                                trace = (cand, pts, _vision_method(hit[1]), hit[1])
                                break
                if not trace:
                    # Line first: a straight line of the section's length on a map face,
                    # confirmed by its end letters read by OCR.
                    for cand in printed:
                        hit = line_first_trace(cand.page, Lp_of(cand), letter, exclude=printed_frames(found, cand))
                        if hit:
                            trace = (cand, hit[0], "line_letters", None)
                            break
                if not trace:
                    # The end letters read by a vision model, and the drawn line traced
                    # between them (vtrace.py). Within a factor of two of the section's
                    # length; the 3DEP check judges the rest.
                    # Of several plates' lines, one between two letters before one
                    # from a single letter, then the nearest the section's length:
                    # PP 152 letters five sets of sections A to K on nine maps.
                    hits = []
                    for cand in printed:
                        hit = vision_trace(cand.page, f"{cand.sha}:p{cand.number}:k{cand.scale:.4f}", letter,
                                           Lp_of(cand), exclude=printed_frames(found, cand), partner=s.get("line_to"),
                                           one_letter=id(cand) not in one_no)
                        ratio = hit[1]["length_vs_section"] if hit else None
                        if hit and (ratio is None or 0.5 <= ratio <= 2.0):
                            hits.append((bool(hit[1].get("anchored")), abs(math.log(ratio)) if ratio else 0.7, len(hits),
                                         cand, hit))
                            if not hits[-1][0] and hits[-1][1] <= 0.03:
                                break
                    if hits:
                        _, _, _, cand, hit = min(hits, key=lambda h: h[:3])
                        trace = _found_line(cand, hit, letter, s.get("line_to"), log)
                if not trace:
                    # One end letter read on the plate, the other read close up at the
                    # far end of a line of its length leaving it (vtrace.close_letter_line):
                    # letters too small for the plate's tiles on hairlines of old scans.
                    for cand in printed:
                        hit = close_letter_line(cand.page, f"{cand.sha}:p{cand.number}:k{cand.scale:.4f}", letter,
                                                s.get("line_to"), Lp_of(cand), exclude=printed_frames(found, cand),
                                                log=log)
                        if hit:
                            log(f"  {letter}: a line from its letter on {cand.name}, the other end's letter read "
                                f"close up ({hit[1]['length_vs_section']:.2f}× the section's length, line "
                                f"{hit[1]['rank']} of its length from the letter)")
                            trace = (cand, hit[0], "vision_close_letter", hit[1])
                            break
                if not trace:
                    # A line from edge to edge, lettered in the margins, one end read
                    for cand in printed:
                        hit = _margin_trace(cand, letter, s.get("line_to"), Lp_of(cand), printed_frames(found, cand),
                                            lambda cand=cand: _face(cand, bounds, m["scale"], exclude=[]), margins)
                        if hit:
                            log(f"  {letter}: one end read on {cand.name}, the other a margin letter "
                                f"{hit[1]['length_vs_section']:.2f}× the section's length from it")
                            trace = (cand, hit[0], "margin_letters", hit[1])
                            break
                if not trace and classify.available("lines"):
                    # The straight lines of its length, each shown to the decision
                    # model; the one it is sure is the section's (classify.is_line).
                    for cand in printed:
                        hit = clef_line(cand, Lp_of(cand), letter, printed_frames(found, cand), log)
                        if hit:
                            log(f"  {letter}: the decision model takes a line of its length on {cand.name} for its "
                                f"line ({hit[1]['p']:.2f}, of {hit[1]['candidates']})")
                            trace = (cand, hit[0], "clef_line", hit[1])
                            break
                if not trace and REREAD and s.get("_second") != "as read":
                    # Its letters still unread: each scanned map plate read again closer,
                    # the whole plate, naming the map's section letters as they were before
                    # this search (vtrace.section_labels_closer: the same tiles and prompt
                    # each run, so read once); then the letter pairs, and a letter with its
                    # far end read close up, as above.
                    wanted = sorted(set(map_letters) | {letter} | ({s["line_to"]} if s.get("line_to") else set()))
                    for cand in printed:
                        if cand.prof["kind"] == "vector" or _no_map(cand):
                            continue
                        closer = (wanted, None)
                        ckey = f"{cand.sha}:p{cand.number}:k{cand.scale:.4f}"
                        hit = vision_trace(cand.page, ckey, letter, Lp_of(cand), exclude=printed_frames(found, cand),
                                           partner=s.get("line_to"), closer=closer, one_letter=id(cand) not in one_no)
                        ratio = hit[1]["length_vs_section"] if hit else None
                        if hit and (ratio is None or 0.5 <= ratio <= 2.0):
                            got = _found_line(cand, hit, letter, s.get("line_to"), log)
                            trace = (*got[:2], got[2] + "+reread", got[3])
                        else:
                            hit = close_letter_line(cand.page, ckey, letter, s.get("line_to"), Lp_of(cand),
                                                    exclude=printed_frames(found, cand), log=log, closer=closer)
                            if hit:
                                trace = (cand, hit[0], "vision_close_letter+reread", hit[1])
                        if trace:
                            log(f"  {letter}: its letters read again closer on {cand.name} "
                                f"({trace[2]}, {trace[3]['length_vs_section']:.2f}× the section's length)")
                            break
                if trace:
                    break
            printed = first + others
            # Where its drawing marks bends (BEND IN SECTION), a straight line
            # is not its line: the line with those bends, from its letters,
            # where nothing found one or what was found is straight, or bends
            # but lies less on ink.
            if "bends" not in s:
                s["bends"] = bend_marks(pl.page, pl.words, s, ocr=pl.prof["kind"] != "vector") \
                    if vision_mod.available() else []
                if s["bends"]:
                    log(f"  {letter}: its drawing bends at {', '.join(f'{b:.2f}' for b in s['bends'])} of its width")
            if s["bends"] and not windows_only and (not trace or not trace[2].startswith("stroke")):
                # (on scans: a vector map's strokes keep a line's bends, and
                # find_trace follows them)
                for cand in (c for c in printed if c.prof["kind"] != "vector"):
                    hit = bent_line(cand.page, f"{cand.sha}:p{cand.number}:k{cand.scale:.4f}", letter,
                                    s.get("line_to"), Lp_of(cand), s["bends"], _runs_back(s),
                                    exclude=printed_frames(found, cand))
                    if hit and trace and len(trace[1]) > 2 and trace[0].prof["kind"] != "vector":
                        # A line another method followed round its own bends
                        # stands unless the bent one is more on ink (C-97-A's C:
                        # 0.96 against 0.79; PP 414-F's G: 0.54 against 0.87).
                        had = line_coverage(trace[0].page, trace[1])
                        if had >= hit[1]["coverage"]:
                            log(f"  {letter}: a line with its {len(s['bends'])} bend(s) on {cand.name} is "
                                f"{hit[1]['coverage']:.2f} on ink, the line {trace[2]} found {had:.2f}; that one kept")
                            break
                    if hit:
                        both = hit[1]["letters_read"] == "both"
                        log(f"  {letter}: a line with its {len(s['bends'])} bend(s) on {cand.name}, from "
                            f"{'both its letters' if both else 'one letter'} ({hit[1]['coverage']:.2f} on ink)"
                            + (f", not the line {trace[2]} found" if trace else ""))
                        if trace:
                            s["_bent_over"] = True     # the line found before, to go back to
                        trace = (cand, hit[0], "bent_letters" if both else "bent_letter", hit[1])
                        break
            if not trace and not windows_only:
                # The only straight line of the section's length (letters unread).
                # A straight line between two OCR'd letters, the weakest evidence,
                # is the fallback after this.
                for cand in printed:
                    hit = length_only_trace(cand.page, Lp_of(cand), exclude=printed_frames(found, cand))
                    if hit:
                        trace = (cand, hit[0], "line_length", None)
                        break
            trace = trace or fallback
            if not trace and linefind.ON and not s.get("_second"):
                # Nothing found, or what was found turned down by the ground:
                # the best straight lines of its length that stop at both ends,
                # one after another (linefind.py; BSGX_WINDOW_LINES=off turns it off).
                trace = _window_line(s, printed, Lp_of, found, barred, letter, log)
            if not trace:
                whys = s.get("_whys") or []
                log(f"  {letter}: no {letter}/{s.get('line_to') or letter + '′'} line found on any map face" +
                    (f" that fits the ground ({len(whys)} turned down)" if whys else "") + "; queued as needs_trace")
                yield from untraced(pl, s, "; then ".join(whys) if whys else "no line found on any plate of the map",
                         unplaced.get(id(s)))
                continue
            tpl, tpts, tmethod, tscore = trace
            ends = (list(tpts[0]), list(tpts[-1]))
            owner = next((o for o in lines_taken if o[0] == id(tpl) and o[1] == letter and o[3] != pl.sha
                          and _same_line(o[2], ends)), None)
            if owner:
                log(f"  {letter}: its line on {tpl.name} is {letter}'s of {owner[4]}, placed there already; "
                    f"looking again without that plate")
                queue.insert(0, (pl, s, barred | {id(tpl)}))
                continue
            line_found = (tpl, ends)
            line_as = {"pl": pl, "s": dict(s), "points": [list(q) for q in tpts], "method": tmethod, "evidence": tscore}
            on = tried.setdefault(id(tpl), {"plate": tpl, "face": None, "lines": {}, "good": {}})
            if s.get("_second"):
                pass
            elif not tmethod.startswith(("line_length", "line_window", "clef_line")) or (pl.sha, letter) not in on["lines"]:
                # (a copy: nothing its naming puts in the section after is to be found here)
                on["lines"][(pl.sha, letter)] = {"pl": pl, "s": dict(s), "letter": letter, "points": [list(q) for q in tpts],
                                                 "method": tmethod, "evidence": tscore, "lift": lift}
            key = id(tpl)
            mid = list(LineString(tpts).interpolate(0.5, normalized=True).coords[0])
            if faces.get(key) and faces[key].get("method") == "graticule_fit" and not _holds_line(faces[key], mid):
                # The plate's label fit was made for another section's line, on
                # another of its maps (PP 478's plates 3 and 5 carry two, labeled
                # alike): this line gets a fit of its own.
                key = (id(tpl), round(mid[0]), round(mid[1]))
            elif key in faces and faces[key] is None and not placed:
                # No face was found for another section's line on this plate;
                # its labels may still place this one (Bulletin 1153's plate 3:
                # G's line held by no fit, B's and D's by one at 1:48,000).
                key = (id(tpl), round(mid[0]), round(mid[1]))
                if key not in faces:
                    g = _label_face(tpl, bounds, m["scale"], holds=[mid])
                    held = g and g["graticule_fit"]["holds"] and Polygon(
                        [g["corners_pt"][c] for c in ("tl", "tr", "br", "bl")]).buffer(0.5 * IN).contains(Point(mid))
                    faces[key] = g if held else _by_coordinates(tpl, None, tpts, bounds, m["scale"], log)
                    if held:
                        f = g["graticule_fit"]
                        log(f"  {tpl.name}: georeferenced for {letter}'s line from {g['source']} (RMS {f['rms_pt']} pt, "
                            f"page at {f['k']:.3f}×, turned {f['turn_deg']:+.2f}°)")
            if key not in faces and by_points(tpl):
                # The reviewer's placement in place of the search for a face (SPEC.md §10.5).
                faces[key] = review.placement_face(review.placed_plate(placed_map, tpl.name), tpl.page.rect)
                log(f"  {tpl.name}: {faces[key]['source']}")
            if key not in faces:
                faces[key] = _place_plate(tpl, tpts, mid, bounds, m["scale"], printed_frames(found, tpl), turned_copies, log)
                faces[key] = _by_land_grid(c, tpl, faces[key], tpts, bounds, m["scale"], log)
                if not faces[key]:
                    faces[key] = _by_topo(c, tpl, [_middle(tpts)], bounds, m["year"], m["scale"], log)
                    if faces[key]:
                        log(f"  {tpl.name}: placed by {_topo_said(faces[key])}")
            face = faces[key]
            on["face"] = on["face"] or face
            if not face and not placed:
                faceless.add(tpl.name)
                unplaced.setdefault(id(s), []).append(
                    {"plate": tpl.name, "points": [[round(float(x), 1), round(float(y), 1)] for x, y in tpts],
                     "method": tmethod})
            if not face and not placed and tpl is own and _between_letters(tmethod, tscore):
                # Its line is there, on a plan that prints nothing to place it by:
                # any other plate's line of that letter is another section's
                # (nine sections of Bulletin 1010's mines, each lettered on its
                # own plan, were laid on the Argentena map's A-A′ and C-C′).
                why = (f"its line is on the map on its own sheet ({tpl.name}), between its letters; no coordinates read "
                       f"there place it")
                log(f"  {letter}: {why}; queued as needs_trace")
                yield from untraced(pl, s, why, unplaced.get(id(s)))
                continue
            if not face and not placed and id(tpl) not in barred:
                # A line on a plate with no map to it: look again without that
                # plate. Bulletin 1142-F's C found one on a sheet of columnar
                # sections; I-589's A and C found theirs on their own plate, a
                # sheet of sections, with the maps on five others.
                log(f"  {letter}: no map face found around its line on {tpl.name}; looking again without that plate")
                queue.insert(0, (pl, s, barred | {id(tpl)}))
                continue
            if not face:
                log(f"  {letter}: no map face found around its line on {tpl.name}; queued as needs_trace")
                yield from untraced(pl, s, f"a line was found on {tpl.name}, which has no map face round it", unplaced.get(id(s)))
                continue
            to_ll = PageToLonLat(face["corners_pt"], bounds, face.get("corners_lonlat"))
            k = s.get("letter_ratio", {}).get(id(tpl))
            if k:
                # its own scale, by its letters on the plate its line is on (_letter_scales)
                sec_scale = round((own_scale(face) or m["scale"]) * k)
                s["scale_by_letters"] = sec_scale
            # A line found from its labels can run on past the neatline to a label in
            # the margin; the section only covers the part on the map.
            quad = Polygon([face["corners_pt"][k] for k in ("tl", "tr", "br", "bl")])
            line = LineString(tpts)
            clipped = line.intersection(quad.buffer(0.5))
            # (a face fitted to labels is a box of latitude and longitude, not the map's edge)
            # (nor is one laid by the land grid, whose box is its townships'; nor does a line the ground lengthened stop there)
            if face.get("method") != "graticule_fit" and not face.get("land_fit") and not face.get("topo_fit") and \
                    not {"lengthened", "uncut"} & set(tmethod.split("+")) and not clipped.is_empty and \
                    clipped.geom_type == "LineString" and clipped.length < line.length - 1:
                tpts = [list(xy) for xy in clipped.coords]
                tmethod = f"{tmethod}+clipped"
            if face.get("method") == "reviewer_placement":
                tmethod = f"{tmethod}+map_placed" + ("_by_ai" if (face.get("placement") or {}).get("made_by") == "ai" else "")
                epsg, datum_note = datum_of(tpl, face)
            elif face.get("moved_by_sections"):
                epsg, datum_note = 4269, face["moved_by_sections"]["note"]
            else:
                epsg, datum_note = datum_of(tpl, face)
            if face.get("land_fit"):
                tmethod = f"{tmethod}+map_by_land_grid"
            if face.get("topo_fit"):
                tmethod = f"{tmethod}+map_by_topo"

        ax = axis_from_dict(s["axis"])
        surf = np.array(s["surface_pt"], dtype=float)
        sx0, sx1 = s["extent_x_pt"]
        ts = (surf[:, 0] - sx0) / (sx1 - sx0)
        slant_ft = _datum_slant_ft(s, sx1 - sx0)

        if lift != (1.0, 0.0):
            log(f"  {letter}: heights corrected by a reviewer (×{lift[0]:g}, {lift[1]:+.0f} ft)")

        def elev_ft(x, y, ax=ax, sx0=sx0, sx1=sx1, slant_ft=slant_ft, lift=lift):
            e = ax.elev_ft(y) + slant_ft * (np.asarray(x, dtype=float) - sx0) / (sx1 - sx0)
            return e * lift[0] + lift[1]

        t = np.linspace(0.0, 1.0, n_samples)
        drawn_ft = np.interp(t, ts, elev_ft(surf[:, 0], surf[:, 1]))
        section_m = (sx1 - sx0) / IN * sec_scale * 0.0254
        # No letters on the map, or not both letters read on the section
        # (found from its axes; a targeted read can miss a prime): no
        # direction, so the ground picks the orientation.
        # (a reviewer's line runs from the drawing's left end to its right)
        # (and a line between two letters read alike on the map, the prime missed,
        # or one of them read close up without a prime to tell them apart)
        undirected = not placed and _undirected(s, tmethod, tscore)
        if not placed and _follows_other_ink(tpts, tmethod, tscore, Lp_of(tpl), s):
            def fit_r(pts):
                xy = np.array(pts, dtype=float)
                cum = np.concatenate([[0.0], np.cumsum(np.hypot(*np.diff(xy, axis=0).T))])
                at_lon, at_lat, _ = to_nad83(*to_ll(np.interp(t * cum[-1], cum, xy[:, 0]), np.interp(t * cum[-1], cum, xy[:, 1])), epsg)
                far, z = float(_cumdist_m(at_lon, at_lat)[-1]), sample_ft(c, at_lon, at_lat)
                if (~np.isnan(z) & ~np.isnan(drawn_ft)).sum() < 2:     # (off the ground 3DEP has: OF-95-261's index map)
                    return -1.0
                return max(compare(t, h, z, far)["corr_at_best_offset"] for h in ([drawn_ft, drawn_ft[::-1]] if undirected else [drawn_ft]))
            bent_r, straight_r = fit_r(tpts), fit_r([tpts[0], tpts[-1]])
            if straight_r > bent_r + STRAIGHT_BETTER_R:
                log(f"  {letter}: its letters are the section's length apart and its drawing marks no bend; straight between "
                    f"the ends of the line followed it fits the ground at r {straight_r:.3f}, as followed {bent_r:.3f}: taken straight")
                tpts, tmethod = [list(tpts[0]), list(tpts[-1])], f"{tmethod}+straight_by_dem"
        part = None
        line_key = ("placed",) if placed else (tpl.name, *(round(float(v), 1) for q in (tpts[0], tpts[-1]) for v in q))
        whole = None        # the ground along all of its line, where only a part of it is taken
        while True:
            if placed:
                lon, lat = review.along(placed, t)
                xform = None
            else:
                trace_arr = np.array(tpts, dtype=float)
                seg = np.hypot(np.diff(trace_arr[:, 0]), np.diff(trace_arr[:, 1]))
                cum = np.concatenate([[0.0], np.cumsum(seg)])
                px = np.interp(t * cum[-1], cum, trace_arr[:, 0])
                py = np.interp(t * cum[-1], cum, trace_arr[:, 1])
                lon_src, lat_src = to_ll(px, py)
                lon, lat, xform = to_nad83(lon_src, lat_src, epsg)
            dist_m = _cumdist_m(lon, lat)
            length_m = float(dist_m[-1])
            dem_ft = sample_ft(c, lon, lat)
            if nowhere := (~np.isnan(dem_ft) & ~np.isnan(drawn_ft)).sum() < 2:
                break

            sec_ft = drawn_ft
            metrics = compare(t, sec_ft, dem_ft, length_m)
            turned = False
            if undirected:
                rev = compare(t, sec_ft[::-1], dem_ft, length_m)
                if rev["corr_at_best_offset"] > metrics["corr_at_best_offset"]:
                    metrics, sec_ft, turned = rev, sec_ft[::-1].copy(), True
            if part is None and not placed:
                least = min(PART_OF_LINE[0], (sx1 - sx0) / s["line_span_pt"] - 0.05) if s.get("line_span_pt") \
                    else PART_OF_LINE[0]
                part = _part_of_line(t, drawn_ft, dem_ft, length_m, section_m, undirected, metrics, least)
                if part:
                    # The drawing covers one end of the line found: go again
                    # on that part of it.
                    whole_m, whole = length_m, (dem_ft, length_m)
                    tpts = [list(q) for q in substring(LineString(tpts), part[1], part[2], normalized=True).coords]
                    continue
            break
        if nowhere:         # at sea or over the border (OF-95-261's index map, laid off Florida's coast): nothing to hold it against
            why = "its line lies where 3DEP has no ground; not taken"
            if given:
                log(f"  {letter}: {why}")
                continue
            log(f"  {letter}: {why}; queued as needs_trace")
            if not placed:
                try_elsewhere(pl, s, tpl, tmethod, tscore, barred)
            yield from untraced(pl, s, why, unplaced.get(id(s)))
            continue
        along = [(dem_ft, length_m)] + ([whole] if whole else [])
        if _nearer_surface(s, line_key, t, [z for z, _ in along], [far for _, far in along], elev_ft, metrics, undirected, log):
            if given:
                s["_given"], s["_moved"] = given, same_place
            elif tmethod.startswith("line_window"):     # the same line again, not the next
                s["window_lines"].pop()
                s["_windows"].insert(0, (tpl, {"ends": tscore["ends"], "score": tscore["score"], "cover": tscore["cover"],
                                               "length_pt": tscore["length_vs_section"] * Lp_of(tpl)}))
            queue.insert(0, (pl, s, barred))
            continue
        smooth_ft, jumps = _without_jumps(drawn_ft, length_m) if not placed else (drawn_ft, [])
        if jumps:
            nearer = compare(t, smooth_ft[::-1] if turned else smooth_ft, dem_ft, length_m)
            if nearer["rmse_at_best_offset_ft"] < 0.95 * metrics["rmse_at_best_offset_ft"] and \
                    nearer["corr_at_best_offset"] >= metrics["corr_at_best_offset"]:
                log(f"  {letter}: {len(jumps)} jump(s) in the surface read, over {sum(b - a for a, b in jumps):.0%} of its length, "
                    f"bridged (RMSE {metrics['rmse_at_best_offset_ft']:.0f} ft to {nearer['rmse_at_best_offset_ft']:.0f})")
                metrics, drawn_ft = nearer, smooth_ft
                sec_ft = smooth_ft[::-1].copy() if turned else smooth_ft
                pts = np.array(s["surface_pt"], dtype=float)
                order = np.argsort(pts[:, 0], kind="stable")
                for a, b in jumps:
                    xa, xb = sx0 + a * (sx1 - sx0), sx0 + b * (sx1 - sx0)
                    ya, yb = np.interp([xa, xb], pts[order, 0], pts[order, 1])
                    over = (pts[:, 0] > xa) & (pts[:, 0] < xb)
                    pts[over, 1] = np.interp(pts[over, 0], [xa, xb], [ya, yb])
                s.setdefault("_surface_read", s["surface_pt"])
                s["surface_pt"] = pts.tolist()
                s["surface_bridged"] = [[round(a, 3), round(b, 3)] for a, b in sorted(jumps)]
        lim_scale = limits_scale(face, m["scale"])
        tidy = _tidied(t, drawn_ft, dem_ft, length_m, turned, metrics, lim_scale, (sec_scale / IN / 12.0) / ax.ft_per_pt) \
            if not placed and lift == (1.0, 0.0) else None
        if tidy:
            log(f"  {letter}: {tidy[2]['what']} taken off the surface read, {tidy[2]['share']:.0%} of it "
                f"(RMSE {metrics['rmse_at_best_offset_ft']:.0f} ft to {tidy[1]['rmse_at_best_offset_ft']:.0f})")
            pts = np.array(s["surface_pt"], dtype=float)
            read = np.isfinite(tidy[0])     # (level from there where an end is left out: nothing says what it does)
            down = np.interp((pts[:, 0] - sx0) / (sx1 - sx0), t, np.nan_to_num(drawn_ft - np.interp(t, t[read], tidy[0][read])))
            s.setdefault("_surface_read", s["surface_pt"])
            s["_surface_shown"] = s["surface_pt"]       # what the model's pictures were cut by (bodies.of_section)
            pts[:, 1] += down / abs(ax.ft_per_pt)
            s["surface_pt"], s["surface_tidied"] = pts.tolist(), tidy[2]
            drawn_ft, metrics = tidy[0], tidy[1]
            sec_ft = drawn_ft[::-1].copy() if turned else drawn_ft
        if undirected:
            tmethod += "+reversed_by_dem" if turned else "+oriented_by_dem"
        if part:
            tmethod += f"+{part[0]}_part_by_dem"
            log(f"  {letter}: the drawing is {section_m / 1000:.2f} km on a line of {whole_m / 1000:.2f} km; "
                f"laid along the {part[0]} of it, {part[1] * whole_m:.0f} m in, where it fits the ground "
                f"(r {part[3]:.3f} against {part[4]:.3f} over the whole line)")
        # How many times exaggerated the heights read, a reviewer's factor on
        # them taken in: read flatter than any section is drawn, they are
        # misread, and the section fails (verdict).
        metrics["vertical_exaggeration"] = (sec_scale / IN / 12.0) / ax.ft_per_pt / (lift[0] or 1.0)
        status = verdict(metrics, lim_scale)
        other = own_scale(face)
        ratio = ((sx1 - sx0) / IN * sec_scale * 0.0254) / length_m
        if other and not placed and abs(ratio - 1) > OTHER_SCALE_LENGTH:
            # A plate placed by its labels at another scale than the map's (its
            # own, printed or a standard one): a line found at the section's
            # length on the page is the section's on the ground only if the
            # section is drawn at the plate's scale too. It is taken so where,
            # read at that scale, the section is drawn true, its line its
            # length and its heights unexaggerated (OF-70-128's A at 1:48,000);
            # a scale that makes it squashed is wrong (PP 349-D's V at 1:24,000,
            # exaggerated 0.5 times). Or where the line runs between its two
            # letters: then the drawing is as long as its line on that plate, and
            # so at its scale (Bulletin 1111-G's A, exaggerated 3.3 times as it says).
            at_other, ve_other = ratio * other / sec_scale, (other / IN / 12.0) / ax.ft_per_pt
            if (not s.get("printed_scale") or s.get("scale_by") == "sheet") and abs(at_other - 1) <= OTHER_SCALE_LENGTH and \
                    (abs(ve_other - 1) <= OTHER_SCALE_VE or _between_letters(tmethod, tscore)):
                log(f"  {letter}: drawn at its line's plate's 1:{other:,}, not the map's 1:{m['scale']:,} "
                    f"(its line {1 / at_other:.2f} times its length, exaggerated {ve_other:.2f} times there)")
                sec_scale, ratio = other, at_other
                metrics["vertical_exaggeration"] = ve_other / (lift[0] or 1.0)
                status = verdict(metrics, lim_scale)
            else:
                why = (f"its line's plate, placed by its labels at 1:{other:,}, makes the line "
                       f"{1 / ratio:.2f} times the section's length, and the section is not drawn true at that "
                       f"scale (exaggerated {ve_other:.2f} times); not taken")
                if given:
                    log(f"  {letter}: {why}")
                    continue
                if tmethod.startswith("line_window") and _try_next_window(s, tmethod, why, metrics):
                    log(f"  {letter}: {why}; the next line of its length that stops at both ends is tried")
                    queue.insert(0, (pl, s, barred))
                    continue
                log(f"  {letter}: {why}; queued as needs_trace")
                try_elsewhere(pl, s, tpl, tmethod, tscore, barred)
                yield from untraced(pl, s, "; then ".join(s.get("_whys") or [why]), unplaced.get(id(s)))
                continue
        found_by = tmethod.split("+")[0]
        if s.get("scale_by") == "bar" and found_by not in PROVEN_BY | {"by_eye"}:
            # A bar by a drawing can be another's: a line of the length it gives is kept only from one of its letters to
            # the other (I-514-B's small B, laid from one letter, 0.59 times its length).
            why = "a line at the scale of a bar by its drawing that doesn't run between both its letters; not taken"
            log(f"  {letter}: {why}; queued as needs_trace")
            yield from untraced(pl, s, why, unplaced.get(id(s)))
            continue
        # A line whose two ends are its letters says itself what scale the drawing is at, better than the bar
        # by it or the map's: PP 486-H's H, ten times its line's length, had read 210 times exaggerated and is 20.
        ends_known = found_by in LETTERED_ENDS and s.get("scale_by") == "bar" or \
            found_by == "by_eye" and (not (tscore or {}).get("bends") or "+followed" in tmethod or not 0.8 <= ratio <= 1.5)
        # A scale printed for the drawing stands; the one a sheet prints can be of a small map on it (OF-95-577's 1:250,000).
        printed_so = bool(s.get("printed_scale")) and s.get("scale_by") not in ("bar", "sheet")
        if not placed and ends_known and not printed_so and abs(ratio - 1) > OTHER_SCALE_LENGTH and status != "qa_fail" and "_part_by_dem" not in tmethod:
            metrics["vertical_exaggeration"] /= ratio
            log(f"  {letter}: its drawing is {ratio:.2f} times the length of the line between its letters: drawn at "
                f"1:{sec_scale / ratio:,.0f}, {metrics['vertical_exaggeration']:.1f} times exaggerated")
            sec_scale, ratio = round(sec_scale / ratio), 1.0
            status = verdict(metrics, lim_scale)
        # Drawn at a scale of its own, that nothing read says: its drawing is as many times longer than its line (or
        # shorter) as it reads too much exaggerated, and by its own length it is so a round number of times. PP 478's six,
        # 4.4 times their lines and 4.4 times exaggerated, r 0.99, are drawn true.
        own_ve = metrics["vertical_exaggeration"] / ratio
        if not placed and not s.get("printed_scale") and abs(ratio - 1) > OTHER_SCALE_LENGTH and status != "qa_fail" and \
                tmethod.split("+")[0] in PROVEN_BY and \
                (_between_letters(tmethod, tscore) or metrics["corr_at_best_offset"] >= 0.95) and \
                min(abs(own_ve / n - 1) for n in ROUND_VE) <= OWN_SCALE_VE < \
                min(abs(metrics["vertical_exaggeration"] / n - 1) for n in ROUND_VE):
            log(f"  {letter}: its drawing is {ratio:.2f} times its line's length and reads {metrics['vertical_exaggeration']:.2f} times "
                f"exaggerated: drawn at 1:{sec_scale / ratio:,.0f}, {own_ve:.2f} times")
            sec_scale, ratio = round(sec_scale / ratio), 1.0
            metrics["vertical_exaggeration"] = own_ve
            status = verdict(metrics, lim_scale)
        # Its scale in meters, read in feet. The unit is set sideways along
        # the axis (OF-84-494's "Meters"), beside the top value on one of two
        # scales side by side ("3000 m", OF-79-1656), elsewhere on the sheet,
        # or not at all (OF-82-1030's ticks at 305 and 1525, round feet in
        # meters). Drawn true, such a section reads 3.28 times exaggerated and
        # its heights fail; read in meters it is kept where the ground fits it
        # clearly better, under half the error, as a folio strip's other
        # readings are. A reviewer's factor on the heights stands instead.
        # A scale a vision model read (section._vision_end_axes) can have its
        # unit wrong either way: OF-99-533-B's 4 to −4 is thousands of feet,
        # read as kilometers, and sat 9,000 ft high. Its other unit is tried
        # where its heights are misread, under the same rule.
        in_metres = None
        other_unit = None
        if lift == (1.0, 0.0) and _heights_wrong(metrics, lim_scale):
            if ax.unit == "ft" and METRES_AS_FEET_VE[0] <= metrics["vertical_exaggeration"] <= METRES_AS_FEET_VE[1]:
                other_unit = "m"
            elif s.get("scale_read") == "vision":
                other_unit = "ft" if ax.unit == "m" else "m"
        # And a section drawn exaggerated, by its number: SIM-3181's three read
        # 16.4 times in feet, 5.0 in meters, and PP 495-D's M 0.31 in meters,
        # 1.02 in feet. The ground must then be all but settled by it.
        nearer = 0.5
        if not other_unit and lift == (1.0, 0.0) and status != "qa_pass":
            ve = metrics["vertical_exaggeration"]
            in_other = ve / FT_PER_M if ax.unit == "ft" else ve * FT_PER_M
            # (or by how much of the ground's relief it has: I-1311's A, 1.2 times exaggerated, 0.35 of it)
            share = metrics["relief_share"] * (FT_PER_M if ax.unit == "ft" else 1.0 / FT_PER_M)
            if (_usual_ve(in_other) and not _usual_ve(ve)) or (0.8 < share < 1.25 and in_other > 0.9):
                other_unit, nearer = ("m" if ax.unit == "ft" else "ft"), 0.3
        if other_unit:
            factor = FT_PER_M if other_unit == "m" else 1.0 / FT_PER_M
            as_m = compare(t, sec_ft * factor, dem_ft, length_m)
            if as_m["rmse_at_best_offset_ft"] < nearer * metrics["rmse_at_best_offset_ft"]:
                log(f"  {letter}: read {metrics['vertical_exaggeration']:.2f} times exaggerated, its heights "
                    f"{abs(metrics['bias_at_best_offset_ft']):.0f} ft off; its scale read in "
                    f"{'metres' if other_unit == 'm' else 'feet'} fits the ground "
                    f"(RMSE {as_m['rmse_at_best_offset_ft']:.0f} ft against {metrics['rmse_at_best_offset_ft']:.0f})")
                in_metres = {"unit": other_unit, "rmse_as_read_ft": round(metrics["rmse_at_best_offset_ft"], 1),
                             "rmse_in_it_ft": round(as_m["rmse_at_best_offset_ft"], 1)}
                ax, slant_ft, sec_ft = replace(ax, unit=other_unit), slant_ft * factor, sec_ft * factor

                def elev_ft(x, y, ax=ax, sx0=sx0, sx1=sx1, slant_ft=slant_ft, lift=lift):
                    e = ax.elev_ft(y) + slant_ft * (np.asarray(x, dtype=float) - sx0) / (sx1 - sx0)
                    return e * lift[0] + lift[1]
                metrics = as_m | {"vertical_exaggeration": (sec_scale / IN / 12.0) / ax.ft_per_pt}
                status = verdict(metrics, lim_scale)
        slanted = _slanted(pl, t, sec_ft, dem_ft, length_m, s, slant_ft, turned, metrics) \
            if not in_metres and lift == (1.0, 0.0) else None
        # (never to a lower grade: PP 495-D's G, 246 ft off with it and 452 without, then fitted best at the search's end)
        grades = ("qa_fail", "qa_review", "qa_pass")
        if slanted and grades.index(verdict(slanted[1] | {"vertical_exaggeration": metrics["vertical_exaggeration"]}, lim_scale)) \
                >= grades.index(status):
            was, had_ft, slant_ft = metrics["rmse_at_best_offset_ft"], slant_ft, slanted[0]
            log(f"  {letter}: it lies {slant_ft:+.0f} ft askew by {slanted[2]} ({slant_ft / abs(ax.ft_per_pt):+.1f} pt); "
                f"sloped by that it is nearer the ground (RMSE {was:.0f} ft to {slanted[1]['rmse_at_best_offset_ft']:.0f})")
            s["slant_by"] = slanted[2]
            sec_ft = sec_ft + slanted[3] + (slant_ft - had_ft) * (1 - t if turned else t)
            if slanted[3]:
                log(f"  {letter}: the scale read is not its left end's, where its heights lie {slanted[3]:+.0f} ft from it")
                ax = replace(ax, a=ax.a + slanted[3] / (1.0 if ax.unit == "ft" else FT_PER_M))
                s["axis"] = asdict(ax)
            metrics = slanted[1] | {"vertical_exaggeration": metrics["vertical_exaggeration"]}
            status = verdict(metrics, lim_scale)
        if status == "qa_fail" and not s.get("surface_line") and not s.get("_surface_asked") and \
                metrics["bias_at_best_offset_ft"] > 0 and not placed:
            # Above the ground: is the ground a line through its color?
            s["_surface_asked"] = True
            lettered = _lettered_surface(pl, s, True, log)
            if lettered:
                s.update(lettered)
                s.pop("_surface_read", None)
                if given:
                    s["_given"], s["_moved"] = given, same_place
                queue.insert(0, (pl, s, barred))
                continue
        weak = WEAK_LINES.get(tmethod.split("+")[0])
        if status != "qa_pass" and not weak and not s.get("surface_line") and not s.get("_drawn_tried") and lift == (1.0, 0.0):
            # Is it another of the lines drawn across it that is the ground?
            s["_drawn_tried"] = True
            drawn = _drawn_surface(pl, s, t, dem_ft, length_m, metrics, undirected, turned, slant_ft, lim_scale, log) \
                if not in_metres else None
            if drawn:
                for k in ("surface_bridged", "surface_tidied", "_surface_shown", "_surface_read"):
                    s.pop(k, None)
                s.update(drawn)
                if given:
                    s["_given"], s["_moved"] = given, same_place
                queue.insert(0, (pl, s, barred))
                continue
        edge = not placed and _along_edge(tpts, face)
        # A weak line is confirmed by how the drawing's shape fits along it;
        # heights read wrong (the drawing's, not the line's fault) don't undo that.
        shape = verdict(metrics | {"vertical_exaggeration": None, "bias_at_best_offset_ft": None}, lim_scale)
        if tmethod.startswith("bent_letters") and shape == "qa_fail" and s.pop("_bent_over", False):
            # A line bent from both its letters, taken over a line another
            # method found, is no weak line; but where the ground fails it the
            # line found before is checked too, and the better kept (GQ-438's
            # A: r 0.98 straight, 0.02 bent; Bulletin 1107-G's A: 0.975, and
            # 0.94 510 m along, bent; OF-70-128's A fails both ways, nearer
            # the ground bent).
            log(f"  {letter}: a line with its bends from both its letters did not fit the ground (r "
                f"{metrics['corr_at_best_offset']:.2f} where it fits best, {metrics['best_offset_m']:+.0f} m along); "
                f"the line found before it is checked too")
            straight = {k: v for k, v in s.items() if k not in ("_whole", "_straight")}
            straight["bends_tried"], straight["bends"] = s["bends"], []
            s["_straight"] = (straight, barred)
        # Nor is it confirmed where the ground would have it further along than was
        # looked (WSP 1421's C, its surface one step: r 0.92 at 800 m).
        confirmed = shape == "qa_pass" or (shape == "qa_review" and metrics["corr_at_best_offset"] >= WEAK_LINE_R
                                           and not edge and abs(metrics["best_offset_m"]) < OFFSET_SEARCH_M - 5)
        if edge and not confirmed and tmethod.startswith("pixels") and id(tpl) not in s.get("_neat_line", ()):
            log(f"  {letter}: the dark line followed is its map's own edge; its line is looked for further")
            s["_neat_line"] = s.get("_neat_line", frozenset()) | {id(tpl)}
            queue.insert(0, (pl, s, barred))
            continue
        if (weak or edge) and not confirmed:
            weak = weak or "a line along the map's own edge"
            if given:
                log(f"  {letter}: {weak} did not fit the ground closely enough there either; left as it was")
                continue
            why = (f"{weak} did not fit the ground (r {metrics['corr_at_best_offset']:.2f} where it fits best, "
                   f"{metrics['best_offset_m']:+.0f} m along) and is not taken as its line")
            if tmethod.startswith("bent_letter") and s.pop("_bent_over", False):
                # back to the line the other methods found, judged as before
                log(f"  {letter}: {why}; the line found before it is checked instead")
                s["bends_tried"], s["bends"] = s["bends"], []
                queue.insert(0, (pl, s, barred))
                continue
            if tmethod.startswith("one_letter"):
                # the other methods and plates, without that line
                log(f"  {letter}: {why}; its line is looked for further")
                s["_one_letter"] = one_no | {id(tpl)}
                s.setdefault("_whys", []).append(why)
                queue.insert(0, (pl, s, barred))
                continue
            if _try_next_window(s, tmethod, why, metrics):
                log(f"  {letter}: {why}; " + ("the next" if tmethod.startswith("line_window") else "a") +
                    " straight line of its length that stops at both ends is tried")
                queue.insert(0, (pl, s, barred))
                continue
            log(f"  {letter}: {why}; queued as needs_trace")
            yield from untraced(pl, s, "; then ".join(s.get("_whys") or [why]), unplaced.get(id(s)))
            continue
        if tmethod.startswith("line_window") and not _window_lettered(tpl, tscore, letter, s.get("line_to")):
            # The ground took it; its letters must be at its ends too.
            if given:
                continue
            got = tscore["letters_at_ends"]
            why = (f"a straight line of its length that stops at both ends fitted the ground (r "
                   f"{metrics['corr_at_best_offset']:.2f}), but no {letter} was read at its ends close up (read: "
                   f"{', '.join(got[0]) or 'none'} and {', '.join(got[1]) or 'none'}); not taken as its line")
            if s.get("window_lines"):
                s["window_lines"][-1]["letters_at_ends"] = got
            if _try_next_window(s, tmethod, why, metrics):
                log(f"  {letter}: {why}; the next straight line of its length that stops at both ends is tried")
                queue.insert(0, (pl, s, barred))
                continue
            log(f"  {letter}: {why}; queued as needs_trace")
            yield from untraced(pl, s, "; then ".join(s.get("_whys") or [why]), unplaced.get(id(s)))
            continue
        if given and face.get("ground_fit") and _too_level(metrics, lim_scale):
            # a line near level goes with any slope (Bulletin 1010's A of another mine, its base read: r 0.96)
            log(f"  {letter}: what was read as its surface has {metrics['relief_share']:.0%} of the ground's rise and fall there; "
                f"left as it was")
            continue
        if s.get("_second") and status != "qa_pass" and not (
                status == "qa_review" and metrics["corr_at_best_offset"] >= WEAK_LINE_R and
                abs(metrics["best_offset_m"]) < OFFSET_SEARCH_M - 5):
            log(f"  {letter}: along its line on {tpl.name} it doesn't fit either (r {metrics['corr_at_best_offset']:.2f}); left as it was")
            try_elsewhere(pl, s, tpl, tmethod, tscore, barred)
            settled(pl, s, "qa_fail", later_of(s))
            continue
        if status == "qa_fail" and line_found and not given:
            try_elsewhere(pl, s, tpl, tmethod, tscore, barred)
        s.pop("_bent_over", None)
        _drop_windows(s)
        if status == "qa_pass" and (face.get("ground_fit") or {}).get("sections") == [letter]:
            metrics["held"] = "its map lies where this section's own surface put it, with nothing else to say so"
            log(f"  {letter}: it fits, but {metrics['held']}: review")
            status = "qa_review"
        # Drawn with bends, and laid on a straight line that is hardly on ink: that is not its printed line
        # (Bulletin 1027-N's B: r 0.915 along the way between two letters; its line turns off to a third). Nor is
        # one that bends where no ink does (Bulletin 803's H, r 0.98 along a zigzag beside its own straight line).
        on_ink, enough = (None, 0) if placed else _on_ink(tpl.page, tpts, tmethod)
        unlike = on_ink is not None and on_ink < enough and not s.get("line_followed") and \
            (len(tpts) > 2 or bool(s.get("bends") or s.get("bends_tried")))
        metrics["line_on_ink"] = None if on_ink is None else round(on_ink, 2)
        if not placed and traced_line(tmethod, len(tpts), bool(s.get("bends") or s.get("bends_tried"))):
            metrics["line_traced"] = True
        if unlike and status == "qa_pass":
            metrics["held"] = "the line it is laid on bends where the map's ink doesn't" if len(tpts) > 2 else \
                "its drawing says that its line bends, and the straight one it is laid on is hardly on ink"
            log(f"  {letter}: it fits, but {metrics['held']}: review")
            status = "qa_review"
        if tmethod.startswith("by_eye") and status == "qa_review" and len(tpts) == 2 and (tscore or {}).get("bends"):
            # Seen to bend on its map, and not followed yet: a straight line between its ends that half fits is no
            # reading of it (PP 414-F's C: r 0.78, 100 ft off, on level ground). A pass can bend so little that it is one.
            metrics["held"], unlike, status = STRAIGHT_FOR_BENT, True, "qa_fail"
        strict = status
        # What is measured decided all the above; the allowances (Blake, 2026-12-25) come last. A map one section's
        # surface put where it is can't be passed by them either.
        barred_from = (face.get("ground_fit") or {}).get("sections") == [letter] or unlike or \
            (not placed and _on_graticule(lon_src, lat_src, lim_scale))
        # (kept, so that the rules can be put to the record again without a check: tools/rejudge.py)
        metrics["line_is"] = "doubtful" if barred_from else "sure" if placed or not (weak or edge) else "weak"
        allow = allowed(metrics, lim_scale, sure_line=metrics["line_is"] == "sure",
                        level=_but_for_a_constant(t, sec_ft, dem_ft, length_m, metrics),
                        proven=proven_line(metrics, tmethod)) if not barred_from else None
        if allow and {"flat", "on_line"} & set(allow["by"]) and line_found and not {"topo_fit", "land_fit"} & set(face):
            # Nothing but the map says where it is then: so the map must be where it is taken to be. I-514-A's five sheets are
            # printed 32° aslant and were laid upright, 18 to 33 cm off, by the coordinates of their index maps; two sections
            # passed there (2026-12-26).
            topo = _by_topo(c, tpl, [_middle(tpts)], bounds, m["year"], m["scale"], log)
            apart = _apart_mm(face, epsg, topo, tpts, bounds, m["scale"]) if topo else 0.0
            if apart > 2 * TOPO_APART_MM:
                log(f"  {letter}: by {_topo_said(topo)} its map lies {apart:.0f} mm from where it is taken to; laid there")
                s["_given"], s["_moved"] = (tpl, line_as["points"], line_as["method"], tscore, topo), "printed"
                queue.insert(0, (pl, s, barred))
                continue
        if allow:
            log(f"  {letter}: passes all the same: {allow['note']}")
            metrics, status = metrics | {"allowed": allow}, "qa_pass"
        if status == "qa_fail":
            still_open(pl, s)
        else:
            unplaced_ones.pop((pl.sha, letter), None)
        metrics["limits_scale"] = lim_scale
        later = later_of(s)
        had = kept_readings.get((pl.sha, letter))
        if same_place and had and (same_place == "printed" or had[1] not in grades or grades.index(status) >= grades.index(had[1])):
            # its sheet has been moved, or its line followed: where it lies now stands, if its grade is no lower or the line is certain
            del kept_readings[(pl.sha, letter)]
        if not keeps(pl, letter, status, metrics["rmse_ft"]):
            settled(pl, s, status, later)
            continue
        if line_found and id(line_found[0]) in tried:
            kept_on[(pl.sha, letter)] = id(line_found[0])
            tried[id(line_found[0])].setdefault("reads", {})[(pl.sha, letter)] = {
                "lon": lon, "lat": lat, "feet": sec_ft, "face": face, "status": status, "scale": lim_scale, "line": line_as,
                "strict": strict, "points": tpts, "ratio": ratio, "epsg": epsg, "metrics": metrics,
                "method": tmethod}
            if given and (pl.sha, letter) in tried[id(line_found[0])]["lines"]:     # what is laid by it after goes by this line
                tried[id(line_found[0])]["lines"][(pl.sha, letter)] |= {k: line_as[k] for k in ("points", "method", "evidence")}
        # Against the section's own scale: the map's, unless one is printed under it.
        scales = {
            "section_length_vs_trace": ratio,
            "vertical_exaggeration": (sec_scale / IN / 12.0) / ax.ft_per_pt,
            "section_scale": sec_scale,
            "datum_slant_ft": round(slant_ft, 1),
        }
        yield "section", {
            "pl": pl, "s": s, "letter": letter, "status": status, "metrics": metrics, "scales": scales, "in_metres": in_metres,
            "face": face, "tpl": tpl, "tpts": tpts, "tmethod": tmethod, "tscore": tscore, "placed": placed,
            "ground": ground_of(c, lon, lat),
            "datum": {"epsg": epsg, "note": datum_note, "transform": xform}, "ax": ax, "slant_ft": slant_ft, "lift": lift,
            "ends_lonlat": [[round(float(a), 6), round(float(b), 6)] for a, b in zip(lon[[0, -1]], lat[[0, -1]])],
            "length_m": length_m, "dist_m": dist_m, "dem_ft": dem_ft, "sec_ft": sec_ft, "same_place": bool(same_place)}
        if status in ("qa_pass", "qa_review") and (old := mislettered.pop((pl.sha, letter), None)):
            if kept_readings.get((pl.sha, old), (0, ""))[1] not in ("qa_pass", "qa_review"):
                log(f"  {old}: the drawing read as {old} is {letter}'s; no record of {old} is kept")
                unplaced_ones.pop((pl.sha, old), None)
                readings.pop((pl.sha, old), None)
                yield "mislettered", {"pl": pl, "letter": old}
        if line_found and status in ("qa_pass", "qa_review"):
            lines_taken.append((id(line_found[0]), letter, line_found[1], pl.sha, pl.name))
            if id(line_found[0]) in tried:
                tried[id(line_found[0])]["good"][(pl.sha, letter)] = metrics["rmse_at_best_offset_ft"]
                tried[id(line_found[0])]["face"] = face
        settled(pl, s, status, later)
    yield "end", {"faceless": sorted(faceless), "any_face": any(faces.values()), "found": bool(found),
                  "not_sections": not_sections}


STRAY_TICK_GAP = 2.5     # a lowest tick this many times the usual step under the next one up may be another drawing's


def _ticks_y(s: dict) -> list[float]:
    """The page heights of the ticks read at a drawing's two ends, down the page."""
    ys: list[float] = []
    for y in sorted((v - a["a"]) / a["b"] for a in (s.get("axis"), s.get("axis_right")) if a for v in a["values"]):
        if not ys or y - ys[-1] > 3:
            ys.append(y)
    return ys


def _without_stray_tick(pl: "Plate", s: dict, found: list, letter: str, log) -> None:
    """Takes a section's base back up to its own lowest tick where the lowest
    one read is of the drawing below: two scales one over the other read as
    one where a number of the lower fits the upper's (96263 A's took "3,000"
    of B under its SEA LEVEL for 3,000 m below the sea, and B's rock for its
    own). Most gaps in a scale are only ticks not read. This one is the other
    drawing's where it is the top tick of a section found under this one, or
    where a strip of bare paper lies in the gap across the drawing and its
    side lines: 0.47 in or more on the three it was, 0.09 or less on 66
    others (2026-12-31)."""
    ys = _ticks_y(s)
    if len(ys) < 3 or s.get("base_y_pt") is None or s["base_y_pt"] < ys[-1] - 3:
        return
    steps = np.diff(ys)
    if steps[-1] < STRAY_TICK_GAP * np.median(steps[:-1]):
        return
    x0, x1 = s["extent_x_pt"]
    theirs = next((o["label"] for p, o in found if p is pl and o is not s and o.get("axis") and o.get("extent_x_pt")
                   and min(x1, o["extent_x_pt"][1]) > max(x0, o["extent_x_pt"][0]) and abs(_ticks_y(o)[0] - ys[-1]) <= 4), None)
    # (from just under the tick over the gap: a base line is ruled along it)
    end = ys[-1] - 0.1 * IN if theirs else bare_strip(pl.page, (x0, x1), ys[-2] + 0.05 * IN, ys[-1])
    if end is None:
        return
    f = s["frame_pt"]
    s |= {"base_y_pt": float(ys[-2]), "frame_pt": [f[0], f[1], f[2], ys[-2] + 0.1 * IN],
          "stray_tick": {"in": round(float(steps[-1]) / IN, 2), "base_was_pt": round(s["base_y_pt"], 1)} | ({"of": theirs} if theirs else {})}
    if s.get("_fills"):
        over = shapely_box(f[0] - IN, f[1] - 10 * IN, f[2] + IN, end)
        cut = [(g.intersection(over), col) for g, col in s["_fills"]]
        s["_fills"] = [(g, col) for g, col in cut if not g.is_empty and g.area > 0.5]
        if s["_fills"]:
            s["base_y_pt"] = max(g.bounds[3] for g, _ in s["_fills"])
            s["frame_pt"][3] = s["base_y_pt"] + 0.1 * IN
    log(f"  {letter}: its lowest height read stands {steps[-1] / IN:.1f} in under the next, "
        + (f"and is the top one of {theirs}, the drawing below" if theirs else "with bare paper across the drawing between them: it is of what is drawn below")
        + f"; read to {(s['base_y_pt'] - ys[-2]) / IN:.2f} in under its own lowest")


def _to_its_base(pl: "Plate", s: dict, ax, found: list, letter: str, log) -> None:
    """Takes a section's base and frame down to where its drawing ends, where
    that is under the lowest tick read (`raster.drawn_below`). Only what is
    read in the section goes by them, and not where it lies. 10011 B (Nephi)
    was cut at 1,000 m on a drawing that goes to the sea and under it."""
    base = s.get("base_y_pt", ax.y_bottom)
    x0, x1 = s["extent_x_pt"]
    # the land surface of the next drawing down, less room for its letters
    below = [min(y for _, y in o["surface_pt"]) - 0.1 * IN for p, o in found
             if p is pl and o is not s and o.get("surface_pt") and min(x1, o["extent_x_pt"][1]) > max(x0, o["extent_x_pt"][0])]
    got = drawn_below(pl.page, s["surface_pt"], (x0, x1), base, min((y for y in below if y > base), default=None))
    if not got:
        return
    f = s["frame_pt"]
    # what is read in a section goes 0.03 in past its base, for a tick on a leaning sheet; this base is the drawing's end
    s |= {"base_y_pt": got["y"] - 0.03 * IN, "frame_pt": [f[0], f[1], f[2], max(f[3], got["y"] + 0.1 * IN)],
          "base_below_scale": {"in": round((got["y"] - base) / IN, 2), "by": got["by"]}}
    log(f"  {letter}: its drawing goes on {(got['y'] - base) / IN:.2f} in under the lowest height read, by its {got['by']}; read to there")


def _colour_prior(plates: list, found: list, legends: dict) -> dict:
    """What printed labels say each fill color is, over all the map's vector
    sections: sections lump units, so several legend units share a color,
    and a section with no label on a color takes the others' word for it.
    Without the boxes behind labels: SIM 3429's dike is lettered beside itself,
    in a box of the color of the rock there, and by that box the rock was the dike's."""
    prior: dict = {}
    if any(s.get("_fills") for _, s in found):
        legend_all = _map_legend(plates, found, legends)
        for pl, s in found:
            if s.get("_fills"):
                fills, _, _ = ink.cleaned(s["_fills"], [e["fill"] for e in legend_all if e["fill"] is not None], pl.page, s["frame_pt"])
                fills, _, _ = ink.visible(fills, pl.page, s["frame_pt"])
                colour_votes(fills, attribute(pl.page, pymupdf.Rect(s["frame_pt"]), fills, legend_all,
                                              _printed_labels(pl, s, legends)), prior)
    return prior


def _named_section(conn: sqlite3.Connection, ngmdb_id: int, m, plates: list, found: list, bounds: dict, snap: float,
                   p: dict, legends: dict, colour_prior: dict, fixes: list[dict], log) -> dict:
    """The record of a section placed on the ground (`_placements`): its
    polygons, their names, its lines and faults, its geology's grade."""
    pl, s, letter, status, metrics = (p[k] for k in ("pl", "s", "letter", "status", "metrics"))
    scales, in_metres, face, tpl, tpts = (p[k] for k in ("scales", "in_metres", "face", "tpl", "tpts"))
    tmethod, tscore, placed, ax = (p[k] for k in ("tmethod", "tscore", "placed", "ax"))
    slant_ft, lift, length_m = (p[k] for k in ("slant_ft", "lift", "length_m"))
    dist_m, dem_ft, sec_ft = (p[k] for k in ("dist_m", "dem_ft", "sec_ft"))
    sx0, sx1 = s["extent_x_pt"]
    fix = review.corrections(review.find(fixes, ngmdb_id, pl.sha, pl.number, review.place(s), letter, pl.member))
    if fix:
        scales = scales | {"reviewer": {"line": bool(placed), "vertical_scale": lift[0], "shift_ft": lift[1]}}
    if in_metres:
        scales = scales | {"unit_by_ground": in_metres}

    def to_dz(x, y):
        e = ax.elev_ft(y) + slant_ft * (np.asarray(x, dtype=float) - sx0) / (sx1 - sx0)
        return (x - sx0) / (sx1 - sx0) * length_m / 1000.0, e * lift[0] + lift[1]

    _without_stray_tick(pl, s, found, letter, log)
    fills = s.pop("_fills")
    vector_fills = bool(fills)     # the publisher's own colors, exact
    # A reviewer's lines (review.py): cuts and deletes change the polygons before they are named.
    shape_ops = fix.get("shapes") or []
    shapes_done: set[int] = set()
    if fills and shape_ops:
        fills, shapes_done = review.edit_shapes(fills, shape_ops)
    attribution = [None] * len(fills)
    legend = _map_legend(plates, found, legends)
    if fills:
        key = id(pl)
        if key not in legends:
            legends[key] = [] if pl.rotation else _fixed_legend(
                read_legend(pl.page, [pymupdf.Rect(x["frame_pt"]) for p2, x in found if p2 is pl]), legends)
        # what the plate fills that is no rock of its own: strokes, the boxes behind labels, crumbs along a cut
        as_filled = [g for g, _ in fills]
        fills, not_rock, origin = ink.cleaned(fills, [e["fill"] for e in legends[key] or legend if e["fill"] is not None],
                                              pl.page, s["frame_pt"])
        s.pop("not_rock", None)
        if not_rock:
            s["not_rock"] = not_rock
            log(f"  {letter}: {sum(not_rock.values())} of the plate's shapes are no rock of their own ("
                f"{', '.join(f'{k} {n}' for k, n in sorted(not_rock.items()))}); {len(fills)} fills left")
        # ... and what it paints over: a shape is the rock only where it shows
        painted = len(fills)
        fills, shown, covered = ink.visible(fills, pl.page, s["frame_pt"])
        origin = [origin[i] for i in shown]
        s.pop("covered", None)
        if covered:
            s["covered"] = {"partly": covered - (painted - len(fills)), "wholly": painted - len(fills)}
            log(f"  {letter}: {covered} of the plate's shapes lie partly or wholly under others; {len(fills)} show")
        # vector fills: the plate's own legend colors
        attribution = unitorder.dropped(
            attribute(pl.page, pymupdf.Rect(s["frame_pt"]), fills, legends[key] or legend,
                      _printed_labels(pl, s, legends), colour_prior),
            [g for g, _ in fills], {e["symbol"]: e for e in reversed(legends[key] or legend)}, -1, unitorder.LEAST_IN * IN,
            lambda said: log(f"  {letter}: {said}"), sure=("legend_colour", "label+colour"))
        s.pop("bodies", None)
        if status != "qa_fail":     # a section that isn't where it was put is not asked about: it would be again once it is
            fills, attribution, legend = _names_seen(pl, s, fills, attribution, legends[key] or legend, legend, letter, log, as_filled, origin)
        # one body filled in pieces is one body
        pieces = len(fills)
        fills, largest = ink.joined(fills, [(a or {}).get("symbol") for a in attribution], pl.page, s["frame_pt"],
                                    [LineString(op["line"]) for op in shape_ops if op["op"] == "cut"])
        attribution = [attribution[i] for i in largest]
        s.pop("pieces", None)
        if len(fills) < pieces:
            s["pieces"] = pieces
            log(f"  {letter}: {pieces} shapes are {len(fills)} bodies: the others meet with no line printed between them")
    elif s.get("surface_method", "").startswith("pixels"):
        # scans, line drawings, patterned plates: segment the section's pixels
        _to_its_base(pl, s, ax, found, letter, log)
        frame = pymupdf.Rect(s["frame_pt"])
        # what kind of drawing it is, where a decision model is set up (classify.py):
        # a patterned black-and-white one is read by its patterns' textures
        drawing = classify.drawing_kind(pl.page, frame, log)
        if drawing:
            s["drawing"] = drawing
            log(f"  {letter}: drawing {drawing['kind']} ({', '.join(f'{k} {v:.2f}' for k, v in drawing['probabilities'].items())}; "
                f"{drawing['reader']})" + ("; read by its patterns" if drawing["patterned"] else ""))
        patterned = bool(drawing and drawing["patterned"])
        known = {e["symbol"] for e in legend}
        # A legend read under its plate's headings (_headed_legend) may be
        # part of one: OF-56-38's gave 2 units, and its sections' labels
        # of seven others lost their symbols. Labels a vision model reads
        # that it lacks are kept, as symbols the legend lacks, if they are
        # symbol-shaped; OCR words still must match it (Tesseract reads
        # hatching as TT, TTT, SS: kept, they cost I-330 A and OF-85-277 A
        # their passes).
        partial = any((e.get("source") or "").endswith(")") and "(under " in e["source"] for e in legend)
        words = (decoded_words(pl.page, frame) if pl.drawings is not None else []) + \
            [w for w in pl.words if len(w) > 5 and w[5] < 100]
        near = unlisted = None
        if pl.prof.get("text_layer") == "none":
            # A scan: its labels stand above the land surface or on leader
            # lines, and Tesseract reads few of them. A vision model reads
            # them; each names a region near it (label_regions).
            seen = [(Point(x, y), text) for x, y, text in _seen_labels(pl, s, legends, pointed=True)]
            legend = _completed_legend([text for _, text in seen], legend, plates, legends, letter, strict=not partial)
            known = {e["symbol"] for e in legend}
            near = [(pt, sym) for pt, text in seen if (sym := read_symbol(text, known, strict=not partial))]
            # ... and the labels of units the legend lacks, which name nothing
            unlisted = [(pt, sym) for pt, text in seen if not read_symbol(text, known, strict=not partial)
                        and (sym := unit_shaped(text))]

        def divided(close: bool, legend=legend):
            """The section's regions, a reviewer's lines on them, and their names."""
            regs, done = segment(pl.page, s, pl.words, s.get("base_y_pt", ax.y_bottom) + 0.03 * IN,
                                 patterned=patterned, close=close), set()
            if shape_ops:
                pairs, done = review.edit_shapes([(r["geom"], r) for r in regs], shape_ops)
                regs = [r | {"geom": g} for g, r in pairs]
            # OCR words (they carry a confidence) must match the legend; text-layer labels needn't.
            entries = {e["symbol"]: e for e in reversed(legend)}
            return regs, unitorder.settled(
                lambda barred: label_regions(regs, words, frame, known,
                                             lambda w: canonical_symbol(w[4], known, strict=len(w) > 5),
                                             near=near, legend_fill={e["symbol"]: e["fill"] for e in legend},
                                             own_swatches=pl.prof["kind"] == "vector", unlisted=unlisted,
                                             covers={s for s, e in entries.items() if unitorder.loose(e)}, barred=barred),
                [r["geom"] for r in regs], entries, -1, unitorder.LEAST_IN * IN, lambda said: log(f"  {letter}: {said}")), done
        y_base = s.get("base_y_pt", ax.y_bottom) + 0.03 * IN
        s.pop("broken_lines", None)
        s.pop("bodies", None)
        traced = bodies.of_section(pl.page, s, y_base, legend) if status != "qa_fail" else None
        if traced:
            regs, units = traced
            if shape_ops:
                pairs, shapes_done = review.edit_shapes([(r["geom"], (r, u)) for r, u in zip(regs, units)], shape_ops)
                regs, units = [r | {"geom": g} for g, (r, _) in pairs], [u for _, (_, u) in pairs]
            words_said = [u["unit"] for u in units if u["unit"]]
            legend = _completed_legend(words_said, legend, plates, legends, letter, strict=not partial)
            known = {e["symbol"] for e in legend}
            attribution = label_regions(regs, words, frame, known, lambda w: canonical_symbol(w[4], known, strict=len(w) > 5), near=near,
                                        unlisted=unlisted) if regs else []
            points = [(Point((w[0] + w[2]) / 2, (w[1] + w[3]) / 2), sym) for w in words
                      if (sym := canonical_symbol(w[4], known, strict=len(w) > 5))] + [*(near or []), *(unlisted or [])]
            attribution, legend = _traced_names(regs, units, attribution, legend, s, letter, log, points)
        else:
            regs, attribution, shapes_done = divided(False)
            # A line drawing whose labels show it undivided: its contacts may be
            # dashed or dotted (brokenlines.py). Tried with them closed, and kept
            # where more of it is named and divided.
            as_read = _named_and_undivided(regs, attribution, legend)
            if not patterned and as_read[1] > geology.UNDIVIDED_MAX:
                again = divided(True)
                closed = _named_and_undivided(again[0], again[1], legend)
                kept = closed[0] >= as_read[0] + CLOSED_GAIN
                if kept:
                    regs, attribution, shapes_done = again
                    s["broken_lines"] = {"closed": True, "named": [round(as_read[0], 3), round(closed[0], 3)],
                                         "undivided": [round(as_read[1], 3), round(closed[1], 3)]}
                log(f"  {letter}: {as_read[1]:.0%} of it undivided and {as_read[0]:.0%} named; with its dashed and dotted lines "
                    f"closed {closed[1]:.0%} and {closed[0]:.0%}" + (", and read so" if kept else ": left as it was"))
            regs, attribution, legend = _named_in_words(pl, s, regs, attribution, legend, [*(near or []), *(unlisted or [])],
                                                        letter, log)
        fills = [(r["geom"], r["rgb"]) for r in regs]
        # paper below a drawing that stops short of the base, which no label names, is not rock
        # (a label printed in it keeps it; one from above the surface, attached by distance, doesn't)
        undrawn = [] if traced else below_drawing(regs, attribution, pl.words, [*(near or []), *(unlisted or [])])
        if undrawn:
            keep = [k for k in range(len(regs)) if k not in set(undrawn)]
            log(f"  {letter}: {len(undrawn)} region(s) of paper below the drawing left out "
                f"({sum(regs[k]['geom'].area for k in undrawn) / max(1e-9, sum(r['geom'].area for r in regs)):.0%} of it)")
            regs, fills, attribution = [regs[k] for k in keep], [fills[k] for k in keep], [attribution[k] for k in keep]
    names_applied = None
    if fix.get("names") and fills:
        attribution, keep, names_applied = _reviewer_names(log, letter, fix["names"], [g for g, _ in fills],
                                                           attribution, {e["symbol"] for e in _legend_record(
                                                               legends.get(id(pl)), legend)})
        fills = [fills[k] for k in keep]
        attribution, spread = review.spread_names([rgb for _, rgb in fills], attribution, exact=vector_fills)
        if spread:
            log(f"  {letter}: {spread} more polygon(s) named by the color of one a reviewer named")
    if s.get("bodies"):
        legend = _with_listed(plates, [(g, a and a["symbol"]) for (g, _), a in zip(fills, attribution)], legend, legends.get(id(pl)) or [],
                              legends, letter, log)
    units_used = _units_used(attribution, legend)

    def to_m_ft(x, y):
        dk, dz = to_dz(np.asarray(x), np.asarray(y))
        return dk * 1000, dz

    polygons = _polygon_records(fills, attribution, to_m_ft)
    # The map along the line against the section's top (not on a reviewer's
    # line, which is on the ground and not on a plate).
    map_match = None
    if tpl is not None and tpts and polygons:
        map_match = mapmatch.framed(tpl.page, tpts, polygons, length_m, m["scale"],
                                    turned="reversed_by_dem" in tmethod)
        if map_match:
            log(f"  {letter}: the map along its line matches the section's top best "
                f"{map_match['best_offset_m']:+.0f} m along (clearness {map_match['clearness']:.2f})")
    # Its names against the legend's colors and, on a line found on a plate, the map's.
    on_map = tpl is not None and bool(tpts)
    name_check = namecheck.check(polygons, (legends.get(id(pl)) or []) + legend, tpl.page if on_map else None,
                                 tpts if on_map else None, length_m, turned="reversed_by_dem" in tmethod)
    _log_name_check(log, letter, name_check)

    # Faults from the plate's own linework, then the section's GeMS lines.
    frame = pymupdf.Rect(s["frame_pt"])
    polys_pt = [g for geom, _ in fills for g in getattr(geom, "geoms", [geom]) if g.geom_type == "Polygon"]
    vector_fills = bool(fills) and not s.get("surface_method", "").startswith("pixels")
    faults, strokes = [], []
    # Only fully vector plates: a scan's publisher-made vector layer (OF-97-04)
    # doesn't reproduce the drawing's line weights.
    if pl.drawings is not None and pl.prof["kind"] == "vector":
        strokes = section_strokes(pl.page, frame, tuple(s["extent_x_pt"]), s["surface_pt"],
                                  s.get("base_y_pt", ax.y_bottom), polys_pt)
        faults = classify_faults(strokes, _map_line_legend(plates, legends))
        faults = chain_faults(seen_faults(pl.page, faults, polys_pt))
        faults = drop_motion_arrows(faults_in_body(faults, polys_pt, 1.5 if vector_fills else 2.5))
        annotate_faults(pl.page, frame, faults)
    elif s.get("surface_method", "").startswith("pixels") and polys_pt and _faults_on_legend(plates, legends):
        # scans: a vision model finds faults on the section image
        dpi_v = 300
        img_v = render(pl.page, dpi_v, clip=frame)
        k_v = dpi_v / 72.0
        at = np.array([p for g in polys_pt for p in g.exterior.coords])
        rock = tuple((np.r_[at.min(axis=0), at.max(axis=0)] - [frame.x0, frame.y0] * 2) * k_v + [-60, -60, 60, 60])
        faults = vision_faults(img_v, dpi_v, lambda x, y: (frame.x0 + x / k_v, frame.y0 + y / k_v),
                               vision_mod.READER, rock=rock)
    # the surface without any drop at the section's ends, which are boundary
    surf_in = [p for p in s["surface_pt"] if sx0 + 0.5 < p[0] < sx1 - 0.5]
    drawn = []
    if shape_ops:
        faults, drawn, more = review.line_ops(faults, polys_pt, shape_ops)
        shapes_done |= more
        log(f"  {letter}: {len(shapes_done)} of {len(shape_ops)} reviewer's line edit(s) made"
            + (f"; {len(shape_ops) - len(shapes_done)} changed nothing" if len(shapes_done) < len(shape_ops) else ""))
    cf = contacts_and_faults(polys_pt, LineString(surf_in) if len(surf_in) >= 2 else None, faults + drawn,
                             1.5 if vector_fills else 2.5, distinguished=bool(strokes))
    line_recs = _line_records(cf, to_m_ft)
    faults = faults + [d for d in drawn if d["Type"] != "contact"]
    n_faults = len({f["chain"] for f in faults})
    if n_faults:
        names = sorted({f["FaultName"] for f in faults if f.get("FaultName")})
        log(f"  {letter}: {n_faults} fault(s)" + (f" ({', '.join(names)})" if names else "") +
            f" by {', '.join(sorted({f['TypeAssignment'] for f in faults}))}")

    out_dir = OUT_DIR / str(ngmdb_id) / pl.sha[:16]
    out_dir.mkdir(parents=True, exist_ok=True)
    stem = letter
    title = f"{m['series']} {letter}–{letter}′"
    back = -1 if "reversed_by_dem" in tmethod else 1        # the plot runs as the drawing does
    _plot(out_dir / f"{stem}.png", title, pl, s, fills, to_dz, dist_m / 1000.0, dem_ft[::back], sec_ft[::back], metrics)
    record = {
        "ngmdb_id": ngmdb_id,
        "sheet_sha256": pl.sha,
        "sheet_member": pl.member,
        "map": {"title": m["title"], "series": m["series"], "year": m["year"], "scale": m["scale"]},
        "label": letter,
        "page": pl.number,
        "plate": pl.prof | {"ocr": pl.ocr, "rotation": pl.rotation},
        "bounds": bounds,
        "bounds_snap_deg": snap,
        "datum": p["datum"],
        "map_face": face | {"plate": tpl.name if tpl else None},
        "section": {k: v for k, v in s.items() if k not in ("surface_pt", "_surface_shown", "_surface_read", "line_followed")} | (_axes_in(s, in_metres["unit"]) if in_metres else {}),
        "trace": {
            "plate": tpl.name if tpl else None,
            "method": tmethod,
            "score": tscore,
            "trace_pt": tpts,
            "lonlat_nad83": p["ends_lonlat"],
            "length_m": length_m,
        } | ({"line_lonlat_nad83": placed} if placed else {}) | ({"followed": s["line_followed"]} if s.get("line_followed") else {}),
        "scales": scales,
        "qa": metrics | {"status": status, "reasons": [] if metrics.get("allowed") else
                         reasons(metrics, metrics.get("limits_scale") or m["scale"])},
        "map_match": map_match,
        "name_check": name_check,
        "polygons": polygons,
        "contacts_and_faults": line_recs,
        "units": units_used,
        "legend": _legend_record(legends.get(id(pl)), legend),
        "ground": p["ground"],
        "software": software_version(),
        "profile": {"distance_m": dist_m.round(1).tolist(),
                    "dem_ft": np.round(dem_ft, 1).tolist(),
                    "section_ft": [None if v != v else round(float(v), 1) for v in sec_ft]},
    }
    if names_applied:
        record["reviewer_names"] = names_applied
    if shape_ops:
        record["reviewer_shapes"] = {"ops": shape_ops, "missed": [i for i in range(len(shape_ops))
                                                                 if i not in shapes_done]}
    status = _graded(log, letter, record, fixes)
    rec_path = out_dir / f"{stem}.json"
    rec_path.write_text(json.dumps(record, indent=1))
    conn.execute(
        """INSERT OR REPLACE INTO sections
           (ngmdb_id, sha256, label, page, record_path, status, rmse_ft, corr, updated_at)
           VALUES (?,?,?,?,?,?,?,?, datetime('now'))""",
        (ngmdb_id, pl.sha, letter, pl.number, str(rec_path), status,
         metrics["rmse_ft"], metrics["corr"]),
    )
    conn.commit()
    return record


def map_bounds(m, log=print) -> tuple[dict, float]:
    """A map's bounds as its row has them, on the quadrangle grid where it is
    a quadrangle's or of a small scale, and how far they were moved to it."""
    raw = {k: m[k] for k in ("north", "south", "east", "west")}
    bounds, snap = snap_bounds(raw) if m["scale"] in QUAD_SCALES or m["scale"] >= 100_000 else (raw, 0.0)
    if snap > SNAP_MAX_DEG:
        # Not a map on the quadrangle grid, whatever its scale: OF-90-25
        # (1:24,000, Bare Mountain) ends 2.5′ north of a 7.5′ line, and the
        # snapped bounds sought a face 3/4 the height of the one printed.
        log(f"bounds are {snap * 60:.1f}′ off the quadrangle grid; kept as NGMDB gives them")
        return raw, 0.0
    return bounds, snap


def check_map(conn: sqlite3.Connection, c: httpx.Client, ngmdb_id: int,
              n_samples: int = 400, only: str | None = None, log=print, saved: bool = False) -> list[dict]:
    """Find a map's sections, place them on the ground and read what is in
    them; its records. `saved`: start from the places the last check gave
    them, where those still hold (placed.py)."""
    m = conn.execute("SELECT * FROM maps WHERE ngmdb_id = ?", (ngmdb_id,)).fetchone()
    if m is None:
        raise SystemExit(f"NGMDB {ngmdb_id} isn't in the inventory; run `bsgx inventory` for its area")
    bounds, snap = map_bounds(m, log)

    if only is None:
        # A rerun replaces the map's sections; readings can change in number, so
        # clear the old ones rather than leave strays behind.
        for (path,) in conn.execute("SELECT record_path FROM sections WHERE ngmdb_id = ?", (ngmdb_id,)):
            for stale in (Path(path), Path(path).with_suffix(".png")):
                stale.unlink(missing_ok=True)
        conn.execute("DELETE FROM sections WHERE ngmdb_id = ?", (ngmdb_id,))
        # The check has begun and not ended. It is marked ended only at the
        # foot of this function: stopped before then (a time limit, the vision
        # usage limit, an error), the map keeps the sections it had got to
        # and says they are not all of it (db.py, `checks`).
        conn.execute("INSERT OR REPLACE INTO checks (ngmdb_id, started_at, finished_at, note) "
                     "VALUES (?, datetime('now'), NULL, NULL)", (ngmdb_id,))
        conn.commit()
        caches.begin()      # the readings this check uses, for others to check the map the same way
    fixes = review.load()
    map_fix = review.map_entry(review.load_maps(), ngmdb_id)
    legend_fix = review.legend_corrections(map_fix)
    placed_map = review.map_placement(map_fix)      # a plate georeferenced by a reviewer's points
    for p in [placed_map, *(placed_map.get("others") or [])] if placed_map else ():
        log(f"{p['plate']}: placed by {'an AI assistant' if p.get('made_by') == 'ai' else 'a reviewer'} ({len(p['points'])} points)")
    if legend_fix:
        log("legend corrected by a reviewer: " + "; ".join(
            f"{f['was']} dropped" if f.get("drop") else
            (f"{f['was']} as {f.get('symbol', f['was'])}" if f.get("was") else f"{f['symbol']}") for f in legend_fix))
    steps = _placements(conn, c, ngmdb_id, m, bounds, snap, n_samples, only, fixes, placed_map, log)
    if only is None:
        files = sheet_files(conn, ngmdb_id)
        going_by = placed.inputs(m, files, bounds, snap, n_samples, colour_managed(ngmdb_id), fixes, placed_map)
        kept = placed.Saved(ngmdb_id, going_by) if saved else None
        if kept and not kept.why_not:
            log(f"sections as placed {kept.doc['made']}; read again from there")
            steps = kept.steps(files, Plate)
        else:
            if kept:
                log(f"placed again: {kept.why_not}")
            steps = placed.watched(steps, ngmdb_id, going_by, Plate)
    records, folio = [], None
    for what, p in steps:
        if what == "plates":
            plates, found = p["plates"], p["found"]
            # the map's text, read for a legend when no plate has one (maptext.py)
            legends: dict = {"legend_fix": legend_fix, "texts": text_files(conn, ngmdb_id), "log": log}
            colour_prior = _colour_prior(plates, found, legends)
        elif what == "strip":
            if folio is None:
                folio_legend, faults = _folio_legend(plates, bounds, m["scale"], log)
                folio = review.legend_with(folio_legend or _map_legend(plates, [], {}), legend_fix), faults
            records.append(_named_strip(conn, ngmdb_id, m, bounds, snap, p, *folio, fixes, log))
        elif what == "untraced":
            _record_untraced(conn, ngmdb_id, m, p["pl"], p["s"], p["why"], p["lines"])
        elif what == "section":
            record = _named_section(conn, ngmdb_id, m, plates, found, bounds, snap, p, legends, colour_prior, fixes, log)
            # a worse reading of this letter on this sheet, kept before, is replaced
            records = [r for r in records if not (r["sheet_sha256"] == record["sheet_sha256"] and
                                                  r["label"] == record["label"])]
            records.append(record)
        elif what == "end":
            end = p
    if only is None:
        records = _one_record_a_sheet(conn, ngmdb_id, plates, records, log)
        if records:     # what its legend prints and a box read by itself misses: whole names, and the ages beside the boxes
            paths = [Path(r[0]) for r in conn.execute("SELECT record_path FROM sections WHERE ngmdb_id = ?", (ngmdb_id,)).fetchall()]
            legendnames.fill(paths, plates, legends["texts"], log)        # names read in part, or with a heading or a description joined to them
            legendages.fill(paths, plates, legends["texts"], log)
            sectionsymbols.fill(conn, ngmdb_id, plates, log)        # a folio's symbols for its sections, aged by their units
        note = None
        if not records and end["faceless"] and not end["any_face"] and m["scale"] <= UNPLACEABLE_SCALE:
            note = _unplaceable(conn, ngmdb_id, m, end["faceless"], len(plates), log)
        elif not records and not end["found"] and end["not_sections"]:
            note = (f"no section: every frame found as one is, by the decision model, something else: "
                    f"{', '.join(dict.fromkeys(end['not_sections']))}")
        conn.execute("UPDATE checks SET finished_at = datetime('now'), note = ? WHERE ngmdb_id = ?", (note, ngmdb_id))
        conn.commit()
        caches.write(ngmdb_id)
    return records
