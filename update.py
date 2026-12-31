"""Redraw the contributions chart in index.html from the public GitHub profile."""
import re
import urllib.request
from datetime import date
from pathlib import Path

USER = "p1erremonreal"
PAGE = Path(__file__).with_name("index.html")
CELL, PITCH = 10, 13


def fetch_days():
    """Return [(date, level 0-4, count)], oldest first."""
    url = f"https://github.com/users/{USER}/contributions"
    with urllib.request.urlopen(url, timeout=30) as response:
        html = response.read().decode()
    counts = dict(re.findall(r'<tool-tip[^>]*\bfor="([^"]+)"[^>]*>(No|[\d,]+) contribution', html))
    days = []
    for cell in re.findall(r"<td[^>]*\bdata-date=[^>]*>", html):
        attr = dict(re.findall(r'([\w-]+)="([^"]*)"', cell))
        count = counts[attr["id"]].replace("No", "0").replace(",", "")
        days.append((date.fromisoformat(attr["data-date"]), int(attr["data-level"]), int(count)))
    if len(days) < 365:
        raise SystemExit(f"expected a year of days, got {len(days)}; GitHub's page may have changed")
    return sorted(days)


def plural(count):
    return f"{count:,} contribution{'' if count == 1 else 's'}"


def draw(days):
    first = days[0][0]  # GitHub's calendar always starts on a Sunday
    total = f"{plural(sum(count for *_, count in days))} in the last year"
    cells = []
    for day, level, count in days:
        week, weekday = divmod((day - first).days, 7)
        label = f"{plural(count)} on {day:%b} {day.day} {day.year}".lower()
        cells.append(f'<rect class="l{level}" x="{week * PITCH}" y="{weekday * PITCH}" data-label="{label}"/>')
    width = week * PITCH + CELL
    height = 6 * PITCH + CELL
    return "\n".join([
        f'<svg viewBox="0 0 {width} {height}" style="max-width: {width}px" role="img" aria-label="github: {total}">',
        *cells,
        "</svg>",
        f'<p id="count">{total}</p>',
    ])


page = PAGE.read_text()
chart = draw(fetch_days())
page, found = re.subn(r"(<!-- chart -->\n).*?(<!-- /chart -->)", lambda m: f"{m[1]}{chart}\n{m[2]}", page, flags=re.S)
if found != 1:
    raise SystemExit("chart markers not found in index.html")
PAGE.write_text(page)
