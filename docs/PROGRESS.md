# WWE Universe Tracker — Build Progress & Tracker

Use this file to track progress across sessions. Update the status and notes after completing and verifying each step.

**Current Phase:** Step 2 code complete — awaiting verification, then **Step 3**

---

## Build Steps Checklist

| Step | Title | Status | Verification Command / Check |
| :--- | :--- | :--- | :--- |
| **Step 1** | Project Setup, Tooling & Reference Data | `[x] Done` | `pytest` + `ruff check .` |
| **Step 2** | Domain Models & Local Storage Repository (CSV / Excel) | `[~] Ready to Verify` | `pytest tests/test_models.py tests/test_local_repo.py` + `ruff check .` |
| **Step 3** | Core Business Logic Services (Matches, Reordering, Titles, Stats) | `[ ] Not Started` | `pytest` (all unit tests pass) |
| **Step 4** | Streamlit App Shell & Page 1 (View Shows, Start Show, Add Match) | `[ ] Not Started` | `streamlit run app.py` — create show & add match |
| **Step 5** | Full Match Editing & Reordering UI (Within & Across Shows) | `[ ] Not Started` | `streamlit run app.py` — edit, delete, move up/down & across shows |
| **Step 6** | Page 2 (Championships & MitB) & Page 3 (Roster Statistics) | `[ ] Not Started` | `streamlit run app.py` — verify title updates, initial/vacate, W/L/D stats |
| **Step 7** | Google Drive / Google Sheets Backend & CSV/Excel Import-Export | `[ ] Not Started` | Switch backend to `gsheets` & verify live Google Sheet sync |
| **Step 8** | Android Mobile Polish & Free Deployment (Streamlit Community Cloud) | `[ ] Not Started` | Open live HTTPS URL on laptop & Android phone |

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
- [x] Write tests (`tests/test_models.py`, `tests/test_local_repo.py`) verifying `data/` loading and CSV/Excel round-trip persistence — ready for verification

### Step 3: Core Business Logic Services
- [ ] Implement `match_service`: start show, add match (default Normal, 2 teams × 1), edit match, delete match, move up/down within show, move to previous/next show
- [ ] Implement `title_service`: chronological replay of `Initial Holders` + `matches` + `title_adjustments` for Championships & Men's/Women's MitB
- [ ] Implement `stats_service`: compute Wins, Losses, Draws, Matches, Win % (ignoring `Scheduled` blank-winner matches)
- [ ] Write thorough `pytest` coverage for all edge cases

### Step 4: Streamlit App Shell & Page 1 (Core Workflow)
- [ ] Create `app.py` with responsive navigation (Shows & Matches, Championships, Roster Stats)
- [ ] Implement Page 1 view of historical shows & matches
- [ ] Implement "Start New Show" and "Add Match to Latest Show" form with dynamic team/wrestler pickers and 3-state Winner selector

### Step 5: Full Match Editing & Reordering UI
- [ ] Add ability to add a match to any previous show
- [ ] Add in-place Edit Match and Delete Match (with confirmation)
- [ ] Add Move Up / Move Down controls (within show and across previous/next show)

### Step 6: Page 2 (Championships & MitB) & Page 3 (Roster Statistics)
- [ ] Build Championships page showing all titles + Men's/Women's MitB, Vacant indicators, and manual Set/Vacate/Cash-In controls
- [ ] Build Roster Statistics page with search, sorting, and filters (`Gender`, `Tier`, `Team`)
- [ ] Confirm `current_champions` and `roster_stats` stay automatically updated in storage

### Step 7: Google Drive / Google Sheets Backend & CSV/Excel Import-Export
- [ ] Document & guide Google Cloud Service Account + Google Sheet sharing setup
- [ ] Implement `GoogleSheetsRepository` with Streamlit caching & batch writes
- [ ] Add CSV/Excel import & export utilities in the UI

### Step 8: Android Mobile Polish & Free Cloud Deployment
- [ ] Optimize card layouts, controls, and spacing for Android phone screens
- [ ] Push to GitHub and deploy to Streamlit Community Cloud with `st.secrets`
- [ ] Verify end-to-end on laptop and Android phone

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
- **2026-12-06 (Step 2):** Implemented Pydantic models (`models/reference.py`, `models/tracker.py`, `models/validators.py`), canonical `TABLE_COLUMNS` (`storage/schemas.py`), `BaseRepository` (`storage/base.py`), `LocalFileRepository` for CSV & Excel (`storage/local_repo.py`), and tests (`tests/test_models.py`, `tests/test_local_repo.py`). Pending test verification.
