"""Redraw the contributions charts in index.html from the public GitHub profile."""
import re
import urllib.request
from datetime import date, timedelta
from pathlib import Path

USER = "p1erremonreal"
FIRST_YEAR = 2025  # the year the account was created
PAGE = Path(__file__).with_name("index.html")
CELL, PITCH = 10, 13
TODAY = date.today()


def fetch_days(year=None):
    """Return [(date, level 0-4, count)], oldest first, for a calendar year or the last 12 months."""
    url = f"https://github.com/users/{USER}/contributions"
    if year:
        url += f"?from={year}-01-01&to={year}-12-31"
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


def draw(days, period, hidden=False):
    first = days[0][0]
    sunday = first - timedelta(days=first.isoweekday() % 7)
    total = f"{plural(sum(count for *_, count in days))} in {period}"
    cells = []
    for day, level, count in days:
        week, weekday = divmod((day - sunday).days, 7)
        label = f' data-label="{plural(count)} on {day:%b} {day.day} {day.year}"'.lower() if day <= TODAY else ""
        cells.append(f'<rect class="l{level}" x="{week * PITCH}" y="{weekday * PITCH}"{label}/>')
    width = week * PITCH + CELL
    height = 6 * PITCH + CELL
    return "\n".join([
        f'<div class="chart"{" hidden" if hidden else ""}>',
        f'<svg viewBox="0 0 {width} {height}" style="max-width: {width}px" role="img" aria-label="github: {total}">',
        *cells,
        "</svg>",
        f"<p>{total}</p>",
        "</div>",
    ])


def draw_all():
    years = range(TODAY.year, FIRST_YEAR - 1, -1)
    return "\n".join([
        draw(fetch_days(), "the last year"),
        *(draw(fetch_days(year), year, hidden=True) for year in years),
        '<p class="years">',
        '<button aria-pressed="true">last 12 months</button>',
        *(f'<button aria-pressed="false">{year}</button>' for year in years),
        "</p>",
    ])


page = PAGE.read_text()
charts = draw_all()
page, found = re.subn(r"(<!-- chart -->\n).*?(<!-- /chart -->)", lambda m: f"{m[1]}{charts}\n{m[2]}", page, flags=re.S)
if found != 1:
    raise SystemExit("chart markers not found in index.html")
PAGE.write_text(page)
