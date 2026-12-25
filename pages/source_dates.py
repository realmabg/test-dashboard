"""Render source dates without using checkout or dashboard build timestamps."""
import pandas as pd
from shiny import ui


def source_date(label, value):
    timestamp = pd.to_datetime(value, utc=True, errors="coerce")
    if pd.isna(timestamp):
        return ui.span(f"{label} · Update date unavailable")
    local = timestamp.tz_convert("America/Los_Angeles")
    return ui.span(
        f"{label} ",
        ui.tags.time(local.strftime("%b %d, %Y, %I:%M %p PT"), datetime=timestamp.isoformat()),
    )


def dashboard_source_dates(division_i, division_ii_file, historical_season):
    d1 = source_date("Division I stats last pulled", division_i)
    d2 = "Division II · 2025–26 archive"
    d3 = "Division III · 2025–26 archive"
    archive = "Historical players through 2025–26"
    return {
        "ratings": [ui.output_ui("ratings_last_updated", inline=True)],
        "d1": [d1],
        "d2": [d2],
        "d3": [d3],
        "sim-beta": [d1, archive],
        "hist": [archive, d1],
        "triton": [d1],
        "info": ["Eight Division I archetypes"],
        "wl": [d1, d2, d3],
    }
