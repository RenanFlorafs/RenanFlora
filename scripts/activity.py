"""Run locally with an authenticated gh: private repositories are not visible to the Actions token."""
import datetime
import subprocess
from pathlib import Path

from header import ACCENT, BG, CYAN, LINE, MONO, MUTED, SANS, text


def count(query):
    command = ['gh', 'api', '-X', 'GET', f'search/{query[0]}', '-f', f'q={query[1]}', '-F', 'per_page=1', '--jq', '.total_count']
    return int(subprocess.check_output(command, text=True))


def main():
    login, today = 'RenanFlorafs', datetime.date.today()
    period = f'{today - datetime.timedelta(days=365)}..{today}'
    tiles = [
        ('commits', count(('commits', f'author:{login} author-date:{period}')), CYAN),
        ('pull requests opened', count(('issues', f'type:pr author:{login} created:{period}')), CYAN),
        ('pull requests reviewed', count(('issues', f'type:pr reviewed-by:{login} -author:{login} created:{period}')), ACCENT),
    ]
    body = f'<rect x=".5" y=".5" width="849" height="169" rx="12" fill="{BG}" stroke="{LINE}"/>'
    for index, (label, value, color) in enumerate(tiles):
        x = 142 + index * 283
        body += f'<g text-anchor="middle">{text(x, 80, f"{value:,}", 46, color, SANS, 700)}{text(x, 110, label, 13, MUTED, MONO)}</g>'
    note = f'last 12 months · public and private repositories · updated {today:%b %Y}'
    body += f'<path d="M24 132H826" stroke="{LINE}"/><g text-anchor="middle">{text(425, 155, note, 11.5, MUTED, MONO)}</g>'
    summary = ', '.join(f'{value} {label}' for label, value, _ in tiles)
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 850 170" width="850" height="170" role="img" aria-label="Last 12 months: {summary}">{body}</svg>'
    (Path(__file__).parent.parent / 'assets' / 'activity.svg').write_text(svg)


if __name__ == '__main__':
    main()
