"""Shiny layout for the Division I tab."""

from shiny import ui


def make_division_i_tab(sidebar, content):
    return ui.div(
        {"id": "d1-tab", "class": "tab-panel"},
        ui.div({"class": "body-grid"}, sidebar, content),
    )


def snapshot_note(ratings_day, box_day, retrieved_at):
    local_day = retrieved_at.tz_convert("America/Los_Angeles").date().isoformat()
    return ui.div(
        f"Ratings through {ratings_day} · Box scores through {box_day} "
        f"* Shot tracking and archetypes updated on {local_day}",
        class_="sb-snapshot-note",
    )
