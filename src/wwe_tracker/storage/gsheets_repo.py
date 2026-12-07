"""Google Sheets (Google Drive) repository implementation with in-memory caching."""

import math
import re
from collections.abc import Mapping
from numbers import Real
from pathlib import Path
from typing import Any

import gspread
import pandas as pd
from google.oauth2.service_account import Credentials

from wwe_tracker.storage.base import BaseRepository
from wwe_tracker.storage.schemas import ALL_TABLES, REFERENCE_TABLES, TABLE_COLUMNS

GOOGLE_SCOPES = (
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive",
)

_SHEET_ID_PATTERN = re.compile(r"/spreadsheets/d/([a-zA-Z0-9-_]+)")


def extract_spreadsheet_id(id_or_url: str) -> str:
    """Extract a Google Spreadsheet ID from either a raw ID or a full Sheets URL."""
    cleaned = id_or_url.strip()
    match = _SHEET_ID_PATTERN.search(cleaned)
    if match:
        return match.group(1)
    return cleaned


class GoogleSheetsRepository(BaseRepository):
    """Stores universe tables as tabs in a single Google Sheet on Google Drive."""

    def __init__(
        self,
        spreadsheet: Any,
        *,
        seed_dir: Path | None = None,
    ) -> None:
        self.spreadsheet = spreadsheet
        self.seed_dir = Path(seed_dir) if seed_dir is not None else None
        self._table_cache: dict[str, pd.DataFrame] = {}
        self._last_synced_rows: dict[str, list[list[str]]] = {}
        self._worksheets: dict[str, Any] | None = None

    @classmethod
    def from_service_account(
        cls,
        service_account_info: Mapping[str, Any],
        spreadsheet_id: str,
        *,
        seed_dir: Path | None = None,
    ) -> "GoogleSheetsRepository":
        """Authenticate via a Google Service Account mapping and open the target sheet."""
        resolved_id = extract_spreadsheet_id(spreadsheet_id)
        if not resolved_id:
            raise ValueError("Google Spreadsheet ID cannot be empty")
        credentials = Credentials.from_service_account_info(
            dict(service_account_info),
            scopes=GOOGLE_SCOPES,
        )
        client = gspread.authorize(credentials)
        spreadsheet = client.open_by_key(resolved_id)
        return cls(spreadsheet=spreadsheet, seed_dir=seed_dir)

    def refresh_cache(self) -> None:
        """Clear cached worksheets and DataFrames so the next read fetches live Drive data."""
        self._table_cache.clear()
        self._last_synced_rows.clear()
        self._worksheets = None

    def ensure_all_tabs(self) -> None:
        """Ensure all canonical tabs exist in the Google Sheet with header rows."""
        for table_name in ALL_TABLES:
            df = self.read_table(table_name)
            worksheet = self._get_worksheets().get(table_name)
            if worksheet is None:
                self.write_table(table_name, df)

    def read_table(self, table_name: str) -> pd.DataFrame:
        """Read a Google Sheet tab as a DataFrame, using cache and seeding missing inputs."""
        self._validate_table_name(table_name)
        if table_name in self._table_cache:
            return self._table_cache[table_name].copy()

        worksheets = self._get_worksheets()
        worksheet = worksheets.get(table_name)

        if worksheet is None:
            df = self._handle_missing_or_empty_tab(table_name)
            self._table_cache[table_name] = df.copy()
            return df

        raw_values: list[list[str]] = worksheet.get_all_values()
        if not raw_values:
            df = self._handle_missing_or_empty_tab(table_name)
            self._table_cache[table_name] = df.copy()
            return df

        headers = raw_values[0]
        width = len(headers)
        rows = [
            (row + [""] * (width - len(row)))[:width]
            for row in raw_values[1:]
        ]
        df = pd.DataFrame(rows, columns=headers).reindex(columns=TABLE_COLUMNS[table_name])
        self._table_cache[table_name] = df.copy()
        self._last_synced_rows[table_name] = self._stringify_payload(
            self._dataframe_to_rows(table_name, df)
        )
        return df

    def write_table(self, table_name: str, df: pd.DataFrame) -> None:
        """Write a DataFrame to Google Sheets, skipping unchanged tables."""
        self._validate_table_name(table_name)
        canonical_df = df.reindex(columns=TABLE_COLUMNS[table_name])
        payload = self._dataframe_to_rows(table_name, canonical_df)
        str_payload = self._stringify_payload(payload)

        worksheets = self._get_worksheets()
        if (
            table_name in worksheets
            and self._last_synced_rows.get(table_name) == str_payload
        ):
            self._table_cache[table_name] = canonical_df.copy()
            return

        worksheet = self._get_or_create_worksheet(
            table_name,
            rows=max(len(canonical_df) + 20, 50),
            cols=max(len(TABLE_COLUMNS[table_name]), 5),
        )
        previous_rows = self._last_synced_rows.get(table_name)
        if previous_rows is not None and len(str_payload) < len(previous_rows):
            worksheet.clear()

        worksheet.update(payload, value_input_option="RAW")
        self._last_synced_rows[table_name] = str_payload
        self._table_cache[table_name] = canonical_df.copy()

    def _get_worksheets(self) -> dict[str, Any]:
        if self._worksheets is None:
            self._worksheets = {ws.title: ws for ws in self.spreadsheet.worksheets()}
        return self._worksheets

    def _get_or_create_worksheet(self, table_name: str, *, rows: int, cols: int) -> Any:
        worksheets = self._get_worksheets()
        if table_name in worksheets:
            return worksheets[table_name]
        created = self.spreadsheet.add_worksheet(title=table_name, rows=rows, cols=cols)
        worksheets[table_name] = created
        return created

    def _handle_missing_or_empty_tab(self, table_name: str) -> pd.DataFrame:
        if table_name in REFERENCE_TABLES and self.seed_dir is not None:
            seed_csv = self.seed_dir / f"{table_name}.csv"
            if seed_csv.exists():
                seeded = pd.read_csv(seed_csv, keep_default_na=True).reindex(
                    columns=TABLE_COLUMNS[table_name]
                )
                self.write_table(table_name, seeded)
                return seeded
        return pd.DataFrame(columns=TABLE_COLUMNS[table_name])

    @staticmethod
    def _dataframe_to_rows(table_name: str, df: pd.DataFrame) -> list[list[Any]]:
        columns = TABLE_COLUMNS[table_name]
        rows: list[list[Any]] = [list(columns)]
        for record in df.to_dict(orient="records"):
            rows.append([_to_sheet_cell(record.get(col)) for col in columns])
        return rows

    @staticmethod
    def _stringify_payload(payload: list[list[Any]]) -> list[list[str]]:
        return [[str(cell) for cell in row] for row in payload]

    @staticmethod
    def _validate_table_name(table_name: str) -> None:
        if table_name not in TABLE_COLUMNS:
            raise ValueError(f"Unknown table name: '{table_name}'")


def _to_sheet_cell(value: Any) -> str | int | float | bool:
    if value is None:
        return ""
    if isinstance(value, bool):
        return value
    if isinstance(value, Real):
        as_float = float(value)
        if math.isnan(as_float):
            return ""
        if isinstance(value, int) or as_float.is_integer():
            return int(as_float)
        return as_float
    if type(value).__name__ in ("NAType", "NaTType"):
        return ""
    return str(value)
