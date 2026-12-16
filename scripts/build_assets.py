#!/usr/bin/env python3
"""Generate the profile's hand-drawn SVG assets.

Usage:
  python3 scripts/build_assets.py
  python3 scripts/build_assets.py --preview-out /path/to/preview.html

Outputs (relative to the repository root):
  assets/banner-light.svg,  assets/banner-dark.svg   animated woven name banner
  assets/divider-light.svg, assets/divider-dark.svg animated woven divider
  assets/draft-light.svg,   assets/draft-dark.svg   animated project x technology draft
  <preview-out>                                      optional self-contained local preview

Project cards live in assets/cards/ and are refreshed from the GitHub API by
scripts/update_cards.py (also run on a schedule by GitHub Actions).

Only the Python standard library is used. The SVGs contain no scripts, no
external fonts and no external images, so GitHub renders them as-is. Edit
GLYPHS / PROJECTS / LANGS / PLATS below and re-run to update.
"""

from __future__ import annotations

import argparse
import base64
import html
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"

# ---------------------------------------------------------------------------
# Palette: indigo and weld (the two classic dye plants), on cool raw silk.
# ---------------------------------------------------------------------------
THEMES = {
    "light": {
        "ground": "#EDF0F7",   # raw silk
        "ground_mark": "#DCE1EE",  # plain-weave ticks
        "float": "#26317F",    # indigo floats (the name)
        "float_hi": "#4652A8",
        "punch_on": "#B7790A",     # weld / saffron
        "punch_off": "#C4CBDD",
        "ink": "#1F2A5C",      # primary text on white page
        "muted": "#57606A",    # secondary text on white page
        "head": "#3B4573",
        "dot": "#C9CFDD",
        "rule": "#D8DDE8",
    },
    "dark": {
        "ground": "#161C40",   # indigo vat
        "ground_mark": "#20285A",
        "float": "#E9ECF8",    # undyed silk floats
        "float_hi": "#FFFFFF",
        "punch_on": "#F0B43C",
        "punch_off": "#2E3870",
        "ink": "#E6E9F5",      # on GitHub dark page (#0d1117)
        "muted": "#9198A1",
        "head": "#B8C0DE",
        "dot": "#3A4166",
        "rule": "#2A3050",
    },
}

FONT = ("-apple-system, BlinkMacSystemFont, &quot;Segoe UI&quot;, &quot;Noto Sans&quot;, "
        "Helvetica, Arial, &quot;PingFang SC&quot;, &quot;Noto Sans CJK SC&quot;, sans-serif")

# ---------------------------------------------------------------------------
# Banner: "CyberNova" as weft floats on a plain-weave ground.
# Rows 0-8 cap height, rows 3-8 x-height, rows 9-10 descender.
# Glyphs are original 5x11 / 4x11 bitmaps drawn for this banner.
# ---------------------------------------------------------------------------
GLYPHS = {
    "C": [".###.", "#...#", "#....", "#....", "#....", "#....", "#....", "#...#", ".###."],
    "y": [None, None, None, "#...#", "#...#", "#...#", "#...#", "#..##", ".##.#", "....#", ".###."],
    "b": ["#....", "#....", "#....", "####.", "#...#", "#...#", "#...#", "#...#", "####."],
    "e": [None, None, None, ".###.", "#...#", "#####", "#....", "#...#", ".###."],
    "r": [None, None, None, "#.##", "##..", "#...", "#...", "#...", "#..."],
    "N": ["#...#", "##..#", "##..#", "#.#.#", "#.#.#", "#.#.#", "#..##", "#..##", "#...#"],
    "o": [None, None, None, ".###.", "#...#", "#...#", "#...#", "#...#", ".###."],
    "v": [None, None, None, "#...#", "#...#", "#...#", ".#.#.", ".#.#.", "..#.."],
    "a": [None, None, None, ".###.", "....#", ".####", "#...#", "#..##", ".##.#"],
}
NAME = "CyberNova"

BANNER_W, BANNER_H = 1200, 318
CELL = 20          # one warp/weft cell
LETTER_GAP = 1     # empty columns between letters

BANNER_CSS = """
.bit{opacity:.58;animation:bitwave 5.2s ease-in-out infinite}
@keyframes bitwave{0%,100%{opacity:.58}4%{opacity:1}16%{opacity:.58}}
.shine{animation:shine 9s linear infinite}
@keyframes shine{0%{transform:translateX(0)}55%,100%{transform:translateX(1500px)}}
.shuttle{animation:shuttle 8.5s cubic-bezier(.4,0,.6,1) infinite alternate}
@keyframes shuttle{from{transform:translateX(0)}to{transform:translateX(__TRAVEL__px)}}
@media (prefers-reduced-motion: reduce){.bit,.shine,.shuttle{animation:none}.shine{display:none}}
"""

DIVIDER_CSS = """
.thread-shuttle{animation:thread-shuttle 9s ease-in-out infinite alternate}
@keyframes thread-shuttle{from{transform:translateX(0)}to{transform:translateX(920px)}}
@media (prefers-reduced-motion: reduce){.thread-shuttle{animation:none}}
"""

DRAFT_CSS = """
.scan{animation:draft-scan 11s linear infinite}
@keyframes draft-scan{0%{transform:translateX(0)}100%{transform:translateX(__TRAVEL__px)}}
@media (prefers-reduced-motion: reduce){.scan{animation:none;display:none}}
"""


def name_runs():
    """Yield (col, row, length) horizontal runs for the woven name."""
    col = 0
    for ch in NAME:
        rows = GLYPHS[ch]
        width = max(len(r) for r in rows if r)
        for r, line in enumerate(rows):
            if not line:
                continue
            c = 0
            while c < len(line):
                if line[c] == "#":
                    start = c
                    while c < len(line) and line[c] == "#":
                        c += 1
                    yield col + start, r, c - start
                else:
                    c += 1
        col += width + LETTER_GAP
    name_runs.total_cols = col - LETTER_GAP


def ascii_bits(text: str) -> str:
    return "".join(f"{ord(ch):08b}" for ch in text)


def banner_svg(theme: str) -> str:
    t = THEMES[theme]
    runs = list(name_runs())
    cols = name_runs.total_cols
    name_w = cols * CELL
    x0 = (BANNER_W - name_w) // 2
    y0 = 58
    # plain-weave ground pattern aligned to the same warp grid as the name:
    # warp runs as continuous hairlines, weft shows as a short tick in every
    # other cell (where it passes over the warp).
    p = CELL
    tick_long, tick_short = 12, 4

    # woven name: each run is one float; a cleared ground cell sits behind it
    inset_y = 1.5
    floats, sheen, clear = [], [], []
    for c, r, n in runs:
        x = x0 + c * CELL
        y = y0 + r * CELL
        clear.append(f"M{x} {y}h{n*CELL}v{CELL}h-{n*CELL}z")
        fx, fy = x + 1.5, y + inset_y
        fw, fh = n * CELL - 3, CELL - 2 * inset_y
        rad = 5
        floats.append(
            f"M{fx+rad} {fy}h{fw-2*rad}a{rad} {rad} 0 0 1 {rad} {rad}v{fh-2*rad}"
            f"a{rad} {rad} 0 0 1 -{rad} {rad}h-{fw-2*rad}a{rad} {rad} 0 0 1 -{rad} -{rad}"
            f"v-{fh-2*rad}a{rad} {rad} 0 0 1 {rad} -{rad}z")
        sheen.append(f"M{fx+rad} {fy+3}h{max(fw-2*rad, 0.5):.1f}")
    floats_d = " ".join(floats)
    sheen_d = " ".join(sheen)
    clear_d = " ".join(clear)

    # jacquard punch card: one gold circle per 1 bit, waving left to right
    bits = ascii_bits(NAME)
    step = name_w / len(bits)
    py = 29
    on, off = [], []
    for i, b in enumerate(bits):
        cx = x0 + step * (i + 0.5)
        if b == "1":
            delay = i * 0.052
            on.append(
                f'<circle cx="{cx:.1f}" cy="{py}" r="3.25" fill="{t["punch_on"]}" '
                f'class="bit" style="animation-delay:{delay:.2f}s"/>')
        else:
            off.append(f"M{cx:.1f} {py}h0")

    shine_color = "#FFFFFF" if theme == "light" else "#F0B43C"
    shine_op = ".42" if theme == "light" else ".32"
    travel = name_w - 24
    css = BANNER_CSS.replace("__TRAVEL__", str(travel))

    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {BANNER_W} {BANNER_H}" '
        f'width="{BANNER_W}" height="{BANNER_H}" role="img" aria-labelledby="t d">',
        '<title id="t">CyberNova</title>',
        '<desc id="d">The name CyberNova woven as thread floats on a plain-weave ground; '
        'the gold row above encodes the same name in 8-bit ASCII like a jacquard card, '
        'with a soft wave of light and a shuttle moving along the bottom thread.</desc>',
        f'<style>{css}</style>',
        '<defs>',
        f'<pattern id="w" x="{x0}" y="{y0}" width="{2*p}" height="{2*p}" patternUnits="userSpaceOnUse">',
        f'<path d="M{p/2} 0v{2*p}M{p*1.5} 0v{2*p}" stroke="{t["ground_mark"]}" stroke-width="1.2"/>',
        f'<rect x="{(p-tick_long)/2}" y="{(p-tick_short)/2}" width="{tick_long}" height="{tick_short}" rx="2" fill="{t["ground_mark"]}"/>',
        f'<rect x="{p+(p-tick_long)/2}" y="{p+(p-tick_short)/2}" width="{tick_long}" height="{tick_short}" rx="2" fill="{t["ground_mark"]}"/>',
        '</pattern>',
        f'<clipPath id="nameclip"><path d="{floats_d}"/></clipPath>',
        f'<linearGradient id="sg" x1="0" y1="0" x2="1" y2="0">'
        f'<stop offset="0" stop-color="{shine_color}" stop-opacity="0"/>'
        f'<stop offset=".5" stop-color="{shine_color}" stop-opacity="{shine_op}"/>'
        f'<stop offset="1" stop-color="{shine_color}" stop-opacity="0"/>'
        f'</linearGradient>',
        '</defs>',
        f'<rect width="{BANNER_W}" height="{BANNER_H}" rx="16" fill="{t["ground"]}"/>',
        f'<rect width="{BANNER_W}" height="{BANNER_H}" rx="16" fill="url(#w)"/>',
        f'<path d="{" ".join(off)}" stroke="{t["punch_off"]}" stroke-width="3" stroke-linecap="round"/>',
        *on,
        f'<path d="{clear_d}" fill="{t["ground"]}"/>',
        f'<path d="{floats_d}" fill="{t["float"]}"/>',
        f'<path d="{sheen_d}" stroke="{t["float_hi"]}" stroke-width="1.6" '
        f'stroke-linecap="round" opacity=".45"/>',
        f'<g clip-path="url(#nameclip)">'
        f'<rect class="shine" x="-210" y="{y0-10}" width="190" height="{11*CELL+20}" fill="url(#sg)"/>'
        f'</g>',
        f'<path d="M{x0} 298H{x0+name_w}" stroke="{t["rule"]}" stroke-width="1.2"/>',
        f'<g class="shuttle">'
        f'<rect x="{x0}" y="294" width="24" height="8" rx="4" fill="{t["punch_on"]}"/>'
        f'<rect x="{x0+5}" y="296" width="9" height="1.6" rx=".8" fill="#FFFFFF" opacity=".4"/>'
        f'</g>',
        "</svg>",
    ]
    return "\n".join(out) + "\n"


def divider_svg(theme: str) -> str:
    t = THEMES[theme]
    w, h = 1000, 26
    y = 13
    ticks = []
    x = 34
    i = 0
    while x <= 966:
        ticks.append(f"M{x} {y - (5 if i % 2 == 0 else 3)}v{(10 if i % 2 == 0 else 6)}")
        x += 32
        i += 1
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
        f'role="img" aria-labelledby="t d">',
        '<title id="t">Woven divider</title>',
        '<desc id="d">A thin woven thread with a gold shuttle travelling along it.</desc>',
        f'<style>{DIVIDER_CSS}</style>',
        f'<path d="M24 {y}H976" stroke="{t["rule"]}" stroke-width="1"/>',
        f'<path d="{" ".join(ticks)}" stroke="{t["rule"]}" stroke-width="1.4" stroke-linecap="round"/>',
        f'<g class="thread-shuttle">'
        f'<rect x="30" y="9" width="20" height="8" rx="4" fill="{t["punch_on"]}"/>'
        f'<rect x="34" y="11" width="7" height="1.5" rx=".75" fill="#FFFFFF" opacity=".4"/>'
        f'</g>',
        '</svg>',
    ]
    return "\n".join(out) + "\n"


# ---------------------------------------------------------------------------
# Draft: which public project is woven from which technology.
# Languages are drawn as warp (vertical floats), frameworks / platforms /
# runtimes as weft (horizontal floats). Only facts visible in each public
# repository (README, topics, GitHub language stats) are marked.
# ---------------------------------------------------------------------------
LANGS = ["TypeScript", "JavaScript", "Rust", "Java", "Python", "C"]
PLATS = ["Cordis", "Cloudflare Workers", "Tauri 2", "Vue", "WebAssembly", "WebGPU / WebGL2", "Android"]

FEATURED = 6
PROJECTS = [
    ("weftale",                  {"TypeScript", "Rust", "Cordis", "Tauri 2", "WebAssembly"}),
    ("loomward",                 {"JavaScript", "Cordis", "Cloudflare Workers"}),
    ("cloudforge",               {"TypeScript", "Cloudflare Workers"}),
    ("frameflow",                {"JavaScript", "Python", "WebGPU / WebGL2"}),
    ("anabranch-core",           {"Java", "Android"}),
    ("mechrevo-linux-control",   {"Rust", "TypeScript", "Tauri 2", "Vue"}),
    ("modelbridge",              {"JavaScript", "Cloudflare Workers"}),
    ("aegiscore",                {"JavaScript", "Python", "Cordis"}),
    ("pagehaven",                {"JavaScript", "WebAssembly"}),
    ("swipereaper",              {"Rust", "Android"}),
    ("astrbot-resource-monitor", {"Python"}),
    ("mumu-resukisu",            {"C", "Python", "Android"}),
]

D_CELL = 30
D_LABEL_RIGHT = 250
D_GRID_X = 266
D_GROUP_GAP = 18
D_TOP = 150
D_FONT = 16


def draft_svg(theme: str) -> str:
    t = THEMES[theme]
    columns = [(name, "lang") for name in LANGS] + [(name, "plat") for name in PLATS]

    def col_x(i):
        gap = D_GROUP_GAP if i >= len(LANGS) else 0
        return D_GRID_X + i * D_CELL + gap + D_CELL / 2

    rows_h = len(PROJECTS) * D_CELL + 10  # +10 for the featured separator
    # rotated headers lean right; leave room for the last few labels
    width = int(col_x(len(columns) - 1) + D_CELL / 2 + 96)
    height = D_TOP + rows_h + 14

    def row_y(j):
        extra = 10 if j >= FEATURED else 0
        return D_TOP + j * D_CELL + extra + D_CELL / 2

    grid_right = col_x(len(columns) - 1) + D_CELL / 2
    plot_left = D_GRID_X - 22
    plot_right = grid_right + 12
    plot_top = D_TOP - 4
    plot_bottom = height - 10
    scan_w = 90
    scan_travel = (plot_right - plot_left) + scan_w
    scan_op = ".18" if theme == "light" else ".26"
    css = DRAFT_CSS.replace("__TRAVEL__", str(scan_travel))

    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
        f'width="{width}" height="{height}" role="img" aria-labelledby="t d">',
        '<title id="t">Project and technology draft</title>',
        '<desc id="d">Rows are public repositories, columns are technologies. '
        'Vertical marks are programming languages, horizontal marks are frameworks, platforms and runtimes.</desc>',
        f'<style>{css}</style>',
        '<defs>',
        f'<clipPath id="plotclip"><rect x="{plot_left}" y="{plot_top}" '
        f'width="{plot_right - plot_left:.1f}" height="{plot_bottom - plot_top}"/></clipPath>',
        f'<linearGradient id="scang" x1="0" y1="0" x2="1" y2="0">'
        f'<stop offset="0" stop-color="{t["punch_on"]}" stop-opacity="0"/>'
        f'<stop offset=".5" stop-color="{t["punch_on"]}" stop-opacity="{scan_op}"/>'
        f'<stop offset="1" stop-color="{t["punch_on"]}" stop-opacity="0"/>'
        f'</linearGradient>',
        '</defs>',
        f'<g font-family="{FONT}" font-size="{D_FONT}">',
    ]
    # column headers, rotated
    for i, (name, kind) in enumerate(columns):
        x = col_x(i) + 4
        y = D_TOP - 12
        out.append(f'<text x="{x:.1f}" y="{y}" transform="rotate(-52 {x:.1f} {y})" '
                   f'fill="{t["head"]}">{html.escape(name)}</text>')
    # featured separator
    sep_y = D_TOP + FEATURED * D_CELL + 5
    out.append(f'<path d="M{D_GRID_X - 220} {sep_y}H{grid_right:.1f}" stroke="{t["rule"]}" stroke-width="1"/>')
    dots, warps, wefts = [], [], []
    for j, (proj, uses) in enumerate(PROJECTS):
        y = row_y(j)
        featured = j < FEATURED
        fill = t["ink"] if featured else t["muted"]
        weight = ' font-weight="600"' if featured else ""
        out.append(f'<text x="{D_LABEL_RIGHT}" y="{y + 5.5:.1f}" text-anchor="end" fill="{fill}"{weight}>'
                   f'{html.escape(proj)}</text>')
        for i, (name, kind) in enumerate(columns):
            x = col_x(i)
            if name in uses:
                if kind == "lang":
                    warps.append(f"M{x:.1f} {y - 10:.1f}v20")
                else:
                    wefts.append(f"M{x - 10:.1f} {y:.1f}h20")
            else:
                dots.append(f"M{x:.1f} {y:.1f}h0")
    out.append("</g>")
    out.append(f'<path d="{" ".join(dots)}" stroke="{t["dot"]}" stroke-width="3.2" stroke-linecap="round"/>')
    out.append(f'<path d="{" ".join(warps)}" stroke="{t["float"] if theme == "light" else t["ink"]}" '
               f'stroke-width="8" stroke-linecap="round"/>')
    out.append(f'<path d="{" ".join(wefts)}" stroke="{t["punch_on"]}" stroke-width="8" stroke-linecap="round"/>')
    out.append(
        f'<g clip-path="url(#plotclip)">'
        f'<rect class="scan" x="{plot_left - scan_w}" y="{plot_top}" width="{scan_w}" '
        f'height="{plot_bottom - plot_top}" fill="url(#scang)"/>'
        f'</g>')
    out.append("</svg>")
    return "\n".join(out) + "\n"


# ---------------------------------------------------------------------------
# Preview: a tiny Markdown subset renderer, enough for README.md as written.
# ---------------------------------------------------------------------------
def inline(md: str) -> str:
    md = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", md)
    md = re.sub(r"(?<![*\w])\*([^*\s][^*]*)\*(?![*\w])", r"<em>\1</em>", md)
    md = re.sub(r"`([^`]+)`", r"<code>\1</code>", md)
    md = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r'<a href="\2">\1</a>', md)
    return md


def render_markdown(text: str) -> str:
    lines = text.splitlines()
    out, para, in_list = [], [], False
    html_block = None

    def flush_para():
        nonlocal para
        if para:
            out.append("<p>" + inline(" ".join(para)).replace("  <br>", "<br>") + "</p>")
            para = []

    def flush_list():
        nonlocal in_list
        if in_list:
            out.append("</ul>")
            in_list = False

    def flush():
        flush_para()
        flush_list()

    for raw in lines:
        s = raw.strip()
        if html_block is not None:
            if not s:
                out.append("\n".join(html_block))
                html_block = None
            else:
                html_block.append(raw)
            continue
        line = raw.rstrip()
        if raw.endswith("  "):
            line = line + "  <br>"
        if not s:
            flush()
            continue
        if s.startswith("<!--"):
            continue
        # Raw HTML block (picture / centered paragraphs / details etc.).
        # GFM leaves the block untouched until a blank line.
        if s.startswith("<") and not s.startswith(("<sub>", "<a ", "<code>")):
            flush()
            html_block = [raw]
            continue
        m = re.match(r"(#{1,6})\s+(.*)", s)
        if m:
            flush()
            level = len(m.group(1))
            out.append(f"<h{level}>{inline(m.group(2))}</h{level}>")
            continue
        if s.startswith("- "):
            flush_para()
            if not in_list:
                out.append("<ul>")
                in_list = True
            out.append(f"<li>{inline(s[2:])}</li>")
            continue
        para.append(line.strip())
    if html_block is not None:
        out.append("\n".join(html_block))
    flush()
    return "\n".join(out)


PREVIEW_CSS = """
:root{color-scheme:light dark;--bg:#ffffff;--fg:#1f2328;--muted:#59636e;--link:#0969da;--line:#d1d9e0;--code:#eff2f5}
:root[data-theme=dark]{--bg:#0d1117;--fg:#f0f6fc;--muted:#9198a1;--link:#4493f8;--line:#3d444d;--code:#262c36}
@media (prefers-color-scheme:dark){:root:not([data-theme=light]){--bg:#0d1117;--fg:#f0f6fc;--muted:#9198a1;--link:#4493f8;--line:#3d444d;--code:#262c36}}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--fg);font:16px/1.5 -apple-system,BlinkMacSystemFont,"Segoe UI","Noto Sans",Helvetica,Arial,"PingFang SC","Noto Sans CJK SC",sans-serif}
.bar{position:sticky;top:0;display:flex;gap:8px;flex-wrap:wrap;padding:10px 16px;border-bottom:1px solid var(--line);background:var(--bg);font-size:14px;z-index:1}
.bar button{font:inherit;padding:4px 10px;border:1px solid var(--line);border-radius:6px;background:transparent;color:var(--fg);cursor:pointer}
.bar button[aria-pressed=true]{border-color:var(--link);color:var(--link)}
.bar button:focus-visible{outline:2px solid var(--link);outline-offset:2px}
.page{max-width:var(--w,896px);margin:24px auto;padding:24px;border:1px solid var(--line);border-radius:6px}
.page img{max-width:100%;height:auto}
.page a{color:var(--link);text-decoration:none}.page a:hover{text-decoration:underline}
.page h2{font-size:1.5em;padding-bottom:.3em;border-bottom:1px solid var(--line);margin:24px 0 16px;font-weight:600}
.page h3{font-size:1.25em;margin:24px 0 8px;font-weight:600}
.page p,.page ul{margin:0 0 16px}.page ul{padding-left:2em}
.page p[align=center]{text-align:center}
.page sub{color:var(--muted);font-size:75%}
.page code{background:var(--code);padding:.2em .4em;border-radius:6px;font-size:85%}
.page summary{cursor:pointer}
.page details{margin:0 0 16px}
"""

PREVIEW_JS = """
const root=document.documentElement;
document.querySelectorAll('picture').forEach(p=>{const s=p.querySelector('source');const i=p.querySelector('img');
if(s){i.dataset.light=i.getAttribute('src');i.dataset.dark=s.getAttribute('srcset');s.remove();}});
function setTheme(t){if(t==='auto'){root.removeAttribute('data-theme')}else{root.setAttribute('data-theme',t)}
const dark=t==='dark'||(t==='auto'&&matchMedia('(prefers-color-scheme: dark)').matches);
document.querySelectorAll('picture img').forEach(i=>{if(!i.dataset.dark||!i.dataset.light)return;i.src=dark?i.dataset.dark:i.dataset.light;});
document.querySelectorAll('[data-theme-btn]').forEach(b=>b.setAttribute('aria-pressed',b.dataset.themeBtn===t))}
function setWidth(w){document.querySelector('.page').style.setProperty('--w',w);
document.querySelectorAll('[data-w]').forEach(b=>b.setAttribute('aria-pressed',b.dataset.w===w))}
document.querySelectorAll('[data-theme-btn]').forEach(b=>b.onclick=()=>setTheme(b.dataset.themeBtn));
document.querySelectorAll('[data-w]').forEach(b=>b.onclick=()=>setWidth(b.dataset.w));
const q=new URLSearchParams(location.search);setTheme(q.get('theme')||'auto');setWidth(q.get('w')||'896px');
"""


def build_preview(svgs: dict[str, str]) -> str:
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    body = render_markdown(readme)

    def data_uri(content: str) -> str:
        return "data:image/svg+xml;base64," + base64.b64encode(content.encode()).decode()

    for name in sorted(svgs, key=len, reverse=True):
        body = body.replace(f"./assets/{name}", data_uri(svgs[name]))
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src data:; style-src 'unsafe-inline'; script-src 'unsafe-inline'">
<title>CyberNova2333 profile README preview</title>
<style>{PREVIEW_CSS}</style>
</head>
<body>
<div class="bar" role="toolbar" aria-label="Preview options">
<button data-theme-btn="auto">跟随系统</button><button data-theme-btn="light">浅色</button><button data-theme-btn="dark">深色</button>
<button data-w="896px">桌面宽度</button><button data-w="390px">手机宽度</button>
</div>
<article class="page">
{body}
</article>
<script>{PREVIEW_JS}</script>
</body>
</html>
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preview-out", help="write a self-contained local preview HTML to this path")
    args = parser.parse_args()

    ASSETS.mkdir(exist_ok=True)
    svgs = {}
    for theme in THEMES:
        svgs[f"banner-{theme}.svg"] = banner_svg(theme)
        svgs[f"divider-{theme}.svg"] = divider_svg(theme)
        svgs[f"draft-{theme}.svg"] = draft_svg(theme)
    for name, content in svgs.items():
        (ASSETS / name).write_text(content, encoding="utf-8")
        print(f"assets/{name}: {len(content.encode())} bytes")
    if args.preview_out:
        cards_dir = ASSETS / "cards"
        if cards_dir.is_dir():
            for path in sorted(cards_dir.glob("*.svg")):
                svgs[f"cards/{path.name}"] = path.read_text(encoding="utf-8")
        out_path = Path(args.preview_out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(build_preview(svgs), encoding="utf-8")
        print(f"preview written: {out_path}")


if __name__ == "__main__":
    main()
