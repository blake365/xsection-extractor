"""Styles for QGIS, kept in a map's GeoPackage (SPEC §5.6): its sections open
in the map's own colors, each unit with its symbol, faults heavier than
contacts. QGIS reads them from the table `layer_styles` (`gpkg.styles`);
other software leaves them alone."""

from xml.etree import ElementTree as ET

VERSION = "3.34.0"      # of QGIS whose way of writing this is; later ones read it
WHITE, BLACK = "255,255,255", "0,0,0"
# what each type of line looks like: (color, width in mm); faults are FAULT
LINES = {"topographic profile": ("40,40,40", 0.4), "cross section boundary": ("140,140,140", 0.15),
         "contact": (BLACK, 0.18), "contact or fault, not distinguished": ("80,80,80", 0.18)}
FAULT = (BLACK, 0.6)
# The first of these a machine has is used. It has to have one: QGIS 3 counts a font's weight to 99 and QGIS 4 to 900, so that a
# number for the one is wrong in the other, and only a font that is there has its "Regular" looked up (QGIS 4 draws 50 hair-thin).
FONTS = ("Arial", "Liberation Sans", "DejaVu Sans", "Open Sans", "Noto Sans")
AS_PRINTED = """CASE WHEN "LineStyle" = 'dashed' THEN 'dash' WHEN "LineStyle" = 'dotted' THEN 'dot' ELSE 'solid' END"""


def _options(parent: ET.Element, values: dict) -> None:
    top = ET.SubElement(parent, "Option", type="Map")
    for name, v in values.items():
        ET.SubElement(top, "Option", name=name, type="QString", value=str(v))


def _by_field(parent: ET.Element, tag: str, name: str, expression: str) -> None:
    """A property set by an expression in place of one value."""
    top = ET.SubElement(ET.SubElement(parent, tag), "Option", type="Map")
    ET.SubElement(top, "Option", name="name", type="QString", value="")
    one = ET.SubElement(ET.SubElement(top, "Option", name="properties", type="Map"), "Option", name=name, type="Map")
    ET.SubElement(one, "Option", name="active", type="bool", value="true")
    ET.SubElement(one, "Option", name="expression", type="QString", value=expression)
    ET.SubElement(one, "Option", name="type", type="int", value="3")
    ET.SubElement(top, "Option", name="type", type="QString", value="collection")


def _symbol(parent: ET.Element, name: str, kind: str) -> ET.Element:
    return ET.SubElement(parent, "symbol", name=name, type=kind, alpha="1", clip_to_extent="1", force_rhr="0")


def _line(symbol: ET.Element, rgb: str, width: float, printed: bool = False) -> None:
    layer = ET.SubElement(symbol, "layer", {"class": "SimpleLine", "enabled": "1", "locked": "0", "pass": "0"})
    _options(layer, {"line_color": f"{rgb},255", "line_width": width, "line_width_unit": "MM", "line_style": "solid",
                     "capstyle": "flat" if printed else "round", "joinstyle": "round"})
    if printed:
        _by_field(layer, "data_defined_properties", "outlineStyle", AS_PRINTED)


def _fill(symbol: ET.Element, rgb: str) -> None:
    # edged in its own color, or the paper shows between polygons that meet
    layer = ET.SubElement(symbol, "layer", {"class": "SimpleFill", "enabled": "1", "locked": "0", "pass": "0"})
    _options(layer, {"color": f"{rgb},255", "style": "solid", "outline_color": f"{rgb},255", "outline_style": "solid",
                     "outline_width": 0.1, "outline_width_unit": "MM", "joinstyle": "round"})


def _labels(top: ET.Element, field: str, size: float, placement: int) -> None:
    settings = ET.SubElement(ET.SubElement(top, "labeling", type="simple"), "settings", calloutType="simple")
    text = ET.SubElement(settings, "text-style", fieldName=field, isExpression="0", fontFamily=FONTS[0],
                         namedStyle="Regular", fontWeight="50", fontSize=str(size), fontSizeUnit="Point",
                         textColor=f"{BLACK},255", textOpacity="1", multilineHeight="1")
    others = ET.SubElement(text, "families")
    for name in FONTS[1:]:
        ET.SubElement(others, "family", name=name)
    ET.SubElement(text, "text-buffer", bufferDraw="1", bufferSize="0.7", bufferSizeUnits="MM", bufferColor=f"{WHITE},255",
                  bufferOpacity="0.8")
    ET.SubElement(settings, "placement", placement=str(placement), placementFlags="2", priority="5", dist="1", distUnits="MM")
    ET.SubElement(settings, "rendering", scaleVisibility="0", obstacle="1", drawLabels="1", limitNumLabels="0")


def _top(labeled: bool) -> ET.Element:
    return ET.Element("qgis", version=VERSION, styleCategories="Symbology|Labeling", labelsEnabled="1" if labeled else "0")


def _categories(top: ET.Element, field: str, rows: list[tuple[str, str]]) -> ET.Element:
    """A renderer by a field's values, (value, what the legend calls it), and where its symbols go."""
    renderer = ET.SubElement(top, "renderer-v2", type="categorizedSymbol", attr=field, enableorderby="0", forceraster="0",
                             symbollevels="0", referencescale="-1")
    cats = ET.SubElement(renderer, "categories")
    for k, (value, label) in enumerate(rows):
        ET.SubElement(cats, "category", symbol=str(k), value=value, label=label, render="true", type="string")
    return ET.SubElement(renderer, "symbols")


def _written(top: ET.Element) -> str:
    return "<!DOCTYPE qgis PUBLIC 'http://mrcc.com/qgis.dtd' 'SYSTEM'>\n" + ET.tostring(top, encoding="unicode")


def units(rows: list[tuple[str, str, str]]) -> str:
    """Unit polygons in the map's colors: (MapUnit, what the legend calls it, 'rrr,ggg,bbb')."""
    top = _top(True)
    symbols = _categories(top, "MapUnit", [r[:2] for r in rows])
    for k, (_, _, rgb) in enumerate(rows):
        _fill(_symbol(symbols, str(k), "fill"), ",".join(str(int(v)) for v in rgb.split(",")))
    _labels(top, "Label", 8, 4)
    return _written(top)


def lines(types: list[str], faults: set[str]) -> str:
    """Contacts and faults by `Type`, a fault solid, dashed or dotted as printed."""
    rows = sorted(types, key=lambda t: (t not in faults, t))
    top = _top(False)
    symbols = _categories(top, "Type", [(t, t) for t in rows])
    for k, t in enumerate(rows):
        rgb, width = FAULT if t in faults else LINES.get(t, LINES["contact"])
        _line(_symbol(symbols, str(k), "line"), rgb, width, printed=t in faults)
    return _written(top)


def section_lines() -> str:
    """Section lines on the map: black on white, so that they show on any base map, with their letters."""
    top = _top(True)
    renderer = ET.SubElement(top, "renderer-v2", type="singleSymbol", enableorderby="0", forceraster="0", symbollevels="0",
                             referencescale="-1")
    symbol = _symbol(ET.SubElement(renderer, "symbols"), "0", "line")
    _line(symbol, WHITE, 1.4)
    _line(symbol, BLACK, 0.6)
    _labels(top, "Label", 9, 2)
    return _written(top)
