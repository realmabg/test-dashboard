"""Shiny layout for the Division I tab."""

from shiny import ui
from pages.source_dates import game_day


def make_division_i_tab(sidebar, content):
    return ui.div(
        {"id": "d1-tab", "class": "tab-panel"},
        ui.div({"class": "body-grid"}, sidebar, content),
    )


def snapshot_note(ratings_day, box_day, retrieved_at):
    local_day = retrieved_at.tz_convert("America/Los_Angeles").date()
    return ui.div(
        f"Ratings through {game_day(ratings_day)} · Box scores through {game_day(box_day)} "
        f"* Shot tracking and archetypes updated on {game_day(local_day)}",
        class_="sb-snapshot-note",
    )
