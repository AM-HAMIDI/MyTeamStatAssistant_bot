"""Invented data, for theme previews and the pictures in the README."""
from myteamstat.agent.claude.board import Board, Row
from myteamstat.summary import Project, Summary


def example_board() -> Board:
    return Board(
        rows={
            "running": [Row("#24 my-app", "Add a payment page", "18m", "14:12", (2, 5)),
                        Row("↳ Explore", "", "6m", "14:24")],
            "remaining": [Row("Connect the payment API", "my-app"), Row("Write tests", "my-app")],
            "done": [Row("#23 api-server", "Rename config keys", "4m", "13:26"),
                     Row("#21 website", "Fix the header on phones", "12m", "11:20")],
            "failed": [Row("#22 my-app", "Update dependencies (rate limit)", "2m", "12:00")],
        },
        counts={"running": 1, "remaining": 2, "done": 9, "failed": 1}, updated="14:30:00")


def example_summary() -> Summary:
    return Summary(
        day="Friday, 1 January", done=9, failed=1, seconds=11520,
        projects=[Project("my-app", 5, 6480), Project("website", 3, 3600),
                  Project("api-server", 2, 1440)],
        usage=[("5-hour", 62, "resets in 1h 20m"), ("weekly", 18, "resets in 4d 6h")],
        github={"incoming": "2", "mine": "3", "refused": "1", "unread": "4"})
