"""Streamlit UI pages and reusable components."""

from wwe_tracker.ui.components import get_repository
from wwe_tracker.ui.data_page import render_data_page
from wwe_tracker.ui.history_page import render_history_page
from wwe_tracker.ui.shows_page import render_shows_page
from wwe_tracker.ui.stats_page import render_stats_page
from wwe_tracker.ui.titles_page import render_titles_page

__all__ = [
    "get_repository",
    "render_data_page",
    "render_history_page",
    "render_shows_page",
    "render_stats_page",
    "render_titles_page",
]
