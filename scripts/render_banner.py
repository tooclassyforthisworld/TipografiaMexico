#!/usr/bin/env python3
"""Render documentation/banner/banner.html to documentation/banner.png (needs playwright + chromium).
Usage: render_banner.py [OUT_PNG]"""
import sys, pathlib
from playwright.sync_api import sync_playwright

root = pathlib.Path(__file__).resolve().parent.parent
out = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else root / "documentation" / "banner.png"
with sync_playwright() as p:
    b = p.chromium.launch()
    page = b.new_page(viewport={"width": 1600, "height": 880}, device_scale_factor=2)
    page.goto((root / "documentation" / "banner" / "banner.html").as_uri())
    page.wait_for_selector("body[data-ready='1']")
    page.evaluate("document.fonts.ready")
    page.wait_for_timeout(300)
    page.screenshot(path=str(out), clip={"x": 0, "y": 0, "width": 1600, "height": 880})
    b.close()
print("wrote", out)
