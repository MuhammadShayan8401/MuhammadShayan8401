#!/usr/bin/env python3
"""Turns the SVGs/HTML made by generate.py into what GitHub shows:
   scene.gif, garden-beds.gif, growing-season.gif (animated, corners kept transparent) + top-repos.png

Needs: Google Chrome (preinstalled on GitHub's ubuntu runners), `pip install playwright`, and ffmpeg.
Env: SRC_DIR (default build), OUT_DIR (default assets), CHROME_PATH (optional path to chrome binary),
     CARD_SCALE (default 1, pixel density of the two card GIFs; 1.5 is sharper but ~2x bigger)

Loop lengths must match generate.py: every scene animation divides 16 s, every card animation divides 4 s.
"""
import os, re, subprocess, shutil, tempfile
from playwright.sync_api import sync_playwright

SRC = os.environ.get("SRC_DIR", "build")
OUT = os.environ.get("OUT_DIR", "assets")
CHROME = os.environ.get("CHROME_PATH")
CARD_SCALE = float(os.environ.get("CARD_SCALE", "1"))
os.makedirs(OUT, exist_ok=True)

# Every image is output at the SAME width so they all shrink by the same factor on small screens.
TARGET_W = 880
# name -> (pixel scale, loop seconds, fps, palette colours, dither); scale None = fit TARGET_W * CARD_SCALE
SETTINGS = {
    "scene":          (None,       16, 8,  128, "dither=bayer:bayer_scale=5"),
    "garden-beds":    (CARD_SCALE, 4,  12, 128, "dither=none"),
    "growing-season": (CARD_SCALE, 4,  12, 128, "dither=none"),
}


def size_of(svg_path):
    s = open(svg_path, encoding="utf-8").read(2000)
    return int(re.search(r'width="(\d+)"', s).group(1)), int(re.search(r'height="(\d+)"', s).group(1))


def animated_gif(browser, name):
    scale, loop, fps, colors, dither = SETTINGS[name]
    path = os.path.abspath(f"{SRC}/{name}.svg")
    w, h = size_of(path)
    if scale is None:
        scale = TARGET_W / w
    pg = browser.new_page(viewport={"width": w, "height": h}, device_scale_factor=scale)
    pg.goto("file://" + path)
    tmp = tempfile.mkdtemp()
    for i in range(int(loop * fps)):
        pg.evaluate("t => { const s = document.documentElement; s.pauseAnimations(); s.setCurrentTime(t); }", i / fps)
        pg.screenshot(path=f"{tmp}/f_{i:03d}.png", omit_background=True)  # transparent outside the rounded corners
    pg.close()
    vf = (f"split[a][b];[a]palettegen=max_colors={colors}:reserve_transparent=1:stats_mode=diff[p];"
          f"[b][p]paletteuse=alpha_threshold=128:{dither}:diff_mode=rectangle")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(fps), "-i", f"{tmp}/f_%03d.png",
                    "-vf", vf, "-loop", "0", f"{OUT}/{name}.gif"], check=True)
    shutil.rmtree(tmp, ignore_errors=True)


def main():
    with sync_playwright() as p:
        kw = {"executable_path": CHROME} if CHROME else {"channel": "chrome"}
        browser = p.chromium.launch(args=["--no-sandbox"], **kw)

        # repo list: the HTML card is screenshotted to a PNG with transparent rounded corners
        path = os.path.abspath(f"{SRC}/top-repos.html")
        pg = browser.new_page(viewport={"width": 1008, "height": 900}, device_scale_factor=2 * TARGET_W / 1008)
        pg.goto("file://" + path)
        pg.add_style_tag(content="html,body{background:transparent!important;padding:0!important}")
        pg.wait_for_selector("#card .row")
        pg.locator("#card").screenshot(path=f"{OUT}/top-repos.png", omit_background=True)
        pg.close()

        for name in SETTINGS:
            animated_gif(browser, name)
        browser.close()
    print("wrote scene.gif, garden-beds.gif, growing-season.gif, top-repos.png")


if __name__ == "__main__":
    main()
