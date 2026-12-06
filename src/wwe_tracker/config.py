"""Application configuration and workspace paths."""

from dataclasses import dataclass
from pathlib import Path
from typing import Literal

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data"

REFERENCE_FILES = {
    "roster": "roster.csv",
    "shows": "shows.csv",
    "match_types": "match_types.csv",
    "titles": "titles.csv",
}


@dataclass(frozen=True)
class AppConfig:
    """Runtime configuration for storage backend and data directory."""

    storage_backend: Literal["local", "gsheets"] = "local"
    local_format: Literal["csv", "excel"] = "csv"
    data_dir: Path = DATA_DIR
    excel_filename: str = "wwe_universe.xlsx"
    spreadsheet_id: str = ""
