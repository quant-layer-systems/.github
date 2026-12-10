"""Render the dot-github profile SVGs to seamlessly looping GIFs.

One headless-Chrome launch per GIF: every frame is a paused copy on a grid. Each
animation's duration is snapped to an exact divisor of the loop, so the GIF
loops without a seam; ffmpeg builds the GIF from the cropped frames.

Usage: python3 scripts/render_profile_gif.py [name ...]   (no names = all)
Needs Google Chrome, ffmpeg and Pillow. Set CHROME to override the browser path.
"""
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

from PIL import Image

CHROME = os.environ.get("CHROME", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
MEDIA = pathlib.Path(__file__).resolve().parent.parent / "profile" / "media"
TMP = pathlib.Path(tempfile.gettempdir()) / "render-profile-gif"
BG = "#050505"
# animations held still in the GIF (full-frame motion that bloats every frame)
FREEZE = {"hero": ["drift", "sweep"]}

# name: (output width px, loop seconds, fps)
JOBS = {
    "hero": (800, 12.0, 6),
    "domains": (1000, 14.0, 6),
    "method": (1000, 8.8, 8),
    "footer": (1000, 2.2, 5),
    "sec-firm": (1200, 2.4, 8),
    "sec-domains": (1200, 2.4, 8),
    "sec-method": (1200, 2.4, 8),
    "sec-protocol": (1200, 2.4, 8),
    "sec-credentials": (1200, 2.4, 8),
    "sec-open-source": (1200, 2.4, 8),
}


def render(name, width, loop, fps):
    svg = (MEDIA / f"{name}.svg").read_text(encoding="utf-8")
    vw, vh = (float(x) for x in re.search(r'viewBox="0 0 ([\d.]+) ([\d.]+)"', svg).groups())
    w, h = width, round(width * vh / vw)
    svg = re.sub(r'\s(width|height)="[^"]*"', "", svg, count=2)
    n = round(loop * fps)
    d = TMP / name
    shutil.rmtree(d, ignore_errors=True)
    d.mkdir(parents=True)
    ids = set(re.findall(r'\sid="([^"]+)"', svg))

    def scoped(i):
        # Each copy gets its own ids, or url(#x) resolves to the wrong copy.
        s = svg
        for k in ids:
            s = s.replace(f'id="{k}"', f'id="{k}_{i}"').replace(f"url(#{k})", f"url(#{k}_{i})") \
                 .replace(f'href="#{k}"', f'href="#{k}_{i}"')
        return s

    L = loop * 1000
    BATCH = 24  # larger sheets make headless Chrome drop content
    for start in range(0, n, BATCH):
        idx = list(range(start, min(n, start + BATCH)))
        cols = max(1, min(len(idx), 8000 // w))
        rows = -(-len(idx) // cols)
        cells = "".join(f"<div data-t='{round(i * 1000 / fps)}'>{scoped(i)}</div>" for i in idx)
        html = d / f"sheet{start}.html"
        html.write_text(
            "<!doctype html><html><head><meta charset='utf-8'><style>"
            f"html,body{{margin:0;background:{BG}}}"
            f"body{{display:grid;grid-template-columns:repeat({cols},{w}px);width:{cols * w}px}}"
            f"div{{width:{w}px;height:{h}px;overflow:hidden}}"
            f"svg{{display:block;width:{w}px;height:{h}px}}"
            "</style></head><body>" + cells +
            f"<script>var FREEZE={FREEZE.get(name, [])!r};"
            "document.getAnimations().forEach(function(a){"
            "var c=a.effect.target.closest('[data-t]'),t=a.effect.getTiming(),d=+t.duration;"
            f"if(d>0){{a.effect.updateTiming({{duration:{L}/Math.max(1,Math.round({L}/d))}});}}"
            "var fz=FREEZE.indexOf(a.animationName)>=0;a.pause();a.currentTime=fz?0:+c.dataset.t;});</script></body></html>",
            encoding="utf-8")
        png = d / f"sheet{start}.png"
        subprocess.run([
            CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars",
            f"--window-size={cols * w},{rows * h}", "--virtual-time-budget=3000",
            f"--screenshot={png}", html.as_uri()],
            check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        img = Image.open(png).convert("RGB")
        for k, i in enumerate(idx):
            x, y = (k % cols) * w, (k // cols) * h
            img.crop((x, y, x + w, y + h)).save(d / f"f{i:03d}.png")
    gif = MEDIA / f"{name}.gif"
    subprocess.run([
        "ffmpeg", "-y", "-loglevel", "error", "-framerate", str(fps), "-i", str(d / "f%03d.png"),
        "-vf", "split[a][b];[a]palettegen=max_colors=64:stats_mode=full[p];"
               "[b][p]paletteuse=dither=none:diff_mode=rectangle",
        "-loop", "0", str(gif)], check=True)
    return f"{name}.gif {w}x{h} {n}f {gif.stat().st_size // 1024}KB"


if __name__ == "__main__":
    for nm in sys.argv[1:] or list(JOBS):
        print(render(nm, *JOBS[nm]), flush=True)
