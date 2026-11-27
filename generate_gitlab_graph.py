#!/usr/bin/env python3
"""Generate an SVG contribution calendar from an exported GitLab calendar JSON."""
import argparse
import json
from datetime import date, timedelta
from pathlib import Path
from xml.sax.saxutils import escape

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('calendar', type=Path, help='GitLab calendar.json saved from your browser')
parser.add_argument('--output', type=Path, default=Path('assets/gitlab-contributions.svg'))
args = parser.parse_args()
raw = json.loads(args.calendar.read_text(encoding='utf-8'))
if not isinstance(raw, dict):
    parser.error('Expected an object mapping YYYY-MM-DD to contribution counts.')
counts = {}
for key, value in raw.items():
    try:
        day = date.fromisoformat(key)
    except (ValueError, TypeError):
        parser.error(f'Invalid calendar date: {key!r}')
    if type(value) is not int or value < 0:
        parser.error(f'Invalid contribution count for {key}')
    counts[day] = value
end = date.today()
start = end - timedelta(days=364)
first_sunday = start - timedelta(days=(start.weekday() + 1) % 7)
weeks = (end - first_sunday).days // 7 + 1
palette = ['#8993a433', '#9be9a8', '#40c463', '#30a14e', '#216e39']
# Fixed count thresholds ensure colors are comparable across exports.
step, left, top = 14, 35, 29
width = left + weeks * step + 10
parts = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} 164" role="img" aria-labelledby="title">',
         '<title id="title">GitLab contribution calendar, last 365 days</title>',
         '<g font-family="Arial,sans-serif" font-size="10" fill="#858b94">']
for row, label in [(1, 'Mon'), (3, 'Wed'), (5, 'Fri')]:
    parts.append(f'<text x="3" y="{top + row * step + 10}">{label}</text>')
last_month = None
last_label_week = -4
for w in range(weeks):
    for r in range(7):
        day = first_sunday + timedelta(days=w*7+r)
        if not start <= day <= end:
            continue
        if day.month != last_month and w - last_label_week >= 3:
            parts.append(f'<text x="{left+w*step}" y="18">{day.strftime("%b")}</text>')
            last_month, last_label_week = day.month, w
        n = counts.get(day, 0)
        level = 0 if n == 0 else 1 if n <= 3 else 2 if n <= 6 else 3 if n <= 10 else 4
        color = palette[level]
        if level == 0:
            color = '#8993a4'
        opacity = ' fill-opacity="0.20"' if level == 0 else ''
        label = escape(f'{day.isoformat()}: {n} contributions')
        parts.append(f'<rect x="{left+w*step}" y="{top+r*step}" width="11" height="11" rx="2" fill="{color}"{opacity}><title>{label}</title></rect>')
total = sum(n for day, n in counts.items() if start <= day <= end)
parts.append(f'<text x="3" y="151">{total:,} contributions in the last 365 days</text>')
x = width - 122
parts.append(f'<text x="{x}" y="151">Less</text>')
for i, color in enumerate(palette):
    opacity = ' fill-opacity="0.20"' if i == 0 else ''
    if i == 0: color = '#8993a4'
    parts.append(f'<rect x="{x+25+i*13}" y="141" width="10" height="10" rx="2" fill="{color}"{opacity}/>')
parts.append(f'<text x="{x+92}" y="151">More</text></g></svg>')
args.output.parent.mkdir(parents=True, exist_ok=True)
args.output.write_text('\n'.join(parts), encoding='utf-8')
print(f'Generated {args.output} ({total} contributions).')
