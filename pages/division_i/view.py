"""Shiny layout for the Division I tab."""

from shiny import ui
from pages.source_dates import game_day


def make_division_i_tab(sidebar, content):
    return ui.div(
        {"id": "d1-tab", "class": "tab-panel"},
        ui.div({"class": "body-grid"}, sidebar, content),
    )


def snapshot_note(ratings_day, box_day, retrieved_at, shot_day=None):
    local_day = retrieved_at.tz_convert("America/Los_Angeles").date()
    tracking = (f"Shot tracking through {game_day(shot_day)} · Archetypes" if shot_day
                else "Shot tracking and archetypes")
    return ui.div(
        f"Ratings through {game_day(ratings_day)} · Box scores through {game_day(box_day)} "
        f"* {tracking} updated on {game_day(local_day)}",
        class_="sb-snapshot-note",
    )
