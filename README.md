# WWE Universe Tracker

A portable Python web application for tracking your WWE Universe shows, matches, championships, Money in the Bank briefcases, and wrestler win/loss/draw statistics across laptop and Android phone — backed by Google Sheets on Google Drive (or local CSV/Excel).

---

## Features

- **Shows & Matches (`🎬 Shows & Matches`):**
  - Start new shows from `data/shows.csv`.
  - Add matches with reactive team/wrestler builders (defaults to **Normal**, **2 teams**, **1 wrestler per team**; supports multi-team, tag, and handicap matches).
  - Three winner states: **Blank (Scheduled)**, **Choose Winner**, or **Draw / No Contest**.
  - Edit, delete, add to any historical show, and move matches up/down within a show or across adjacent shows.
- **Championships & MitB (`🏆 Championships & MitB`):**
  - Live tracking of all championships plus `Men's MitB` and `Women's MitB`.
  - Supports pre-Show #1 initial champions, vacant titles, mid-universe title changes, and one-click MitB cash-ins.
- **Roster Statistics (`📊 Roster Stats`):**
  - Automatic Wins, Losses, Draws, Total Matches, and Win % for every wrestler in `data/roster.csv`, with search, sorting, and Gender / Tier / Team filters.
- **Data & Backup (`💾 Data & Backup`):**
  - Export full snapshots to Excel (`.xlsx`) or CSV `.zip`, restore from backups, reset/clear universe progress, and sync with Google Drive.

---

## Quick Start (Local)

```bat
conda activate wwe-tracker
pip install -e ".[dev]"
pytest
ruff check .
streamlit run app.py
```

---

## Documentation

- [Architecture & Data Schemas](docs/ARCHITECTURE.md)
- [Build Progress Tracker](docs/PROGRESS.md)
- [Google Drive / Google Sheets Setup](docs/GOOGLE_DRIVE_SETUP.md)
- [Free Cloud Deployment & Android Guide](docs/DEPLOYMENT.md)
