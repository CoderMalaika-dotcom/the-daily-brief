"""Stages 8 and 9: fill the HTML template, make it fit exactly two A4 pages,
and print it to PDF with a headless Chromium browser (Playwright).

How "fit" works: every section that can overflow is marked data-fit. After the
page is laid out in the browser we measure each one. If anything spills over,
we shorten summaries, then drop the least important story, then (last resort)
reduce the font a little, never below min_font_size_pt. Then we try again.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import urlparse

from jinja2 import Environment, FileSystemLoader, select_autoescape

from .news import shorten

TEMPLATES = Path(__file__).parent / "templates"

MEASURE_JS = """
() => {
  const out = [];
  const TOL = 2;  // pixels; ignore sub-pixel rounding
  document.querySelectorAll('[data-fit]').forEach(el => {
    const box = el.getBoundingClientRect();
    let over = el.scrollHeight > el.clientHeight + TOL;
    // In newspaper columns, overflowing content creates an extra column to the right.
    el.querySelectorAll(':scope > *, :scope > * > *').forEach(c => {
      const r = c.getBoundingClientRect();
      if (r.width === 0 && r.height === 0) return;
      if (r.right > box.right + TOL || r.bottom > box.bottom + TOL) over = true;
    });
    if (over) out.push(el.dataset.fit);
  });
  document.querySelectorAll('.page').forEach(pg => {
    const inner = pg.querySelector('.inner');
    if (inner.scrollHeight > inner.clientHeight + 1) out.push(pg.id);
  });
  return out;
}
"""


@dataclass
class Params:
    font_pt: float
    min_font_pt: float
    world_words: int = 85
    pk_words: int = 70
    tech_words: int = 75
    tech_mm: float = 62
    arabic_pt: float = 19
    urdu_pt: float = 10.5
    root_pt: float = 7.6
    root_cols: int = 3
    garden_full: bool = True
    log: list[str] = field(default_factory=list)


def short_url(url: str) -> str:
    u = urlparse(url)
    text = (u.netloc.removeprefix("www.") + u.path).rstrip("/")
    return text if len(text) <= 60 else text[:57] + "…"


def money(n) -> str:
    return f"{n:,}" if isinstance(n, int) else "n/a"


def make_env() -> Environment:
    env = Environment(loader=FileSystemLoader(TEMPLATES), autoescape=select_autoescape(["html"]))
    env.globals.update(shorten=shorten, short_url=short_url, money=money)
    return env


def render_html(ctx: dict, p: Params, fonts_dir: Path) -> str:
    env = make_env()
    css = env.get_template("style.css").render(a=ctx["cfg"]["appearance"], p=p, fonts=fonts_dir.resolve().as_uri())
    return env.get_template("newspaper.html").render(**ctx, p=p, css=css)


def adjust(p: Params, problems: list[str], ctx: dict) -> bool:
    """Make one change to reduce overflow. Returns False if nothing is left to try."""
    def drop(key: str, minimum: int) -> bool:
        if len(ctx[key]) > minimum:
            removed = ctx[key].pop()
            p.log.append(f"dropped {key} story: {removed.title[:50]}")
            return True
        return False

    if "quran" in problems or ("page1" in problems and ctx.get("verse") and p.arabic_pt > 16):
        if p.root_pt > 6.8:
            p.root_pt -= 0.3; p.urdu_pt -= 0.3; p.arabic_pt -= 0.5
            p.log.append("smaller Quran text"); return True
    if "world" in problems or "page1" in problems:
        if p.world_words > 45:
            p.world_words -= 10; p.log.append(f"world summaries → {p.world_words} words"); return True
        if drop("world", 2):
            return True
    if "pakistan" in problems or "page1" in problems:
        if p.pk_words > 40:
            p.pk_words -= 10; p.log.append(f"Pakistan summaries → {p.pk_words} words"); return True
        if drop("pakistan", 2):
            return True
    if "tech" in problems:
        if p.tech_words > 40:
            p.tech_words -= 10; p.log.append(f"tech summaries → {p.tech_words} words"); return True
        if drop("tech", 2):
            return True
    if "garden" in problems and p.garden_full:
        p.garden_full = False; p.log.append("shorter gardening section"); return True
    if p.font_pt - 0.25 >= p.min_font_pt:
        p.font_pt = round(p.font_pt - 0.25, 2); p.log.append(f"font → {p.font_pt}pt"); return True
    return False


def grow_tech(p: Params, ctx: dict) -> None:
    """Give the tech area a height that suits the number of stories."""
    p.tech_mm = 62 if len(ctx.get("tech", [])) >= 3 else 52


def launch_browser(pw):
    """Use Playwright's own Chromium; fall back to an installed Chrome/Edge."""
    try:
        return pw.chromium.launch()
    except Exception:
        for channel in ("chrome", "msedge"):
            try:
                return pw.chromium.launch(channel=channel)
            except Exception:
                continue
        raise RuntimeError("No browser found. Run: python -m playwright install chromium")


def build_pdf(ctx: dict, out_pdf: Path, fonts_dir: Path, appearance: dict, max_rounds: int = 40) -> Params:
    from playwright.sync_api import sync_playwright

    p = Params(font_pt=appearance["body_font_size_pt"], min_font_pt=appearance["min_font_size_pt"])
    grow_tech(p, ctx)
    html_path = out_pdf.with_suffix(".html")
    with sync_playwright() as pw:
        browser = launch_browser(pw)
        page = browser.new_page()
        page.emulate_media(media="print")
        for _ in range(max_rounds):
            html_path.write_text(render_html(ctx, p, fonts_dir), encoding="utf-8")
            page.goto(html_path.resolve().as_uri(), wait_until="load")
            page.evaluate("document.fonts.ready")
            problems = page.evaluate(MEASURE_JS)
            if not problems:
                break
            p.log.append(f"[overflow: {', '.join(problems)}]")
            if not adjust(p, problems, ctx):
                browser.close()
                raise RuntimeError(f"Content still overflows at the minimum font size: {problems}")
        else:
            browser.close()
            raise RuntimeError("Could not fit the content after many attempts.")
        page.pdf(path=str(out_pdf), prefer_css_page_size=True, print_background=True,
                 margin={"top": "0", "right": "0", "bottom": "0", "left": "0"})
        browser.close()
    return p
