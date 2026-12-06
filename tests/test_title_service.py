"""Unit tests for championship and Money in the Bank title replay logic."""

import shutil
from pathlib import Path

import pytest

from wwe_tracker.config import DATA_DIR, REFERENCE_FILES
from wwe_tracker.services import (
    add_match,
    add_title_adjustment,
    cash_in_mitb,
    delete_title_adjustment,
    move_match,
    start_new_show,
)
from wwe_tracker.storage import LocalFileRepository


def _make_repo(tmp_path: Path) -> LocalFileRepository:
    for filename in REFERENCE_FILES.values():
        shutil.copy(DATA_DIR / filename, tmp_path / filename)
    return LocalFileRepository(tmp_path, file_format="csv")


def test_initial_champions_defenses_title_change_and_mitb(tmp_path: Path) -> None:
    """Title engine tracks initial holders, defenses, tag champs, draws, and MitB cash-ins."""
    repo = _make_repo(tmp_path)

    # Set initial champion before Show #1
    add_title_adjustment(
        repo,
        title_name="World Heavyweight Championship",
        action="Set",
        holders=["Gunther"],
        after_show_event_id="",
        note="Starting champ",
    )

    show1 = start_new_show(repo, "RAW")
    # Successful defense
    add_match(
        repo,
        show_event_id=show1.show_event_id,
        teams=[["Gunther"], ["Jey Uso"]],
        reward="World Heavyweight Championship",
        result_status="Completed",
        winner_team=1,
    )
    # Tag Team Championship won by 2-person team
    add_match(
        repo,
        show_event_id=show1.show_event_id,
        match_type="Tag Team",
        num_teams=2,
        wrestlers_per_team=2,
        teams=[["Jeff Hardy", "Matt Hardy"], ["Bubba Ray Dudley", "D-Von Dudley"]],
        reward="Tag Team Championship",
        result_status="Completed",
        winner_team=1,
    )
    # Draw keeps title with current champion without incrementing defenses
    add_match(
        repo,
        show_event_id=show1.show_event_id,
        teams=[["Gunther"], ["CM Punk"]],
        reward="World Heavyweight Championship",
        result_status="Draw",
    )
    # Scheduled match has no effect
    add_match(
        repo,
        show_event_id=show1.show_event_id,
        teams=[["Cody Rhodes"], ["Roman Reigns"]],
        reward="Undisputed WWE Championship",
        result_status="Scheduled",
    )

    champions = {c.title_name: c for c in repo.load_current_champions()}
    assert champions["World Heavyweight Championship"].holders == ["Gunther"]
    assert champions["World Heavyweight Championship"].defenses == 1
    assert champions["World Heavyweight Championship"].won_on_show == "Initial"
    assert champions["Tag Team Championship"].holders == ["Jeff Hardy", "Matt Hardy"]
    assert champions["Tag Team Championship"].won_on_show == "RAW (#1)"
    assert champions["Undisputed WWE Championship"].status == "Vacant"

    # Show 2: Women's MitB won, Men's MitB won and cashed in
    show2 = start_new_show(repo, "Money in the Bank")
    add_match(
        repo,
        show_event_id=show2.show_event_id,
        match_type="Ladder Match",
        num_teams=4,
        wrestlers_per_team=1,
        teams=[["Rhea Ripley"], ["Liv Morgan"], ["Becky Lynch"], ["Iyo Sky"]],
        reward="Women's MitB",
        result_status="Completed",
        winner_team=4,
    )
    add_match(
        repo,
        show_event_id=show2.show_event_id,
        match_type="Ladder Match",
        num_teams=2,
        wrestlers_per_team=1,
        teams=[["CM Punk"], ["LA Knight"]],
        reward="Men's MitB",
        result_status="Completed",
        winner_team=1,
    )

    champions = {c.title_name: c for c in repo.load_current_champions()}
    assert champions["Women's MitB"].holders == ["Iyo Sky"]
    assert champions["Women's MitB"].category == "MitB"
    assert champions["Men's MitB"].holders == ["CM Punk"]

    cash_in_mitb(
        repo,
        mitb_title_name="Men's MitB",
        target_title_name="World Heavyweight Championship",
        cash_in_holder="CM Punk",
        after_show_event_id=show2.show_event_id,
    )
    champions = {c.title_name: c for c in repo.load_current_champions()}
    assert champions["World Heavyweight Championship"].holders == ["CM Punk"]
    assert champions["World Heavyweight Championship"].won_on_show == (
        "Money in the Bank (#2) (Cash-In)"
    )
    assert champions["Men's MitB"].status == "Vacant"


def test_reordering_title_matches_recomputes_current_champion(tmp_path: Path) -> None:
    """Swapping chronological order of title wins updates who holds the belt now."""
    repo = _make_repo(tmp_path)
    start_new_show(repo, "RAW")

    m1 = add_match(
        repo,
        teams=[["John Cena"], ["The Rock"]],
        reward="Undisputed WWE Championship",
        result_status="Completed",
        winner_team=1,
    )
    m2 = add_match(
        repo,
        teams=[["John Cena"], ["Randy Orton"]],
        reward="Undisputed WWE Championship",
        result_status="Completed",
        winner_team=2,
    )
    assert {c.title_name: c.holders for c in repo.load_current_champions()}[
        "Undisputed WWE Championship"
    ] == ["Randy Orton"]

    # Move m2 before m1 -> John Cena wins last and holds the title
    move_match(repo, m2.match_id, "up")
    champions = {c.title_name: c for c in repo.load_current_champions()}
    assert champions["Undisputed WWE Championship"].holders == ["John Cena"]
    assert m1.match_id != m2.match_id


def test_vacate_and_validation_errors(tmp_path: Path) -> None:
    """Vacating clears holder and unknown title/empty holders raise ValueError."""
    repo = _make_repo(tmp_path)
    add_title_adjustment(
        repo,
        title_name="Intercontinental Championship",
        action="Set",
        holders=["Bron Brekker"],
        after_show_event_id="",
    )
    add_title_adjustment(
        repo,
        title_name="Intercontinental Championship",
        action="Vacate",
        after_show_event_id="",
    )
    champions = {c.title_name: c for c in repo.load_current_champions()}
    assert champions["Intercontinental Championship"].status == "Vacant"

    with pytest.raises(ValueError, match="Unknown title"):
        add_title_adjustment(repo, title_name="Fake Belt", action="Set", holders=["John Cena"])

    with pytest.raises(ValueError, match="At least one holder"):
        add_title_adjustment(
            repo,
            title_name="Intercontinental Championship",
            action="Set",
            holders=[],
        )


def test_delete_title_adjustment_recomputes_champions(tmp_path: Path) -> None:
    """Removing a manual adjustment restores the prior title state."""
    repo = _make_repo(tmp_path)
    adj = add_title_adjustment(
        repo,
        title_name="Intercontinental Championship",
        action="Set",
        holders=["Bron Brekker"],
        after_show_event_id="",
    )
    assert {c.title_name: c.holders for c in repo.load_current_champions()}[
        "Intercontinental Championship"
    ] == ["Bron Brekker"]

    delete_title_adjustment(repo, adj.adjustment_id)
    assert {c.title_name: c.status for c in repo.load_current_champions()}[
        "Intercontinental Championship"
    ] == "Vacant"

    with pytest.raises(ValueError, match="not found"):
        delete_title_adjustment(repo, "missing_adj")
