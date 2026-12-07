"""Stage 9: check the finished PDF is printable as ONE double-sided A4 sheet."""

from __future__ import annotations

from pathlib import Path

A4_PT = (595.28, 841.89)


def validate_pdf(pdf: Path, margin_mm: float, preview_dir: Path | None = None) -> list[str]:
    from pypdf import PdfReader
    import pypdfium2 as pdfium

    problems: list[str] = []
    reader = PdfReader(str(pdf))
    if len(reader.pages) != 2:
        problems.append(f"PDF has {len(reader.pages)} pages; it must have exactly 2.")
    for i, page in enumerate(reader.pages, 1):
        w, h = float(page.mediabox.width), float(page.mediabox.height)
        if abs(w - A4_PT[0]) > 2 or abs(h - A4_PT[1]) > 2:
            problems.append(f"Page {i} is {w:.0f}x{h:.0f} pt, not A4 portrait (595x842).")

    text = "".join(p.extract_text() or "" for p in reader.pages)
    if not any("؀" <= ch <= "ۿ" for ch in text):
        problems.append("No Arabic/Urdu text found in the PDF (fonts may have failed).")

    # Render each page and make sure nothing is printed inside the outer safe band.
    doc = pdfium.PdfDocument(str(pdf))
    band_mm = max(3.0, margin_mm - 6)   # the folio line sits ~4.5 mm from the edge
    for i in range(len(doc)):
        img = doc[i].render(scale=100 / 72).to_pil().convert("L")
        if preview_dir:
            preview_dir.mkdir(parents=True, exist_ok=True)
            img.save(preview_dir / f"page-{i + 1}.png")
        W, H = img.size
        band = int(band_mm / 25.4 * 100)
        px = img.load()
        dark = 0
        for x in range(W):
            for y in list(range(band)) + list(range(H - band, H)):
                if px[x, y] < 140:
                    dark += 1
        for y in range(H):
            for x in list(range(band)) + list(range(W - band, W)):
                if px[x, y] < 140:
                    dark += 1
        if dark > 20:
            problems.append(f"Page {i + 1}: {dark} dark pixels within {band_mm:.0f} mm of the paper edge (may be clipped by printers).")
    return problems
