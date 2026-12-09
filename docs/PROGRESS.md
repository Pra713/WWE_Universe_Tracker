# WWE Universe Tracker — Build Progress & Tracker

Use this file to track progress across sessions. Update the status and notes after completing and verifying each step.

**Current Phase:** Step 8 code complete — ready for final verification & cloud deployment

---

## Build Steps Checklist

| Step | Title | Status | Verification Command / Check |
| :--- | :--- | :--- | :--- |
| **Step 1** | Project Setup, Tooling & Reference Data | `[x] Done` | `pytest` + `ruff check .` |
| **Step 2** | Domain Models & Local Storage Repository (CSV / Excel) | `[x] Done` | `pytest tests/test_models.py tests/test_local_repo.py` + `ruff check .` |
| **Step 3** | Core Business Logic Services (Matches, Reordering, Titles, Stats) | `[x] Done` | `pytest` + `ruff check .` |
| **Step 4** | Streamlit App Shell & Page 1 (View Shows, Start Show, Add Match) | `[x] Done` | `pytest` + `ruff check .` + `streamlit run app.py` |
| **Step 5** | Full Match Editing & Reordering UI (Within & Across Shows) | `[x] Done` | `pytest` + `ruff check .` + `streamlit run app.py` |
| **Step 6** | Page 2 (Championships & MitB) & Page 3 (Roster Statistics) | `[x] Done` | `pytest` + `ruff check .` + `streamlit run app.py` |
| **Step 7** | Google Drive / Google Sheets Backend & CSV/Excel Import-Export | `[x] Done` | `pytest` + `ruff check .` + live Google Sheet sync verified |
| **Step 8** | Android Mobile Polish & Free Deployment (Streamlit Community Cloud) | `[~] Ready to Verify` | `pytest` + `ruff check .` + open live URL on laptop & Android |

---

## Step Details

### Step 1: Project Setup, Tooling & Reference Data
- [x] Create dedicated conda environment (`wwe-tracker`, Python 3.11) and install dependencies (`pip install -e ".[dev]"`)
- [x] Add `.gitignore`, `pyproject.toml`, `requirements.txt`, `.streamlit/config.toml`, `.streamlit/secrets.toml.example`
- [x] Create `src/wwe_tracker/` (`config.py`, `models/`, `storage/`, `services/`, `ui/`) and `tests/` package layout + `app.py`
- [x] Reference CSV files ready in `data/`: `roster.csv`, `shows.csv`, `match_types.csv`, `titles.csv`
- [x] Add smoke test (`tests/test_smoke.py`) and verify `pytest` + `ruff check .`

### Step 2: Domain Models & Local Storage Repository (CSV / Excel)
- [x] Define Pydantic models (`Wrestler`, `ShowTemplate`, `MatchType`, `Title`, `ShowEvent`, `Match`, `TitleAdjustment`, `ChampionRecord`, `RosterStat`) + shared coercion helpers
- [x] Define abstract `BaseRepository` and canonical `TABLE_COLUMNS` schema map (`storage/schemas.py`)
- [x] Implement `LocalFileRepository` supporting CSV folder & single Excel `.xlsx` workbook with identical schemas
- [x] Write tests (`tests/test_models.py`, `tests/test_local_repo.py`) verifying `data/` loading and CSV/Excel round-trip persistence — verified with `pytest` and `ruff check .`

### Step 3: Core Business Logic Services
- [x] Implement `match_service`: start show, delete show, add match (default Normal, 2 teams × 1), edit match, delete match, move up/down within show & across adjacent shows, direct move to show
- [x] Implement `title_service`: chronological replay of pre-Show #1 initial holders, match wins/defenses, and post-show `Set`/`Vacate`/`Cash-In` adjustments (`cash_in_mitb`)
- [x] Implement `stats_service`: compute Wins, Losses, Draws, Matches, Win % (ignoring `Scheduled` blank-winner matches)
- [x] Implement `sync_service`: unified `sync_derived_tables` to keep `current_champions` and `roster_stats` consistent
- [x] Write `pytest` coverage (`test_match_service.py`, `test_title_service.py`, `test_stats_service.py`) — verified with `pytest` and `ruff check .`

### Step 4: Streamlit App Shell & Page 1 (Core Workflow)
- [x] Update `app.py` with `st.navigation` multi-page shell (Shows & Matches, Championships & MitB, Roster Stats)
- [x] Implement Page 1 (`ui/shows_page.py`): view historical shows & matches (latest expanded first)
- [x] Implement "Start a New Show" picker from `shows.csv` and dynamic "Add Match to Latest Show" form (defaults: `Normal`, `2` teams × `1` wrestler, optional reward, 3-state winner, optional note)
- [x] Add UI helper & AppTest smoke coverage (`tests/test_ui_components.py`) — verified with `pytest`, `ruff check .`, and `streamlit run app.py`

### Step 5: Full Match Editing & Reordering UI + Data Utilities
- [x] Add ability to add a match to any previous show (both via Target Show selector and inline `➕ Add Match to This Show` inside each show)
- [x] Add in-place Edit Match (using shared `_render_match_fields` helper) and Delete Match (with inline confirmation) + Delete Empty Show
- [x] Add Move Up / Move Down controls with clear boundary labels (`⬆️ Prev Show` / `⬇️ Next Show`) and direct show reassignment in Edit mode
- [x] Add **Newest show first** toggle (default `False`) and handicap match support (only 1 wrestler per team compulsory)
- [x] Add **Data & Backup** page (`ui/data_page.py`, `services/backup_service.py`) for Excel/CSV-ZIP Export, Import, and Clear/Reset Universe — verified with `pytest`, `ruff check .`, and `streamlit run app.py`

### Step 6: Page 2 (Championships & MitB) & Page 3 (Roster Statistics)
- [x] Build Championships & MitB page (`ui/titles_page.py`) showing all 6 championships + `Men's MitB` + `Women's MitB`, `Vacant` status, won-on show, defenses, initial/mid-universe Set & Vacate controls, MitB Cash-In flow, and adjustment undo log
- [x] Build Roster Statistics page (`ui/stats_page.py`) with summary metrics, search, sorting, and filters (`Gender`, `Tier`, `Team`, `Active only`)
- [x] Add unit & AppTest coverage for `delete_title_adjustment`, `filter_roster_stats`, and all 4 pages — verified with `pytest`, `ruff check .`, and `streamlit run app.py`

### Step 7: Google Drive / Google Sheets Backend & CSV/Excel Import-Export
- [x] Document Google Cloud Service Account + Google Sheet sharing setup (`docs/GOOGLE_DRIVE_SETUP.md`)
- [x] Implement `GoogleSheetsRepository` (`storage/gsheets_repo.py`) with in-memory caching, auto-seeding from `data/*.csv`, `ensure_all_tabs()`, and `refresh_cache()`
- [x] Wire secrets-based `gsheets` vs `local` backend selection (`ui/components.py`), sidebar & Data page Refresh/Sync controls, and mock unit tests (`tests/test_gsheets_repo.py`) — verified live with Google Drive

### Step 8: Android Mobile Polish & Free Cloud Deployment
- [x] Optimize `GoogleSheetsRepository.write_table` to skip unchanged tables and avoid unnecessary `clear()` calls (tested in `tests/test_gsheets_repo.py`)
- [x] Add mobile-friendly touch target & responsive padding CSS in `app.py`
- [x] Add `README.md` and `docs/DEPLOYMENT.md` for GitHub + Streamlit Community Cloud deployment and Android Home Screen pinning — ready for final verification & deploy

---

## Session Log & Decisions

- **2026-12-03:** Architecture finalized and saved to `docs/ARCHITECTURE.md`.
  - Confirmed 3-state Winner (`Scheduled` / blank, `Completed` / winning team, `Draw` / no contest).
  - Confirmed support for initial champions or vacant titles before Show #1, plus mid-universe adjustments.
  - Confirmed single Google Sheet workbook on Google Drive with identical schema consistency across CSV, Excel, and Google Sheets.
- **2026-12-06:** Analyzed user-provided `data/` files (`roster.csv`, `shows.csv`, `match_types.csv`, `titles.csv`) and aligned `docs/ARCHITECTURE.md` & `docs/PROGRESS.md`:
  - Aligned schemas to single-column `shows` (`Shows`), `match_types` (`match_types`), and `titles` (`Titles`).
  - `titles.csv` updated by user to 8 entries (including `Men's MitB`, `Women's MitB`, and consistent `Tag Team Championship` casing), making it the single source of truth for all titles & MitB rewards.
  - Confirmed `Character` in `roster.csv` as the unique key and display name for wrestlers.
  - Confirmed pre-Show #1 initial champions and mid-universe adjustments are stored in `title_adjustments`.
- **2026-12-06 (Step 1):** Created project scaffolding (`.gitignore`, `pyproject.toml`, `requirements.txt`, `.streamlit/config.toml`, `.streamlit/secrets.toml.example`, `src/wwe_tracker/` package structure, `app.py`, and `tests/test_smoke.py`). User verified Step 1 in `wwe-tracker` conda environment.
- **2026-12-06 (Step 2):** Implemented Pydantic models (`models/reference.py`, `models/tracker.py`, `models/validators.py`), canonical `TABLE_COLUMNS` (`storage/schemas.py`), `BaseRepository` (`storage/base.py`), `LocalFileRepository` for CSV & Excel (`storage/local_repo.py`), and tests (`tests/test_models.py`, `tests/test_local_repo.py`). Verified passing `pytest` and `ruff check .`.
- **2026-12-06 (Step 3):** Implemented `match_service.py`, `title_service.py`, `stats_service.py`, `sync_service.py`, and unit tests (`test_match_service.py`, `test_title_service.py`, `test_stats_service.py`). Verified passing `pytest` and `ruff check .`.
- **2026-12-06 (Step 4):** Built Streamlit `st.navigation` shell (`app.py`), shared UI helpers (`ui/components.py`), Page 1 core workflow (`ui/shows_page.py`), Page 2/3 previews (`ui/titles_page.py`, `ui/stats_page.py`), and `tests/test_ui_components.py`. Verified passing `pytest`, `ruff check .`, and `streamlit run app.py`.
- **2026-12-06 (Step 5):** Added full match editing, deletion with confirmation, within-show & cross-show Move Up/Down (`⬆️ Prev Show` / `⬇️ Next Show`), target-show & inline previous-show match adding, empty show deletion, handicap match support (1 compulsory wrestler per team), chronological default history order, `Data & Backup` page (`backup_service.py`, `data_page.py`), and `st.session_state` flash feedback across reruns. Verified passing.
- **2026-12-06 (Step 6):** Built full Page 2 (`ui/titles_page.py`: Championships & MitB cards, initial/mid-universe Set & Vacate, MitB Cash-In, adjustment undo) and Page 3 (`ui/stats_page.py`: summary metrics, search, Gender/Tier/Team/Active filters, sorting), plus `delete_title_adjustment`, `filter_roster_stats`, and multi-page `AppTest` checks. Verified passing.
- **2026-12-06 (Step 7):** Implemented `GoogleSheetsRepository` (`storage/gsheets_repo.py`) with caching, automatic reference CSV seeding, and URL/ID parsing; wired `st.secrets` backend switching and Google Drive Refresh/Sync controls into `app.py` and `data_page.py`; added `tests/test_gsheets_repo.py` and `docs/GOOGLE_DRIVE_SETUP.md`. Verified live Google Drive sync after fixing `.streamlit/secrets.toml` TOML syntax and system clock sync.
- **2026-12-06 (Step 8):** Added Google Sheets write optimization (skips unchanged derived tables and redundant `clear()` calls), added mobile touch-target CSS polish in `app.py`, and created `README.md` + `docs/DEPLOYMENT.md`. Verified passing `pytest` and `ruff check .`.
- **2026-12-08 (Enhancement):** Added **📜 Match History** tabular page (`ui/history_page.py`, `build_match_history` & `filter_match_history` in `match_service.py`) displaying all historical matches chronologically from start to end with multi-wrestler filtering (Any / All selected), Show & Result filters, and tests.
