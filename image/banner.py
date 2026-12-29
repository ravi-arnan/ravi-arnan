"""Draws image/banner.svg: the raviarnan.dev banner, moving, with nothing to load.

uv run --no-project --with fonttools --with brotli --with uharfbuzz python image/banner.py

GitHub shows an SVG as a sealed picture, so the painting is embedded and the type
is turned into outlines. Assets come from ../portfolio-cosmic.
"""
import base64
import io
import re
import subprocess
from pathlib import Path

import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont

HERE = Path(__file__).parent
SITE = HERE.parent.parent / "portfolio-cosmic"
WIDTH, HEIGHT, LEFT = 1280, 480, 104
LOGOS = ["typescript", "python", "go", "rust", "docker", "linux", "nixos"]


def load_font(weight):
    font = TTFont(SITE / f"src/fonts/hkgrotesk-{weight}.woff2")
    font.flavor = None
    raw = io.BytesIO()
    font.save(raw)
    return hb.Font(hb.Face(raw.getvalue()))


FONTS = {weight: load_font(weight) for weight in ("regular", "semibold")}


def words(text, size, y, weight, tracking=0.0):
    """One outline per word, so each can arrive on its own."""
    font = FONTS[weight]
    scale = size / font.face.upem
    x = LEFT
    outlines = []
    for word in text.split(" "):
        buffer = hb.Buffer()
        buffer.add_str(word + " ")
        buffer.guess_segment_properties()
        hb.shape(font, buffer, {"ss01": True})
        glyphs = []
        for info, position in zip(buffer.glyph_infos, buffer.glyph_positions):
            pen = SVGPathPen(None, ntos=lambda n: f"{n:.0f}")
            font.draw_glyph_with_pen(info.codepoint, pen)
            path = pen.getCommands()
            if path:
                glyphs.append(f'<path transform="translate({x:.2f} {y}) scale({scale:.5f} {-scale:.5f})" d="{path}"/>')
            x += position.x_advance * scale + tracking * size
        outlines.append("".join(glyphs))
    return outlines


def main():
    webp = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", SITE / "src/assets/canvas.webp", "-vf", "scale=1400:-1",
         "-c:v", "libwebp", "-quality", "78", "-f", "webp", "-"],
        check=True, capture_output=True,
    ).stdout
    painting = "data:image/webp;base64," + base64.b64encode(webp).decode()

    groups = [
        *words("Nixpkgs Maintainer", 35, 142, "semibold"),
        *words("Fullstack & AI Systems Engineer", 70, 222, "semibold", -0.015),
        "".join(words("Specialized in Agentic Workflows, LLM / RAG Systems & Linux Infrastructure", 28.5, 282, "regular")),
    ]
    for i, name in enumerate(LOGOS):
        path = re.search(r' d="([^"]+)"', (SITE / f"node_modules/simple-icons/icons/{name}.svg").read_text())[1]
        groups.append(f'<path transform="translate({LEFT + i * 56} 322) scale(1.6)" d="{path}"/>')
    copy = "\n".join(f'<g style="--i:{i}">{group}</g>' for i, group in enumerate(groups))

    (HERE / "banner.svg").write_text(f"""<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 {WIDTH} {HEIGHT}" role="img" aria-labelledby="t">
<title id="t">Ravi Arnan Irianto. Nixpkgs Maintainer. Fullstack and AI Systems Engineer.</title>
<style>
.paint {{ transform-origin: 640px 240px; }}
@media (prefers-reduced-motion: no-preference) {{
  .far {{ animation: far 17s ease-in-out infinite alternate; }}
  .near {{ animation: near 11s ease-in-out infinite alternate; }}
  .copy g {{ animation: arrive 1s cubic-bezier(.16,1,.3,1) backwards; animation-delay: calc(var(--i) * 70ms); }}
}}
@keyframes far {{ to {{ transform: translate(70px, -40px) scale(1.12) rotate(5deg); }} }}
@keyframes near {{ from {{ opacity: 0; }} to {{ opacity: .8; transform: translate(120px, 50px) scale(1.25) rotate(-14deg); }} }}
@keyframes arrive {{ from {{ opacity: 0; filter: blur(14px); }} }}
</style>
<defs>
<image id="p" width="1500" height="675" x="-110" y="-98" preserveAspectRatio="none" xlink:href="{painting}"/>
</defs>
<rect width="{WIDTH}" height="{HEIGHT}" fill="#0560be"/>
<use xlink:href="#p" class="paint far"/>
<use xlink:href="#p" class="paint near" opacity="0"/>
<g class="copy" fill="#fff">
{copy}
</g>
</svg>
""")
    print(f"banner.svg {(HERE / 'banner.svg').stat().st_size / 1024:.0f} kB")


main()
