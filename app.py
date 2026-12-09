"""Streamlit entry point for the WWE Universe Tracker."""

import sys
from pathlib import Path

import streamlit as st

SRC_DIR = Path(__file__).resolve().parent / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from wwe_tracker import __version__  # noqa: E402
from wwe_tracker.storage import GoogleSheetsRepository  # noqa: E402
from wwe_tracker.ui import (  # noqa: E402
    get_repository,
    render_data_page,
    render_history_page,
    render_shows_page,
    render_stats_page,
    render_titles_page,
)
from wwe_tracker.ui.components import get_backend_label  # noqa: E402


def _inject_mobile_styles() -> None:
    """Apply lightweight CSS tweaks for comfortable touch targets on Android phones."""
    st.markdown(
        """
        <style>
        div.stButton > button, div.stDownloadButton > button {
            min-height: 2.6rem;
        }
        div[data-testid="stRadio"] > div {
            flex-wrap: wrap;
            gap: 0.4rem;
        }
        @media (max-width: 640px) {
            .block-container {
                padding-top: 1.5rem;
                padding-left: 0.9rem;
                padding-right: 0.9rem;
            }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def main() -> None:
    """Configure app shell and multi-page navigation."""
    st.set_page_config(
        page_title="WWE Universe Tracker",
        page_icon="🏆",
        layout="centered",
    )
    _inject_mobile_styles()

    repo = get_repository()

    def page_shows() -> None:
        render_shows_page(repo)

    def page_history() -> None:
        render_history_page(repo)

    def page_titles() -> None:
        render_titles_page(repo)

    def page_stats() -> None:
        render_stats_page(repo)

    def page_data() -> None:
        render_data_page(repo)

    navigation = st.navigation(
        [
            st.Page(page_shows, title="Shows & Matches", icon="🎬", url_path="shows"),
            st.Page(page_history, title="Match History", icon="📜", url_path="history"),
            st.Page(page_titles, title="Championships & MitB", icon="🏆", url_path="titles"),
            st.Page(page_stats, title="Roster Stats", icon="📊", url_path="stats"),
            st.Page(page_data, title="Data & Backup", icon="💾", url_path="data"),
        ]
    )

    with st.sidebar:
        st.caption(f"WWE Universe Tracker v{__version__}")
        st.caption(f"Storage: **{get_backend_label(repo)}**")
        if isinstance(repo, GoogleSheetsRepository) and st.button(
            "🔄 Refresh from Drive",
            use_container_width=True,
        ):
            repo.refresh_cache()
            st.rerun()

    navigation.run()


if __name__ == "__main__":
    main()
