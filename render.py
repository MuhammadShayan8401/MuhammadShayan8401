#!/usr/bin/env python3
"""Turns scene.svg (made by generate.py) into scene.gif, the animated picture GitHub shows (corners stay transparent).

Needs: Google Chrome (preinstalled on GitHub's ubuntu runners), `pip install playwright`, and ffmpeg.
Env: SRC_DIR (default build), OUT_DIR (default assets), CHROME_PATH (optional path to chrome binary),

Loop length must match generate.py: every scene animation divides 16 s.
"""
import os, re, subprocess, shutil, tempfile
from playwright.sync_api import sync_playwright

SRC = os.environ.get("SRC_DIR", "build")
OUT = os.environ.get("OUT_DIR", "assets")
CHROME = os.environ.get("CHROME_PATH")
os.makedirs(OUT, exist_ok=True)

# name -> (pixel scale, loop seconds, fps, palette colours, dither)
SETTINGS = {"scene": (1, 16, 8, 128, "dither=bayer:bayer_scale=5")}


def size_of(svg_path):
    s = open(svg_path, encoding="utf-8").read(2000)
    return int(re.search(r'width="(\d+)"', s).group(1)), int(re.search(r'height="(\d+)"', s).group(1))


def animated_gif(browser, name):
    scale, loop, fps, colors, dither = SETTINGS[name]
    path = os.path.abspath(f"{SRC}/{name}.svg")
    w, h = size_of(path)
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

        for name in SETTINGS:
            animated_gif(browser, name)
        browser.close()
    print("wrote scene.gif")


if __name__ == "__main__":
    main()
