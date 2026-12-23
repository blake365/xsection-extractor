"""A static viewer over the published products (publish/index.html).

It reads only what `publish` wrote (data embedded in data.js so the page opens
straight from disk), which makes it a check on the product schema as much as a
way to look at sections. Clicking the map runs the same "near" query an API
would, in the browser.
"""

import json
from pathlib import Path

HTML = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Cross Sections</title>
<link rel="stylesheet" href="https://unpkg.com/maplibre-gl@4.7.1/dist/maplibre-gl.css">
<script src="https://unpkg.com/maplibre-gl@4.7.1/dist/maplibre-gl.js"></script>
<style>
  :root { --bg:#f7f5f0; --panel:#fffdf8; --ink:#222; --muted:#6b6b6b; --line:#ddd6c8;
          --pass:#2f855a; --review:#c27c0e; --accent:#b4412f; }
  @media (prefers-color-scheme: dark) {
    :root { --bg:#151515; --panel:#1d1d1d; --ink:#e8e6e1; --muted:#9a968e; --line:#333;
            --pass:#5fbf8a; --review:#e0a33a; --accent:#e06a55; } }
  * { box-sizing: border-box; }
  body { margin:0; font:14px/1.45 -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
         background:var(--bg); color:var(--ink); }
  #app { display:grid; grid-template-columns: minmax(0,1fr) minmax(360px, 44%); height:100vh; }
  #map { height:100%; }
  #panel { background:var(--panel); border-left:1px solid var(--line); overflow:auto; padding:16px; }
  h1 { font-size:15px; margin:0 0 4px; } h2 { font-size:14px; margin:16px 0 6px; }
  .muted { color:var(--muted); } .small { font-size:12px; }
  .chip { display:inline-block; padding:1px 7px; border-radius:9px; font-size:11px; color:#fff; }
  .qa_pass { background:var(--pass); } .qa_review { background:var(--review); }
  .list button { display:block; width:100%; text-align:left; background:none; border:0;
                 border-bottom:1px solid var(--line); padding:7px 2px; color:inherit; cursor:pointer; font:inherit; }
  .list button:hover { background:rgba(127,127,127,.08); }
  .ve button { font:inherit; font-size:12px; padding:2px 8px; margin-right:4px; border:1px solid var(--line);
               background:none; color:inherit; border-radius:6px; cursor:pointer; }
  .ve button.on { background:var(--ink); color:var(--panel); }
  svg text { fill:var(--muted); font-size:10px; }
  table { border-collapse:collapse; width:100%; font-size:12px; }
  td { padding:3px 4px; border-bottom:1px solid var(--line); }
  .swatch { display:inline-block; width:12px; height:12px; border-radius:2px; vertical-align:-2px; margin-right:4px; }
  @media (max-width: 800px) { #app { grid-template-columns:1fr; grid-template-rows: 50vh 1fr; }
    #panel { border-left:0; border-top:1px solid var(--line); } }
</style>
</head>
<body>
<div id="app"><div id="map"></div><div id="panel"></div></div>
<script src="data.js"></script>
<script>
const D = window.BSGX, P = D.products, byId = Object.fromEntries(P.map(p => [p.id, p]));
let current = null, probe = null, ve = "auto";
const panel = document.getElementById("panel");

const map = new maplibregl.Map({
  container: "map",
  style: { version: 8, sources: { osm: { type: "raster", tileSize: 256,
      tiles: ["https://tile.openstreetmap.org/{z}/{x}/{y}.png"],
      attribution: "© OpenStreetMap contributors" } },
    layers: [{ id: "osm", type: "raster", source: "osm" }] },
});
map.addControl(new maplibregl.NavigationControl(), "top-right");
const features = { type: "FeatureCollection", features: P.map(p => ({ type: "Feature", geometry: p.line,
  properties: { id: p.id, status: p.qa.status } })) };
map.on("load", () => {
  map.addSource("sections", { type: "geojson", data: features });
  map.addLayer({ id: "sections-halo", type: "line", source: "sections",
    paint: { "line-color": "#fff", "line-width": 6, "line-opacity": 0.8 } });
  map.addLayer({ id: "sections", type: "line", source: "sections",
    paint: { "line-color": ["match", ["get", "status"], "qa_pass", "#2f855a", "#c27c0e"], "line-width": 3 } });
  map.addSource("sel", { type: "geojson", data: { type: "FeatureCollection", features: [] } });
  map.addLayer({ id: "sel", type: "line", source: "sel", paint: { "line-color": "#b4412f", "line-width": 5 } });
  map.addSource("probe", { type: "geojson", data: { type: "FeatureCollection", features: [] } });
  map.addLayer({ id: "probe", type: "circle", source: "probe",
    paint: { "circle-radius": 6, "circle-color": "#b4412f", "circle-stroke-color": "#fff", "circle-stroke-width": 2 } });
  const b = new maplibregl.LngLatBounds();
  P.forEach(p => p.line.coordinates.forEach(c => b.extend(c)));
  if (P.length) map.fitBounds(b, { padding: 40, duration: 0 });
  map.on("mouseenter", "sections", () => map.getCanvas().style.cursor = "pointer");
  map.on("mouseleave", "sections", () => map.getCanvas().style.cursor = "");
});
map.on("click", e => {
  const hit = map.queryRenderedFeatures(e.point, { layers: ["sections"] })[0];
  probe = { lon: e.lngLat.lng, lat: e.lngLat.lat };
  map.getSource("probe").setData({ type: "Feature", geometry: { type: "Point", coordinates: [probe.lon, probe.lat] } });
  const near = nearQuery(probe.lat, probe.lon, 3000);
  if (hit) select(hit.properties.id, near); else if (near.length) select(near[0].id, near); else showList(near);
});

// The API's "near" query, in the browser: local metric projection, point-to-line.
function nearQuery(lat, lon, radius) {
  const kx = 111320 * Math.cos(lat * Math.PI / 180), ky = 110540, out = [];
  for (const p of P) {
    const xy = p.line.coordinates.map(([x, y]) => [(x - lon) * kx, (y - lat) * ky]);
    let best = { d: Infinity, along: 0 }, run = 0, total = 0;
    for (let i = 1; i < xy.length; i++) total += Math.hypot(xy[i][0] - xy[i-1][0], xy[i][1] - xy[i-1][1]);
    for (let i = 1; i < xy.length; i++) {
      const [ax, ay] = xy[i-1], [bx, by] = xy[i], vx = bx - ax, vy = by - ay, L = Math.hypot(vx, vy);
      const t = Math.max(0, Math.min(1, -(ax * vx + ay * vy) / (L * L)));
      const d = Math.hypot(ax + t * vx, ay + t * vy);
      if (d < best.d) best = { d, along: run + t * L };
      run += L;
    }
    if (best.d <= radius) out.push({ id: p.id, distance_m: best.d, along_m: best.along / total * p.length_m });
  }
  return out.sort((a, b) => a.distance_m - b.distance_m);
}

function columnAt(p, d) {
  const out = [];
  for (const poly of p.polygons) {
    const r = poly.ring, zs = [];
    for (let i = 1; i < r.length; i++) {
      const [x1, z1] = r[i-1], [x2, z2] = r[i];
      if ((x1 <= d && x2 > d) || (x2 <= d && x1 > d)) zs.push(z1 + (d - x1) / (x2 - x1) * (z2 - z1));
    }
    zs.sort((a, b) => b - a);
    for (let i = 0; i + 1 < zs.length; i += 2) out.push({ unit: poly.unit, top: zs[i], bottom: zs[i+1] });
  }
  return out.sort((a, b) => b.top - a.top);
}

function showList(near) {
  panel.innerHTML = `<h1>${P.length} cross sections</h1>
    <p class="muted small">Green passed the 3DEP ground check; amber needs review. Click a line, or anywhere
    on the map to see what's beneath it.</p>` +
    (near && probe ? `<p class="small">Nothing within 3 km of that point.</p>` : "") +
    `<div class="list">${P.map(p => `<button data-id="${p.id}"><span class="chip ${p.qa.status}">${p.qa.status.replace("qa_","")}</span>
      ${p.title}<br><span class="muted small">${p.source.year} · 1:${p.source.scale.toLocaleString()} ·
      ${(p.length_m/1000).toFixed(1)} km</span></button>`).join("")}</div>`;
  panel.querySelectorAll("button[data-id]").forEach(b => b.onclick = () => { probe = null; select(b.dataset.id, []); });
}

function select(id, near) {
  current = byId[id];
  map.getSource("sel").setData({ type: "Feature", geometry: current.line });
  const b = new maplibregl.LngLatBounds();
  current.line.coordinates.forEach(c => b.extend(c));
  map.fitBounds(b, { padding: 60, maxZoom: 13, duration: 400 });
  const hit = (near || []).find(n => n.id === id);
  render(hit, near || []);
}

function render(hit, near) {
  const p = current, q = p.qa;
  const others = near.filter(n => n.id !== p.id);
  panel.innerHTML = `<button class="small" id="back" style="background:none;border:0;color:inherit;cursor:pointer;padding:0">← all sections</button>
    <h1>${p.title}</h1>
    <div class="small muted"><span class="chip ${q.status}">${q.status.replace("qa_","")}</span>
      r ${q.corr} · RMSE ${Math.round(q.rmse_m)} m · offset ${q.offset_m} m · ${(p.length_m/1000).toFixed(1)} km · line by ${q.trace_method}</div>
    ${q.reasons.length ? `<div class="small muted">${q.reasons.join("; ")}</div>` : ""}
    <div class="ve small" style="margin:10px 0 4px">Vertical scale:
      ${["auto", 1, 2, 5].map(v => `<button data-ve="${v}" class="${String(ve) === String(v) ? "on" : ""}">${v === "auto" ? "auto" : v + "×"}</button>`).join("")}</div>
    <div id="sec"></div>
    <div class="small muted">Black: 3DEP ground today. Red dashed: land surface as drawn on the map.</div>
    ${hit ? column(p, hit) : `<p class="small muted">Click the map near this line to see what's beneath a point.</p>`}
    ${unitList(p)}
    ${others.length ? `<h2>Also nearby</h2><div class="list">${others.map(n => `<button data-id="${n.id}">${byId[n.id].title}
      <span class="muted small">· ${(n.distance_m/1000).toFixed(1)} km away</span></button>`).join("")}</div>` : ""}
    <h2>Source</h2><div class="small">${p.source.credit}<br><a href="${p.source.url}">${p.source.url}</a><br>
      License: ${p.source.license}${p.source.license_verified ? "" : " (not yet verified; not for distribution)"}</div>`;
  panel.querySelector("#back").onclick = () => { current = null; map.getSource("sel").setData({type:"FeatureCollection",features:[]}); showList(); };
  panel.querySelectorAll(".ve button").forEach(b => b.onclick = () => { ve = b.dataset.ve; render(hit, near); });
  panel.querySelectorAll(".list button[data-id]").forEach(b => b.onclick = () => select(b.dataset.id, near));
  drawSection(document.getElementById("sec"), p, hit);
}

function column(p, hit) {
  const units = Object.fromEntries(p.units.map(u => [u.id, u]));
  const surf = interp(p.surface, hit.along_m), col = columnAt(p, hit.along_m);
  return `<h2>Beneath the marked point</h2>
    <div class="small muted">${Math.round(hit.distance_m)} m from the line, ${(hit.along_m/1000).toFixed(2)} km along it;
      surface ${Math.round(surf)} m (${Math.round(surf / 0.3048)} ft)</div>` +
    (col.length ? `<table>${col.map(c => `<tr><td><span class="swatch" style="background:${units[c.unit].fill}"></span>${units[c.unit].name || units[c.unit].symbol || "unnamed unit"}
      <span class="muted">${units[c.unit].age || ""}</span></td>
      <td>${Math.round(c.top)}–${Math.round(c.bottom)} m</td><td>${Math.round(c.top - c.bottom)} m thick</td></tr>`).join("")}</table>`
      : `<p class="small muted">This section was read from a scan; unit polygons aren't extracted yet.</p>`);
}

function unitList(p) {
  const named = p.units.filter(u => u.name || u.symbol);
  if (!named.length) return "";
  const ma = u => u.age_ma ? ` · ${fmtMa(u.age_ma.base)}–${fmtMa(u.age_ma.top)}` : "";
  return `<h2>Units in this section</h2>` + named.map(u => `<details class="small"><summary>
      <span class="swatch" style="background:${u.fill}"></span><b>${u.symbol || ""}</b> ${u.name || "not described on the plate"}
      <span class="muted">${u.age || ""}${ma(u)}</span></summary>
      <div class="muted" style="margin:4px 0 8px 18px">${u.description || "No description on the plate."}
      ${u.macrostrat ? `<br>Macrostrat: <a href="https://macrostrat.org/lex/strat-names/${u.macrostrat.strat_name_ids[0]}">${u.macrostrat.strat_name_long}</a>` : ""}
      ${u.geolex ? `<br>Geolex: <a href="${u.geolex.url}">${u.geolex.name}</a>` : ""}</div></details>`).join("");
}

function fmtMa(v) { return v >= 1 ? `${Math.round(v)} Ma` : v > 0.001 ? `${Math.round(v * 1000)} ka` : "today"; }

function interp(pts, d) {
  for (let i = 1; i < pts.length; i++) if (pts[i][0] >= d) {
    const [x1, z1] = pts[i-1], [x2, z2] = pts[i]; return z1 + (d - x1) / (x2 - x1 || 1) * (z2 - z1); }
  return pts[pts.length - 1][1];
}

function drawSection(el, p, hit) {
  const W = Math.max(320, el.clientWidth || 520), ml = 44, mr = 10, mt = 8, mb = 22;
  const zs = p.surface.map(s => s[1]).concat(p.ground.map(g => g[1]));
  let zTop = Math.max(...zs), zBot = Math.min(...zs);
  if (p.image) { zTop = Math.max(zTop, p.image.extent.z_top); zBot = Math.min(zBot, p.image.extent.z_bottom); }
  p.polygons.forEach(pl => pl.ring.forEach(r => { zBot = Math.min(zBot, r[1]); }));
  const sx = (W - ml - mr) / p.length_m;
  const exag = ve === "auto" ? Math.max(1, Math.round(180 / ((zTop - zBot) * sx))) : Number(ve);
  const H = Math.min(900, (zTop - zBot) * sx * exag) + mt + mb;
  const X = d => ml + d * sx, Z = z => mt + (zTop - z) * sx * exag;
  let s = `<svg width="${W}" height="${H}" viewBox="0 0 ${W} ${H}">`;
  if (p.image) { const e = p.image.extent;
    s += `<image href="${p.image.href}" x="${X(e.d0)}" y="${Z(e.z_top)}" width="${X(e.d1) - X(e.d0)}"
            height="${Z(e.z_bottom) - Z(e.z_top)}" preserveAspectRatio="none" opacity="${p.polygons.length ? 0.35 : 0.9}"/>`; }
  const units = Object.fromEntries(p.units.map(u => [u.id, u]));
  p.polygons.forEach(pl => s += `<polygon points="${pl.ring.map(r => X(r[0]) + "," + Z(r[1])).join(" ")}"
      fill="${units[pl.unit].fill}" stroke="#555" stroke-width="0.3"/>`);
  const path = pts => pts.map((q, i) => (i ? "L" : "M") + X(q[0]).toFixed(1) + "," + Z(q[1]).toFixed(1)).join("");
  (p.contacts_and_faults || []).filter(l => l.fault).forEach(l => {
    s += `<path d="${path(l.coords)}" fill="none" stroke="#7a1f12" stroke-width="2.2"
            ${l.LineStyle && l.LineStyle !== "solid" ? 'stroke-dasharray="5 3"' : ""}><title>${l.FaultName || l.Type}${l.ExistenceConfidence === "questionable" ? " (queried)" : ""} · ${l.TypeAssignment}</title></path>`;
    if (l.FaultName) { const q = l.coords.reduce((a, b) => (b[1] > a[1] ? b : a));
      s += `<text x="${X(q[0]) + 3}" y="${Z(q[1]) - 3}" style="fill:#7a1f12">${l.FaultName}</text>`; }
  });
  s += `<path d="${path(p.ground)}" fill="none" stroke="currentColor" stroke-width="1.4" style="color:var(--ink)"/>`;
  s += `<path d="${path(p.surface)}" fill="none" stroke="#d62728" stroke-width="1" stroke-dasharray="4 3"/>`;
  const step = niceStep(zTop - zBot);
  for (let z = Math.ceil(zBot / step) * step; z <= zTop; z += step)
    s += `<line x1="${ml - 4}" x2="${ml}" y1="${Z(z)}" y2="${Z(z)}" stroke="#999"/><text x="${ml - 6}" y="${Z(z) + 3}" text-anchor="end">${z} m</text>`;
  const kstep = niceStep(p.length_m / 1000) || 1;
  for (let k = 0; k <= p.length_m / 1000; k += kstep)
    s += `<text x="${X(k * 1000)}" y="${H - 6}" text-anchor="middle">${k} km</text>`;
  s += `<text x="${ml}" y="${mt + 10}">${p.label}</text><text x="${W - mr}" y="${mt + 10}" text-anchor="end">${p.label}′</text>`;
  if (hit) s += `<line x1="${X(hit.along_m)}" x2="${X(hit.along_m)}" y1="${mt}" y2="${H - mb}" stroke="#b4412f" stroke-width="1.5"/>`;
  s += `<text x="${W - mr}" y="${H - 6}" text-anchor="end">${exag}× vertical</text></svg>`;
  el.innerHTML = s;
}

function niceStep(range) {
  const raw = range / 5, mag = Math.pow(10, Math.floor(Math.log10(raw || 1)));
  return [1, 2, 5, 10].map(m => m * mag).find(v => v >= raw) || mag;
}
showList();
</script>
</body>
</html>
"""


def write_viewer(out: Path, manifest: dict) -> Path:
    products = manifest.pop("products")
    (out / "data.js").write_text("window.BSGX = " + json.dumps(
        {"manifest": manifest, "products": products}, separators=(",", ":")) + ";\n")
    (out / "index.html").write_text(HTML)
    return out / "index.html"
