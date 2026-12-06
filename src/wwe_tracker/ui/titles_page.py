"""Page 2: Championships & Money in the Bank holders, initial setup, vacate, and cash-ins."""

import streamlit as st

from wwe_tracker.models import ChampionRecord, ShowEvent, TitleAdjustment
from wwe_tracker.services import (
    add_title_adjustment,
    cash_in_mitb,
    compute_current_champions,
    delete_title_adjustment,
)
from wwe_tracker.storage import BaseRepository
from wwe_tracker.ui.components import render_flash, set_flash


def render_titles_page(repo: BaseRepository) -> None:
    """Render Page 2: Championships & MitB status plus manual adjustment tools."""
    st.header("Championships & MitB")
    render_flash("titles_flash")

    titles_ref = repo.load_titles()
    roster_ref = repo.load_roster()
    show_events = repo.load_show_events()
    matches = repo.load_matches()
    adjustments = repo.load_title_adjustments()

    records = compute_current_champions(
        titles=titles_ref,
        show_events=show_events,
        matches=matches,
        title_adjustments=adjustments,
    )

    championships = [r for r in records if r.category != "MitB"]
    mitb_records = [r for r in records if r.category == "MitB"]

    st.subheader("🏆 Championships")
    for record in championships:
        _render_title_card(record)

    st.subheader("💼 Money in the Bank")
    for record in mitb_records:
        _render_title_card(record)

    st.divider()
    wrestler_names = [w.character for w in roster_ref]
    _render_set_or_vacate_section(
        repo=repo,
        title_names=[t.name for t in titles_ref],
        wrestler_names=wrestler_names,
        show_events=show_events,
    )
    _render_cash_in_section(
        repo=repo,
        championship_names=[r.title_name for r in championships],
        held_mitb=[r for r in mitb_records if r.status == "Held"],
        show_events=show_events,
    )
    _render_adjustment_history(repo, adjustments, show_events)


def _render_title_card(record: ChampionRecord) -> None:
    icon = "💼" if record.category == "MitB" else "🏆"
    holder_display = ", ".join(record.holders) if record.holders else "Vacant"
    with st.container(border=True):
        st.markdown(f"**{icon} {record.title_name}**")
        if record.status == "Held":
            st.markdown(f"Current Holder: **{holder_display}**")
            detail_parts = []
            if record.won_on_show:
                detail_parts.append(f"Won: {record.won_on_show}")
            if record.category != "MitB":
                detail_parts.append(f"Defenses: {record.defenses}")
            if detail_parts:
                st.caption(" • ".join(detail_parts))
        else:
            st.caption("Current Holder: **Vacant**")


def _render_set_or_vacate_section(
    *,
    repo: BaseRepository,
    title_names: list[str],
    wrestler_names: list[str],
    show_events: list[ShowEvent],
) -> None:
    if not title_names:
        return

    with st.expander("Set Initial Champions / Vacate / Override", expanded=(not show_events)):
        selected_title = st.selectbox(
            "Title / Briefcase",
            options=title_names,
            key="adj_title_name",
        )
        action_label = st.radio(
            "Action",
            options=["Set Holder(s)", "Vacate"],
            horizontal=True,
            key="adj_action",
        )

        timing_options, timing_labels = _build_timing_options(show_events)
        default_timing_idx = 1 if len(timing_options) > 1 else 0
        after_show_id = st.selectbox(
            "Effective Timing",
            options=timing_options,
            index=default_timing_idx,
            format_func=lambda sid: timing_labels[sid],
            key="adj_timing",
        )

        holders: list[str] = []
        if action_label == "Set Holder(s)":
            holders = st.multiselect(
                "Holder(s) — pick 1 for singles or 2+ for tag titles",
                options=wrestler_names,
                key="adj_holders",
            )

        note = st.text_input("Note (optional)", value="", key="adj_note")

        if st.button("Apply Title Change", type="primary", use_container_width=True):
            action = "Vacate" if action_label == "Vacate" else "Set"
            if action == "Set" and not holders:
                st.error("Please select at least one wrestler.")
                return

            add_title_adjustment(
                repo,
                title_name=selected_title,
                action=action,
                holders=holders,
                after_show_event_id=after_show_id,
                note=note.strip(),
            )
            msg = (
                f"Vacated {selected_title}."
                if action == "Vacate"
                else f"Updated {selected_title} holder(s): {', '.join(holders)}."
            )
            set_flash(msg, key="titles_flash")
            st.rerun()


def _render_cash_in_section(
    *,
    repo: BaseRepository,
    championship_names: list[str],
    held_mitb: list[ChampionRecord],
    show_events: list[ShowEvent],
) -> None:
    if not held_mitb or not championship_names:
        return

    with st.expander("💼 Cash In Money in the Bank", expanded=False):
        mitb_options = [record.title_name for record in held_mitb]
        mitb_by_name = {record.title_name: record for record in held_mitb}

        chosen_mitb = st.selectbox(
            "Briefcase",
            options=mitb_options,
            format_func=lambda name: f"{name} ({', '.join(mitb_by_name[name].holders)})",
            key="cashin_mitb",
        )
        mitb_holders = mitb_by_name[chosen_mitb].holders
        cash_in_holder = st.selectbox(
            "Cash-In Winner",
            options=mitb_holders,
            key="cashin_holder",
        )
        target_title = st.selectbox(
            "Target Championship",
            options=championship_names,
            key="cashin_target",
        )

        timing_options, timing_labels = _build_timing_options(show_events)
        default_timing_idx = 1 if len(timing_options) > 1 else 0
        after_show_id = st.selectbox(
            "Cash-In Timing",
            options=timing_options,
            index=default_timing_idx,
            format_func=lambda sid: timing_labels[sid],
            key="cashin_timing",
        )
        note = st.text_input("Cash-In Note (optional)", value="", key="cashin_note")

        if st.button("Execute MitB Cash-In", type="primary", use_container_width=True):
            cash_in_mitb(
                repo,
                mitb_title_name=chosen_mitb,
                target_title_name=target_title,
                cash_in_holder=cash_in_holder,
                after_show_event_id=after_show_id,
                note=note.strip(),
            )
            set_flash(
                f"{cash_in_holder} cashed in {chosen_mitb} to win {target_title}!",
                key="titles_flash",
            )
            st.rerun()


def _render_adjustment_history(
    repo: BaseRepository,
    adjustments: list[TitleAdjustment],
    show_events: list[ShowEvent],
) -> None:
    if not adjustments:
        return

    show_lookup = {
        event.show_event_id: f"After #{event.show_order} — {event.show_name}"
        for event in show_events
    }

    with st.expander(f"Manual Title Adjustments ({len(adjustments)})", expanded=False):
        for adj in reversed(adjustments):
            timing = (
                "Before Show #1 (Initial)"
                if not adj.after_show_event_id
                else show_lookup.get(adj.after_show_event_id, adj.after_show_event_id)
            )
            holders_text = ", ".join(adj.holders) if adj.holders else "Vacant"
            with st.container(border=True):
                st.markdown(f"**{adj.title_name}** — {adj.action}: **{holders_text}**")
                caption = f"{timing}" + (f" • {adj.note}" if adj.note else "")
                st.caption(caption)
                if st.button(
                    "🗑️ Remove Adjustment",
                    key=f"del_adj_{adj.adjustment_id}",
                ):
                    delete_title_adjustment(repo, adj.adjustment_id)
                    set_flash(
                        f"Removed adjustment for {adj.title_name}.",
                        key="titles_flash",
                    )
                    st.rerun()


def _build_timing_options(show_events: list[ShowEvent]) -> tuple[list[str], dict[str, str]]:
    options = [""]
    labels = {"": "Before Show #1 (Initial)"}
    for event in reversed(show_events):
        options.append(event.show_event_id)
        labels[event.show_event_id] = f"After #{event.show_order} — {event.show_name}"
    return options, labels
