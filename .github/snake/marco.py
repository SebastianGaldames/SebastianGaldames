"""Puts the generated snake inside the comic panel, with its months,
and makes it grow as it eats.

Usage: python marco.py <snake.svg> <output.svg> [YYYY-MM-DD]
"""
import datetime
import pathlib
import re
import sys

CELL = 16  # Size of a day in the snake's own drawing.
SCALE = 1.25
LEFT, TOP = 92, 78  # Where the first day goes in the panel.
STEP = 100  # Milliseconds the snake takes from one day to the next.
START = 4  # Its length before eating.
MEALS = 3  # How many days it eats for each new piece.
LONGEST = 40  # Pieces it can gain.


def months(columns, today):
    """(column, month) where each month starts; weeks start on Sunday."""
    sunday = today - datetime.timedelta(days=(today.weekday() + 1) % 7)
    first = sunday - datetime.timedelta(weeks=columns - 1)
    found = []
    for column in range(columns):
        month = (first + datetime.timedelta(weeks=column)).month
        if not found or found[-1][1] != month:
            found.append((column, month))
    # A label needs room: drop the first one if the next comes right after,
    # and a last one that would not fit.
    if len(found) > 1 and found[1][0] - found[0][0] < 3:
        found.pop(0)
    if columns - found[-1][0] < 2:
        found.pop()
    return found


def grow(snake):
    """More body as the snake eats: pieces that follow the head's path a step
    behind each other, each one showing up after a few meals."""
    duration = int(re.search(r"\.s\{[^}]*?(\d+)ms", snake).group(1))
    eaten = sorted(float(at) for at in re.findall(r"@keyframes c\w+\{([\d.]+)%", snake))
    pieces = min(len(eaten) // MEALS, LONGEST)
    style, body = "", ""
    for piece in range(pieces):
        at = eaten[(piece + 1) * MEALS - 1]
        gone = 99.6 - 1.5 * piece / pieces  # The tail goes first, before starting over.
        green = 0xD6 - round(0x50 * piece / pieces)
        delay = (START + piece) * STEP - duration
        style += (
            f"@keyframes g{piece}{{0%,{at:.2f}%{{opacity:0}}"
            f"{at + 0.02:.2f}%,{gone:.2f}%{{opacity:1}}{gone + 0.02:.2f}%,100%{{opacity:0}}}}"
        )
        body = (
            f'<rect x="2.8" y="2.8" width="10.4" height="10.4" rx="3.4" fill="#ff{green:02x}0a" '
            f'opacity="0" style="animation:s0 {duration}ms linear {delay}ms infinite,'
            f'g{piece} {duration}ms linear infinite"/>'
        ) + body
    snake = snake.replace("</style>", style + "</style>", 1)
    return snake.replace('<rect class="s s0"', body + '<rect class="s s0"', 1)


def main():
    source, target = map(pathlib.Path, sys.argv[1:3])
    if len(sys.argv) > 3:
        today = datetime.date.fromisoformat(sys.argv[3])
    else:
        today = datetime.datetime.now(datetime.timezone.utc).date()
    snake = grow(source.read_text(encoding="utf-8"))
    box = re.search(r'viewBox="(-?\d+) (-?\d+) (\d+) (\d+)"', snake)
    x, y, width, height = map(int, box.groups())
    columns = (width + 2 * x) // CELL
    inner = snake[snake.index(">", snake.index("<svg")) + 1 : snake.rindex("</svg>")]
    placed = (
        f'<svg x="{LEFT + x * SCALE}" y="{TOP + y * SCALE}" width="{width * SCALE}" '
        f'height="{height * SCALE}" viewBox="{x} {y} {width} {height}">{inner}</svg>'
    )
    labels = "".join(
        f'<use href="#mes{month}" x="{LEFT + column * CELL * SCALE:g}" y="{TOP - 14}"/>'
        for column, month in months(columns, today)
    )
    panel = pathlib.Path(__file__).with_name("marco.svg").read_text(encoding="utf-8")
    panel = panel.replace("<!--MESES-->", labels).replace("<!--SNAKE-->", placed)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(panel, encoding="utf-8")


main()
