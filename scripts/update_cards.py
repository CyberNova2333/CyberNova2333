#!/usr/bin/env python3
"""Refresh the dynamic featured-project card SVGs from public GitHub data.

Usage: GITHUB_TOKEN=... python3 scripts/update_cards.py

Reads public repository metadata for CyberNova2333 (description, main language,
license, stars, last push date) through the GitHub REST API and rewrites
assets/cards/<repo>-{light,dark}.svg. Files are only touched when their content
changes, so scheduled runs (see .github/workflows/update-cards.yml) produce a
commit only when something actually moved.

Only the Python standard library is used. Tokens are read from GITHUB_TOKEN
when present and never written anywhere.
"""

from __future__ import annotations

import html
import json
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_assets import ASSETS, FONT, THEMES  # noqa: E402

OWNER = "CyberNova2333"
API_URL = f"https://api.github.com/users/{OWNER}/repos?per_page=100&type=owner&sort=pushed"

# (repository name, display title, folio kicker)
FEATURED = [
    ("weftale", "Weftale 织叙", "01 · 视觉小说框架"),
    ("loomward", "LoomWard", "02 · Agent 管控"),
    ("cloudforge", "CloudForge", "03 · 边缘自托管"),
    ("frameflow", "FrameFlow", "04 · 图形运行时"),
    ("anabranch-core", "Anabranch Core", "05 · 下载基础库"),
    ("mechrevo-linux-control", "mechrevo-linux-control", "06 · 硬件控制"),
]

CARD_W, CARD_H = 400, 156
PAD = 22
KICKER_Y = 20
TITLE_Y = 43
DESC_SIZE = 12
DESC_Y0 = 64
DESC_LH = 18
META_Y = 131


def fetch_repos() -> dict[str, dict]:
    repos: dict[str, dict] = {}
    page = 1
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": f"{OWNER}-profile-cards",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    while True:
        url = API_URL if page == 1 else f"{API_URL}&page={page}"
        last_error: Exception | None = None
        payload = None
        for attempt in range(3):
            try:
                req = urllib.request.Request(url, headers=headers)
                with urllib.request.urlopen(req, timeout=20) as resp:
                    payload = json.load(resp)
                break
            except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
                last_error = exc
                if attempt < 2:
                    time.sleep(2 * (attempt + 1))
        if payload is None:
            raise RuntimeError(f"GitHub API request failed: {url}: {last_error}")
        if not isinstance(payload, list):
            raise RuntimeError(f"unexpected GitHub API response for {url}")
        for item in payload:
            if isinstance(item, dict) and item.get("name"):
                repos[item["name"]] = item
        if len(payload) < 100:
            break
        page += 1
    return repos


def char_width(ch: str, size: float) -> float:
    if ch == " ":
        return size * 0.30
    if ch in "ilI.,:;'|!()[]{}/":
        return size * 0.30
    if ch.isascii():
        if ch in "mwMW":
            return size * 0.86
        if ch.isupper() or ch.isdigit():
            return size * 0.64
        return size * 0.56
    return size


def tokenize(text: str) -> list[str]:
    tokens: list[str] = []
    buf = ""
    for ch in text:
        if ch.isascii() and (ch.isalnum() or ch in "._-+#/@"):
            buf += ch
        else:
            if buf:
                tokens.append(buf)
                buf = ""
            tokens.append(ch)
    if buf:
        tokens.append(buf)
    return tokens


def wrap_text(text: str, size: float, max_width: float, max_lines: int = 3) -> list[str]:
    text = " ".join(text.split())
    if not text:
        return []
    no_start = set("，。、；：！？）】」』》…·,.;:!?)]}")
    lines: list[str] = []
    cur = ""
    cur_w = 0.0
    for tok in tokenize(text):
        tw = sum(char_width(ch, size) for ch in tok)
        if cur and cur_w + tw > max_width and tok[0] not in no_start:
            lines.append(cur.rstrip())
            cur, cur_w = tok, tw
        else:
            cur += tok
            cur_w += tw
    if cur.strip():
        lines.append(cur.rstrip())
    if len(lines) > max_lines:
        lines = lines[:max_lines]
        ell = "…"
        budget = max_width - char_width(ell, size)
        kept, used = [], 0.0
        for ch in lines[-1]:
            cw = char_width(ch, size)
            if used + cw > budget:
                break
            kept.append(ch)
            used += cw
        lines[-1] = "".join(kept).rstrip(" ，、；：,;:") + ell
    return lines


def normalize(item: dict, title: str, kicker: str) -> dict:
    license_info = item.get("license") or {}
    spdx = license_info.get("spdx_id") or ""
    if not spdx or spdx == "NOASSERTION":
        spdx = "自定义" if license_info else "未声明"
    pushed = (item.get("pushed_at") or "")[:10] or "—"
    return {
        "title": title,
        "kicker": kicker,
        "description": " ".join((item.get("description") or "").split()),
        "language": item.get("language") or "—",
        "license": spdx,
        "stars": int(item.get("stargazers_count") or 0),
        "pushed": pushed,
    }


def card_svg(theme: str, data: dict) -> str:
    t = THEMES[theme]
    esc = lambda s: html.escape(str(s), quote=True)  # noqa: E731
    desc_lines = wrap_text(data["description"], DESC_SIZE, CARD_W - 2 * PAD, max_lines=3)
    desc_elts = "".join(
        f'<text x="{PAD}" y="{DESC_Y0 + i * DESC_LH}" font-size="{DESC_SIZE}" fill="{t["ink"]}">'
        f'{esc(line)}</text>'
        for i, line in enumerate(desc_lines)
    )
    meta = (
        f'<tspan fill="{t["ink"]}" font-weight="600">{esc(data["language"])}</tspan>'
        f'<tspan> · License </tspan><tspan fill="{t["ink"]}">{esc(data["license"])}</tspan>'
        f'<tspan> · ★ </tspan><tspan fill="{t["ink"]}">{data["stars"]}</tspan>'
        f'<tspan> · 更新 </tspan><tspan fill="{t["ink"]}">{esc(data["pushed"])}</tspan>'
    )
    # tiny jacquard-card accent in the top-right corner
    dot_colors = [t["punch_on"], t["dot"], t["dot"], t["punch_on"]]
    dots = "".join(
        f'<circle cx="{CARD_W - PAD - 24 + i * 8}" cy="16" r="2.1" fill="{color}"/>'
        for i, color in enumerate(dot_colors)
    )
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {CARD_W} {CARD_H}" '
        f'width="{CARD_W}" height="{CARD_H}" role="img" aria-labelledby="t d">',
        f'<title id="t">{esc(data["title"])}</title>',
        f'<desc id="d">{esc(data["title"])}（{esc(data["kicker"])}）：{esc(data["description"])} '
        f'语言 {esc(data["language"])}，{esc(data["license"])}，{data["stars"]} stars，'
        f'最近提交 {esc(data["pushed"])}。</desc>',
        f'<rect x="0.5" y="0.5" width="{CARD_W - 1}" height="{CARD_H - 1}" rx="14" '
        f'fill="{t["ground"]}" stroke="{t["rule"]}"/>',
        f'<g font-family="{FONT}">',
        f'<text x="{PAD}" y="{KICKER_Y}" font-size="10" fill="{t["muted"]}" '
        f'letter-spacing=".4">{esc(data["kicker"])}</text>',
        dots,
        f'<text x="{PAD}" y="{TITLE_Y}" font-size="16.5" font-weight="600" fill="{t["float"]}">'
        f'{esc(data["title"])}</text>',
        *([desc_elts] if desc_elts else []),
        f'<circle cx="{PAD + 4}" cy="{META_Y - 3.5}" r="3.5" fill="{t["punch_on"]}"/>',
        f'<text x="{PAD + 13}" y="{META_Y}" font-size="11" fill="{t["muted"]}">{meta}</text>',
        '</g>',
        '</svg>',
    ]
    return "\n".join(out) + "\n"


def main() -> int:
    repos = fetch_repos()
    cards_dir = ASSETS / "cards"
    cards_dir.mkdir(parents=True, exist_ok=True)
    changed = 0
    for repo, title, kicker in FEATURED:
        item = repos.get(repo)
        if item is None:
            raise RuntimeError(f"featured repository not found or not public: {OWNER}/{repo}")
        data = normalize(item, title, kicker)
        for theme in THEMES:
            content = card_svg(theme, data)
            path = cards_dir / f"{repo}-{theme}.svg"
            old = path.read_text(encoding="utf-8") if path.exists() else None
            if old != content:
                path.write_text(content, encoding="utf-8")
                changed += 1
                print(f"updated assets/cards/{path.name}")
        print(
            f"{repo}: {data['language']} · {data['license']} · "
            f"★ {data['stars']} · {data['pushed']}"
        )
    print(f"{changed} card file(s) changed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
