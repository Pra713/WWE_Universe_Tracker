# WWE Universe Tracker — Build Progress & Tracker

Use this file to track progress across sessions. Update the status and notes after completing and verifying each step.

**Current Phase:** Ready to start **Step 1**

---

## Build Steps Checklist

| Step | Title | Status | Verification Command / Check |
| :--- | :--- | :--- | :--- |
| **Step 1** | Project Setup, Tooling & Reference Data | `[ ] Not Started` | `pytest` + `ruff check .` |
| **Step 2** | Domain Models & Local Storage Repository (CSV / Excel) | `[ ] Not Started` | `pytest tests/test_models.py tests/test_local_repo.py` |
| **Step 3** | Core Business Logic Services (Matches, Reordering, Titles, Stats) | `[ ] Not Started` | `pytest` (all unit tests pass) |
| **Step 4** | Streamlit App Shell & Page 1 (View Shows, Start Show, Add Match) | `[ ] Not Started` | `streamlit run app.py` — create show & add match |
| **Step 5** | Full Match Editing & Reordering UI (Within & Across Shows) | `[ ] Not Started` | `streamlit run app.py` — edit, delete, move up/down & across shows |
| **Step 6** | Page 2 (Championships & MitB) & Page 3 (Roster Statistics) | `[ ] Not Started` | `streamlit run app.py` — verify title updates, initial/vacate, W/L/D stats |
| **Step 7** | Google Drive / Google Sheets Backend & CSV/Excel Import-Export | `[ ] Not Started` | Switch backend to `gsheets` & verify live Google Sheet sync |
| **Step 8** | Android Mobile Polish & Free Deployment (Streamlit Community Cloud) | `[ ] Not Started` | Open live HTTPS URL on laptop & Android phone |

---

## Step Details

### Step 1: Project Setup, Tooling & Reference Data
- [ ] Create Python virtual environment and install dependencies (`pyproject.toml`, `requirements.txt`)
- [ ] Add `.gitignore`, `.streamlit/config.toml`, `.streamlit/secrets.toml.example`
- [ ] Create `src/wwe_tracker/` and `tests/` package layout
- [x] Reference CSV files ready in `data/`: `roster.csv`, `shows.csv`, `match_types.csv`, `titles.csv`
- [ ] Add smoke test and verify `pytest` + `ruff check .`

### Step 2: Domain Models & Local Storage Repository (CSV / Excel)
- [ ] Define Pydantic models (`Wrestler`, `ShowTemplate`, `MatchType`, `Title`, `ShowEvent`, `Match`, `TitleAdjustment`, `ChampionRecord`, `RosterStat`)
- [ ] Define abstract `BaseRepository`
- [ ] Implement `LocalFileRepository` supporting CSV folder & single Excel `.xlsx` workbook with identical schemas
- [ ] Write and run tests verifying `data/` loading (`roster.csv`, `shows.csv`, `match_types.csv`, `titles.csv`) and round-trip persistence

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
