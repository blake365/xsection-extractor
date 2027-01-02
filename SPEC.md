# Geologic cross sections from published maps: data specification

Draft 1.0 (2026-12-06, second draft 2026-12-23). Project: **xsection-extractor**. Schema identifier:
`xsection/1.0-draft.2`. Code: MIT. Released data: CC-BY 4.0 (§11).

This document specifies how cross sections extracted from published geologic
maps are delivered, so that anyone (a state survey, Macrostrat, a GIS user, a
web map) can use them without this project's code. It is aligned with the USGS
Geologic Map Schema (GeMS) and uses open formats throughout. Where GeMS is
silent (notably, the coordinate frame of a cross section), this spec fills the
gap and says so.

The key words MUST, SHOULD and MAY are used as in RFC 2119.

## 1. Principles

1. **Align with GeMS.** Tables, field names, keys, confidence terms and the
   Glossary follow GeMS. Anything GeMS doesn't have is an *extension*: added
   fields and tables, never repurposed GeMS fields (GeMS allows and encourages
   this).
2. **One vocabulary across encodings.** The JSON record, the GeoPackage and
   the 3D layer use the same field names for the same things.
3. **The source's words first.** Unit symbols, names, ages and descriptions
   are kept as printed. Links to Macrostrat, Geolex and the ICS time scale are
   added beside them, never in their place.
4. **Two kinds of confidence, kept apart.** GeMS confidence fields describe
   the source geologist's confidence, as printed. How sure *this extraction* is
   (QA against elevation data, how a unit was named) lives in extension fields.
5. **Provenance on everything.** Every section records the exact source sheet
   (publication ID, URL or DOI, file hash), the method that extracted it, its
   QA results and the software version.
6. **Open formats.** JSON, GeoJSON, OGC GeoPackage, PNG with world files.

## 2. Concepts

| Term | Meaning |
|---|---|
| Source map | A published geologic map (one NGMDB publication or equivalent) |
| Sheet | One file of a source map (a PDF plate), identified by its SHA-256 |
| Section | One cross section printed on a sheet, e.g. A–A′ |
| Section line | Where the section runs on the ground, from its first-named end (A) to the other (A′) |
| Section frame | The section's own 2-D coordinate system (§3.2) |
| Unit | A map unit from the source's legend (GeMS: a DMU entry) |
| Boundary | A line between units or along the section's edge |
| Extraction | The automated process that turned the printed section into data |

## 3. Coordinates

### 3.1 Map frame

- The section line is a polyline in longitude/latitude, **NAD83** (EPSG:4269).
  Sources on NAD27 are converted (NADCON); the transformation used is
  recorded.
- In GeoJSON (RFC 7946) the same coordinates are labeled CRS84 (WGS 84), as
  that format requires. NAD83 and WGS 84 differ by 1–2 m in the conterminous
  US, far below the positional uncertainty of the data.
- Vertices run from the first-named end (A) to the second (A′). Bent sections
  keep every vertex.

### 3.2 Section frame (where GeMS is silent)

GeMS gives each cross section "its own spatial reference framework" but does
not define it. This spec defines it:

- **x = distance along the section line, in meters**, measured along the
  polyline from its A end (x = 0) to its A′ end. For bent sections, x is the
  cumulative distance along the bends.
- **y = elevation, in meters**, above the vertical datum recorded for the
  section (`VerticalDatum`, §8.3).
- **True scale.** Coordinates are stored without vertical exaggeration
  (1 m of x equals 1 m of y). The exaggeration printed on the source is kept as
  metadata (`PrintedVerticalExaggeration`).
- Each section's frame is a separate engineering coordinate reference system.
  In the GeoPackage it gets its own `gpkg_spatial_ref_sys` entry (§5.2).

Section-frame geometry is **not** GeoJSON in the RFC 7946 sense (it isn't
lon/lat). In JSON it is written as plain coordinate arrays under a key that
says which frame it is in (§4).

### 3.3 Real-world 3-D (derived)

Any section-frame point (x, y) maps to a point in space: the location x
meters along the section line, at elevation y. A section is then a vertical
sheet that can be drawn in QGIS, Cesium, ArcGIS Pro or a fence diagram.

- In the GeoPackage, 3-D layers use **EPSG:5498** (NAD83 + NAVD88 height), so
  heights stay elevations.
- In GeoJSON, RFC 7946 says the third coordinate is height above the WGS 84
  ellipsoid. 3-D GeoJSON therefore carries ellipsoidal heights (elevation plus
  the GEOID18 geoid height), and says so in its metadata.

## 4. Package layout

A release is a directory (or zip) per source map, plus a catalog:

```
<release>/
  catalog.geojson                 every section line, with summary properties (§9)
  manifest.json                   release metadata, licenses, spec version
  <source-id>/                    e.g. ngmdb-2349
    <source-id>.gpkg              GeMS-aligned GeoPackage, all sections of this map (§5)
    sections/<section-uid>.json   one JSON record per section (§6)
    images/<section-uid>.png      the printed section, straightened (§7)
    images/<section-uid>.pgw      its world file, in the section frame
    3d/<section-uid>.geojson      3-D polygons and boundaries (§3.3; not yet produced, see §14)
```

`bsgx release` builds this directory (license-verified sources only;
`--include-unverified` builds a local, not-for-distribution copy). A section
on which no polygon was given a map unit is held out: it is placed on the
ground and checked, but carries no geology, only shapes
(`--include-unidentified` adds such sections).

The JSON records and the GeoPackage carry the same content. A consumer can
use either.

### Identifiers

- `SectionUID`: `<scheme>:<source id>:<label>`, e.g. `ngmdb:2349:S3`,
  `ngmdb:87479:A`. Where two or more released sections of one source share a
  label (a publication whose plates are each lettered from A), each of them
  is `<scheme>:<source id>:<label>.<plate>`: the plate as the source names
  its file, `p` and its number for `plate-3.pdf` or `plate-03.pdf` (`p3`),
  and any other name lowercased with its extension dropped, with `-<page>`
  after it for a page past a file's first, e.g. `ngmdb:20901:B.p3`. Stable
  across releases for the same source, label and plate; a section's
  identifier takes the plate when a second section of its label is released
  (Bulletin 1153 B and D, PP 478 A in 0.2.0). **Not stable: the numbers of
  folio strips.** A strip has no printed letter, and `S1`, `S2`, … count the
  strips found on the sheet in reading order, so finding one more changes the
  numbers after it: some 25 identifiers of 0.3.0 are another strip's in 0.4.0, and four of 0.4.0 in 0.5.0. None changed in 0.6.0 to 0.6.4. One letter did: `ngmdb:290:A.p3` of 0.6.3 is `ngmdb:290:H` in 0.6.4, which its drawing prints.
  Compare `Line` before joining strips across releases. The file name form
  replaces `:` with `-` (`ngmdb-20901-B.p3`).
- Within a GeoPackage, GeMS IDs (`CSAMapUnitPolys_ID` = `CSAMUP1`, …) are
  unique within that file only, and section letters (§5.1) are assigned among
  the sections in that release: they can change between releases. Join on
  `SectionUID`.

## 5. GeoPackage encoding (GeMS-aligned)

One GeoPackage per source map. It is a GeMS-style database restricted to the
cross sections: it has the DMU, DataSources and Glossary for the units and
terms the sections use, the section lines on the map, and one set of
cross-section tables per section. It does **not** contain the map's own
`MapUnitPolys` or `ContactsAndFaults` (this project doesn't vectorize maps),
so it is GeMS-aligned, not a complete GeMS database. Merging it into a
survey's full GeMS database for the same map is straightforward: the table
and field names match.

GeoPackage has no feature datasets. The GeMS feature dataset `CrossSectionA`
becomes the table-name prefix `CSA`, and its spatial reference is set per
table.

### 5.1 Section letters

GeMS names cross-section datasets A, B, C… in order. Sections printed with
letters keep them (`A–A′` → `CSA`). Of sections sharing a printed letter
(§4), the one on the first plate keeps it and the others take free letters,
as sections without letters (folio strips) do, in reading order. The
printed label is kept in `CrossSections.Label`.

### 5.2 Spatial reference systems

- `4269` (NAD83) for map-frame tables; `5498` (NAD83 + NAVD88 height) for 3-D
  tables.
- One engineering CRS per section, `srs_id` 900001, 900002, … with
  `organization` = `xsection` and a WKT2 `ENGCRS` definition (GeoPackage CRS
  WKT extension, `definition_12_063`): Cartesian, axes "distance along section
  line" (meter) and "elevation" (meter), datum "section <SectionUID>". The
  WKT1 `definition` is the equivalent `LOCAL_CS`.
- The files are GeoPackage 1.2 (the version the CRS WKT extension belongs to)
  and pass GDAL's `validate_gpkg.py --extra --warning-as-error`.

### 5.3 Map-frame tables

**CartographicLines** (LineString, NAD83). GeMS as-needed class; one row per
section line. The line has a vertex every ~250 m along its geodesics, so GIS
software that draws straight lon/lat segments follows the same path as the
3-D layers.

| Field | GeMS | Value |
|---|---|---|
| CartographicLines_ID | required key | `CAL1`, `CAL2`, … |
| Type | required, Glossary term | `cross section line` |
| Symbol | GeMS | null |
| Label | GeMS | printed designation, e.g. `A–A′` |
| DataSourceID | required | the source map's DataSources_ID |
| Notes | GeMS | null or free text |
| CrossSection | extension | section letter (`A`), joins to CrossSections |

### 5.4 Cross-section tables (per section; shown for `A`)

**CSAMapUnitPolys** (Polygon, section frame). GeMS rules apply: no overlaps,
no gaps within the section body, every boundary covered by a
CSAContactsAndFaults line. Overlaps from the extraction (polygons traced from
pixels by their outer boundary cover the units inside them) are resolved
smallest polygon first, which cuts the inner units back out as holes. Areas
the source left blank (folio strips often leave depths undrawn, and a scanned
drawing can stop short of its frame's base) are not units and stay as gaps;
their edges are `cross section boundary` lines. On a scan such an area is one
in the sheet's own color that reaches the base, with little or nothing drawn
in it, no unit's label printed in it clear of the drawing and no rock named in
it in words. It can come up to the land surface: a label there is a thin
cover's and doesn't count, unless it names the area and more than half
of that lies under nothing else drawn.

| Field | GeMS | Value |
|---|---|---|
| CSAMapUnitPolys_ID | required key | `CSAMUP1`, … |
| MapUnit | required, DMU key | ASCII unit identifier (§8.1) |
| IdentityConfidence | required, Glossary term | `questionable` if the printed label carries "?", else `unspecified` (the extraction can't know the geologist's confidence) |
| Label | GeMS | the unit symbol as printed (Unicode, e.g. `Ꞓsh`), `?` appended when questionable |
| Symbol | GeMS | null (no GeMS style file; §5.6 has the colors) |
| DataSourceID | required | the source map's DataSources_ID |
| Notes | GeMS | null |
| UnitAssignment | extension | how the polygon got its unit (§10.2) |
| UnitAssignmentReader | extension | the OCR or model that read the label, if any |
| FillRGB | extension | the polygon's own color on the sheet, `rrr,ggg,bbb` |

**CSAContactsAndFaults** (LineString, section frame).

| Field | GeMS | Value |
|---|---|---|
| CSAContactsAndFaults_ID | required key | `CSACAF1`, … |
| Type | required, Glossary term | `topographic profile`, `cross section boundary`, `contact`, `fault` or the legend's fault kind (`thrust fault`, `shear zone`, …), or `contact or fault, not distinguished` (§8.2, §10.4) |
| IsConcealed | required, Y/N | `Y` where the line is drawn dotted (legends: "dotted where concealed"), else `N` |
| LocationConfidenceMeters | required, float | `-9` (unknown: the source states no uncertainty; see `ExtractionErrorMeters`) |
| ExistenceConfidence | required, Glossary term | `questionable` where the source queries the line ("?" beside it), else `unspecified` |
| IdentityConfidence | required, Glossary term | `unspecified` |
| Label | GeMS | null |
| Symbol | GeMS | null |
| DataSourceID | required | the source map's DataSources_ID |
| Notes | GeMS | null |
| TypeAssignment | extension | how the Type was decided (§10.4) |
| LineStyle | extension | the line as printed: `solid`, `dashed`, `dotted` (faults; a fault drawn solid above and dashed at depth is two lines) |
| FaultName | extension | the fault's name printed on the section, e.g. `GRIZZLY CREEK FAULT` |
| LegendText | extension | the legend entry whose symbol the line matched, verbatim |
| MotionArrows | extension | number of motion arrows (half-arrows) drawn beside the fault; their sense is not yet read |
| ExtractionErrorMeters | extension | estimated half-width of the extraction's positional error, from the section's QA (§10.3) |

Optional, when extracted: **CSAOrientationPoints**, **CSAGeologicLines**
(GeMS classes, GeMS fields).

### 5.5 Shared tables

**DescriptionOfMapUnits.** One row per unit used in any section, plus heading
rows from the legend when known.

| Field | Value |
|---|---|
| DescriptionOfMapUnits_ID | `DMU1`, … |
| MapUnit | ASCII identifier (§8.1); null for headings |
| Name | the unit name as printed; of units that a source draws as one on its sections, all their names (§10.2) |
| FullName | name with age as printed, e.g. `Shady limestone (Cambrian)` |
| Age | the age as printed: in parentheses after the name, in the heading the unit stands under, or beside a brace along the legend's boxes (§8.4), not normalized |
| Description | the legend description as printed; of units drawn as one, which they are, each with its symbol on the map |
| HierarchyKey | legend order as read, `nnn` (GeMS format); units the legend lacks follow, then unidentified units |
| ParagraphStyle | `DMUUnit1`, `DMUHeading1`, … (Glossary terms) |
| Label | symbol as printed (Unicode) |
| Symbol | null |
| AreaFillRGB | legend swatch color, GeMS format `rrr,ggg,bbb`; null if not sampled |
| AreaFillPatternDescription | short description of the swatch pattern, if read |
| DescriptionSourceID | the source map's DataSources_ID (DAS1 for unidentified units) |
| GeoMaterial | null unless assigned (GeMS appendix 1 terms) |
| GeoMaterialConfidence | null unless assigned |
| LegendReader | extension: how the legend entry was read (§10.2) |

Polygons with no unit get a DMU row per fill color, `MapUnit` = `UNID1`,
`UNID2`, …, `Name` = `Unidentified unit`, `AreaFillRGB` = that color, so
every polygon still has a valid `MapUnit`. A symbol read on the section but
missing from the legend (the plate's legend is partial) gets a row with its
symbol and no name.

**MapUnitLinks** (extension table). Links from a unit to outside
vocabularies; any number per unit.

| Field | Value |
|---|---|
| MapUnitLinks_ID | `MUL1`, … |
| MapUnit | DMU key |
| Scheme | `macrostrat:strat_name`, `macrostrat:interval`, `macrostrat:source`, `geolex`, `ics` |
| Identifier | the scheme's ID, e.g. `85` |
| URI | resolvable URI where one exists |
| Relation | `exact` or `close` (SKOS sense) |
| Method | how the link was made, e.g. `exact name match`, `name and age match, in Macrostrat's columns at the map`, `age text match`, `age letter of the unit's symbol` |
| DataSourceID | DataSources_ID of the vocabulary |

Numeric age bounds belong in links, not in `Age`: the interval link's
`Method` states the printed term, the Macrostrat interval it was matched to and
its bounds in Ma. An age with several terms has a link for each ("Upper and
Middle Jurassic": Late and Middle Jurassic), and the unit's range is from
the oldest base to the youngest top. A unit with no `Age` whose symbol
begins with age letters has the links of their periods, all `close`, with a
`Method` that says so (`age letter of the unit's symbol ('K' → Cretaceous,
66.0–143.1 Ma)`; §8.4). ICS links use
`http://resource.geosciml.org/classifier/ics/ischart/<Name>` URIs, emitted only
for intervals in Macrostrat's international timescales, with Early/Late
translated to the chart's Lower/Upper (`LowerCretaceous`), and only after the
URI is checked to resolve. Name links are for units whose name gives a
formation, member or group ("MOWRY SHALE"; each of "Woodside and Dinwoody
Formations"), not for "Alluvium" or "Biotite gneiss". Names are used more
than once (Macrostrat has an Eocene Orwell Member beside Vermont's Ordovician
Orwell Limestone), so a unit is linked to the name that Macrostrat's columns
within 200 km of the map hold, whatever age it has there, else to those whose
age has time in common with the unit's. `Method` says which: `name and age
match, in Macrostrat's columns at the map`, `name match, in Macrostrat's
columns at the map, where it has another age`, or `name and age match, not in
Macrostrat's columns at the map`. These are `close`, not `exact`, for several
can still match. A Geolex link is `exact` in name, and to an entry used in the
map's state where there is one; never to one of another age, nor to one used
only elsewhere whose age or the unit's isn't known.

**DataSources.** GeMS table: `DataSources_ID`, `Source` (short citation),
`Notes` (full citation), `URL` (URL or DOI). Required rows:

| ID | Source |
|---|---|
| DAS1 | this report (the release that last changed the file, with this spec's version; §9.1) |
| DAS2 | the source map (authors, year, title, publisher, series; NGMDB link) |
| DAS3 | USGS 3D Elevation Program, as used for QA: the elevation files and the date of each, or the service, in `Notes` |
| further | Macrostrat, Geolex, ICS, when links use them; the USGS topographic maps a section's map was placed by (§10.1.5); the BLM National PLSS CadNSDI, when a section's map was placed by it (§10.1.4) or by points taken from it |

**Glossary.** GeMS table: `Term`, `Definition`, `DefinitionSourceID`,
`Glossary_ID`. Every value used in a `Type`, confidence or `ParagraphStyle`
field MUST be defined here. Definitions are this release's wording and cite
DAS1 (GeMS terms are used in the GeMS sense); a fault kind taken from a
source's legend is defined by that legend entry and cites the source (DAS2).

**CrossSections** (extension table). One row per section: the section's
metadata, provenance and QA.

| Field | Value |
|---|---|
| CrossSections_ID | `XS1`, … |
| CrossSection | letter (`A`), the table prefix |
| SectionUID | global ID (§4) |
| Label | printed designation, e.g. `A–A′`; where the source prints none (folio strips), a generated one, `S1`, `S2`, … |
| SrsID | the section frame's `srs_id` |
| CartographicLinesID | the section line on the map |
| LengthMeters | length of the section line |
| MapScale | denominator, e.g. `24000` |
| VerticalDatum | `NAVD88` or `source sea level` (§8.3) |
| PrintedVerticalExaggeration | as printed (1 for true scale) |
| SheetSHA256 | hash of the source file the section was read from |
| SheetPage | page number within it |
| ExtractionMethod | §10.1 |
| GeoreferenceMethod | how the line was placed on the map (§10.1) |
| DatumTransformation | e.g. `NAD27 to NAD83 (7)`, or null |
| QAStatus | `pass` or `review`: the placement and the geology together (§10.3); for a part a person approved, that person's word (§10.5) |
| QAPlacementStatus | `pass` or `review`: the 3DEP check alone (§10.3); it can be `fail` where a person approved the placement (§10.5) |
| QAPlacementNotes | why the placement is not a pass; or, for one that passes outside a limit (§10.3), what was measured; null when it passes within them all |
| QAGeologyStatus | `pass`, `review` or `fail`: the grade of the section's units and legend (§10.3) |
| QANamedShare | share of the section's drawn area in a unit its legend names, 0 to 1 (§10.3) |
| QAGeologyNotes | why the geology is not a pass, or a reviewer's word on it; null when it passes unremarked |
| ImageXMin, ImageXMax, ImageYMin, ImageYMax | the image's extent in the section frame (also in its world file) |
| QACorrelation, QARmseMeters, QABiasMeters, QAOffsetMeters, QAReliefMeters | §10.3 |
| ReviewStatus, ReviewDate, ReviewNote, ReviewerHeightShiftMeters, ReviewerVerticalScale | what a person decided and changed (§10.5); null where nobody has looked |
| KeptFromRelease | the date of the release this section is kept from, whole, because of what is approved on it (§10.5); null for all others |
| ImageFile | `images/<SectionUID file name>.png` |
| License, LicenseVerified, Credit | §11 |
| SoftwareVersion | the extraction software that checked this section, e.g. `xsection-extractor 0.1 (c128376)`; sections of one release can differ, as one is checked again only where a change can move it |
| SpecVersion | `xsection/1.0-draft.2` |

**SectionReviews** (extension table). One row per part of a section that a
person looked at and another approved (§10.5). There where any section of the map has one.

| Field | Value |
|---|---|
| SectionReviews_ID | `SR1`, … |
| CrossSection | letter (`A`) |
| Part | `placement`, `geology` or `faults` |
| Label | `good` or `not_right` |
| Changes | how many changes the reviewer made to the part; 0 where it is good as it was read |
| Note | the reviewer's note, or null |
| ReviewedBy, ApprovedBy | names, as those people gave them; `a former reviewer` for one who asked for theirs to be removed |
| ApprovedDate | the day it was approved (ISO 8601) |
| ReviewedRelease | the release the reviewer looked at, e.g. `0.5.0` |
| ReviewID | the review's number on the review page |

**UnitReviews** (extension table). One row per unit that a person corrected for the whole map and another
approved (§10.5), if a section of this release draws it or drew it. There where the map has one.

| Field | Value |
|---|---|
| UnitReviews_ID | `UR1`, … |
| Correction | `named`, `another unit` or `not rock` |
| MapUnit | the unit it is now; null where it was no rock |
| SymbolRead, NameRead | its symbol and its name as the program read them; the name is null where it read none |
| ReviewedBy, ApprovedBy, ApprovedDate, ReviewedRelease | as in `SectionReviews` |
| CorrectionID | the correction's number on the review page |

The 3-D layers (§3.3) are **MapUnitPolys3D** (PolygonZ) and
**ContactsAndFaults3D** (LineStringZ), in EPSG:5498. Each has a
`CrossSection` field and the section-frame feature's ID (`MapUnitPolys_ID`,
`ContactsAndFaults_ID`), and otherwise mirrors its section-frame table. A
vertex at x meters along the section is placed on the section line's
geodesic, x meters from its first end, at height y.

### 5.6 Styles

**layer_styles** (the table QGIS keeps styles in; not GeMS, and nothing refers to it). A style, as QML and the layer's default,
for each layer in the map's or a section's own frame, so that QGIS opens them as below. Other software can ignore the table. The
3-D layers have none.

| Layer | Style |
|---|---|
| CSAMapUnitPolys | by `MapUnit`, in the unit's `AreaFillRGB`, or where the legend gave none in the `FillRGB` most of its area has on the section; labeled with `Label` |
| CSAContactsAndFaults | by `Type`: faults heavier than contacts and solid, dashed or dotted by `LineStyle`; the land surface and the section's edges in gray |
| CartographicLines | the section lines, labeled with `Label` |

The colors are those of the sheet as scanned or printed: a unit's swatch and
its polygons can differ, and a map printed without color gives none.

## 6. JSON record

One file per section, for consumers who don't want a database (web maps,
scripts). Same content and field names as the GeoPackage.

Example: Pisgah folio structure section S3, from the release (`ngmdb-2349/sections/ngmdb-2349-S3.json`;
arrays shortened with "…"). Its letter is B: letters are assigned among the released
sections of a map (S2 doesn't pass QA), so join on `SectionUID`.

```json
{
  "SpecVersion": "xsection/1.0-draft.2",
  "SectionUID": "ngmdb:2349:S3",
  "CrossSection": "B",
  "Label": "S3–S3′",
  "Line": {
    "type": "LineString",
    "coordinates": [[-82.504172, 35.002245], [-82.5061899, 35.0037657], "…"]
  },
  "LengthMeters": 60947.3,
  "MapScale": 125000,
  "VerticalDatum": "source sea level",
  "PrintedVerticalExaggeration": 1.0,
  "SectionFrame": {
    "x": "meters along Line from its first vertex",
    "y": "meters above VerticalDatum"
  },
  "LandSurface": {
    "frame": "section",
    "coordinates": [[0.0, 396.9], [305.5, 396.9], "…"]
  },
  "MapUnitPolys": [
    {
      "MapUnitPolys_ID": "CSBMUP4",
      "MapUnit": "ARh",
      "IdentityConfidence": "unspecified",
      "Label": "ARh",
      "Symbol": null,
      "DataSourceID": "DAS2",
      "Notes": null,
      "UnitAssignment": "adjacent color",
      "UnitAssignmentReader": null,
      "FillRGB": "208,176,160",
      "frame": "section",
      "coordinates": [
        [[32290.0, 692.6], [32623.1, 708.4], "…"]
      ]
    },
    "…"
  ],
  "ContactsAndFaults": [
    {
      "ContactsAndFaults_ID": "CSBCAF1",
      "Type": "topographic profile",
      "IsConcealed": "N",
      "LocationConfidenceMeters": -9.0,
      "ExistenceConfidence": "unspecified",
      "IdentityConfidence": "unspecified",
      "Label": null,
      "Symbol": null,
      "DataSourceID": "DAS2",
      "Notes": null,
      "TypeAssignment": "land surface",
      "LineStyle": null,
      "FaultName": null,
      "LegendText": null,
      "MotionArrows": null,
      "ExtractionErrorMeters": 80.8,
      "frame": "section",
      "coordinates": [[7.9, 325.4], [7.9, 358.6], "…"]
    },
    "…"
  ],
  "DescriptionOfMapUnits": [
    {
      "MapUnit": "ARh",
      "Name": "Henderson granite",
      "FullName": "Henderson granite (Archean)",
      "Age": "Archean",
      "Description": "porphyritic granite and gneissoid granite",
      "HierarchyKey": "003",
      "ParagraphStyle": "DMUUnit1",
      "Label": "ARh",
      "Symbol": null,
      "AreaFillRGB": "211,169,158",
      "AreaFillPatternDescription": null,
      "DescriptionSourceID": "DAS2",
      "GeoMaterial": null,
      "GeoMaterialConfidence": null,
      "LegendReader": "vision:claude-cli:sonnet"
    },
    "…"
  ],
  "MapUnitLinks": [
    {
      "MapUnit": "ARh",
      "Scheme": "macrostrat:interval",
      "Identifier": "132",
      "URI": "https://macrostrat.org/api/v2/defs/intervals?int_id=132",
      "Relation": "exact",
      "Method": "age text match ('Archean' → Archean, 2500–4031 Ma)",
      "DataSourceID": "DAS4"
    },
    {
      "MapUnit": "ARh",
      "Scheme": "ics",
      "Identifier": "Archean",
      "URI": "http://resource.geosciml.org/classifier/ics/ischart/Archean",
      "Relation": "exact",
      "Method": "age text match via Macrostrat (Archean)",
      "DataSourceID": "DAS5"
    },
    "…"
  ],
  "DataSources": [
    {
      "DataSources_ID": "DAS1",
      "Source": "this report",
      "Notes": "xsection-extractor release, xsection/1.0-draft.2, xsection-extractor 0.1 (0ee895f+changes). Cross sections extracted automatically from the source map; see CrossSections for method and QA.",
      "URL": null
    },
    {
      "DataSources_ID": "DAS2",
      "Source": "Keith, Arthur, 1907",
      "Notes": "Keith, Arthur, 1907, Pisgah folio, North Carolina-South Carolina. U.S. Geological Survey, Geologic Atlas of the United States Folio GF-147",
      "URL": "https://pubs.usgs.gov/gf/147/quad-structure.pdf"
    },
    "…"
  ],
  "Image": {
    "file": "images/ngmdb-2349-S3.png",
    "worldFile": "images/ngmdb-2349-S3.pgw",
    "extent": {
      "xMin": 0.0,
      "xMax": 60947.3,
      "yMin": -331.4,
      "yMax": 2272.1
    }
  },
  "Provenance": {
    "SheetSHA256": "502b581073d5f51fa8edcba6606f2e5b5c3f40d32459489b757a7a2d37d9a79c",
    "SheetPage": 0,
    "ExtractionMethod": "folio strip",
    "GeoreferenceMethod": "folio strip on map face",
    "DatumTransformation": "NAD27 to NAD83 (7) (with axis order normalized for visualization)",
    "SoftwareVersion": "xsection-extractor 0.1 (0ee895f+changes)"
  },
  "QA": {
    "QAStatus": "pass",
    "QACorrelation": 0.993,
    "QARmseMeters": 80.8,
    "QABiasMeters": 64.2,
    "QAOffsetMeters": -200.0,
    "QAReliefMeters": 1646.6,
    "QAPlacementStatus": "pass",
    "QAPlacementNotes": null,
    "QAGeologyStatus": "pass",
    "QANamedShare": 0.962,
    "QAGeologyNotes": null,
    "Reference": "DAS3"
  },
  "Review": {
    "ReviewStatus": null,
    "ReviewDate": null,
    "ReviewNote": null,
    "ReviewerHeightShiftMeters": null,
    "ReviewerVerticalScale": null,
    "KeptFromRelease": null,
    "Parts": []
  },
  "License": "public domain (USGS)",
  "LicenseVerified": true,
  "Credit": "Keith, Arthur, 1907, Pisgah folio, North Carolina-South Carolina. U.S. Geological Survey, Geologic Atlas of the United States Folio GF-147"
}
```

`Review.Parts` has the section's rows of `SectionReviews` (§5.5), without their
ID and letter:

```json
"Parts": [
  {
    "Part": "geology", "Label": "good", "Changes": 2, "Note": null, "ReviewedBy": "Ann Example", "ApprovedBy": "Bea Example",
    "ApprovedDate": "2027-01-04", "ReviewedRelease": "0.5.0", "ReviewID": 12
  }
]
```

Where units of the map were corrected, `Review.Units` has the rows of `UnitReviews` that bear on this section, without
their ID. Else it isn't there.

A JSON Schema for this record will ship with the spec once the format
settles (`spec/xsection.schema.json`).

## 7. Images

GeMS notes that delivering cross sections as images is "the conventional, and
quite reasonable, approach". Every section ships its printed image, so users
can check the vector data against the original.

- PNG, at least 150 dpi of the source paper.
- Straightened into the section frame where needed (folio strips are cut
  along a slanted line on the map; they are resampled so x runs along the
  section line and y is elevation).
- A **world file** (`.pgw`) gives the pixel → section-frame transform: pixel
  size in meters along x and y (negative), zero rotation, and the center of
  the upper-left pixel in (x, y). Any GIS can then overlay the image on the
  section-frame vectors.
- The image's extent in the section frame is also in `CrossSections` /
  `Image`, for consumers without world-file support.

## 8. Values and vocabularies

### 8.1 MapUnit

GeMS requires `MapUnit` to be ASCII. Printed symbols often aren't: the
Cambrian `Ꞓ`, the Pennsylvanian `IP`/`P` with bar, Triassic `TR` ligatures,
Archean `AR`. Rules:

- `Label` keeps the symbol as printed, in Unicode.
- `MapUnit` is the ASCII transliteration: `Ꞓ` → `C`, Pennsylvanian → `IP`,
  Triassic → `TR`, Archean ligature → `AR`, other characters by Unicode
  decomposition. Collisions within one map are resolved by appending `_2`,
  `_3`, and the DMU `Label` disambiguates.
- A unit that the drawing names in words and gives no symbol (§10.2) has its
  name for `Label`, and the name's words joined by `_` for `MapUnit`:
  `Jurassic_rocks_undivided`.

### 8.2 Glossary terms introduced by this spec

| Term | Definition |
|---|---|
| topographic profile | The land surface as drawn on the cross section |
| cross section boundary | The edge of the drawn section: its base or an end |
| contact or fault, not distinguished | A boundary between units whose kind (contact or fault) was not determined by the extraction |
| cross section line | (GeMS example term) the line of a cross section on the map |

GeMS terms are used in the GeMS sense (`contact`, `fault`, `questionable`,
`unspecified`, `DMUUnit1`, …); their Glossary definitions are this release's
wording and cite DAS1. Fault kinds taken from a source's legend (`thrust
fault`, `shear zone`, …) are defined by that legend entry and cite the source
map.

### 8.3 Vertical datum

- `VerticalDatum` is the datum the source states for its elevations (`NGVD29`,
  `NAVD88`), or `source sea level` when it states none (most older maps, and
  the folios, which mark "sea level" on the section itself, or stand a strip
  on a height printed at its base, "2500 feet above sea level", which is
  then its datum).
- Every released section has been checked against USGS 3DEP elevations
  (NAVD88). The NGVD29–NAVD88 difference (about a meter or two in most of the
  US) is far below the data's uncertainty, so the 3-D layers place all
  sections in EPSG:5498 (NAVD88 height). The stated datum stays in the
  metadata.

### 8.4 Names and ages

**Names.** `Name` is the unit's name alone: not a heading that stands over it ("UNITS SHOWN ONLY IN CROSS
SECTION"), a note beside it ("(subsurface only)") or the description after it, which go to `Description` where they
say something. A member or a tongue is given with the formation it is listed under: "Hubbard Creek Member of Tyee
Formation". Where a legend prints a description and no name, its first words stand for one. A name that the legend's
reading cut off or ran together with other text is read again on the printed legend, or in the map's report.

`Age` is the printed text, and only the age: "middle Miocene" for a member
under the heading "Timber Mountain Tuff (middle Miocene)", "PALEOZOIC" under
"PALEOZOIC SEDIMENTARY ROCKS". The age beside the unit itself comes first. Where a
legend has a brace along its boxes on both sides, the epoch on one and the period on the other, the
one that says more is taken: "Lower Cambrian" and not "CAMBRIAN". A
heading that is an age holds until the next heading, a formation's or
group's for its own members and parts. An age from a heading or a bracket is
not given to a unit whose symbol's letters can't have it (Jurassic on `TRt`):
`Age` is then null.

**Age letters.** By custom a map symbol begins with its unit's age: `Kmv`
is Cretaceous, `QTg` Quaternary and Tertiary. For a unit with no printed age
the release links the periods its letters stand for. What a letter stands
for is taken from the map itself, from its units with a printed age: `P` has
been the Permian, the Pennsylvanian, the Pleistocene and the Proterozoic,
`C` the Carboniferous and the Cambrian. A letter with several uses that the
map doesn't settle gives no link. Letters give a period, never an epoch, and
`Age` stays null: the map doesn't print it.

Normalized ages are links: Macrostrat interval IDs
(with Macrostrat's numeric bounds in Ma) and ICS chart URIs. Old terms are
mapped explicitly when linking (e.g. `Lower X` → Early X; `Algonkian`,
`Late Proterozoic` → Neoproterozoic is close, not exact), and the
`Relation` says which.

## 9. Catalog

`catalog.geojson`: a GeoJSON FeatureCollection with one LineString per
section (map frame), properties: `SectionUID`, `Label`, `Title` (source
title), `Year`, `MapScale`, `LengthMeters`, `QAStatus`, `QAGeologyStatus`, `License`,
`LicenseVerified`, `Record` (relative path to the JSON record), `GeoPackage`,
`LastChanged` and `LastDrawn` (the releases that last changed the section, and its drawing or its line, §9.1).

`manifest.json`: spec version, release date, software version, counts by QA
status and by geology status, the list of licenses, the release's own license, how many sections
were skipped for an unverified license, the `SectionUID`s held out for
having no identified unit (`SkippedUnidentifiedSections`), and those held
out because the extraction of their source map was stopped before it had
read the whole map (`SkippedUnfinishedSections`): a release holds every
section found on a map or none of them. `SkippedMisplacedSections` gives those
held out because they are known to lie somewhere else than their line on the
map, each with why (`sources/known_wrong.json`). `SkippedSetAsideSections`, where there are any, gives those left
out because they show something other than rock, or can't be placed, each with why (`sources/set_aside_sections.json`;
`water_chemistry`: a drawing divided by kinds of water; `ground_water`: by how wells yield, or one of an aquifer's top alone).
`RejectedSections`, where there are any, gives those a person rejected, by themselves or with their whole map, each with why (§10.5). `SkippedLettersGivenTwice` lists
`SectionUID`s that two sections of one map would share even with their
plates (§4: the same label on the same plate and page); neither is
released. What people approved (§10.5) adds four: `KeptSections`, the
`SectionUID`s kept from an earlier release, each with why; `RenamedSections`, those approved under one
`SectionUID` and released under another; `SkippedByReview`, those held out because
their placement was found not right or their review and another contradict each
other, each with why; and `ApprovedParts`, how many parts of each kind are in the release.
`CorrectedUnits` has the symbols corrected for whole maps, by map, where there are any.
`Since` says what is different from the release before (§9.1).

### 9.1 What a release has in common with the one before

A release is whole: every section and every map is in it. But a file that says what the release before said is
**that file, to the byte**, so that whoever has the one before needs only what changed. What tells two builds apart
and nothing else, the software's version and commit in `DAS1` (§5.5) and the times in a GeoPackage's own tables, is
not looked at. A record or GeoPackage that nothing changed in therefore names, in `DAS1`, the release that last did.

- `LastChanged` of a section in `catalog.geojson` is the release in which its record or its picture last became
  other than it was: `0.6.0` in release 0.6.1 for a section that is as it was in 0.6.0. A section can be as it was on a
  map whose GeoPackage isn't, where another section of the map changed.
- `LastDrawn` is the release in which what the section draws, or where it lies, last became other than it was: its line and length,
  its map's scale, the printed exaggeration and the datum, its land surface, the outlines of its bodies, its contacts and faults with their kinds and
  names, and its picture. It is `LastChanged` or earlier. Where it is earlier, only what the rock is called has changed since: which unit a body is, units'
  names, symbols, ages, colors and links, and the grades and notes. A place on the drawing or a body's `MapUnitPolys_ID` taken from any release from
  `LastDrawn` on is the same in this one.
- `Since` in `manifest.json` has the release before (`Release`, `ReleaseDate`); the `SectionUID`s of sections that
  changed, are new, or are gone (`ChangedSections`, `NewSections`, `GoneSections`); and the maps whose GeoPackage is
  another (`ChangedSources`).

## 10. Provenance, extraction and QA

### 10.1 Methods

`ExtractionMethod` (how the section body was read):

| Value | Meaning |
|---|---|
| `vector fills` | Polygons taken from the PDF's own vector fills, but for those that are no rock of their own: strokes drawn as shapes, the boxes behind printed labels, and slivers along a cut (joined to their body) |
| `pixel segmentation` | Polygons segmented from the image (scans, line drawings) |
| `pattern segmentation` | Polygons from a black-and-white drawing whose units are told apart by fill patterns, segmented by the patterns' textures, not by the drawn lines; used where a decision model called the section patterned, and only to the depth its patterns reach |
| `traced by a vision model` | A vision model shown the drawing (a scan, a line drawing or a folio strip) outlined its bodies of rock; the record's `section.bodies` says which model. Contacts follow the drawn ones to about 0.02 in of paper on most of their length, and sheet with nothing printed on it under a drawing that stops short of its base is left out. Where the model can't be asked, or the section's placement fails, the section is read in one of the ways of this table |
| `folio strip` | A Geologic Atlas folio structure section, read from the image: a strip lying along its line on the map, or a section ruled on a sheet of its own |

`GeoreferenceMethod` (how the line was placed on the ground): `vector stroke`,
`dark-pixel line`, `line between section letters`, `line of section length
with OCR'd end letters`, `line traced between end letters read by a vision
model`, `straight line between end letters read by a vision model` (the
letters are the section's length apart, within 5%, and the drawn line
between them couldn't be followed), `line traced between end letters read
by a vision model, the prime not read` and `straight line between end
letters read by a vision model, the prime not read` (the same, where the
two letters were read primed alike, B and B; always `+oriented by
elevation`), `line of section length from an end letter read by a
vision model, the other end's letter read close up` (of the lines of the
section's length leaving the one letter read, the first four on ink, the
one at whose far end a letter of the section's name is read in a piece of
the map enlarged, at the section's length or up to 0.9 in past it;
`+oriented by elevation` unless the two letters' primes say which end is
which), `line of section length from the one end letter a vision model
read` (the same with the far end's letter looked for close up and not
found; kept only where the ground confirms it, `+oriented by elevation`),
`line of section length chosen by a
decision model` (of the straight lines of the section's length on the map,
the one a decision model is sure is lettered as the section's, where no
other line comes near it; kept only where the ground confirms it), `line
of section length`, `label positions`, `folio strip on map face`, `ruled folio section between margin
letters` (a folio section ruled on a sheet of its own with no map under it:
its line runs between the two single letters a vision model read in the
margins of the folio's map, not along the rule it is drawn under), `line
from an end letter to a margin letter` (a line run from edge to edge of
the map, one end letter read by a vision model and the other a letter of
the same name in the map's margin, the section's length apart within 10%;
kept only where the ground confirms it), `line bent at the drawing's bend
marks between end letters read by a vision model` and `line bent at the
drawing's bend marks from an end letter read by a vision model` (a line
whose drawing marks where it bends, BEND IN SECTION: legs of the lengths
the marks give, laid on the map's ink from the letters read there; kept
only where the ground confirms it), each
with `+clipped` when cut at the
map's edge, `+oriented by elevation` when the A/A′ order came from 3DEP,
`+straight between its ends by elevation` when the line followed between two
letters the section's length apart wandered from the straight one between
them, the drawing marks no bend, and the straight one fits 3DEP better, and
`+part of line by elevation` when the drawing is 1% to 15% shorter than the
line found on the map and was laid at its own length along the part of it
where it fits 3DEP best, at an end or between the ends (the section line in
the release is then that part), and `+map placed by a reviewer` when the map
the line was found on was georeferenced by a person's points (§10.5) and
not by its neatline or labels, `+map placed by townships and sections` when
it was laid on BLM's land grid by the townships and sections it prints
(§10.1.4), `+map placed by a topographic map` when it was
laid on the old USGS topographic map it was drawn on (§10.1.5), `+map placed by elevation` when it was laid
where the land surfaces of the sections drawn along its lines fit 3DEP
together (§10.1.1), `+map moved by elevation` when that map was moved a
little by them (§10.1.2), `+printed line followed by a vision model` when
the line, found by the method named first, was then followed from letter to
letter as it is printed (§10.1.3), `+carried on to the drawing's length by
elevation` when the drawing is over 1.08 times as long as the line found and the
line, carried straight on past one of its ends (often past the map's edge, where
the next map has the rest), fits 3DEP clearly better at the drawing's own length,
`+past the map edge as read` when the line between its two letters was not cut at
what was taken for the map's edge, for the same reason, and `+letters read again closer` when the
end letters were found only when the map was read a second time at higher
resolution, asked for the section letters by name. That is done where the drawing fits there
no worse than stretched over the whole line, and the fit reaches the review
correlation.
`line of section length that stops at both ends, an end letter read close up
by a vision model` is a straight line found by its ink, or by where the
ground fits the section's surface with a line drawn along it; the first
kept only with the section's letter at an end, the second only with it at
both, and either only where the ground confirms it.
`line between ends read by an AI assistant` (since 2026-12-26) is the line between the two
ends of the printed line, straight or through the bends read with them (since 2026-12-28), read off the plate by eye by an AI assistant working on the
project, for a section on which every other method had failed. It is kept as any other line is, by
the ground's word, and followed on the map after (`+printed line followed by a vision model`).
Where the drawing is not as long as such a line at the map's scale, its scale is taken from the line's length,
and its vertical exaggeration with it.

The ends, the land surface and the scale of heights of some drawings (since 2026-12-26) were read by a vision
model, where what was read by rule didn't fit the ground: a section's JSON record then has `seen_again` in its
`section`, with the letters read, the share of the land surface that is on ink and whose heights were
used. The model isn't told the ground's heights, and its reading is kept only where 3DEP fits it better.
`line drawn by a reviewer` is a line a person placed on a map in place of
any of these (§10.5), and `line approved by a reviewer` one that an approved
placement has and the extraction hasn't, whichever of the two drew it. `line placed by an AI assistant` and `+map placed by an
AI assistant` are the same two things done by an AI assistant working on the
project, by hand as a person would, and not by the pipeline or a person (since
2026-12-26); where the map's points are corners of BLM's survey, `DataSources`
lists it. Several plates of a map can be placed so. A plan that prints no
coordinates can be placed where the ground fits all its sections together, at the
scale and north it prints (Bulletin 987's plates 10 and 17, 2026-12-29): the record's
`map_face.source` then says so, and as in §10.1.1 the sections confirm each other.

#### 10.1.1 Maps placed by elevation

A mine plan, or a map of an irregular area, can print nothing that places
it, and the catalog's bounds can be another map's. Where fewer than half
the sections with lines on a plate fit the ground as it lies, the plate is
tried, at its scale, everywhere on the ground within its cataloged bounds
and 15% (3 km at least) past them, for the one place where the surfaces drawn along its lines
are the ground's. It is taken there where three sections or more agree
(each with 0.6 or more of its surface's variance explained, 0.8 where that
many do), or two at 0.8, if they are half of those on it at least, with the next best place leaving two and a half
times as much unexplained, or one, the only one on the plate, at 0.9 with
nearly three times. On the ground beside 145 such sheets this places none.
The sheet is taken to lie nearly upright, north at its top; failing that,
three sections or more that agree place it turned by any angle, where the next best
place leaves over three times as much unexplained.

Its QA is then partly circular: the sections are where they fit. Two or
more that fit one rigid sheet at one scale confirm each other, and MAY
pass. A sheet laid by one section alone says nothing of that section, whose
`QAPlacementStatus` is then never better than `review`.

#### 10.1.2 Maps moved by elevation

A map placed by its neatline or its labels can still lie off by a few
millimeters: a face read a line too far out, a datum the sheet doesn't state.
Then every section on it is off the ground by the same way and distance. Where
the lines of a plate all agree that the ground's surface is theirs with the
plate moved by one shift, of 12 mm of map at most, it is moved so; of up to 25 mm
(since 2026-12-28) where three sections of different letters agree and none is further off.
The sheets of one folio, drawn on one base, may be judged together. Each
section is judged by a shift found from the others alone: two at least must
be clearly nearer the ground with it (their error a fifth less or more) and none further, or three,
if those nearer are four times as many as those further, or together four times as long. A shift that is that from NAD27
to NAD83 needs less, for a known cause explains it. One section never moves
its map, and as in §10.1.1 the sections confirm each other.

#### 10.1.3 Lines followed on the map

A line found from its two letters is taken as straight between them, or
through what bends the drawing marks. Where the section is not a pass on it,
where the drawing says that the line bends and the one found is straight, or
where the line found is hardly on the map's ink (under half of it, or under
four fifths of one traced through bends), the strip of the map along
it is shown to a vision model, which says where the printed line begins, bends
and ends. Each point is moved to where the pieces between lie best on dark
ink; an end is put where the ink stops, at the map's edge, across from its
letter or where the model saw it, as these and the drawing's length agree. The
line is taken only where 3DEP is nearer the section's surface along it than
along the line before (by a tenth of the error or more, or, where ink, letters and length
all speak for its ends, by no less); or where the model is sure of it, all of it
lies on ink, and the line before lay on little: that line was not the printed one,
whatever the ground says. So too in place of a line traced through bends and off
its ink, for one with more of it on ink that the ground is not much further from.

#### 10.1.4 Maps placed by townships and sections

A map that prints no latitude and longitude to place it by, or whose edges
were found where nothing printed bears them out, is placed by the federal
land survey where it prints that: `T. 12 N.` and `R. 20 W.` in its margins,
the sections' numbers, the section lines ruled across it. The Bureau of Land
Management publishes where these lie (National PLSS CadNSDI, NAD83). The page
is first laid where most of the section numbers a vision model read fall in
sections of their numbers, the townships' labels in their townships, and the
map in the catalog's bounds; where it prints no section numbers, where its
labels stand at the middles of their townships, or, where they are printed in pairs on either side of
a township line (`T. 28 S.` over `T. 29 S.`), where five pairs or more stand on those lines (since 2026-12-28). It is then fitted to the
section lines found on its ink. A place is taken only where it stands clear of the next
best, and enough miles of line lie on ink both ways. The record's `map_face.land_fit` says how many of each agree.

Of 44 plates that are placed well by other means and were placed so without
them (2026-12-25), 29 were taken, all in the right sections: half within
0.9 mm of map at the middle of their lines, the furthest 3.0. The printed grid is the base map's, and may
itself be off the survey's by some meters. 3DEP has no part in it, so a pass on
such a map is worth what any other is.

#### 10.1.5 Maps placed by old topographic maps

Most geologic maps were drawn on the topographic map in print at the time. USGS
has scanned every edition of its own and placed each scan on the ground (the
Historical Topographic Map Collection, public domain, each in its own datum). A plate with no
map edge or coordinates to place it by, or one whose sections all fail the
ground where it lies, is compared with those over the catalog's bounds, of each quadrangle the last
edition before the map: small marks that look alike on both (contours, streams,
letters; SIFT features) are paired, and the plate is laid where most pairs agree, by one affine fit
to them. Its scale and turn are found with its place, and not taken from the
catalog. A place is taken only where 20 pairs or more agree, two in five of
those near it, with the page stretched no more than 1.5% one way over the other,
over more than a strip of the page. It says something only of the part of the sheet its pairs
surround, by an inch: some sheets have two maps of one quadrangle side by side. A line outside that
is not laid by it. `map_face.topo_fit` has the number of pairs and the
sheets, and `DataSources` names those.

A plate that has a place already is laid anew only where the topographic map puts it more than 2.5 mm of map away.
Where a section would pass by one of the rules for flat ground (§10.3), which leave it to the map to say where
the line is, the topographic maps are asked too, and what they put more than 5 mm away is laid there, with
the other sections of its plate.

Tried on plates placed well by other means, their coordinates unused (2026-12-26):
all it took were right, half within some 0.5 mm of map, nearly all within 2.5. The furthest, 4.0 (`ngmdb:4344`),
may be the other placing's error: 181 of 183 pairs agree there.
3DEP has no part in it.

### 10.2 Unit assignment and legend reading

`UnitAssignment`, per polygon:

| Value | Meaning |
|---|---|
| `legend fill color` | Fill color equals a legend swatch (vector plates) |
| `nearest legend color` | Fill color closest to a legend swatch, without an exact match (vector plates) |
| `printed label and legend color` | Several legend units share the fill color (a formation and the group it is lumped into on sections); a printed label in the polygon says which |
| `section fill color` | Same fill color as a polygon of this section assigned by its label |
| `map fill color` | Same fill color as a polygon assigned by its label on another section of the same map |
| `printed label` | A label from the PDF text layer lies in or on the polygon |
| `printed label (OCR)` | Same, read by OCR; accepted only if it matches the legend |
| `printed label (vision model)` | Same, read by a vision model |
| `pattern or place in the drawing (vision model)` | No symbol is printed for the body; a vision model named it by the pattern and tint of one that has a symbol, or by its place among the layers. Taken only where the model is sure, or where the tint, measured, is also nearest that of rock with that symbol |
| `name printed in words (vision model)` | The rock's name is printed in the polygon in words, with no symbol or beside one the legend lacks ("Jurassic rocks, undivided"), and a vision model read it. An uncolored area with several such names is divided between them by the lines drawn in it |
| `adjacent color` | Borrowed from a labeled polygon of near-identical color |
| `named by a reviewer` | A person looking at the printed drawing said which unit the polygon is (§10.5); `UnitAssignmentReader` is null |
| `color of a polygon named by a reviewer` | Same fill color as a polygon a reviewer named on this section (the same color on vector plates; on scans within a small distance, and nearer it than any polygon named otherwise), where nothing else had named it or its unit was only borrowed from another polygon's color; `UnitAssignmentReader` is null |
| `none` | Not assigned; `MapUnit` is an unidentified unit |

`LegendReader` (DMU) and `UnitAssignmentReader` (polygons): `text layer`,
`tesseract`, `text layer or tesseract` (plates with both, where the reading
isn't recorded per label), `vision:<backend>:<model>`, or `tesseract and
vision:<backend>:<model>` (scans and plates without a text layer, whose
labels are read both ways; not recorded per label). `LegendReader` is
`reviewer` for a legend entry a person added or corrected (§10.5), and
`vision:<backend>:<model>, from the map's text` for one read from the
description of map units in the pamphlet published with the plates, used
where no plate has a legend (such entries have no `AreaFillRGB`). A legend
read in part is completed from that text, or from what a scanned plate lists
under its EXPLANATION or DESCRIPTION heading, with the units a section's own
labels name and it lacks: such an entry's reader ends `; asked for by a
section's label`. A unit no legend lists, which a section names in words, is
`vision:<backend>:<model>, named in words on the section`: its `Name` is the
name as printed there, its `Age` what the name says, if it says one, and its
`Label` the symbol printed with the name, or else the name.

**Units drawn as one.** Many USGS folios print two symbols for each unit beside their sections, the map's and the sections', and draw beds too thin
for the section as one, with a symbol of its own. The legend says which: a note in place of the second symbol, "Combined with Lakota formation on
sections". Such a unit is a DMU row with the sections' symbol, the names of all its units as its `Name` ("Dakota sandstone, Fuson
formation and Lakota sandstone", `Kdlk`), their ages as its `Age`, and a `Description` that begins "Drawn as one on the sections:". Its
`LegendReader` is `vision:<backend>:<model>, from the sections' legend`. So is the row of a symbol that stands for one unit alone
on the map and for more on the sections (`Cp`, the Pahasapa limestone, with the Englewood).

On scans a label counts for a region it lies in, or, read by a vision model,
for a region within 0.35 in whose color is nearest the unit's legend swatch:
printed labels there stand above the land surface or on leader lines.
`nearest legend color` on a scan means the region's color is within a
small distance of one legend swatch and of no other. A label of a unit the
legend lacks still claims its region, which is then left without a name and
not given a neighbor's. Labels of a Quaternary deposit that all stand at or
over the land surface name no region 0.2 in thick or more, unless it is in the
deposit's own color: they are of a cover too thin to be a region.

On vector plates a vision model is also shown the section with its polygons
outlined and numbered, and asked which unit each is. Where it is sure and says
another unit than the fill's color or a label did, its name is the polygon's
(`printed label (vision model)`, or by pattern or place), and a polygon it is sure
is no rock (white paper under the drawing) is left out.

No polygon is named for a loose deposit of the Quaternary (a unit whose symbol
says Q alone, or that is named as fill, and that is no lava) where a quarter
or more of it lies under rock the legend has as older. It takes another name
only from a label printed well inside it or one whose swatch has its color,
and otherwise has none. A deposit that may be older (`QTa`) can lie under
rock, and a publisher's own fill in exactly the legend's color is left as it is.

### 10.3 QA

Each section is checked twice: its placement against the 3DEP elevation
along its line, and its geology against its map's legend. `QAStatus` is the
two together (since 2026-12-12; before, it was the placement alone).

| Field | Meaning |
|---|---|
| QAOffsetMeters | Along-line shift (within ±800 m) that best fits the section's land surface to 3DEP: what is drawn at x matches the ground at x − offset |
| QACorrelation | Pearson r between the section's land surface and 3DEP at that offset |
| QARmseMeters | RMS difference at that offset |
| QABiasMeters | Mean (section − 3DEP), unshifted |
| QAReliefMeters | 3DEP relief along the line |

The elevations are those of the 1/3 arc-second (some 10 m) files USGS
publishes; those of its ImageServer, at up to 1 m, where the files have none
and in records made before 2026-12-23. `DataSources` says which (DAS3).

`QAPlacementStatus`, the 3DEP check:

- `pass`: r ≥ 0.97 (≥ 0.90 at 1:100,000 and smaller), |offset| ≤ 2.5 mm of
  map, RMSE ≤ max(1 mm of map, 5% of relief). "Of map" is at the scale of the
  plate the line is on, where that is not the map's (since 2026-12-25); on mine
  plans the limits are never under 10 m along the line and 10 ft of height,
  which is what the elevations are good for.
- `pass` too, since 2026-12-25, for a section held from it by one of these
  alone. `QAPlacementNotes` says which, with what was measured:
  - it meets the limits for r and RMSE where it lies, though it would fit
    better further along than the limit for that;
  - relief is under 0.25 in of map, where shape says little, and r ≥ 0.85, with
    its heights the ground's: the mean difference within 1 mm of map, the
    scatter about it within 0.5 mm. Only on a line with a letter to say it is the section's;
  - it is drawn a constant distance above or below the ground, up to 2 mm on the
    paper, and is within every limit but for that, the offset too: on a slope a
    drawing a little high fits best some way uphill, so its offset is taken with
    the constant off. The heights are left as drawn; `QABiasMeters` is the distance;
  - (since 2026-12-26) relief is under 0.25 in of map and the line is the printed one by
    the map alone: found between both its letters, 0.9 or more of it on ink. Then its
    heights need only be the ground's where it lies, RMSE within 1 mm of map, whatever
    shape and offset say. Only for a section drawn no more than twice exaggerated, and
    not for one that reaches the limit for r elsewhere along its line or fits best at
    the end of the search: there the shape does say something.

  The two for flat ground rest on the map's place, so that is held against old
  topographic maps first (§10.1.5).

  Since 2026-12-28 none of the four is for a section on relief under 0.25 in of map
  whose line the map doesn't bear out, for nearly any line fits there: one under 0.7 on
  ink, or one traced through bends that its drawing doesn't mark. It is a `review`.

  None of them is for a section whose line lies along a parallel or meridian of
  the kind maps rule, which may be that and not its own, nor for one on a
  straight line hardly on ink where its drawing says that the line bends, or
  one traced through bends of which a fifth or more is on no ink.
- `review`, whatever it measures: a section whose own surface alone placed its
  map (§10.1.1), or one whose drawing says that its line bends and that lies on a
  straight one hardly on ink, or on one traced through bends
  of which a fifth or more is on no ink.
- `review`: r ≥ 0.85, or relief under 0.25 in of map with RMSE in limits
  (and, since 2026-12-20, under the ground's relief along the line, with r
  not below 0); and |offset| ≤ 10 mm of map and short of the end of the ±800 m search (a
  best fit at the end of the search is no fit: the true one is further),
  unless the fit there is under a tenth better than in place (a profile
  with no relief fits as well anywhere).
- `fail`, whatever the shape (since 2026-12-14): heights misread, a
  constant offset from the ground larger than the ground's relief along
  the line (and than 1 mm of map), or heights that read as drawn under 0.6
  times exaggerated. And (since 2026-12-23) a land surface with under 0.4 of
  the ground's rise and fall along the line, by the standard deviations of the
  two at the best offset, where the ground's relief is 50 ft or more and at
  least 1 mm high as the section is drawn: it is not the surface, or its
  heights are misread. A reviewer's height correction (`shift_ft`,
  `vertical_scale`) is applied before the test.

`QAGeologyStatus`, the grade of what is drawn below the surface. Shares are
of the section's drawn area, each point given to the smallest polygon it is
in (as `MapUnitPolys` are cut):

- `fail`: the map's legend was read with fewer than 2 named units, or under
  25% of the area is in a unit the legend names (`QANamedShare`): shapes,
  mostly without geology.
- `review`: under 75% of the area in a unit the legend names; or over 10%
  of it in polygons the drawing's lines weren't divided between (a polygon
  with two or more printed labels of another unit inside it, or labels of
  four or more other units, more of them than of its own; its area doesn't
  count as named); or one polygon of paper white (CIELAB lightness
  over 88, chroma under 10) over 90% of it or more (a line drawing read
  whole); or over 10% of it in symbols the legend lacks; or over 10% of the area whose color
  can be checked against the legend's swatches in another unit's color
  and far from its own; or a body drawn under less than 90% of the line.
- `pass`: none of these.
- A reviewer's verdict on the geology, while the polygons are as they were
  when it was given (§10.5), takes the grade's place: accepted is `pass`,
  rejected `fail`. `QAGeologyNotes` says so, with what was measured.

The map's color along the line is not used: maps show surficial deposits
where sections draw the bedrock under them.

`QAStatus`: `pass` when both are; `review` when the placement is `review`,
or is `pass` with a geology that is not. A geology that fails does not hold
a section out (a section with no unit at all is held out, §4).

Only `pass` and `review` sections are released. Consumers that need
reliability SHOULD use `pass` only; those that need only the line and the
surface MAY use `QAPlacementStatus`.

`ExtractionErrorMeters` on boundaries is the section's QA RMSE, converted to
meters, as an estimate of how far a line may be from where the source drew
it. It says nothing about the geologist's own uncertainty, which grows with
depth and isn't stated on most maps.

### 10.4 Line types

`TypeAssignment`, per CSAContactsAndFaults line:

| Value | Type it gives | Meaning |
|---|---|---|
| `legend style` | `fault`, or the legend's fault kind where its legends name only one | A stroke with the weight, color and dash of the legend's fault symbol, and itself heavier than the plate's contacts (vector plates). A legend's kinds of fault differ by teeth, bars and arrows, which a section's line doesn't carry, so the line's style doesn't say which it is: where the map's legends name more than one kind, a plain fault counting as one, the line is `fault` and `LegendText` is the plain entry's, or empty |
| `line weight` | `fault` | A near-black stroke clearly heavier than the plate's contacts (≥ 0.9 pt and ≥ 1.8× the contact weight), inside the section body; sections don't always use the legend's exact weight |
| `vision model (<backend>:<model>)` | `fault` | Scans and folio strips: a vision model listed the line as a fault (as points along it; a drawing it would be shown under 150 dots an inch of the printed page in pieces at 200) and, shown it again, classed it as a fault rather than a band, contact or blank edge; the geometry is the printed line traced along the model's points, curves included. Lines that are one edge of a thin band are dropped unless the model saw movement arrows. Only where the map's legend has a fault symbol. `Notes` gives the model's reason |
| `polygon boundary, no fault stroke` | `contact` | An edge between units on a vector plate with no fault stroke along it |
| `polygon boundary` | `contact or fault, not distinguished` | An edge between units where the plate has no usable line data (scans, folio strips, scans with a publisher-made vector layer); faults found there by a vision model are marked, but it can miss some |
| `drawn by a reviewer` | `contact` or `fault` | A person drew the line on the printed drawing where the extraction had none (§10.5); the units on either side of it are polygons of their own |
| `typed by a reviewer` | `fault` | A person said the edge between two units there is a fault (§10.5) |
| `land surface` | `topographic profile` | The top of the section |
| `section outline` | `cross section boundary` | The section's base and ends, and the edges of blank (undrawn) areas |

A fault is its drawn stroke clipped to the section: it may run along unit
edges or end inside a unit (GeMS allows dangling faults); contacts end where
they meet it. Faults are not assumed straight: PDF curves are sampled, and on
images the line is traced (listric faults flattening with depth, sweeping
thrusts), so their geometry is a polyline following the drawing. Strokes that run along the section's outline (frame, axes, base,
land-surface profile) are never faults, nor are half-arrows beside a fault
(counted in `MotionArrows`).

### 10.5 Review by a person

`QAPlacementStatus` is a machine's verdict and stays one; `QAGeologyStatus`
is a machine's unless a person has given a verdict on the geology (§10.3).
What a person decided about a section is beside them:

| Field | Meaning |
|---|---|
| ReviewStatus | `accepted` when a reviewer looked at the section as released and accepted it; null when nobody has, or when the section's line or fit has changed since they did |
| ReviewDate | the day of that verdict (ISO 8601) |
| ReviewNote | the reviewer's note, if any |
| ReviewerHeightShiftMeters | meters a reviewer added to every elevation of the section (a sea level read in the wrong place); null if none |
| ReviewerVerticalScale | factor a reviewer applied to elevations about sea level (a vertical scale read wrong); null if none |

A reviewer's line shows as `GeoreferenceMethod` `line drawn by a reviewer`.
A reviewer can also name a polygon, which shows as its `UnitAssignment`
`named by a reviewer` (§10.2), or strike one that is not rock (a label, a
scale, a patch of paper taken for a unit), which is then not in the section
at all. Either is done by a point on the printed drawing and applies to the
polygon found under that point. A name also goes to the section's polygons
of the same color that nothing else named (`color of a polygon named by
a reviewer`, §10.2).

A reviewer can correct a map's legend as read: add a unit it lacks (its
symbol, and the name, age and swatch color where they give them), correct
an entry, or drop one that is not a unit (a map symbol read as one). Such
an entry is a DMU row like any other, with `LegendReader` `reviewer`, and a
swatch color given this way names the map's polygons of that color as a
printed swatch does.

A reviewer types symbols on a keyboard. A typed symbol is matched to the
legend's by its ASCII form, the one `MapUnit` has (Ꞓ as C, Ŧ as TR), then
with the Pennsylvanian IP as P. A unit the legend lacks is printed as the
map prints its ages: a Cambrian C as Ꞓ unless the map's legend writes
Cambrian as a plain C, and Ꞓ where it says nothing. Each P among its age
letters is Permian or Pennsylvanian (IP) as the reviewer says, which a
keyboard can't tell. So its `Label` is as printed and its `MapUnit` the same
as any other reviewer's typing of it.

A reviewer can correct a section's lines, on framed sections (not yet on
folio strips): draw a contact or fault the extraction missed, which divides
the polygons it crosses (`drawn by a reviewer`, §10.4); delete a line that is
not on the drawing, which joins the two polygons it divided and takes away
any fault along it; or say whether a line is a fault (`typed by a reviewer`)
or a contact (the fault there is taken away and the edge is an ordinary
boundary). These are lines and points on the printed drawing, applied on
every run as names are; the polygons they make are named as any others. A
line moved is one deleted where it was and drawn where it is. A drawn line
that would leave a piece of a polygon under a point wide leaves that polygon
whole (a line drawn along an edge wanders across it).

A reviewer can place a map the pipeline could not georeference, or
georeference it again: points on one plate, each paired with the place it
is on a base map in NAD83, three at least. The plate's page is mapped to the
ground by the affine transformation that fits those points best, and the
lines found on that plate are placed by it (`GeoreferenceMethod` with
`+map placed by a reviewer`). A folio's strips are placed by their own
sheets and not by this.
The QA numbers are always those of the section as released, corrections
included.

A section a reviewer rejected is not released, whatever its `QAStatus`. A
section that fails the 3DEP check is not released either, accepted or not.
Consumers that need a person's word SHOULD use `ReviewStatus` = `accepted` or
the `Parts` below; most sections have neither.

**Parts approved on the review page.** Since release 0.6.0 a section
is also reviewed in parts, on a page of its own that shows a release: its
`placement` (the line, where the drawing ends, the heights, the land surface),
its `geology` (the units and the contacts) and its `faults`. A reviewer calls each
`good`, as it is or after changing it, or `not_right`, and an approver confirms
that. Each part so confirmed is a row of `SectionReviews`, and in the JSON record
one of `Review.Parts`.

- **An approved part is released as it was approved,** in every release from
  then on, whatever the extraction reads later. The other parts are the
  extraction's newest reading. An approver can end that.
- **A person's word goes before the program's check** (Blake, 2026-12-30). A section
  whose placement is approved as good has the placement of a pass, and one whose
  geology is, has `QAGeologyStatus` `pass`. `QAPlacementStatus`, `QAPlacementNotes` and the
  numbers stay the machine's, measured on the section as released. A geology
  confirmed as `not_right` is a `fail` and so no pass; the section stays in. One
  whose placement is confirmed as `not_right` is held out until it is
  read or placed otherwise.
- **An approved placement sets the section frame.** The drawing between the ends the
  reviewer gave it is the whole of `Line`, so x still runs from 0 to
  `LengthMeters`; what lay outside is not in the section. Elevations are the
  corrected ones, and the image's extent goes with them. `ReviewerHeightShiftMeters` and
  `ReviewerVerticalScale` say what was done to the heights as read (times the
  factor, then the shift). A line other than the extraction's own has the
  `GeoreferenceMethod` `line approved by a reviewer`.
- **The lines carry who drew them** as for the corrections above: `drawn by a
  reviewer`, `typed by a reviewer`, and `UnitAssignment` `named by a
  reviewer`. Where the faults are approved, the edges that were `contact or
  fault, not distinguished` are contacts.
- **Where a section with an approved part is not read again,** or its drawing is
  read so differently that the approved part can't be laid on it, the whole
  section is kept as the release before had it. `KeptFromRelease` has that
  release's date, and its `SoftwareVersion` is the one it had there.

**Sections and maps rejected.** A section that doesn't belong in the dataset, or a whole map of them, is rejected on the review page with a
reason, and an approver confirms it (Blake, 2027-01-01). No release has it from then on, whatever its `QAStatus` and whatever else is approved
on it, until an approver takes that back. Sections found later on a rejected map are left out too. A rejected section is known by its letter on
its page, or as the page's only section where its letter is read otherwise since. Where one of two sections of a letter is
rejected, or set aside, the other keeps the plate in its `SectionUID` (§4), as the release before had it. The manifest lists what was left out so (`RejectedSections`, §9).

**Units corrected for a whole map.** A unit is also corrected on the review page once for all sections of
its map, and that too is approved. One correction to a unit holds, the newest. It goes by the symbol as the program
reads it, in every release from then on, and is a row of `UnitReviews`. A unit that a person added to a section whose geology is approved
goes by the symbol it got there, and only its name, symbol and age are corrected so.

- **`named`:** the unit has the name a person gave it, and its symbol and age too where they say so. Its DMU row has `LegendReader`
  `reviewer`. No polygon changes but for its `Label`.
- **`another unit`:** the symbol was misread. Its polygons are the other unit's, `named by a reviewer`.
- **`not rock`:** print was read as a unit. Its polygons are not in the section, and rock that was read under them shows there. Lines that ran
  around them stay.
- **The geology is graded again** with them (§10.3): a symbol that a person named is one the legend has.
- **A section whose geology is approved gets the names, and nothing else,** as which polygon is which unit was settled there (Blake, 2026-12-31).
  So does one kept from the release before.

## 11. Licenses and attribution

- Each section carries the source's license (`License`), whether it has been
  verified with the publisher (`LicenseVerified`), and a `Credit` line that
  MUST be shown wherever the section is.
- Sections from sources whose terms aren't verified are not released.
- Released data is licensed **CC-BY 4.0** (attribution to xsection-extractor
  and to each section's source via its `Credit`). Only sources that allow it
  are released; USGS publications are public domain. Links to Macrostrat carry
  Macrostrat's license (CC-BY 4.0) via DataSources.
- The software is MIT-licensed (`LICENSE`).

## 12. Versioning

`SpecVersion` follows semantic versioning. Adding optional fields, tables or
vocabulary terms is a minor version; renaming, removing or changing the
meaning of anything is a major version. Drafts carry `-draft`, and a draft
that renames something a number after it.

- `xsection/1.0-draft.2` (2026-12-23, releases after 0.3.0): American spelling.
  `Licence` is `License`, `LicenceVerified` is `LicenseVerified`; in the
  manifest `Licences`, `IncludesUnverifiedLicences` and `DataLicence` are
  `Licenses`, `IncludesUnverifiedLicenses` and `DataLicense`; the values of
  `UnitAssignment` say `color`, and `SectionFrame` says `meters`. Added
  2026-12-25, before any release had it: the table `layer_styles` (§5.6).
  Added 2026-12-31, with release 0.6.0: the table `SectionReviews`
  (§5.5), `KeptFromRelease`, `Review.Parts` (§6) and four lists in the manifest (§9).
  Added with release 0.6.1: `LastChanged` in the catalog and `Since` in the manifest (§9.1).
  Added after it: the table `UnitReviews` (§5.5), `Review.Units` (§6) and `CorrectedUnits` in the manifest (§9).
  Added with release 0.6.3: `RejectedSections` in the manifest (§9).
  Added after it: `LastDrawn` in the catalog (§9.1).
- `xsection/1.0-draft`: releases 0.1.0 to 0.3.0.

## 13. Alignment summary

| This spec | GeMS | NM Bureau of Geology model (2015) | Macrostrat |
|---|---|---|---|
| Section frame: x m along line, y m elevation, true scale | "own spatial reference framework", undefined | Cartesian, elevation units (usually feet) | none (no map cross sections) |
| CSAMapUnitPolys | same | XsectPoly (GeoID, Confidence, Subsurface) | map polygons (map_id) |
| CSAContactsAndFaults | same | XsectLines (LineClass incl. profile, surface) | map lines |
| CartographicLines `cross section line` | same | Sect_line | – |
| DescriptionOfMapUnits | same | – | legend / unit name, age, descrip |
| MapUnitLinks | extension | – | strat_name_id, interval IDs, source_id |
| CrossSections (QA, provenance) | extension | XsectBound, XsectTics (frame) | – |
| Images + world file | images allowed ("conventional") | – | – |

## 14. Against the current output

`bsgx release` (`release.py`, `gpkg.py`) builds the GeoPackage, the JSON
records, the images with world files, the catalog and the manifest as
specified here. Not yet built:

- `3d/<uid>.geojson`: RFC 7946 wants ellipsoidal heights, which needs the
  GEOID18 grid. The GeoPackage's 3-D layers (NAVD88 heights) carry the same
  geometry.
- The JSON Schema for the record (§6).
- Orientation points and other optional GeMS classes; heading rows in the DMU.

Known quality issues in the released data are in `DATA_QUALITY.md`.

## 15. Open questions

1. **Fault recall on scans and folio strips.** A vision model finds faults
   there (§10.4) with good precision but misses some (OF-97-04: 5 of 7;
   dashed faults are the weakest case). Heavy lines measured from pixels
   could add candidates for the model to check on scans that draw faults
   heavier; folio strips draw faults at contact weight, so there it has to
   stay the model. Known weaknesses, measured: `FAULT_DETECTION.md`.
2. **Fault motion.** Half-arrows and bar-and-ball marks give the sense of
   movement; they are counted, not read.
3. **GeMS shapefile version.** GeMS submissions require an open shapefile
   copy (10-character field names). This spec uses GeoPackage; a shapefile
   export with GeMS's renaming can be added if a survey wants a submission.
4. **Macrostrat legend IDs.** Macrostrat's v2 map API returns `source_id` and
   `map_id` but no legend ID; linking a section's units to the legend entries
   of the same map in Macrostrat needs their input.
5. **GeoMaterial.** Not assigned; it could come from Macrostrat lithologies or
   the description text, with a confidence.
6. **Section frame origin for sections printed B′–B.** The frame always runs
   from the first-named end; whether to keep the printed left-to-right order
   instead is open.
7. **Sections a reviewer accepts that fail the check.** Some fail for what
   the drawing is, not for where it was put (I-2540-A colors the rocks
   eroded off above the ground, so its top isn't the land surface). They
   are not released now on an acceptance in `bsgx review` (§10.5). A placement
   approved on the review page is released on that person's word (2026-12-31),
   but only released sections can be reviewed there, so these can't get one.
8. **Two sections of one letter on one map.** Settled 2026-12-13 (Blake):
   the plate goes in the identifier of those sections only (§4), so that
   every other identifier stays as released. The cost: a released section's
   identifier changes when a second section of its letter is released.

## References

- GeMS (USGS NCGMP), [standard](https://ngmdb.usgs.gov/Info/standards/GeMS/),
  [required elements](https://scgeology.github.io/GeMS/required.html),
  [optional elements incl. cross sections](https://scgeology.github.io/GeMS/appendix-two.html),
  [as-needed elements](https://scgeology.github.io/GeMS/as-needed.html),
  [database design](https://scgeology.github.io/GeMS/database-design.html)
- New Mexico Bureau of Geology, [draft geologic data model, cross sections](https://geoinfo.nmt.edu/statemap/datamodel/xsects/) (v1.0.4, 2015)
- OGC GeoPackage; RFC 7946 (GeoJSON); EPSG:4269, EPSG:5498
- [Macrostrat API v2](https://macrostrat.org/api/v2)
- [ICS chart concepts](https://vocabs.ardc.edu.au/viewById/196) (`resource.geosciml.org/classifier/ics/ischart/`)
