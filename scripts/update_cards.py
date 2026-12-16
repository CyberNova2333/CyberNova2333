#!/usr/bin/env python3
"""Refresh the dynamic featured-project card SVGs from public GitHub data.

Usage: GITHUB_TOKEN=... python3 scripts/update_cards.py

Reads public repository metadata for CyberNova2333 (description, main language,
license, stars, last push date) through the GitHub REST API and rewrites
assets/cards/<repo>-{light,dark}.svg (Chinese README) and
assets/cards/<repo>-en-{light,dark}.svg (English README). Files are only touched
when their content changes, so scheduled runs (see .github/workflows/update-cards.yml)
produce a commit only when something actually moved.

Card styling mirrors the shared VitePress docs theme (surface/line/border,
IBM Plex Sans, --adv-docs-* palette) and renders the license as a compact
two-tone shields-style badge.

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

FEATURED = [
    {
        "repo": "weftale",
        "title": "Weftale 织叙",
        "title_en": "Weftale",
        "kicker": "01 · 视觉小说框架",
        "kicker_en": "01 · Visual Novel Framework",
        "description_en": "Visual novel (ADV) framework with Cordis-based plugin management; runs in the browser and packages to desktop and mobile with Tauri 2.",
    },
    {
        "repo": "loomward",
        "title": "LoomWard",
        "title_en": "LoomWard",
        "kicker": "02 · Agent 管控",
        "kicker_en": "02 · Agent Control",
        "description_en": "Personal agent control platform on the Cordis 4 microkernel: per-argument approval, Docker or native sandboxing, MCP aggregation, and leak guardrails.",
    },
    {
        "repo": "cloudforge",
        "title": "CloudForge",
        "title_en": "CloudForge",
        "kicker": "03 · 边缘自托管",
        "kicker_en": "03 · Edge Self-Hosting",
        "description_en": "Single-tenant self-hosted Git and AI code-review platform inside your Cloudflare account: HTTPS/LFS repos, stacked PRs, and container CI.",
    },
    {
        "repo": "frameflow",
        "title": "FrameFlow",
        "title_en": "FrameFlow",
        "kicker": "04 · 图形运行时",
        "kicker_en": "04 · Graphics Runtime",
        "description_en": "Browser frame pipeline suite with GameFI optical-flow interpolation and GameSR 2× upscaling, from PyTorch training to a WebGPU / WebGL2 runtime.",
    },
    {
        "repo": "anabranch-core",
        "title": "Anabranch Core",
        "title_en": "Anabranch Core",
        "kicker": "05 · 下载基础库",
        "kicker_en": "05 · Download Library",
        "description_en": "Zero-dependency multi-source chunked download library for Java 8 / Android minSdk 21: mirror switching, resumable transfers, and chunk verification.",
    },
    {
        "repo": "mechrevo-linux-control",
        "title": "mechrevo-linux-control",
        "title_en": "mechrevo-linux-control",
        "kicker": "06 · 硬件控制",
        "kicker_en": "06 · Hardware Control",
        "description_en": "Linux hardware control suite for Mechrevo Yaoshi laptops: Tauri 2 + Vue 3 console, Rust CLI, and services for lighting, cooling, EC tuning, and suspend fixes.",
    },
]

CARD_W, CARD_H = 400, 154
PAD = 22
TITLE_SIZE = 16.5
TITLE_Y = 35
KICKER_SIZE = 11
DESC_SIZE = 12
DESC_Y0 = 58
DESC_LH = 18
META_Y = 131
BADGE_SIZE = 9.5
BADGE_H = 16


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


def text_width(text: str, size: float) -> float:
    return sum(char_width(ch, size) for ch in text)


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


def normalize(item: dict, spec: dict, lang: str) -> dict:
    license_info = item.get("license") or {}
    spdx = license_info.get("spdx_id") or ""
    if not spdx or spdx == "NOASSERTION":
        spdx = "自定义" if license_info else "未声明"
    pushed = (item.get("pushed_at") or "")[:10] or "—"
    zh = lang == "zh"
    return {
        "title": spec["title"] if zh else spec["title_en"],
        "kicker": spec["kicker"] if zh else spec["kicker_en"],
        "description": " ".join((item.get("description") or "").split()) if zh else spec["description_en"],
        "language": item.get("language") or "—",
        "license": spdx,
        "stars": int(item.get("stargazers_count") or 0),
        "pushed": pushed,
    }


def card_svg(theme: str, data: dict, lang: str) -> str:
    t = THEMES[theme]
    esc = lambda s: html.escape(str(s), quote=True)  # noqa: E731
    zh = lang == "zh"
    updated_label = "更新 " if zh else "Updated "
    if theme == "light":
        badge_label_bg, badge_label_fg = "#E8EFF7", t["primary"]
        badge_value_bg, badge_value_fg = t["primary"], "#FFFFFF"
    else:
        badge_label_bg, badge_label_fg = "#1B2531", t["primary_bright"]
        badge_value_bg, badge_value_fg = t["primary"], "#09090B"

    desc_lines = wrap_text(data["description"], DESC_SIZE, CARD_W - 2 * PAD, max_lines=3)
    desc_elts = "".join(
        f'<text x="{PAD}" y="{DESC_Y0 + i * DESC_LH}" font-size="{DESC_SIZE}" fill="{t["text_2"]}">'
        f'{esc(line)}</text>'
        for i, line in enumerate(desc_lines)
    )

    # title + inline kicker
    title_w = text_width(data["title"], TITLE_SIZE) * 1.03
    kicker_x = PAD + title_w + 9
    title_elts = (
        f'<text x="{PAD}" y="{TITLE_Y}" font-size="{TITLE_SIZE}" font-weight="600" '
        f'fill="{t["primary"]}">{esc(data["title"])}</text>'
        f'<text x="{kicker_x:.1f}" y="{TITLE_Y}" font-size="{KICKER_SIZE}" '
        f'fill="{t["muted"]}">{esc(data["kicker"])}</text>'
    )

    # meta row: language · shields-style license badge · stars · updated
    meta_parts = []
    meta_parts.append(f'<circle cx="{PAD + 4}" cy="{META_Y - 3.5}" r="3.5" fill="{t["accent"]}"/>')
    meta_parts.append(
        f'<text x="{PAD + 13}" y="{META_Y}" font-size="11" font-weight="600" '
        f'fill="{t["text"]}">{esc(data["language"])}</text>')
    cx = PAD + 13 + text_width(data["language"], 11) * 1.03 + 9

    label = "License"
    value = data["license"]
    label_w = text_width(label, BADGE_SIZE) * 1.04 + 12
    value_w = text_width(value, BADGE_SIZE) * 1.04 + 12
    badge_w = label_w + value_w
    badge_x = cx
    badge_y = META_Y - 12
    meta_parts.append(
        f'<clipPath id="bc"><rect x="{badge_x:.1f}" y="{badge_y}" width="{badge_w:.1f}" '
        f'height="{BADGE_H}" rx="3"/></clipPath>'
        f'<g clip-path="url(#bc)">'
        f'<rect x="{badge_x:.1f}" y="{badge_y}" width="{label_w:.1f}" height="{BADGE_H}" '
        f'fill="{badge_label_bg}"/>'
        f'<rect x="{badge_x + label_w:.1f}" y="{badge_y}" width="{value_w:.1f}" '
        f'height="{BADGE_H}" fill="{badge_value_bg}"/>'
        f'</g>'
        f'<text x="{badge_x + label_w / 2:.1f}" y="{badge_y + 11.4:.1f}" font-size="{BADGE_SIZE}" '
        f'font-weight="600" text-anchor="middle" fill="{badge_label_fg}">{esc(label)}</text>'
        f'<text x="{badge_x + label_w + value_w / 2:.1f}" y="{badge_y + 11.4:.1f}" '
        f'font-size="{BADGE_SIZE}" font-weight="600" text-anchor="middle" '
        f'fill="{badge_value_fg}">{esc(value)}</text>'
    )
    cx = badge_x + badge_w + 9

    meta_parts.append(
        f'<text x="{cx:.1f}" y="{META_Y}" font-size="11" fill="{t["muted"]}">'
        f'<tspan>★ </tspan><tspan fill="{t["text"]}">{data["stars"]}</tspan></text>')
    cx += text_width("★ ", 11) + text_width(str(data["stars"]), 11) + 9

    meta_parts.append(
        f'<text x="{cx:.1f}" y="{META_Y}" font-size="11" fill="{t["muted"]}">'
        f'<tspan>{updated_label}</tspan><tspan fill="{t["text"]}">{esc(data["pushed"])}</tspan></text>')

    dot_colors = [t["accent"], t["dot"], t["dot"], t["accent"]]
    dots = "".join(
        f'<circle cx="{CARD_W - PAD - 24 + i * 8}" cy="16" r="2.1" fill="{color}"/>'
        for i, color in enumerate(dot_colors)
    )
    if zh:
        desc_text = (
            f'{esc(data["title"])}（{esc(data["kicker"])}）：{esc(data["description"])} '
            f'语言 {esc(data["language"])}，License {esc(data["license"])}，{data["stars"]} stars，'
            f'最近提交 {esc(data["pushed"])}。')
    else:
        desc_text = (
            f'{esc(data["title"])} ({esc(data["kicker"])}): {esc(data["description"])} '
            f'Language {esc(data["language"])}, License {esc(data["license"])}, '
            f'{data["stars"]} stars, last push {esc(data["pushed"])}.')
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {CARD_W} {CARD_H}" '
        f'width="{CARD_W}" height="{CARD_H}" role="img" aria-labelledby="t d">',
        f'<title id="t">{esc(data["title"])}</title>',
        f'<desc id="d">{desc_text}</desc>',
        f'<rect x="0.5" y="0.5" width="{CARD_W - 1}" height="{CARD_H - 1}" rx="8" '
        f'fill="{t["surface"]}" stroke="{t["line"]}"/>',
        f'<g font-family="{FONT}">',
        title_elts,
        dots,
        *([desc_elts] if desc_elts else []),
        *meta_parts,
        '</g>',
        '</svg>',
    ]
    return "\n".join(out) + "\n"


def main() -> int:
    repos = fetch_repos()
    cards_dir = ASSETS / "cards"
    cards_dir.mkdir(parents=True, exist_ok=True)
    changed = 0
    for spec in FEATURED:
        repo = spec["repo"]
        item = repos.get(repo)
        if item is None:
            raise RuntimeError(f"featured repository not found or not public: {OWNER}/{repo}")
        for lang, suffix in (("zh", ""), ("en", "-en")):
            data = normalize(item, spec, lang)
            for theme in THEMES:
                content = card_svg(theme, data, lang)
                path = cards_dir / f"{repo}{suffix}-{theme}.svg"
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
