"""
Builds the SVG/PNG assets of the JavierCables GitHub profile README.

All text is converted to vector paths with fontTools, so the images look the
same on every machine and GitHub never has to load a web font. Colours and
fonts follow src/styles/tokens.css of the jvrcab-portfolio repository.

Usage:
    python3 scripts/build_assets.py --fonts <dir with .ttf> --icons <dir with tech .svg>
"""

import argparse
import io
import subprocess
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from PIL import Image

# ------------------------------------------------------------------ tokens
BG = "#130e0f"
SURFACE = "#22181a"
FG = "#f7ebe6"
FG_SOFT = "#beb4b0"
BRAND = "#ef3d56"
BRAND_LIGHT = "#ff7a68"
BRAND_DEEP = "#9e1f33"
GOLD = "#f3b55f"
MUTED = "#a38f7e"
RULE = "#302825"
PIECES = ["#ef3d56", "#f3b55f", "#f47a3d", "#ff8fa0", "#f6dcb2", "#8e1d35", "#b84a8c"]

# Light-theme counterparts for the elements that sit directly on GitHub's page.
LIGHT_FG = "#130e0f"
LIGHT_ACCENT = "#c8243d"
LIGHT_META = "#9e1f33"
LIGHT_MUTED = "#7a6656"

GRID = 8
ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets"

# Final JVRCAB logo (CJ monogram) on its native 6 × 7 block grid.
# G/R = gold/red block; g = gold block chamfered at the top-left corner;
# r = red block chamfered at the bottom-right corner; . = empty.
LOGO_GRID = [
    "gGG...",
    "G.....",
    "G..RR.",
    "G....R",
    ".GG..R",
    ".....R",
    "...RRr",
]


# ------------------------------------------------------------------- text
class Font:
    def __init__(self, path: Path):
        self.font = TTFont(path)
        self.glyphs = self.font.getGlyphSet()
        self.cmap = self.font.getBestCmap()
        self.upm = self.font["head"].unitsPerEm

    def _names(self, text):
        return [self.cmap.get(ord(ch), self.cmap.get(ord("?"))) for ch in text]

    def width(self, text, size, tracking=0.0):
        scale = size / self.upm
        advances = [self.glyphs[name].width * scale for name in self._names(text)]
        return sum(advances) + tracking * max(len(text) - 1, 0)

    def path(self, text, x, y, size, tracking=0.0, anchor="start"):
        """SVG path data for `text` with its baseline at y."""
        if anchor == "end":
            x -= self.width(text, size, tracking)
        elif anchor == "middle":
            x -= self.width(text, size, tracking) / 2
        scale = size / self.upm
        pen = SVGPathPen(self.glyphs, ntos=lambda v: f"{v:.2f}".rstrip("0").rstrip("."))
        cursor = x
        for name in self._names(text):
            glyph = self.glyphs[name]
            glyph.draw(TransformPen(pen, (scale, 0, 0, -scale, cursor, y)))
            cursor += glyph.width * scale + tracking
        return pen.getCommands()


def text(font, value, x, y, size, fill, tracking=0.0, anchor="start", extra=""):
    data = font.path(value, x, y, size, tracking, anchor)
    return f'<path {extra} fill="{fill}" d="{data}"/>'


def runs(font, parts, x, y, size, tracking=0.0, anchor="start"):
    """Several coloured runs on one line: parts = [(text, fill), ...]."""
    full = "".join(p for p, _ in parts)
    total = font.width(full, size, tracking)
    if anchor == "end":
        x -= total
    elif anchor == "middle":
        x -= total / 2
    out = []
    for value, fill in parts:
        out.append(text(font, value, x, y, size, fill, tracking))
        x += font.width(value, size, tracking) + tracking
    return "".join(out)


# ------------------------------------------------------------------ helpers
def svg(width, height, body, title, style=""):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" role="img" aria-label="{title}">'
        f"<title>{title}</title>"
        + (f"<style>{style}</style>" if style else "")
        + body
        + "</svg>"
    )


def grid_background(width, height, radius=0):
    return (
        '<defs><pattern id="g" width="8" height="8" patternUnits="userSpaceOnUse">'
        f'<path d="M8 0H0V8" fill="none" stroke="{SURFACE}" stroke-width="1"/></pattern></defs>'
        f'<rect width="{width}" height="{height}" rx="{radius}" fill="{BG}"/>'
        f'<rect width="{width}" height="{height}" rx="{radius}" fill="url(#g)"/>'
    )


def logo_cells(x0, y0, cell):
    """Logo mark as a list of (svg element, column, row)."""
    items = []
    for cy, row in enumerate(LOGO_GRID):
        for cx, symbol in enumerate(row):
            if symbol == ".":
                continue
            fill = BRAND if symbol.lower() == "r" else GOLD
            x, y = x0 + cx * cell, y0 + cy * cell
            if symbol == "g":
                element = f'<path fill="{fill}" d="M{x} {y + cell}L{x + cell} {y}V{y + cell}Z"/>'
            elif symbol == "r":
                element = f'<path fill="{fill}" d="M{x} {y}H{x + cell}L{x} {y + cell}Z"/>'
            else:
                element = f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" fill="{fill}"/>'
            items.append((element, cx, cy))
    return items


REDUCED_MOTION = "@media (prefers-reduced-motion: reduce){*{animation:none!important}}"


# ------------------------------------------------------------------ header
def build_header(f):
    w, h = 1280, 416
    style = (
        "@keyframes blink{0%,49%{opacity:1}50%,100%{opacity:0}}"
        ".blink{animation:blink 1.1s steps(1) infinite}"
        "@keyframes build{from{opacity:0;transform:translateY(-16px)}to{opacity:1;transform:none}}"
        ".cell{animation:build .32s cubic-bezier(.22,1,.36,1) both}"
        "@keyframes scan{0%{transform:translateY(0);opacity:0}10%{opacity:.25}90%{opacity:.25}100%{transform:translateY(400px);opacity:0}}"
        ".scan{animation:scan 6s linear infinite}" + REDUCED_MOTION
    )
    body = [grid_background(w, h)]
    # status row
    body.append(f'<rect class="blink" x="64" y="56" width="16" height="16" fill="{GOLD}"/>')
    body.append(text(f["meta"], "SYSTEM ONLINE", 96, 72, 18, MUTED, 3))
    body.append(text(f["meta"], "MADRID / ES", 1216, 72, 18, MUTED, 3, "end"))
    # wordmark
    body.append(runs(f["display"], [("JVR", FG), ("//", BRAND), ("CAB", FG)], 58, 224, 152, -11))
    body.append(text(f["display"], "JAVIER CABLES", 64, 288, 40, FG, -1))
    role = "DEVOPS & CLOUD ENGINEER"
    body.append(text(f["meta"], role, 64, 328, 20, GOLD, 4))
    cursor_x = 64 + f["meta"].width(role, 20, 4) + 12
    body.append(f'<rect class="blink" x="{cursor_x:.0f}" y="310" width="12" height="20" fill="{GOLD}"/>')
    # logo mark, assembled cell by cell
    cell = 32
    lx, ly = 1216 - 6 * cell, 96
    for i, (element, cx, cy) in enumerate(sorted(logo_cells(lx, ly, cell), key=lambda c: (c[2], c[1]))):
        body.append(f'<g class="cell" shape-rendering="crispEdges" style="animation-delay:{0.25 + i * 0.06:.2f}s">{element}</g>')
    # scan line over the whole panel
    body.append(f'<rect class="scan" x="0" y="0" width="{w}" height="1" fill="{BRAND}" opacity="0"/>')
    # footer row
    body.append(f'<rect x="64" y="352" width="1152" height="1" fill="{RULE}"/>')
    body.append(text(f["body"], "javiercables.com", 64, 388, 18, FG_SOFT))
    body.append(text(f["meta"], "INFRASTRUCTURE AS AN ART", 1216, 388, 16, MUTED, 3, "end"))
    return svg(w, h, "".join(body), "JVR//CAB — Javier Cables, DevOps and Cloud Engineer", style)


# ----------------------------------------------------------------- sections
def build_section(f, index, label, lead, accent, detail, theme):
    w, h = 1280, 128
    title_fill, accent_fill, meta_fill, muted_fill = (
        (FG, BRAND, BRAND_LIGHT, MUTED) if theme == "dark" else (LIGHT_FG, LIGHT_ACCENT, LIGHT_META, LIGHT_MUTED)
    )
    body = [
        f'<rect x="0" y="16" width="8" height="8" fill="{GOLD}"/>',
        text(f["meta"], f"{index} / {label}", 24, 24, 18, meta_fill, 3),
        text(f["meta"], detail, w, 24, 18, muted_fill, 3, "end"),
        runs(f["display"], [(lead, title_fill), (accent, accent_fill)], -2, 96, 56, -2.5),
    ]
    return svg(w, h, "".join(body), f"{index} / {label} — {lead}{accent}")


# --------------------------------------------------------------- tech stack
TECH = [
    ("AWS", "amazonwebservices-original-wordmark.svg", "certified"),
    ("LINUX", "linux-original.svg", "in-use"),
    ("BASH", "bash-original.svg", "in-use"),
    ("PYTHON", "python-original.svg", "in-use"),
    ("DOCKER", "docker-original.svg", "exploring"),
    ("PUPPET", "puppet-original.svg", "learning"),
    ("TERRAFORM", "terraform-original.svg", "planned"),
    ("KUBERNETES", "kubernetes-original.svg", "planned"),
    ("ANSIBLE", "ansible-original.svg", "planned"),
    ("JENKINS", "jenkins-original.svg", "planned"),
    ("CHEF", "chef-custom.svg", "planned"),
]
LEVELS = {
    "certified": ("CERTIFIED", BRAND, BG, "VALIDATED BY AN OFFICIAL CERTIFICATION"),
    "in-use": ("IN USE", GOLD, BG, "REGULARLY USED"),
    "learning": ("LEARNING", BRAND_LIGHT, None, "CURRENTLY LEARNING"),
    "exploring": ("EXPLORING", FG_SOFT, None, "LIMITED HANDS-ON EXPERIENCE"),
    "planned": ("ROADMAP", MUTED, None, "NOT YET USED; PLANNED LEARNING"),
}


def pixelate(svg_path, resolution, supersample=8, min_coverage=0.42):
    """Same rule as TechPixelMatrix.tsx: dark cells -> brand, light cells -> gold."""
    size = resolution * supersample
    png = subprocess.run(
        ["rsvg-convert", "-a", "-w", str(size), "-h", str(size), str(svg_path)], capture_output=True, check=True
    ).stdout
    src = Image.open(io.BytesIO(png)).convert("RGBA")
    canvas = Image.new("RGBA", (size, size))
    canvas.paste(src, ((size - src.width) // 2, (size - src.height) // 2))
    px = canvas.load()
    cells = []
    for cy in range(resolution):
        row = []
        for cx in range(resolution):
            dark = light = coverage = 0.0
            for sy in range(supersample):
                for sx in range(supersample):
                    r, g, b, a = px[cx * supersample + sx, cy * supersample + sy]
                    a /= 255
                    if a < 0.02:
                        continue
                    coverage += a
                    if 0.2126 * r + 0.7152 * g + 0.0722 * b < 150:
                        dark += a
                    else:
                        light += a
            if coverage / supersample**2 < min_coverage:
                row.append(0)
            else:
                row.append(1 if dark >= light else 2)
        cells.append(row)
    return cells


def pixel_icon(cells, x0, y0, cell):
    paths = {1: "", 2: ""}
    for cy, row in enumerate(cells):
        for cx, value in enumerate(row):
            if value:
                paths[value] += f"M{x0 + cx * cell} {y0 + cy * cell}h{cell}v{cell}h-{cell}z"
    return "".join(
        f'<path fill="{fill}" shape-rendering="crispEdges" d="{d}"/>' for fill, d in ((BRAND, paths[1]), (GOLD, paths[2])) if d
    )


def chip(f, level, x, y):
    label, color, text_color, _ = LEVELS[level]
    width = f["meta"].width(label, 16, 2) + 24
    if text_color:
        box = f'<rect x="{x}" y="{y}" width="{width:.0f}" height="32" fill="{color}"/>'
        fill = text_color
    else:
        box = f'<rect x="{x + .5}" y="{y + .5}" width="{width - 1:.0f}" height="31" fill="none" stroke="{color}"/>'
        fill = color
    return box + text(f["meta"], label, x + 12, y + 22, 16, fill, 2)


def build_stack(f, icons_dir):
    w = 1280
    pad, gap, cols = 48, 16, 4
    card_w = (w - 2 * pad - (cols - 1) * gap) // cols  # 284
    card_h = 224
    top = 48
    rows = 3
    h = top + rows * card_h + (rows - 1) * gap + 120
    style = (
        "@keyframes flicker{0%,92%,100%{opacity:1}94%{opacity:.35}96%{opacity:1}97%{opacity:.6}}"
        ".icon{animation:flicker 7s steps(1) infinite}" + REDUCED_MOTION
    )
    body = [grid_background(w, h)]
    for i, (name, file, level) in enumerate(TECH):
        col, row = i % cols, i // cols
        x, y = pad + col * (card_w + gap), top + row * (card_h + gap)
        body.append(f'<rect x="{x + .5}" y="{y + .5}" width="{card_w - 1}" height="{card_h - 1}" fill="{BG}" stroke="{RULE}"/>')
        body.append(text(f["meta"], f"{i + 1:02d}", x + 24, y + 40, 16, GOLD, 2))
        cells = pixelate(icons_dir / file, 24)
        body.append(
            f'<g class="icon" style="animation-delay:{i * 0.6:.1f}s">{pixel_icon(cells, x + card_w - 24 - 96, y + 24, 4)}</g>'
        )
        body.append(text(f["display"], name, x + 24, y + 160, 36, FG, -1))
        body.append(chip(f, level, x + 24, y + 176))
    # legend fills the last slot
    i = len(TECH)
    col, row = i % cols, i // cols
    x, y = pad + col * (card_w + gap), top + row * (card_h + gap)
    body.append(f'<rect x="{x + .5}" y="{y + .5}" width="{card_w - 1}" height="{card_h - 1}" fill="none" stroke="{RULE}" stroke-dasharray="4 4"/>')
    body.append(text(f["meta"], "LEGEND", x + 24, y + 40, 16, GOLD, 2))
    for j, key in enumerate(["certified", "in-use", "learning", "exploring", "planned"]):
        label, color, text_color, _ = LEVELS[key]
        ly = y + 76 + j * 30
        if text_color:
            body.append(f'<rect x="{x + 24}" y="{ly - 10}" width="12" height="12" fill="{color}"/>')
        else:
            body.append(f'<rect x="{x + 24.5}" y="{ly - 9.5}" width="11" height="11" fill="none" stroke="{color}"/>')
        body.append(text(f["meta"], label, x + 48, ly + 2, 16, FG_SOFT, 2))
    # bottom bar
    fy = h - 48
    body.append(f'<rect x="{pad}" y="{fy - 24}" width="{w - 2 * pad}" height="1" fill="{RULE}"/>')
    body.append(text(f["meta"], "END / TECH STACK", pad, fy + 8, 16, MUTED, 3))
    body.append(text(f["meta"], f"{len(TECH):02d} TECHNOLOGIES INDEXED", w - pad, fy + 8, 16, MUTED, 3, "end"))
    return svg(w, h, "".join(body), "Tech stack: AWS (certified); Linux, Bash, Python (in use); Docker (exploring); Puppet (learning); Terraform, Kubernetes, Ansible, Jenkins, Chef (roadmap)", style)


# ------------------------------------------------------------------ buttons
def build_button(f, index, label, primary=False):
    pad_x = 24
    lw = f["meta"].width(label, 16, 3)
    w = int(((pad_x + 16 + 16 + lw + 16 + 16 + pad_x) + 7) // 8 * 8)
    h = 56
    fill, stroke, fg = (BRAND, BRAND, BG) if primary else (BG, "#4a3a38", FG)
    cell = GOLD if not primary else BG
    body = [
        f'<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" fill="{fill}" stroke="{stroke}"/>',
        f'<rect x="{pad_x}" y="20" width="16" height="16" fill="{cell}"/>',
        text(f["meta"], label, pad_x + 32, 36, 16, fg, 3),
        text(f["body"], "→", w - pad_x, 36, 16, fg if primary else BRAND, 0, "end"),
    ]
    return svg(w, h, "".join(body), label)


# ------------------------------------------------------------------- footer
def build_footer(f):
    w, h = 1280, 368
    cell = 16
    cols = w // cell  # 80
    board_rows = 4
    base_y = h - board_rows * cell
    import random

    rng = random.Random(7)
    body = [grid_background(w, h)]
    style = (
        "@keyframes fall{0%{transform:translateY(144px)}100%{transform:translateY(var(--d))}}"
        ".piece{animation:fall var(--t) steps(var(--s)) infinite}"
        + REDUCED_MOTION
    )
    # settled stack: ragged top with a few holes, coloured per tetromino type
    heights = []
    level = 2
    for c in range(cols):
        if c % 4 == 0:
            level = max(1, min(board_rows, level + rng.choice([-1, 0, 0, 1])))
        heights.append(level)
    blocks = []
    for c in range(0, cols, 2):
        color = rng.choice(PIECES)
        for dc in (0, 1):
            for r in range(heights[c + dc]):
                if rng.random() < 0.05 and r > 0:
                    continue
                y = h - (r + 1) * cell
                blocks.append((c + dc, y, color if rng.random() > 0.25 else rng.choice(PIECES)))
    for c, y, color in blocks:
        body.append(f'<rect x="{c * cell}" y="{y}" width="{cell - 1}" height="{cell - 1}" fill="{color}"/>')
    # falling pieces
    pieces = []
    shapes = {"T": [(0, 0), (1, 0), (2, 0), (1, 1)], "L": [(0, 0), (0, 1), (0, 2), (1, 2)], "I": [(0, 0), (0, 1), (0, 2), (0, 3)], "O": [(0, 0), (1, 0), (0, 1), (1, 1)]}
    for col, shape, color, dur, delay in [(12, "T", PIECES[2], 5.5, 0), (41, "L", PIECES[1], 6.5, 1.8), (66, "I", PIECES[0], 4.8, 3.1), (28, "O", PIECES[3], 7.2, 4.4)]:
        cells = shapes[shape]
        rows = max(r for _, r in cells) + 1
        land = base_y - rows * cell - 16
        steps = max(1, int((land - 144) // cell))
        rects = "".join(
            f'<rect x="{(col + dx) * cell}" y="{dy * cell}" width="{cell - 1}" height="{cell - 1}" fill="{color}"/>'
            for dx, dy in cells
        )
        pieces.append(
            f'<g class="piece" style="--d:{land}px;--t:{dur}s;--s:{steps};animation-delay:{delay}s;transform:translateY(-200px)">{rects}</g>'
        )
    fall_top = 208
    body.append(
        f'<clipPath id="fall"><rect x="0" y="{fall_top}" width="{w}" height="{h - fall_top}"/></clipPath>'
        f'<g clip-path="url(#fall)">{"".join(pieces)}</g>'
    )
    # copy
    body.append(f'<rect x="64" y="56" width="16" height="16" fill="{GOLD}"/>')
    body.append(text(f["meta"], "END OF TRANSMISSION", 96, 72, 18, MUTED, 3))
    body.append(text(f["meta"], "CHANNELS ONLINE / 04", 1216, 72, 18, MUTED, 3, "end"))
    body.append(runs(f["display"], [("START OF SOMETHING ", FG), ("NEW", BRAND)], 62, 152, 56, -2.5))
    body.append(text(f["body"], "javiercables.com", 64, 192, 18, FG_SOFT))
    return svg(w, h, "".join(body), "End of transmission. Start of something new.", style)


# ------------------------------------------------------------------- avatar
# Official logo outlines (CJ logo/SVG/Asset 1.svg, viewBox 453.33 × 530.15). The avatar uses
# them directly instead of the block grid so no anti-aliasing seams appear between blocks.
LOGO_VIEWBOX = (453.33, 530.15)
LOGO_OUTLINES = [
    (BRAND, "377.62 227.21 453.33 227.21 453.33 454.38 377.62 530.15 226.14 530.15 226.14 454.38 377.62 454.38"),
    (BRAND, "226.67 151.47 377.62 151.47 377.62 227.21 226.67 227.21"),
    (GOLD, "75.68 0 227.19 0 227.19 75.77 75.68 75.77 75.68 302.94 0 302.94 0 75.77"),
    (GOLD, "75.68 302.94 226.67 302.94 226.67 378.68 75.68 378.68"),
]


def build_avatar_svg():
    size, logo_height = 512, 320
    scale = logo_height / LOGO_VIEWBOX[1]
    x0 = (size - LOGO_VIEWBOX[0] * scale) / 2
    y0 = (size - logo_height) / 2
    shapes = "".join(f'<polygon fill="{fill}" points="{points}"/>' for fill, points in LOGO_OUTLINES)
    body = (
        f'<rect width="{size}" height="{size}" fill="{BG}"/>'
        f'<g transform="translate({x0:.2f} {y0:.2f}) scale({scale:.5f})">{shapes}</g>'
    )
    return svg(size, size, body, "JVRCAB logo")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--fonts", type=Path, required=True)
    parser.add_argument("--icons", type=Path, required=True)
    args = parser.parse_args()
    f = {
        "display": Font(args.fonts / "ChakraPetch-Bold.ttf"),
        "body": Font(args.fonts / "MartianMono-Regular.ttf"),
        "meta": Font(args.fonts / "Silkscreen-Regular.ttf"),
    }
    OUT.mkdir(exist_ok=True)
    files = {"header.svg": build_header(f), "tech-stack.svg": build_stack(f, args.icons), "footer.svg": build_footer(f)}
    sections = [
        ("about", "01", "ABOUT ME", "THE HUMAN BEHIND THE ", "SYSTEM", "PERSONAL PROFILE"),
        ("stack", "02", "TECH STACK", "WHAT POWERS THE ", "BUILD", "TECHNOLOGY DATABASE"),
        ("work", "03", "SELECTED WORK", "BUILT TO ", "EXPLORE", "SYSTEM EXPLORER"),
        ("credentials", "04", "CREDENTIALS", "PROOF OF ", "PROGRESS", "AUTHENTICATED RECORDS"),
    ]
    for slug, index, label, lead, accent, detail in sections:
        for theme in ("dark", "light"):
            files[f"section-{slug}-{theme}.svg"] = build_section(f, index, label, lead, accent, detail, theme)
    for slug, label, primary in [("portfolio", "PORTFOLIO", True), ("linkedin", "LINKEDIN", False), ("email", "EMAIL", False), ("resume", "RESUME", False)]:
        files[f"button-{slug}.svg"] = build_button(f, 0, label, primary)
    files["avatar.svg"] = build_avatar_svg()
    for name, content in files.items():
        (OUT / name).write_text(content, encoding="utf-8")
    subprocess.run(["rsvg-convert", "-w", "512", "-h", "512", str(OUT / "avatar.svg"), "-o", str(OUT / "avatar.png")], check=True)
    for name in sorted(files):
        print(f"{name:32} {len(files[name].encode()) / 1024:6.1f} KB")


if __name__ == "__main__":
    main()
