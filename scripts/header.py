import json
import sys
from xml.sax.saxutils import escape

WEEKS, CELL, STEP, X0, Y0 = 53, 10, 13, 81, 122
FRAME, PAUSE = 0.06, 40
BG, LINE, EMPTY = '#0b1220', '#243049', '#161f33'
TEXT, MUTED, CYAN, ACCENT = '#e6edf7', '#8b9ab5', '#38bdf8', '#34d399'
LEVELS = {'FIRST_QUARTILE': '#0c4a6e', 'SECOND_QUARTILE': '#0369a1', 'THIRD_QUARTILE': '#0ea5e9', 'FOURTH_QUARTILE': '#7dd3fc'}
MONO = "ui-monospace,SFMono-Regular,Menlo,Consolas,'DejaVu Sans Mono',monospace"
SANS = "-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif"


def text(x, y, value, size, fill, font, weight=400):
    return f'<text x="{x}" y="{y}" font-family="{font}" font-size="{size}" font-weight="{weight}" fill="{fill}">{escape(value)}</text>'


def animate(attribute, values, key_times, duration):
    return (f'<animate attributeName="{attribute}" calcMode="discrete" dur="{duration:.2f}s" repeatCount="indefinite" '
            f'values="{";".join(map(str, values))}" keyTimes="{";".join(f"{t:.4f}" for t in key_times)}"/>')


def board(weeks):
    cells = {(col, day['weekday']): LEVELS.get(day['contributionLevel'], EMPTY)
             for col, week in enumerate(weeks[-WEEKS:]) for day in week['contributionDays']}
    route = [(col, row if col % 2 == 0 else 6 - row) for col in range(WEEKS) for row in range(7)]
    frames = len(route) + PAUSE
    duration = frames * FRAME
    body, eaten_at = '', []
    for index, position in enumerate(route):
        color = cells.get(position)
        if color is None:
            continue
        x, y = X0 + position[0] * STEP, Y0 + position[1] * STEP
        eats = ''
        if color != EMPTY:
            eaten_at.append(index)
            if index:
                eats = animate('fill', [color, EMPTY], [0, index / frames], duration)
            else:
                color = EMPTY
        body += f'<rect x="{x}" y="{y}" width="{CELL}" height="{CELL}" rx="2" fill="{color}">{eats}</rect>'

    length = min(14, 4 + len(eaten_at) // 10)
    for segment in reversed(range(length)):
        path = [route[min(max(frame - segment, 0), len(route) - 1)] for frame in range(frames)]
        times = [frame / frames for frame in range(frames)]
        inset = 0 if segment < 4 else 1
        motion = animate('x', [X0 + c * STEP + inset for c, _ in path], times, duration)
        motion += animate('y', [Y0 + r * STEP + inset for _, r in path], times, duration)
        grown = 0
        if segment >= 4 and eaten_at:
            grown = eaten_at[min((segment - 3) * 10, len(eaten_at)) - 1]
        if grown:
            motion += animate('opacity', [0, 1], [0, grown / frames], duration)
        color = '#a7f3d0' if segment == 0 else ACCENT
        body += f'<rect x="{X0 + inset}" y="{Y0 + inset}" width="{CELL - 2 * inset}" height="{CELL - 2 * inset}" rx="3" fill="{color}">{motion}</rect>'
    return body


def header(weeks):
    grid = ''.join(f'<path d="M{x} 0V236" stroke="{LINE}" opacity=".35"/>' for x in range(0, 851, 34))
    grid += ''.join(f'<path d="M0 {y}H850" stroke="{LINE}" opacity=".35"/>' for y in range(8, 236, 34))
    body = (f'<rect width="850" height="236" rx="14" fill="{BG}"/>{grid}'
            f'<rect x="{X0 - 12}" y="{Y0 - 12}" width="{WEEKS * STEP + 21}" height="{7 * STEP + 21}" rx="10" fill="{BG}" stroke="{LINE}"/>'
            + f'<g text-anchor="middle">{text(425, 52, "Renan Santos", 36, TEXT, SANS, 700)}'
            + text(425, 80, 'Software Engineer  ·  Backend  ·  AI  ·  Geospatial', 14, CYAN, MONO) + '</g>'
            + f'<rect x="397" y="92" width="56" height="3" rx="1.5" fill="{ACCENT}"/>'
            + board(weeks))
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 850 236" width="850" height="236" role="img" '
            f'aria-label="Renan Santos, Software Engineer. A snake eats the contribution graph.">{body}</svg>')


if __name__ == '__main__':
    source, target = sys.argv[1:]
    with open(source) as file:
        calendar = json.load(file)['data']['user']['contributionsCollection']['contributionCalendar']
    with open(target, 'w') as file:
        file.write(header(calendar['weeks']))
