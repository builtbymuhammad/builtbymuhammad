#!/usr/bin/env python3
"""Build the local GitHub profile README cards for builtbymuhammad."""

from __future__ import annotations

import json
import math
import random
import re
import urllib.request
from datetime import date, timedelta
from pathlib import Path
from xml.sax.saxutils import escape

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
CACHE = Path(__file__).resolve().parent / ".cache"
PROFILE = json.loads((ROOT / "profile.json").read_text(encoding="utf-8"))

BG = "#070709"
RED = "#ff2a33"
FAINT = "#5c5c63"
FONT = "'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"
TTF_URL = "https://github.com/JetBrains/JetBrainsMono/raw/master/fonts/ttf/JetBrainsMono-ExtraBold.ttf"
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

DEVICON = {
    "Python": "python/python-original",
    "Django": "django/django-plain",
    "FastAPI": "fastapi/fastapi-original",
    "React": "react/react-original",
    "Next.js": "nextjs/nextjs-original",
    "TypeScript": "typescript/typescript-original",
    "JavaScript": "javascript/javascript-original",
    "Node.js": "nodejs/nodejs-original",
    "PostgreSQL": "postgresql/postgresql-original",
    "Redis": "redis/redis-original",
    "Docker": "docker/docker-original",
    "AWS": "amazonwebservices/amazonwebservices-original-wordmark",
    "Kubernetes": "kubernetes/kubernetes-plain",
    "TensorFlow": "tensorflow/tensorflow-original",
    "Git": "git/git-original",
    "Linux": "linux/linux-original",
}
INVERT = {"Next.js", "Django"}


def fetch(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "builtbymuhammad-profile"})
    with urllib.request.urlopen(req, timeout=30) as response:
        return response.read()


def cached(url: str, name: str) -> bytes:
    CACHE.mkdir(exist_ok=True)
    path = CACHE / name
    if path.exists() and path.stat().st_size > 0:
        return path.read_bytes()
    data = fetch(url)
    path.write_bytes(data)
    return data


def font_path() -> Path:
    CACHE.mkdir(exist_ok=True)
    path = CACHE / "JetBrainsMono-ExtraBold.ttf"
    if not path.exists() or path.stat().st_size == 0:
        path.write_bytes(fetch(TTF_URL))
    return path


def esc(value: object) -> str:
    return escape(str(value), {'"': "&quot;"})


def svg(width: int, height: int, label: str, body: str) -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" role="img" aria-label="{esc(label)}">'
        f"<style>"
        f"text{{font-family:{FONT}}}"
        f".in{{animation:rise .7s cubic-bezier(.2,.8,.25,1) both}}"
        f".sq{{animation:pop .55s cubic-bezier(.2,.8,.25,1) both}}"
        f"@keyframes rise{{from{{opacity:0;transform:translateY(8px)}}to{{opacity:1;transform:none}}}}"
        f"@keyframes pop{{from{{opacity:0;transform:scale(.35)}}to{{opacity:1;transform:none}}}}"
        f"@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}"
        f"</style>"
        f'<rect x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" rx="12" fill="{BG}" stroke="#17171b"/>'
        f"{body}</svg>"
    )


def text(x, y, value, size, fill, weight=400, anchor="start", delay=None, cls="") -> str:
    style = f' style="animation-delay:{delay}s"' if delay is not None else ""
    klass = f' class="{cls}"' if cls else ""
    return (
        f'<text x="{x}" y="{y}" fill="{fill}" font-size="{size}" font-weight="{weight}" '
        f'text-anchor="{anchor}"{klass}{style}>{esc(value)}</text>'
    )


def heading(name: str, command: str = "") -> str:
    parts = [
        f'<rect x="30" y="28" width="9" height="9" rx="1.5" fill="{RED}"/>',
        text(49, 39, name, 15, "#f4f4f6", 700),
    ]
    if command:
        parts.append(text(49 + len(name) * 9 + 16, 38, command, 12.5, FAINT))
    return "".join(parts)


def github_json(url: str):
    try:
        return json.loads(fetch(url).decode("utf-8"))
    except Exception:
        return None


def live_stats() -> dict:
    user = github_json(f"https://api.github.com/users/{PROFILE['username']}") or {}
    contrib = github_json(f"https://github-contributions-api.jogruber.de/v4/{PROFILE['username']}?y=last") or {}
    repos = github_json(f"https://api.github.com/users/{PROFILE['username']}/repos?per_page=100") or []
    return {
        "followers": user.get("followers", 0),
        "following": user.get("following", 0),
        "repos": user.get("public_repos", 0),
        "stars": sum(repo.get("stargazers_count", 0) for repo in repos),
        "contrib": contrib,
        "contributions": (contrib.get("total") or {}).get("lastYear", 0),
    }


def portrait_cells():
    image = Image.open(ROOT / PROFILE["portrait"]).convert("RGB")
    width, height = image.size
    crop = image.crop((
        int(width * 0.26),
        int(height * 0.02),
        int(width * 0.74),
        int(height * 0.50),
    )).resize((42, 42), Image.Resampling.LANCZOS)
    pixels = crop.load()

    def barrier(rgb):
        r, g, b = rgb
        gray_sky = abs(r - g) < 8 and abs(g - b) < 8 and max(r, g, b) > 40
        return max(r, g, b) < 62 and (r + g + b) < 150 and not gray_sky

    seen = set()
    removed = set()
    stack = [(x, y) for x in range(42) for y in (0, 41)] + [(x, y) for y in range(42) for x in (0, 41)]
    while stack:
        x, y = stack.pop()
        if (x, y) in seen or not (0 <= x < 42 and 0 <= y < 42):
            continue
        seen.add((x, y))
        if barrier(pixels[x, y]):
            continue
        removed.add((x, y))
        stack.extend(((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)))

    remaining = {(x, y) for y in range(42) for x in range(42) if (x, y) not in removed}
    subject = set()
    while remaining:
        start = remaining.pop()
        component = {start}
        walk = [start]
        while walk:
            x, y = walk.pop()
            for point in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if point in remaining:
                    remaining.remove(point)
                    component.add(point)
                    walk.append(point)
        if len(component) > len(subject):
            subject = component

    cells = {}
    for x, y in subject:
        r, g, b = pixels[x, y]
        cells[(x, y)] = (0.299 * r + 0.587 * g + 0.114 * b) / 255
    if len(cells) < 40:
        cells = {
            (x, y): (0.299 * pixels[x, y][0] + 0.587 * pixels[x, y][1] + 0.114 * pixels[x, y][2]) / 255
            for y in range(42)
            for x in range(42)
        }
    values = sorted(cells.values())
    low = values[max(0, len(values) // 40)]
    high = values[min(len(values) - 1, len(values) - len(values) // 40)]
    if high - low < 0.08:
        low, high = 0.0, 1.0
    return cells, low, high


PIXEL_FONT = {
    "A": ["..###..", ".#####.", "##...##", "##...##", "#######", "##...##", "##...##", "##...##", "##...##"],
    "B": ["######.", "##...##", "##...##", "######.", "##...##", "##...##", "##...##", "##...##", "######."],
    "C": [".#####.", "##...##", "##.....", "##.....", "##.....", "##.....", "##.....", "##...##", ".#####."],
    "D": ["#####..", "######.", "##...##", "##...##", "##...##", "##...##", "##...##", "######.", "#####.."],
    "E": ["#######", "##.....", "##.....", "######.", "##.....", "##.....", "##.....", "##.....", "#######"],
    "F": ["#######", "##.....", "##.....", "######.", "##.....", "##.....", "##.....", "##.....", "##....."],
    "G": [".#####.", "##...##", "##.....", "##.....", "##..###", "##...##", "##...##", "##...##", ".#####."],
    "H": ["##...##", "##...##", "##...##", "#######", "#######", "##...##", "##...##", "##...##", "##...##"],
    "I": [".#####.", "..###..", "..###..", "..###..", "..###..", "..###..", "..###..", "..###..", ".#####."],
    "J": ["..#####", "...###.", "...###.", "...###.", "...###.", "...###.", "##.###.", "##..##.", ".####.."],
    "K": ["##...#.", "##..##.", "##.##..", "####...", "###....", "####...", "##.##..", "##..##.", "##...#."],
    "L": ["##.....", "##.....", "##.....", "##.....", "##.....", "##.....", "##.....", "##.....", "#######"],
    "M": ["##...##", "###.###", "###.###", "##.#.##", "##...##", "##...##", "##...##", "##...##", "##...##"],
    "N": ["##...##", "###..##", "###..##", "##.#.##", "##..###", "##..###", "##...##", "##...##", "##...##"],
    "O": [".#####.", "##...##", "##...##", "##...##", "##...##", "##...##", "##...##", "##...##", ".#####."],
    "P": ["######.", "##...##", "##...##", "##...##", "######.", "##.....", "##.....", "##.....", "##....."],
    "Q": [".#####.", "##...##", "##...##", "##...##", "##...##", "##...##", "##.#.##", "##..##.", ".####.#"],
    "R": ["######.", "##...##", "##...##", "##...##", "######.", "##.##..", "##..##.", "##...#.", "##...##"],
    "S": [".#####.", "##...##", "##.....", ".####..", "..####.", ".....##", ".....##", "##...##", ".#####."],
    "T": ["#######", "..###..", "..###..", "..###..", "..###..", "..###..", "..###..", "..###..", "..###.."],
    "U": ["##...##", "##...##", "##...##", "##...##", "##...##", "##...##", "##...##", ".#####.", ".#####."],
    "V": ["##...##", "##...##", "##...##", "##...##", ".##.##.", ".##.##.", "..###..", "..###..", "...#..."],
    "W": ["##...##", "##...##", "##...##", "##.#.##", "##.#.##", "###.###", "###.###", "##...##", "##...##"],
    "X": ["##...##", ".##.##.", "..###..", "..###..", "...#...", "..###..", "..###..", ".##.##.", "##...##"],
    "Y": ["##...##", ".##.##.", "..###..", "...#...", "...#...", "...#...", "...#...", "...#...", "...#..."],
    "Z": ["#######", "....##.", "...##..", "..##...", ".##....", "##.....", "##.....", "##.....", "#######"],
    " ": [".......", ".......", ".......", ".......", ".......", ".......", ".......", ".......", "......."],
}


def build_hero() -> str:
    cells, low, high = portrait_cells()
    rng = random.Random(7)
    parts = []
    origin_x, origin_y, size = 28, 36, 308
    cell = size / 42
    gap = 1.5
    for (x, y), lum in sorted(cells.items()):
        level = max(0.0, min(1.0, (lum - low) / (high - low)))
        if level < 0.04:
            continue
        strength = level ** 0.62
        red = round(48 + 207 * strength)
        green = round(8 + 46 * strength * strength)
        blue = round(12 + 42 * strength * strength)
        delay = 0.04 + x * 0.012 + y * 0.006 + rng.random() * 0.18
        parts.append(
            f'<rect class="sq" x="{origin_x + x * cell + gap / 2:.2f}" y="{origin_y + y * cell + gap / 2:.2f}" '
            f'width="{cell - gap:.2f}" height="{cell - gap:.2f}" rx="1.2" fill="rgb({red},{green},{blue})" '
            f'style="animation-delay:{delay:.2f}s;transform-box:fill-box;transform-origin:center"/>'
        )

    name = PROFILE["pixelName"].upper()
    glyphs = [PIXEL_FONT.get(char, PIXEL_FONT[" "]) for char in name]
    glyph_w = 7
    glyph_h = 9
    gap_cols = 1
    cols = max(1, len(glyphs) * glyph_w + max(0, len(glyphs) - 1) * gap_cols)
    name_left, name_right = 352, 868
    pitch = (name_right - name_left) / cols
    square = max(3.2, pitch - 0.85)
    name_y = 96
    rng_name = random.Random(11)
    for index, glyph in enumerate(glyphs):
        origin = index * (glyph_w + gap_cols)
        for row, line in enumerate(glyph):
            for col, bit in enumerate(line):
                if bit != "#":
                    continue
                delay = 0.35 + (origin / cols) * 0.45 + rng_name.random() * 0.2
                x = name_left + (origin + col) * pitch
                y = name_y + row * pitch
                parts.append(
                    f'<rect class="sq" x="{x:.2f}" y="{y:.2f}" '
                    f'width="{square:.2f}" height="{square:.2f}" rx="1.1" fill="{RED}" '
                    f'style="animation-delay:{delay:.2f}s;transform-box:fill-box;transform-origin:center"/>'
                )

    parts.append(text(372, 308, PROFILE["role"], 16, "#f1f1f3", 700, delay=0.9, cls="in"))
    return svg(900, 380, "portrait and name made of contribution squares", "".join(parts))


def build_about() -> str:
    rows = PROFILE["log"]
    height = 78 + len(rows) * 44 + 16
    parts = [heading("about", "git log --graph")]
    parts.append(f'<rect x="36.5" y="68" width="2.2" height="{len(rows) * 44 - 8}" fill="{RED}"/>')
    for index, item in enumerate(rows):
        top = 78 + index * 44
        delay = 0.08 + index * 0.06
        if index == 0:
            parts.append(
                f'<rect class="in" x="31" y="{top + 8}" width="14" height="14" rx="2" fill="{BG}" stroke="{RED}" stroke-width="2" style="animation-delay:{delay}s"/>'
            )
        else:
            parts.append(
                f'<rect class="in" x="31" y="{top + 8}" width="14" height="14" rx="2" fill="{RED}" style="animation-delay:{delay}s"/>'
            )
        parts.append(text(62, top + 22, item["id"], 15, "#e6e6ea", 700, delay=delay, cls="in"))
        cursor = 62 + len(item["id"]) * 9 + 12
        if index == 0:
            parts.append(text(cursor, top + 22, "(HEAD)", 13.5, RED, 700, delay=delay, cls="in"))
            cursor += 62
        parts.append(text(cursor, top + 22, item["text"], 14, "#e4e4e8", 600, delay=delay, cls="in"))
        parts.append(text(870, top + 21, item["when"], 12, FAINT, anchor="end", delay=delay, cls="in"))
    return svg(900, height, "about", "".join(parts))


def devicon(slug: str, prefix: str):
    try:
        raw = cached(f"https://cdn.jsdelivr.net/gh/devicons/devicon@latest/icons/{slug}.svg", prefix + ".svg").decode("utf-8")
    except Exception:
        return None, "0 0 128 128"
    view = re.search(r'viewBox="([^"]+)"', raw)
    viewbox = view.group(1) if view else "0 0 128 128"
    raw = re.sub(r"<\?xml[^>]*\?>", "", raw)
    inner = re.search(r"<svg[^>]*>(.*)</svg>", raw, flags=re.S)
    body = inner.group(1) if inner else raw
    body = re.sub(r'id="([^"]+)"', lambda match: f'id="{prefix}{match.group(1)}"', body)
    body = re.sub(r"url\(#([^)]+)\)", lambda match: f"url(#{prefix}{match.group(1)})", body)
    return body, viewbox


def build_stack() -> str:
    tiles = PROFILE["stack"][:16]
    parts = [heading("stack", f"ls ~/stack | wc -l {len(tiles)}")]
    tile_w = (900 - 60 - 7 * 12) / 8
    for index, name in enumerate(tiles):
        col, row = index % 8, index // 8
        x = 30 + col * (tile_w + 12)
        y = 68 + row * 104
        cx = x + tile_w / 2
        delay = 0.05 + index * 0.03
        parts.append(
            f'<g class="in" style="animation-delay:{delay}s">'
            f'<rect x="{x:.1f}" y="{y}" width="{tile_w:.1f}" height="92" rx="10" fill="#0c0c0f" stroke="#1b1b20"/>'
        )
        slug = DEVICON.get(name)
        inner, viewbox = devicon(slug, f"i{index}-") if slug else (None, "0 0 128 128")
        if inner:
            invert = ' filter="invert(1) brightness(1.35)"' if name in INVERT else ""
            parts.append(
                f'<svg x="{cx - 20:.1f}" y="{y + 14}" width="40" height="40" viewBox="{viewbox}"{invert}>{inner}</svg>'
            )
        else:
            parts.append(text(cx, y + 40, name[:2].upper(), 14, RED, 700, anchor="middle"))
        parts.append(text(cx, y + 76, name, 12, "#e6e6ea", 700, anchor="middle"))
        parts.append("</g>")
    return svg(900, 292, "stack", "".join(parts))


def build_stats(stats: dict) -> str:
    values = [
        ("contribs", stats["contributions"]),
        ("followers", stats["followers"]),
        ("following", stats["following"]),
        ("stars", stats["stars"]),
        ("repos", stats["repos"]),
    ]
    peak = max(1, max(value for _, value in values))
    parts = [
        '<line x1="450" y1="28" x2="450" y2="272" stroke="#17171b"/>',
        heading("stats"),
        heading_at(480, "languages"),
    ]
    base = 246
    for index, (label, value) in enumerate(values):
        cx = 36 + 396 / 5 * (index + 0.5)
        segments = max(2, round(11 * math.sqrt(value / peak))) if value else 2
        top = base - (segments * 11 + (segments - 1) * 4)
        parts.append(text(cx, top - 10, f"{value:,}", 18, "#fdfdff", 700, anchor="middle", delay=0.05 + index * 0.05, cls="in"))
        for step in range(segments):
            fill = "#ff5c64" if step == segments - 1 else "#c4232c"
            parts.append(
                f'<rect class="sq" x="{cx - 26:.1f}" y="{base - (step + 1) * 11 - step * 4:.1f}" width="52" height="11" rx="2" fill="{fill}" style="animation-delay:{0.08 + step * 0.04 + index * 0.04:.2f}s"/>'
            )
        parts.append(text(cx, 272, label, 11, "#a8a8ae", anchor="middle"))

    langs = PROFILE["languages"]
    colors = ["#ff2a33", "#e8e8e8", "#ff8a8f", "#c51722", "#5c5c63"]
    total_cells = 12 * 6
    counts = []
    used = 0
    for index, lang in enumerate(langs):
        if index == len(langs) - 1:
            counts.append(total_cells - used)
        else:
            count = round(lang["pct"] / 100 * total_cells)
            counts.append(count)
            used += count
    cell_index = 0
    for col in range(12):
        for row in range(6):
            acc = 0
            chosen = 0
            for lang_index, count in enumerate(counts):
                acc += count
                if cell_index < acc:
                    chosen = lang_index
                    break
            parts.append(
                f'<rect class="sq" x="{480 + col * 15}" y="{78 + row * 15}" width="12" height="12" rx="2" fill="{colors[chosen]}" style="animation-delay:{0.04 + cell_index * 0.01:.2f}s"/>'
            )
            cell_index += 1
    for index, lang in enumerate(langs):
        y = 92 + index * 22
        parts.append(f'<rect x="678" y="{y - 9}" width="10" height="10" rx="2" fill="{colors[index]}"/>')
        parts.append(text(696, y, lang["name"], 12, "#e4e4e8"))
        parts.append(text(870, y, f'{lang["pct"]:.0f}%', 11, FAINT, anchor="end"))
    return svg(900, 300, "stats and languages", "".join(parts))


def heading_at(x: int, name: str) -> str:
    return (
        f'<rect x="{x}" y="28" width="9" height="9" rx="1.5" fill="{RED}"/>'
        + text(x + 19, 39, name, 15, "#f4f4f6", 700)
    )


def streak_info(days: list[dict]):
    ordered = sorted((day for day in days if day.get("date")), key=lambda day: day["date"])
    current = 0
    for day in reversed(ordered):
        if day.get("count", 0) > 0:
            current += 1
        elif current:
            break
    best = run = 0
    for day in ordered:
        if day.get("count", 0) > 0:
            run += 1
            best = max(best, run)
        else:
            run = 0
    return current, best


def build_streak(stats: dict) -> str:
    days = stats["contrib"].get("contributions") or []
    by_date = {day["date"]: day for day in days if day.get("date")}
    today = date.today()
    start = today - timedelta(days=(today.weekday() + 1) % 7) - timedelta(weeks=51)
    levels = ["#141417", "#4e1116", "#8f1b23", "#d4252f", "#ff4751"]
    parts = [heading("streak")]
    step = 11.5
    origin_x, origin_y = 58, 78
    for week in range(52):
        for weekday in range(7):
            current = start + timedelta(days=week * 7 + weekday)
            record = by_date.get(current.isoformat())
            level = 0 if current > today or not record else max(0, min(4, int(record.get("level", 0))))
            parts.append(
                f'<rect class="sq" x="{origin_x + week * step:.1f}" y="{origin_y + weekday * step:.1f}" width="9" height="9" rx="1.5" fill="{levels[level]}" style="animation-delay:{0.01 + (week * 7 + weekday) * 0.002:.3f}s"/>'
            )
        sample = start + timedelta(days=week * 7)
        if sample.day <= 7:
            parts.append(text(origin_x + week * step, 70, MONTHS[sample.month - 1], 10, FAINT))
    for label, row in (("Mon", 1), ("Wed", 3), ("Fri", 5)):
        parts.append(text(28, origin_y + row * step + 8, label, 10, FAINT))
    current, best = streak_info(days)
    parts.append(text(690, 112, f"{stats['contributions']:,}", 26, RED, 800, delay=0.1, cls="in"))
    parts.append(text(690, 132, "contributions this year", 11, "#b3b3b9"))
    parts.append(text(690, 182, f"{current} day" if current == 1 else f"{current} days", 26, "#f4f4f6", 800, delay=0.16, cls="in"))
    parts.append(text(690, 202, "current streak", 11, "#b3b3b9"))
    parts.append(text(690, 252, f"{best} day" if best == 1 else f"{best} days", 26, "#f4f4f6", 800, delay=0.22, cls="in"))
    parts.append(text(690, 272, "longest streak", 11, "#b3b3b9"))
    return svg(900, 300, "contributions and streak", "".join(parts))


def build_projects_header() -> str:
    return svg(900, 62, "projects", heading("projects", "selected work"))


def wrap(value: str, width: int) -> list[str]:
    words = value.split()
    lines, current = [], ""
    for word in words:
        trial = word if not current else current + " " + word
        if len(trial) <= width:
            current = trial
        else:
            lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines[:2]


def build_projects_row(projects: list[dict]) -> str:
    width = 412 * len(projects) + 8 * (len(projects) - 1)
    parts = []
    for index, project in enumerate(projects):
        x = index * 420
        parts.append(f'<g transform="translate({x} 0)">')
        parts.append('<rect x="0.5" y="0.5" width="411" height="143" rx="12" fill="#070709" stroke="#17171b"/>')
        parts.append(text(22, 34, project["name"], 16, RED, 700))
        parts.append('<rect x="318" y="16" width="72" height="20" rx="10" fill="#141418" stroke="#2a2a30"/>')
        parts.append(text(354, 30, "Work", 11, "#c2c2c8", anchor="middle"))
        lines = wrap(project["description"], 48)
        parts.append(text(22, 66, lines[0], 13, "#b0b0b6"))
        if len(lines) > 1:
            parts.append(text(22, 86, lines[1], 13, "#b0b0b6"))
        tag_x = 22
        for tag in project["tags"][:3]:
            parts.append(f'<circle cx="{tag_x + 4}" cy="116" r="3.5" fill="{RED}"/>')
            parts.append(text(tag_x + 14, 120, tag, 12, "#c2c2c8"))
            tag_x += 18 + len(tag) * 7 + 12
        parts.append("</g>")
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="144" viewBox="0 0 {width} 144" role="img" aria-label="projects">'
        f"<style>text{{font-family:{FONT}}}</style>{''.join(parts)}</svg>"
    )


def build_social(label: str) -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="210" height="46" viewBox="0 0 210 46" role="img" aria-label="{esc(label)}">'
        f"<style>text{{font-family:{FONT}}}</style>"
        f'<rect x="0.5" y="0.5" width="209" height="45" rx="10" fill="#0b0b0d" stroke="#1b1b20"/>'
        f'{text(105, 29, label, 14, "#e6e6ea", 700, anchor="middle")}</svg>'
    )


def build_footer(stats: dict) -> str:
    total = stats["contributions"]
    parts = [
        text(30, 36, "$", 15, RED, 700),
        text(48, 36, "git push", 15, "#f4f4f6", 700),
        text(128, 36, "origin main", 15, "#d2d2d7", 700),
        text(30, 62, f"Writing objects: 100% ({total}/{total}), done.", 13, "#c6c6cb"),
        text(870, 62, PROFILE["username"], 12, RED, anchor="end"),
    ]
    for index in range(44):
        fill = RED if index < 41 else "#3a0d11"
        parts.append(f'<rect x="{30 + index * 18}" y="84" width="12" height="12" rx="2" fill="{fill}"/>')
    return svg(900, 120, "git push origin main", "".join(parts))


def write(name: str, content: str) -> None:
    path = ASSETS / name if name.endswith(".svg") else ROOT / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    print(f"wrote {path.relative_to(ROOT)}")


def readme(projects: list[dict]) -> str:
    rows = [projects[i : i + 2] for i in range(0, len(projects), 2)]
    lines = [
        '<p align="center">',
        '  <img src="./assets/hero.svg" alt="portrait and name made of contribution squares" width="900" />',
        "</p>",
        "",
        '<p align="center">',
        '  <img src="./assets/about.svg" alt="about" width="900" />',
        "</p>",
        "",
        '<p align="center">',
        '  <img src="./assets/stack.svg" alt="stack" width="900" />',
        "</p>",
        "",
        '<p align="center">',
        '  <img src="./assets/stats-langs.svg" alt="stats and languages" width="900" />',
        "</p>",
        "",
        '<p align="center">',
        '  <img src="./assets/streak.svg" alt="contributions and streak" width="900" />',
        "</p>",
        "",
        '<p align="center">',
        '  <img src="./assets/projects-header.svg" alt="projects" width="900" />',
        "</p>",
        "",
    ]
    for index, row in enumerate(rows, start=1):
        width = 832 if len(row) == 2 else 412
        lines += [
            '<p align="center">',
            f'  <a href="{row[0]["href"]}"><img src="./assets/projects-row-{index}.svg" alt="projects" width="{width}" /></a>',
            "</p>",
            "",
        ]
    socials = [
        ("Website", PROFILE["website"], "social-1.svg"),
        ("GitHub", f"https://github.com/{PROFILE['username']}", "social-2.svg"),
        ("LinkedIn", PROFILE["linkedin"], "social-3.svg"),
        ("Email", f"mailto:{PROFILE['email']}", "social-4.svg"),
    ]
    lines.append('<p align="center">')
    for label, href, filename in socials:
        lines.append(f'  <a href="{href}"><img src="./assets/{filename}" alt="{label}" width="210" /></a>')
    lines += [
        "</p>",
        "",
        '<p align="center">',
        '  <img src="./assets/footer.svg" alt="git push origin main" width="900" />',
        "</p>",
        "",
    ]
    return "\n".join(lines)


def preview_html(stats: dict) -> str:
    images = [
        "hero.svg",
        "about.svg",
        "stack.svg",
        "stats-langs.svg",
        "streak.svg",
        "projects-header.svg",
        "projects-row-1.svg",
        "projects-row-2.svg",
    ]
    cards = "\n".join(f'<img src="../assets/{name}" alt="{name}" />' for name in images)
    socials = "".join(
        f'<img src="../assets/social-{index}.svg" alt="social" />' for index in range(1, 5)
    )
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{esc(PROFILE["username"])} · local preview</title>
  <style>
    :root {{ color-scheme: dark; }}
    * {{ box-sizing: border-box; }}
    body {{ margin: 0; background: #0d1117; color: #e6edf3; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; }}
    header {{ height: 62px; display: flex; align-items: center; gap: 18px; padding: 0 24px; border-bottom: 1px solid #21262d; background: #010409; }}
    header strong {{ font-size: 14px; }}
    nav {{ display: flex; gap: 18px; color: #8b949e; font-size: 14px; }}
    nav span.active {{ color: #e6edf3; border-bottom: 2px solid #f78166; padding-bottom: 18px; }}
    main {{ display: grid; grid-template-columns: 260px minmax(0, 900px); gap: 28px; max-width: 1240px; margin: 0 auto; padding: 28px 24px 64px; }}
    .avatar {{ width: 260px; height: 260px; border-radius: 50%; object-fit: cover; object-position: center 16%; border: 1px solid #30363d; }}
    h1 {{ margin: 16px 0 0; font-size: 26px; line-height: 1.2; }}
    .login {{ margin: 0; color: #8b949e; font-size: 20px; font-weight: 300; }}
    .bio {{ color: #e6edf3; line-height: 1.45; }}
    .meta {{ color: #8b949e; font-size: 14px; line-height: 1.8; }}
    .meta a {{ color: #2f81f7; text-decoration: none; }}
    .follow {{ margin-top: 12px; width: 100%; background: #21262d; color: #e6edf3; border: 1px solid #30363d; border-radius: 6px; padding: 6px 12px; }}
    .readme {{ display: flex; flex-direction: column; align-items: center; gap: 12px; }}
    .readme {{ width: 100%; }}
    .readme img {{ max-width: 100%; height: auto; }}
    .socials {{ display: flex; gap: 8px; flex-wrap: wrap; justify-content: center; }}
    .socials img {{ width: 156px; }}
    .note {{ color: #8b949e; font-size: 12px; }}
    @media (max-width: 900px) {{ main {{ grid-template-columns: 1fr; }} .avatar {{ width: 180px; height: 180px; }} }}
  </style>
</head>
<body>
  <header>
    <strong>GitHub</strong>
    <nav>
      <span class="active">Overview</span>
      <span>Repositories {stats["repos"]}</span>
      <span>Projects</span>
      <span>Packages</span>
      <span>Stars {stats["stars"]}</span>
    </nav>
  </header>
  <main>
    <aside>
      <img class="avatar" src="../assets/portrait.jpg?v={int((ROOT / PROFILE["portrait"]).stat().st_mtime)}" alt="{esc(PROFILE["name"])}" />
      <h1>{esc(PROFILE["name"])}</h1>
      <p class="login">{esc(PROFILE["username"])}</p>
      <button class="follow">Follow</button>
      <p class="bio">{esc(PROFILE["bio"])}</p>
      <p class="meta">{stats["followers"]} followers · {stats["following"]} following</p>
      <p class="meta">
        <a href="{esc(PROFILE["website"])}">www.devmuhammad.com</a><br />
        <a href="{esc(PROFILE["linkedin"])}">LinkedIn</a><br />
        <a href="mailto:{esc(PROFILE["email"])}">{esc(PROFILE["email"])}</a>
      </p>
      <p class="note">Local preview only. Nothing has been pushed.</p>
    </aside>
    <section class="readme">
      {cards}
      <div class="socials">{socials}</div>
      <img src="../assets/footer.svg" alt="footer" />
    </section>
  </main>
</body>
</html>
"""


def main() -> None:
    ASSETS.mkdir(exist_ok=True)
    stats = live_stats()
    projects = PROFILE["projects"]
    write("hero.svg", build_hero())
    write("about.svg", build_about())
    write("stack.svg", build_stack())
    write("stats-langs.svg", build_stats(stats))
    write("streak.svg", build_streak(stats))
    write("projects-header.svg", build_projects_header())
    rows = [projects[index : index + 2] for index in range(0, len(projects), 2)]
    for index, row in enumerate(rows, start=1):
        write(f"projects-row-{index}.svg", build_projects_row(row))
    for index, label in enumerate(("Website", "GitHub", "LinkedIn", "Email"), start=1):
        write(f"social-{index}.svg", build_social(label))
    write("footer.svg", build_footer(stats))
    write("README.md", readme(projects))
    preview = ROOT / "preview" / "index.html"
    preview.write_text(preview_html(stats), encoding="utf-8")
    print(f"wrote {preview.relative_to(ROOT)}")
    print(
        f"live github: {stats['followers']} followers, {stats['repos']} repos, {stats['contributions']} contributions"
    )


if __name__ == "__main__":
    main()
