"""The task table as an image: four totals, then one card per section."""
from myteamstat.agent.claude.board import SECTIONS, Board
from myteamstat.images.canvas import MARGIN, WIDTH, Canvas
from myteamstat.themes import Theme

TITLES = {"running": "Running", "remaining": "Remaining", "done": "Done", "failed": "Failed"}
EMPTY = {"running": "Nothing is running", "remaining": "No planned steps left",
         "done": "Nothing finished yet", "failed": "No failures"}
TOTAL_LABELS = {"running": "now", "remaining": "steps left", "done": "today", "failed": "today"}

HEADER, TOTALS, HEADING, ROW, GAP = 120, 132, 64, 68, 24
RIGHT = WIDTH - MARGIN - 28


def _card_height(rows: list) -> int:
    return HEADING + max(1, len(rows)) * ROW + 10


def draw_task_table(board: Board, theme: Theme) -> bytes:
    colors = theme.colors
    height = HEADER + TOTALS + sum(GAP + _card_height(board.rows[name]) for name in SECTIONS) + MARGIN
    canvas = Canvas(height, colors["background"])
    canvas.text(MARGIN, 62, "Claude tasks", 40, colors["text"], bold=True)
    canvas.text(WIDTH - MARGIN, 64, f"Updated {board.updated}", 22, colors["muted"], anchor="rm")

    space = 20
    width = (WIDTH - 2 * MARGIN - 3 * space) / 4
    for index, name in enumerate(SECTIONS):
        x = MARGIN + index * (width + space)
        canvas.box(x, HEADER, width, TOTALS, colors["card"])
        canvas.text(x + 24, HEADER + 52, str(board.counts[name]), 46, colors[name], bold=True)
        canvas.text(x + 24, HEADER + 100, f"{TITLES[name]} {TOTAL_LABELS[name]}"
                    if name != "remaining" else TOTAL_LABELS[name].capitalize(),
                    20, colors["muted"], width=width - 40)

    y = HEADER + TOTALS + GAP
    for name in SECTIONS:
        rows = board.rows[name]
        tall = _card_height(rows)
        canvas.box(MARGIN, y, WIDTH - 2 * MARGIN, tall, colors["card"])
        canvas.box(MARGIN, y + 20, 6, 28, colors[name], 3)
        canvas.text(MARGIN + 28, y + 34, TITLES[name], 26, colors[name], bold=True)
        if name != "remaining":
            canvas.text(RIGHT - 150, y + 34, "STARTED", 16, colors["muted"], anchor="rm")
            canvas.text(RIGHT, y + 34, "TIME", 16, colors["muted"], anchor="rm")
        middle = y + HEADING + ROW / 2
        if not rows:
            canvas.text(MARGIN + 28, middle, EMPTY[name], 22, colors["muted"])
        for row in rows:
            canvas.line([(MARGIN + 28, middle - ROW / 2), (RIGHT, middle - ROW / 2)],
                        colors["line"], 1)
            _draw_row(canvas, row, name, middle, colors)
            middle += ROW
        y += tall + GAP
    return canvas.png()


def _draw_row(canvas: Canvas, row, section: str, y: float, colors: dict) -> None:
    canvas.icon(section, MARGIN + 44, y, colors[section], colors["card"])
    left, space = MARGIN + 78, 640 if section != "remaining" else 850
    if row.steps:
        space = 400
        done, planned = row.steps
        canvas.bar(560, y - 6, 170, 12, done / planned, colors[section], colors["line"])
        canvas.text(744, y, f"{done}/{planned}", 20, colors["muted"])
    if row.note:
        canvas.text(left, y - 13, row.name, 23, colors["text"], width=space)
        canvas.text(left, y + 16, row.note, 18, colors["muted"], width=space)
    else:
        canvas.text(left, y, row.name, 23, colors["text"], width=space)
    canvas.text(RIGHT - 150, y, row.started, 21, colors["muted"], anchor="rm")
    canvas.text(RIGHT, y, row.time, 21, colors["text"], anchor="rm")
