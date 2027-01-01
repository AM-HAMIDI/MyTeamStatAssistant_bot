"""The daily summary as an image."""
from myteamstat.agent.claude.board import duration
from myteamstat.images.canvas import MARGIN, WIDTH, Canvas
from myteamstat.summary import GITHUB_LABELS, MAX_PROJECTS, Summary
from myteamstat.themes import Theme

HEADER, TOTALS, HEADING, ROW, GAP = 120, 132, 64, 56, 24
LEFT, RIGHT = MARGIN + 28, WIDTH - MARGIN - 28
BAR = 470  # where bars begin


def draw_summary(summary: Summary, theme: Theme) -> bytes:
    colors = theme.colors
    projects = summary.projects[:MAX_PROJECTS]
    sections = [("Projects today", "running", len(projects) or 1)]
    if summary.usage:
        sections.append(("Claude usage", "remaining", len(summary.usage)))
    if summary.github:
        sections.append(("GitHub", "done", len(summary.github)))
    height = HEADER + TOTALS + MARGIN + sum(GAP + HEADING + rows * ROW + 14 for *_, rows in sections)
    canvas = Canvas(height, colors["background"])
    canvas.text(MARGIN, 62, "Daily summary", 40, colors["text"], bold=True)
    canvas.text(WIDTH - MARGIN, 64, summary.day, 22, colors["muted"], anchor="rm")

    width = (WIDTH - 2 * MARGIN - 40) / 3
    for index, (value, label, color) in enumerate((
            (str(summary.done), "Tasks done", "done"), (str(summary.failed), "Tasks failed", "failed"),
            (duration(summary.seconds) if summary.seconds else "0m", "Claude worked", "running"))):
        x = MARGIN + index * (width + 20)
        canvas.box(x, HEADER, width, TOTALS, colors["card"])
        canvas.text(x + 24, HEADER + 52, value, 44, colors[color], bold=True, width=width - 40)
        canvas.text(x + 24, HEADER + 100, label, 20, colors["muted"])

    y = HEADER + TOTALS + GAP
    for title, color, rows in sections:
        canvas.box(MARGIN, y, WIDTH - 2 * MARGIN, HEADING + rows * ROW + 14, colors["card"])
        canvas.box(MARGIN, y + 20, 6, 28, colors[color], 3)
        canvas.text(LEFT, y + 34, title, 26, colors[color], bold=True)
        middle = y + HEADING + ROW / 2
        if title == "GitHub":
            for key, value in summary.github.items():
                canvas.text(LEFT, middle, GITHUB_LABELS[key], 22, colors["text"])
                canvas.text(RIGHT, middle, value, 24, colors["text"], bold=True, anchor="rm")
                middle += ROW
        elif title == "Claude usage":
            for name, used, resets in summary.usage:
                shade = "failed" if used >= 95 else "remaining" if used >= 80 else "running"
                canvas.text(LEFT, middle, f"{name}: {used:.0f}%", 22, colors["text"])
                canvas.bar(BAR - 170, middle - 7, 400, 14, used / 100, colors[shade], colors["line"])
                canvas.text(RIGHT, middle, resets, 20, colors["muted"], anchor="rm")
                middle += ROW
        else:
            if not projects:
                canvas.text(LEFT, middle, "No finished tasks yet", 22, colors["muted"])
            longest = max((project.seconds for project in projects), default=0) or 1
            for project in projects:
                canvas.text(LEFT, middle, project.name, 22, colors["text"], width=BAR - LEFT - 20)
                canvas.bar(BAR, middle - 7, 270, 14, project.seconds / longest,
                           colors["running"], colors["line"])
                tasks = "1 task" if project.tasks == 1 else f"{project.tasks} tasks"
                canvas.text(RIGHT - 110, middle, tasks, 20, colors["muted"], anchor="rm")
                canvas.text(RIGHT, middle, duration(project.seconds), 21, colors["text"], anchor="rm")
                middle += ROW
        y += HEADING + rows * ROW + 14 + GAP
    return canvas.png()
