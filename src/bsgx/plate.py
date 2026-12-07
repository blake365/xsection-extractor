"""Find the map plate(s) inside a publication PDF and say what kind of PDF they are."""

import pymupdf

from .pdfgeom import PT_PER_IN
from .pdfgeom import drawings as page_drawings

# Anything at least tabloid-size on its long side is a plate, not a booklet page.
PLATE_MIN_LONG_SIDE_IN = 17.0


def plate_pages(doc: pymupdf.Document) -> list[int]:
    big = [
        p.number for p in doc
        if max(p.rect.width, p.rect.height) / PT_PER_IN >= PLATE_MIN_LONG_SIDE_IN
    ]
    if big:
        return big
    # Fall back to the page with the most vector content.
    return [max(doc, key=lambda p: len(page_drawings(p))).number]


def profile(page: pymupdf.Page) -> dict:
    """How the plate was made: born-digital vector, scanned raster, or a mix.

    Born-digital plates carry a text layer and vector polygons, so sections can be
    read straight from PDF geometry. Scans need the computer-vision path instead.
    """
    area = page.rect.width * page.rect.height
    text_chars = len(page.get_text("text"))
    n_drawings = len(page_drawings(page))
    images = page.get_image_info()
    image_cover = sum(
        max(0.0, (pymupdf.Rect(i["bbox"]) & page.rect).width) *
        max(0.0, (pymupdf.Rect(i["bbox"]) & page.rect).height)
        for i in images
    ) / area
    if text_chars >= 1000 and n_drawings >= 1000:
        kind = "vector"
    elif image_cover >= 0.5 and text_chars < 300:
        kind = "raster"
    else:
        kind = "mixed"
    # Invisible text (render mode 3) over a scan is the publisher's OCR layer.
    trace = page.get_texttrace() if text_chars else []
    invisible = sum(1 for t in trace if t.get("type") == 3) / len(trace) if trace else 0.0
    return {
        "page": page.number,
        "text_layer": "none" if not text_chars else ("ocr" if invisible >= 0.9 else "native"),
        "size_in": [round(page.rect.width / PT_PER_IN, 2), round(page.rect.height / PT_PER_IN, 2)],
        "text_chars": text_chars,
        "drawings": n_drawings,
        "images": len(images),
        "image_cover": round(image_cover, 3),
        "kind": kind,
    }
