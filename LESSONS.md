# Lessons

## NGMDB

- The MapView JSON API (`/connect/apiv1/mv/?llb=[W,S],[E,N]`) is undocumented
  but open, and accepts an honest User-Agent. Coordinates are **lon,lat**;
  lat,lon returns zero results without an error.
- `/connect/apiv1/mv/{id}/` gives per-sheet `maptypes`; "cross section" there
  is how to find maps with sections without downloading anything.
- Sheet downloads (`/ngm-bin/pdp/img_download_form.pl`, GeMS downloads) sit
  behind Cloudflare Turnstile plus a token and 429 rate limits. That is a
  deliberate access control: don't automate past it.
- NGMDB bounds can be off by a minute: MS-35's north is listed as 39.6167
  while the quad (and NGMDB's own record for the 1995 edition) is 39.625.
  Snap 1:24k quads to the 7.5′ grid.

## Born-digital plates (CGS)

- The collar's corner coordinates are part of the raster topo base, not the
  text layer, so corners can't be read as text.
- Neatline edges are not vertex peaks: a polygon clipped at the neatline puts
  only two vertices on it. Weight near-axis-aligned segments by length, and
  require the two edges to sit the map's expected size apart, or scale bars
  and insets below the face get merged into it.
- A plate can have `image_cover` ≈ 1 (the topo base images span the page) and
  still be fully vector. Classify by text and vector counts first.
- CGS sets geologic-age symbols in a custom font, `aaaGeology`, whose text
  layer maps Pennsylvanian `IP` to `&` and Cambrian `Ꞓ` to `_`: `&eu` = IPeu,
  `P&m` = PIPm, `_s` = Ꞓs. The same plate also sets some Cambrian labels in
  Helvetica as `Cs`/`Cd`. Decode unit symbols per font, not per string.

## Elevation and datums

- 3DEP `getSamples` takes a whole multipoint in one POST and returns 1 m
  values in metres, keyed by `locationId` (not in input order). It throws the
  odd 502; retry with backoff and cache replies.
- pyproj's `Transformer.description` reads "unavailable until proj_trans is
  called" even after a transform; use `get_last_used_operation()`. NAD27 →
  NAD83 in western Colorado is about 52 m west, 2 m south (op "NAD27 to NAD83
  (7)", NADCON).

## QA

- Raw RMSE punishes canyon walls: a section drafted 1 mm off along its line
  gives hundreds of feet of vertical error where the wall is steep. Judge the
  fit at the best small along-line offset and keep the raw numbers too.
- Turning the datum shift on or off moved MS-35's best offset only 10 m,
  because the line crosses the canyon obliquely: a sideways shift also looks
  like an along-line shift. Don't use the offset alone to diagnose datum errors.
