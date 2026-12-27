"""Render source dates without using checkout or dashboard build timestamps."""
import pandas as pd
from shiny import ui


def game_day(value):
    # Coverage dates are calendar days, not midnight UTC timestamps.
    day = pd.to_datetime(value, errors="coerce")
    return f"{day:%b} {day.day}, {day.year}" if pd.notna(day) else "date unavailable"


def source_date(label, value):
    timestamp = pd.to_datetime(value, utc=True, errors="coerce")
    if pd.isna(timestamp):
        return ui.span(f"{label} · Update date unavailable")
    local = timestamp.tz_convert("America/Los_Angeles")
    return ui.span(
        f"{label} ",
        ui.tags.time(game_day(local), datetime=local.date().isoformat()),
    )


def dashboard_source_dates(division_i, division_ii_file, historical_season, shot_day=None):
    d1 = (ui.span(f"Shot tracking through {game_day(shot_day)}") if shot_day else
          source_date("Shot tracking updated on", division_i))
    d2 = "Division II · 2025–26 archive"
    d3 = "Division III · 2025–26 archive"
    archive = "Historical players through 2025–26"
    return {
        "ratings": [ui.output_ui("ratings_last_updated", inline=True)],
        "d1": [d1, source_date(" · Archetypes updated on", division_i)],
        "d2": [d2],
        "d3": [d3],
        "sim-beta": [d1, archive],
        "hist": [archive, d1],
        "triton": [ui.output_text("mold_header_date", inline=True)],
        "info": ["Eight Division I archetypes"],
        "wl": [ui.output_text("watchlist_date", inline=True), source_date("Archetypes updated on", division_i), d2, d3],
    }
