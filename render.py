#!/usr/bin/env python3
"""Turns the SVGs made by generate.py into what GitHub shows: scene.gif (animated) + PNG cards.

Needs: Google Chrome (preinstalled on GitHub's ubuntu runners), `pip install playwright`, and ffmpeg.
Env: SRC_DIR (default build), OUT_DIR (default assets), CHROME_PATH (optional path to chrome binary)
"""
import os, re, subprocess, shutil, tempfile
from playwright.sync_api import sync_playwright

SRC = os.environ.get("SRC_DIR", "build")
OUT = os.environ.get("OUT_DIR", "assets")
CHROME = os.environ.get("CHROME_PATH")
LOOP_SECONDS, FPS = 12, 10
os.makedirs(OUT, exist_ok=True)


def size_of(svg_path):
    s = open(svg_path, encoding="utf-8").read(2000)
    return int(re.search(r'width="(\d+)"', s).group(1)), int(re.search(r'height="(\d+)"', s).group(1))


def main():
    with sync_playwright() as p:
        kw = {"executable_path": CHROME} if CHROME else {"channel": "chrome"}
        browser = p.chromium.launch(args=["--no-sandbox"], **kw)

        # static cards -> PNG (2x for crisp text)
        for name in ("top-repos", "garden-beds", "growing-season"):
            path = os.path.abspath(f"{SRC}/{name}.svg")
            w, h = size_of(path)
            pg = browser.new_page(viewport={"width": w, "height": h}, device_scale_factor=2)
            pg.goto("file://" + path)
            pg.screenshot(path=f"{OUT}/{name}.png", omit_background=True)
            pg.close()

        # animated scene -> frames -> GIF
        path = os.path.abspath(f"{SRC}/scene.svg")
        w, h = size_of(path)
        pg = browser.new_page(viewport={"width": w, "height": h}, device_scale_factor=1)
        pg.goto("file://" + path)
        tmp = tempfile.mkdtemp()
        n = LOOP_SECONDS * FPS
        for i in range(n):
            pg.evaluate("t => { const s = document.documentElement; s.pauseAnimations(); s.setCurrentTime(t); }", i / FPS)
            pg.screenshot(path=f"{tmp}/f_{i:03d}.png")
        pg.close()
        browser.close()

    vf = ("split[a][b];[a]palettegen=max_colors=160:stats_mode=full[p];"
          "[b][p]paletteuse=dither=bayer:bayer_scale=4:diff_mode=rectangle")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", f"{tmp}/f_%03d.png",
                    "-vf", vf, "-loop", "0", f"{OUT}/scene.gif"], check=True)
    shutil.rmtree(tmp, ignore_errors=True)
    print("wrote scene.gif, top-repos.png, garden-beds.png, growing-season.png")


if __name__ == "__main__":
    main()
