import datetime
import random
import re
import sys
from xml.sax.saxutils import escape

WEEKS, CELL, STEP, X0, Y0 = 53, 10, 13, 81, 122
FRAME, PAUSE = 0.11, 25
BG, LINE, EMPTY = '#0b1220', '#243049', '#161f33'
TEXT, MUTED, CYAN, ACCENT = '#e6edf7', '#8b9ab5', '#38bdf8', '#34d399'
LEVELS = {'FIRST_QUARTILE': '#0c4a6e', 'SECOND_QUARTILE': '#0369a1', 'THIRD_QUARTILE': '#0ea5e9', 'FOURTH_QUARTILE': '#7dd3fc'}
LEVEL_NAMES = ('NONE', *LEVELS)
MONO = "ui-monospace,SFMono-Regular,Menlo,Consolas,'DejaVu Sans Mono',monospace"
SANS = "-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif"


def text(x, y, value, size, fill, font, weight=400):
    return f'<text x="{x}" y="{y}" font-family="{font}" font-size="{size}" font-weight="{weight}" fill="{fill}">{escape(value)}</text>'


def animate(attribute, values, key_times, duration):
    return (f'<animate attributeName="{attribute}" calcMode="discrete" dur="{duration:.2f}s" repeatCount="indefinite" '
            f'values="{";".join(map(str, values))}" keyTimes="{";".join(f"{t:.4f}" for t in key_times)}"/>')


def size(eaten):
    return min(14, 4 + eaten // 10)


def path_to_food(head, cells, food, blocked):
    """Breadth-first search, picking at random among the closest food so every run differs."""
    paths, frontier, found = {head: []}, [head], []
    closest = None
    while frontier and (closest is None or len(paths[frontier[0]]) <= closest + 1):
        position = frontier.pop(0)
        if position in food and position != head:
            found.append(position)
            closest = len(paths[position]) if closest is None else closest
        col, row = position
        neighbours = [(col + 1, row), (col - 1, row), (col, row + 1), (col, row - 1)]
        random.shuffle(neighbours)
        for neighbour in neighbours:
            if neighbour in cells and neighbour not in paths and neighbour not in blocked:
                paths[neighbour] = paths[position] + [neighbour]
                frontier.append(neighbour)
    return paths[random.choice(found)] if found else []


def wander(cells):
    food = {position for position, color in cells.items() if color != EMPTY}
    route = [random.choice(sorted(cells))]
    total = len(food)
    food.discard(route[0])
    while food:
        body = set(route[-size(total - len(food)):-1])
        steps = path_to_food(route[-1], cells, food, body) or path_to_food(route[-1], cells, food, set())
        for step in steps:
            route.append(step)
            food.discard(step)
    return route


def board(weeks):
    cells = {(col, day['weekday']): LEVELS.get(day['contributionLevel'], EMPTY)
             for col, week in enumerate(weeks[-WEEKS:]) for day in week['contributionDays']}
    route = wander(cells)
    frames = len(route) + PAUSE
    duration = frames * FRAME
    first_visit = {}
    for index, position in enumerate(route):
        first_visit.setdefault(position, index)
    body, eaten_at = '', []
    for position, color in cells.items():
        x, y = X0 + position[0] * STEP, Y0 + position[1] * STEP
        eats = ''
        if color != EMPTY:
            index = first_visit[position]
            eaten_at.append(index)
            if index:
                eats = animate('fill', [color, EMPTY], [0, index / frames], duration)
            else:
                color = EMPTY
        body += f'<rect x="{x}" y="{y}" width="{CELL}" height="{CELL}" rx="2" fill="{color}">{eats}</rect>'
    eaten_at.sort()

    length = size(len(eaten_at))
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


def header(weeks, total):
    grid = ''.join(f'<path d="M{x} 0V262" stroke="{LINE}" opacity=".35"/>' for x in range(0, 851, 34))
    grid += ''.join(f'<path d="M0 {y}H850" stroke="{LINE}" opacity=".35"/>' for y in range(8, 262, 34))
    body = (f'<rect width="850" height="262" rx="14" fill="{BG}"/>{grid}'
            f'<rect x="{X0 - 12}" y="{Y0 - 12}" width="{WEEKS * STEP + 21}" height="{7 * STEP + 21}" rx="10" fill="{BG}" stroke="{LINE}"/>'
            + f'<g text-anchor="middle">{text(425, 52, "Renan Santos", 36, TEXT, SANS, 700)}'
            + text(425, 80, 'Software Engineer  ·  Backend  ·  AI  ·  Geospatial', 14, CYAN, MONO) + '</g>'
            + f'<rect x="397" y="92" width="56" height="3" rx="1.5" fill="{ACCENT}"/>'
            + f'<g text-anchor="middle">{text(425, 246, f"{total:,} contributions in the last year", 13, MUTED, MONO)}</g>'
            + board(weeks))
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 850 262" width="850" height="262" role="img" '
            f'aria-label="Renan Santos, Software Engineer. A snake eats the contribution graph: {total:,} contributions in the last year.">{body}</svg>')


def calendar(page):
    """Reads the public profile calendar, so the numbers match what visitors see on GitHub."""
    total = int(re.search(r'([\d,]+)\s+contributions?\s+in the last year', page).group(1).replace(',', ''))
    weeks = {}
    for cell in re.findall(r'<td[^>]*data-date=[^>]*>', page):
        date = datetime.date.fromisoformat(re.search(r'data-date="([^"]+)"', cell).group(1))
        level = int(re.search(r'data-level="(\d)"', cell).group(1))
        weekday = date.isoweekday() % 7
        sunday = date - datetime.timedelta(days=weekday)
        weeks.setdefault(sunday, []).append({'weekday': weekday, 'contributionLevel': LEVEL_NAMES[level]})
    if not weeks:
        raise SystemExit('No calendar cells found: GitHub may have changed the page')
    return [{'contributionDays': weeks[sunday]} for sunday in sorted(weeks)], total


if __name__ == '__main__':
    source, target = sys.argv[1:]
    with open(source) as file:
        weeks, total = calendar(file.read())
    with open(target, 'w') as file:
        file.write(header(weeks, total))
