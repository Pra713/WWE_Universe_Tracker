"""Data & Backup page: Export, Import, and Clear/Reset Universe."""

import streamlit as st

from wwe_tracker.services import (
    export_universe_csv_zip_bytes,
    export_universe_excel_bytes,
    import_universe_csv_zip_bytes,
    import_universe_excel_bytes,
    reset_universe,
)
from wwe_tracker.storage import BaseRepository, GoogleSheetsRepository
from wwe_tracker.ui.components import get_backend_label, render_flash, set_flash


def render_data_page(repo: BaseRepository) -> None:
    """Render storage status, export, import, and universe reset controls."""
    st.header("Data & Backup")
    st.caption(f"Active storage backend: **{get_backend_label(repo)}**")

    if isinstance(repo, GoogleSheetsRepository):
        _render_gsheets_controls(repo)
        st.divider()

    show_events = repo.load_show_events()
    matches = repo.load_matches()
    adjustments = repo.load_title_adjustments()

    cols = st.columns(3)
    cols[0].metric("Shows", len(show_events))
    cols[1].metric("Matches", len(matches))
    cols[2].metric("Title Adjustments", len(adjustments))

    st.divider()
    _render_export_section(repo)
    st.divider()
    _render_import_section(repo)
    st.divider()
    _render_reset_section(repo)


def _render_gsheets_controls(repo: GoogleSheetsRepository) -> None:
    st.subheader("Google Drive Sync")
    render_flash("data_gsheets_flash")
    col_refresh, col_tabs = st.columns(2)
    with col_refresh:
        if st.button("🔄 Refresh from Drive", use_container_width=True):
            repo.refresh_cache()
            set_flash("Reloaded latest data from Google Drive.", key="data_gsheets_flash")
            st.rerun()
    with col_tabs:
        if st.button("📑 Sync All Sheet Tabs", use_container_width=True):
            repo.ensure_all_tabs()
            set_flash(
                "Verified all 9 tabs exist in your Google Sheet.",
                key="data_gsheets_flash",
            )
            st.rerun()


def _render_export_section(repo: BaseRepository) -> None:
    st.subheader("Export Universe Progress")
    st.caption(
        "Download a complete snapshot (reference lists, shows, matches, champions, and stats)."
    )
    col_xlsx, col_zip = st.columns(2)
    with col_xlsx:
        st.download_button(
            label="📥 Export Excel (.xlsx)",
            data=export_universe_excel_bytes(repo),
            file_name="wwe_universe_backup.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True,
        )
    with col_zip:
        st.download_button(
            label="📦 Export CSV Bundle (.zip)",
            data=export_universe_csv_zip_bytes(repo),
            file_name="wwe_universe_backup.zip",
            mime="application/zip",
            use_container_width=True,
        )


def _render_import_section(repo: BaseRepository) -> None:
    st.subheader("Import Universe Progress")
    st.caption("Restore from a previously exported .xlsx workbook or .zip CSV bundle.")
    render_flash("data_import_flash")

    uploaded = st.file_uploader(
        "Choose a backup file (.xlsx or .zip)",
        type=["xlsx", "zip"],
        key="universe_import_uploader",
    )
    include_ref = st.checkbox(
        "Also overwrite reference tables (roster, shows, match_types, titles)",
        value=False,
        key="import_include_reference",
    )

    if uploaded is not None and st.button(
        "Restore Universe from File",
        type="primary",
        use_container_width=True,
    ):
        raw_bytes = uploaded.getvalue()
        try:
            if uploaded.name.lower().endswith(".xlsx"):
                counts = import_universe_excel_bytes(
                    repo,
                    raw_bytes,
                    include_reference=include_ref,
                )
            else:
                counts = import_universe_csv_zip_bytes(
                    repo,
                    raw_bytes,
                    include_reference=include_ref,
                )
        except Exception as exc:
            st.error(f"Import failed: {exc}")
            return

        _clear_ui_selection_state()
        set_flash(
            f"Restored {counts['show_events']} shows, {counts['matches']} matches, "
            f"and {counts['title_adjustments']} title adjustments.",
            key="data_import_flash",
        )
        st.rerun()


def _render_reset_section(repo: BaseRepository) -> None:
    st.subheader("Reset Universe")
    st.caption(
        "Clears all recorded shows, matches, and title adjustments and resets all titles "
        "to Vacant and stats to 0-0-0. Your reference files (roster, shows, match_types, "
        "titles) are kept intact."
    )
    render_flash("data_reset_flash")

    if not st.session_state.get("confirm_reset_universe", False):
        if st.button("🗑️ Clear Universe & Start From Scratch", use_container_width=True):
            st.session_state["confirm_reset_universe"] = True
            st.rerun()
        return

    st.warning("This will permanently delete all shows, matches, and title history.")
    col_confirm, col_cancel = st.columns(2)
    with col_confirm:
        if st.button(
            "Yes, Clear Everything",
            type="primary",
            use_container_width=True,
        ):
            reset_universe(repo)
            _clear_ui_selection_state()
            st.session_state["confirm_reset_universe"] = False
            set_flash("Universe cleared! Ready to start fresh.", key="data_reset_flash")
            st.rerun()
    with col_cancel:
        if st.button("Cancel", use_container_width=True):
            st.session_state["confirm_reset_universe"] = False
            st.rerun()


def _clear_ui_selection_state() -> None:
    for key in ("editing_match_id", "confirm_delete_match_id", "inline_add_show_id"):
        st.session_state[key] = None
