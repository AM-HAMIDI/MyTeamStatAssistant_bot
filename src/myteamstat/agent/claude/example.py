"""An invented task table, for theme previews and the pictures in the README."""
from myteamstat.agent.claude.board import Board, Row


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
