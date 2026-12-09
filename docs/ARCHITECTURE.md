# WWE Universe Tracker — Architecture & Design

This document captures the agreed architecture, data schemas, and engineering standards for the WWE Universe Tracker app.

---

## 1. Goals & Constraints

- **Portable Web App:** Responsive UI usable on both a laptop screen and an Android phone (can be pinned to the Android Home Screen).
- **100% Free:** Built, hosted, and operated using free tools and free tiers (Python, Streamlit Community Cloud, GitHub, Google Sheets API on Google Drive).
- **Primary Language:** Python 3.11+.
- **Data Storage & Consistency:** Live data stored in **one Google Sheet workbook on Google Drive** (one tab per table), with **identical table names and column schemas** across Google Sheets, local Excel (`.xlsx`), and local CSV files.
- **Maintainable Best Practices:** Clean layered architecture, strict validation (`pydantic`), pure unit-testable business logic (`pytest`), consistent formatting/linting (`ruff`), and secure secret management.

---

## 2. Locked-In Design Decisions

1. **Three Winner States for Every Match:**
   - **Blank / Unplayed (`Scheduled`):** Match is planned/booked but has not happened yet. Excluded from wins, losses, draws, and title changes.
   - **Winning Team (`Completed`):** One team won. Winning wrestlers get `+1 Win`, opposing wrestlers get `+1 Loss`. If a championship or MitB reward is on the line, the winning team becomes the holder(s).
   - **Draw / No Contest (`Draw`):** All participants get `+1 Draw`. Titles do not change hands.
2. **Initial Champions & Mid-Universe Title Changes:**
   - Championships and MitB briefcases can start either **Vacant** or assigned to **Initial Holders** before Show #1.
   - Mid-universe manual adjustments (vacating due to injury, cashing in MitB, stripping a title) are supported cleanly without breaking match history replay.
3. **Deterministic Derived Tables (Single Source of Truth):**
   - Because past matches can be edited, deleted, or reordered within/across shows, `current_champions` and `roster_stats` are **recomputed chronologically** from `show_events`, `matches`, and initial/manual title adjustments, then written back to storage so the backend tables always stay consistent.
4. **Storage Consistency Across Backends:**
   - One `BaseRepository` interface powers `LocalFileRepository` (CSV/Excel) and `GoogleSheetsRepository` (Google Drive). All backends read/write the exact same table names and column headers.

---

## 3. Layered System Architecture

```text
[ Laptop / Android Phone Browser ]
               │  HTTPS (Responsive Streamlit UI)
               ▼
┌───────────────────────────────────────────────────────────┐
│  Presentation Layer (src/wwe_tracker/ui/)                 │
│  • Page 1: Shows & Matches (history, add, edit, reorder)  │
│  • Page 2: Match History (tabular log & wrestler filter)  │
│  • Page 3: Championships & MitB (current holders/vacate)  │
│  • Page 4: Roster Statistics (W/L/D, filters)             │
│  • Utility: Data & Backup (Import/Export, Sync, Reset)    │
└───────────────────────────┬───────────────────────────────┘
                            │
                            ▼
┌───────────────────────────────────────────────────────────┐
│  Service Layer (src/wwe_tracker/services/)                │
│  • match_service.py  — Show/Match CRUD & reordering       │
│  • title_service.py  — Chronological champion/MitB engine │
│  • stats_service.py  — W/L/D & win % aggregation          │
└───────────────────────────┬───────────────────────────────┘
                            │
                            ▼
┌───────────────────────────────────────────────────────────┐
│  Domain Models (src/wwe_tracker/models/)                  │
│  • Pydantic models with validation & match defaults       │
└───────────────────────────┬───────────────────────────────┘
                            │
                            ▼
┌───────────────────────────────────────────────────────────┐
│  Storage Layer (src/wwe_tracker/storage/)                 │
│  • base.py          — Abstract BaseRepository             │
│  • local_repo.py    — CSV / Excel (.xlsx) backend         │
│  • gsheets_repo.py  — Google Sheets (Google Drive) backend│
└───────────────────────────────────────────────────────────┘
```

---

## 4. Unified Data Schema (Identical Across Google Sheets, Excel, and CSV)

### Input / Reference Tables

| Table / Tab | Columns | Notes |
| :--- | :--- | :--- |
| `roster` | `Character`, `Gender`, `Team`, `Team Type`, `Priority`, `Play as`, `Play Against`, `Familiarity`, `Tier`, `Note`, `Variant`, `Source` | Matches `data/roster.csv` (113 wrestlers: 83 Male, 30 Female; `Character` is the unique key & display name; optional numeric ratings may be blank) |
| `shows` | `Shows` | Matches `data/shows.csv` (11 shows, e.g. `RAW`, `Backlash`, `SummerSlam`, `Wrestlemania`) |
| `match_types` | `match_types` | Matches `data/match_types.csv` (19 match types, starting with `Normal`) |
| `titles` | `Titles` | Matches `data/titles.csv` (8 entries: 6 championships + `Men's MitB` + `Women's MitB`) |

### Operational & Derived Backend Tables

| Table / Tab | Columns | Notes |
| :--- | :--- | :--- |
| `show_events` | `Show Event ID`, `Show Order`, `Show Name`, `Date`, `Note` | Tracks every show run (allows newly started shows with 0 matches & cross-show moves) |
| `matches` | `Match ID`, `Show Event ID`, `Match Order`, `Match Type`, `Num Teams`, `Wrestlers Per Team`, `Teams JSON`, `Matchup`, `Reward`, `Result Status`, `Winner Team`, `Winners`, `Note` | Defaults: `Normal`, `2` teams, `1` wrestler/team. `Reward` can be None or any entry from `titles`. `Result Status` ∈ `{Scheduled, Completed, Draw}` |
| `title_adjustments` | `Adjustment ID`, `Title Name`, `Action`, `Holders`, `After Show Event ID`, `Note` | Stores pre-Show #1 initial champions (`After Show Event ID` blank) and mid-universe `Set`, `Vacate`, or `Cash-In` events |
| `current_champions` | `Title Name`, `Category`, `Holders`, `Status`, `Won On Show`, `Defenses` | Covers every entry in `titles` (championships + MitB). Recomputed & persisted on every match/title update |
| `roster_stats` | `Character`, `Gender`, `Team`, `Tier`, `Wins`, `Losses`, `Draws`, `Matches`, `Win %` | Recomputed & persisted on every match update |

---

## 5. Project Directory Layout

```text
d:\Scripts\Python\Temp\AGY Try 2\
├── app.py                        # Streamlit entry point & navigation
├── pyproject.toml                # Project config, ruff, pytest
├── requirements.txt              # Runtime dependencies for cloud deployment
├── .gitignore                    # Ignores venv, caches, local secrets
├── .streamlit/
│   ├── config.toml               # Theme & layout settings
│   └── secrets.toml.example      # Template for Google credentials
├── docs/
│   ├── ARCHITECTURE.md           # This file
│   └── PROGRESS.md               # Step-by-step checklist & session log
├── data/                         # Local CSV/Excel working files
│   ├── roster.csv                # 113 wrestlers
│   ├── shows.csv                 # 11 shows
│   ├── match_types.csv           # 19 match types
│   └── titles.csv                # 8 titles (6 championships + Men's MitB + Women's MitB)
├── src/
│   └── wwe_tracker/
│       ├── __init__.py
│       ├── config.py
│       ├── models/
│       │   ├── reference.py
│       │   ├── tracker.py
│       │   └── validators.py
│       ├── storage/
│       │   ├── base.py
│       │   ├── local_repo.py
│       │   ├── schemas.py
│       │   └── gsheets_repo.py
│       ├── services/
│       │   ├── match_service.py
│       │   ├── title_service.py
│       │   ├── stats_service.py
│       │   ├── sync_service.py
│       │   └── backup_service.py
│       └── ui/
│           ├── shows_page.py
│           ├── history_page.py
│           ├── titles_page.py
│           ├── stats_page.py
│           ├── data_page.py
│           └── components.py
└── tests/
    ├── test_smoke.py
    ├── test_models.py
    ├── test_local_repo.py
    ├── test_match_service.py
    ├── test_title_service.py
    ├── test_stats_service.py
    ├── test_backup_service.py
    └── test_ui_components.py
```

---

## 6. Tech Stack & Free Hosting

| Role | Package / Service |
| :--- | :--- |
| Language | Python 3.11+ |
| Web UI | `streamlit` |
| Models & Validation | `pydantic` |
| Dataframes & CSV/Excel | `pandas`, `openpyxl` |
| Google Drive / Sheets | `gspread`, `google-auth` |
| Testing | `pytest` |
| Linting & Formatting | `ruff` |
| Version Control & Hosting | GitHub + Streamlit Community Cloud (Free) |
