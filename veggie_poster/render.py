"""HTML 模板渲染与 Playwright 截图。"""
from __future__ import annotations

import os
import sys
from pathlib import Path

from jinja2 import Environment, FileSystemLoader
from playwright.sync_api import sync_playwright

from .config import PROJECT_ROOT
from .extract import Poster, fmt_weight

def _bundle_root() -> Path:
    """模板/静态资源目录。打包后位于 _MEIPASS（只读内嵌），开发态位于源码目录。"""
    if getattr(sys, "frozen", False):
        return Path(getattr(sys, "_MEIPASS"))
    return Path(__file__).resolve().parent


TEMPLATES_DIR = _bundle_root() / "templates"
STATIC_DIR = _bundle_root() / "static"


def _file_url(path: Path) -> str:
    return path.resolve().as_uri()


def _resolve_asset(rel: str | None) -> str | None:
    if not rel:
        return None
    path = PROJECT_ROOT / rel
    return _file_url(path) if path.exists() else None


def prepare(poster: Poster, cfg: dict) -> dict:
    """把海报模型整理成模板需要的字典。"""
    sections = []
    for sec in poster.sections:
        sections.append(
            {
                "title": sec.title,
                "title_en": sec.title_en,
                "shipping_point": sec.shipping_point,
                "delivery_time": sec.delivery_time,
                "arrive_rows": [
                    {"label": label, "weekday": weekday, "dates": dates}
                    for label, weekday, dates in sec.arrive_rows
                ],
                "rows": [
                    {
                        "multi": len(row) > 1,
                        "packages": [
                            {
                                "title": p.title,
                                "subtitle": p.subtitle,
                                "dishes": [
                                    {
                                        "name": i.name + ("（赠送）" if i.gift else ""),
                                        "weight": fmt_weight(i.weight),
                                    }
                                    for i in p.items
                                ],
                                "total": fmt_weight(p.total),
                            }
                            for p in row
                        ],
                    }
                    for row in sec.rows
                ],
                "note": sec.note,
                "hero_bg": sec.hero_bg,
            }
        )
    assets = cfg.get("assets") or {}
    return {
        "sections": sections,
        "hills_url": _resolve_asset(assets.get("banner_hills")),
        "logo_url": _resolve_asset(assets.get("logo_footer")),
        "css_url": _file_url(STATIC_DIR / "poster.css"),
        "footer_bg": poster.hero_bg,
    }


def render_html(poster: Poster, cfg: dict) -> str:
    env = Environment(loader=FileSystemLoader(TEMPLATES_DIR), autoescape=True)
    return env.get_template("poster.html").render(**prepare(poster, cfg))


def _configure_browsers_path() -> None:
    """打包后，让 Playwright 使用 exe 旁捆绑的无头浏览器目录。"""
    if getattr(sys, "frozen", False):
        os.environ["PLAYWRIGHT_BROWSERS_PATH"] = str(Path(sys.executable).resolve().parent / "ms-playwright")


def render_png(html_path: Path, png_path: Path, width: int, scale: int) -> None:
    _configure_browsers_path()
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page(viewport={"width": width, "height": 800}, device_scale_factor=scale)
        page.goto(html_path.resolve().as_uri())
        page.wait_for_load_state("networkidle")
        page.evaluate("document.fonts.ready")
        page.wait_for_timeout(300)
        page.locator("#poster").screenshot(path=str(png_path))
        browser.close()
