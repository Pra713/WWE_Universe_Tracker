"""Local CSV and Excel (.xlsx) repository implementation."""

from pathlib import Path
from typing import Literal

import pandas as pd

from wwe_tracker.storage.base import BaseRepository
from wwe_tracker.storage.schemas import REFERENCE_TABLES, TABLE_COLUMNS


class LocalFileRepository(BaseRepository):
    """Stores universe tables either as CSV files in a folder or tabs in an Excel workbook."""

    def __init__(
        self,
        data_dir: Path,
        file_format: Literal["csv", "excel"] = "csv",
        excel_filename: str = "wwe_universe.xlsx",
    ) -> None:
        self.data_dir = Path(data_dir)
        self.file_format = file_format
        self.excel_path = self.data_dir / excel_filename

    def read_table(self, table_name: str) -> pd.DataFrame:
        """Read a table from CSV or Excel, or return an empty canonical DataFrame."""
        self._validate_table_name(table_name)
        if self.file_format == "csv":
            return self._read_csv(table_name)
        return self._read_excel(table_name)

    def write_table(self, table_name: str, df: pd.DataFrame) -> None:
        """Write a DataFrame to CSV or an Excel worksheet with canonical column ordering."""
        self._validate_table_name(table_name)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        canonical_df = df.reindex(columns=TABLE_COLUMNS[table_name])

        if self.file_format == "csv":
            canonical_df.to_csv(self.data_dir / f"{table_name}.csv", index=False)
            return

        if self.excel_path.exists():
            with pd.ExcelWriter(
                self.excel_path,
                engine="openpyxl",
                mode="a",
                if_sheet_exists="replace",
            ) as writer:
                canonical_df.to_excel(writer, sheet_name=table_name, index=False)
        else:
            with pd.ExcelWriter(self.excel_path, engine="openpyxl", mode="w") as writer:
                canonical_df.to_excel(writer, sheet_name=table_name, index=False)

    def export_to_excel(self, output_path: Path) -> Path:
        """Export all canonical tables into a single Excel workbook."""
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        tables = self.export_all_tables()
        with pd.ExcelWriter(output_path, engine="openpyxl", mode="w") as writer:
            for table_name, df in tables.items():
                df.reindex(columns=TABLE_COLUMNS[table_name]).to_excel(
                    writer,
                    sheet_name=table_name,
                    index=False,
                )
        return output_path

    def _read_csv(self, table_name: str) -> pd.DataFrame:
        csv_path = self.data_dir / f"{table_name}.csv"
        if not csv_path.exists():
            return self._missing_table_dataframe(table_name, csv_path)
        df = pd.read_csv(csv_path, keep_default_na=True)
        return df.reindex(columns=TABLE_COLUMNS[table_name])

    def _read_excel(self, table_name: str) -> pd.DataFrame:
        if self.excel_path.exists():
            with pd.ExcelFile(self.excel_path, engine="openpyxl") as excel_file:
                if table_name in excel_file.sheet_names:
                    df = pd.read_excel(excel_file, sheet_name=table_name, keep_default_na=True)
                    return df.reindex(columns=TABLE_COLUMNS[table_name])

        # Fall back to CSV seed for reference tables if Excel workbook has not been seeded yet.
        csv_fallback = self.data_dir / f"{table_name}.csv"
        if table_name in REFERENCE_TABLES and csv_fallback.exists():
            df = pd.read_csv(csv_fallback, keep_default_na=True)
            return df.reindex(columns=TABLE_COLUMNS[table_name])

        return self._missing_table_dataframe(table_name, self.excel_path)

    @staticmethod
    def _missing_table_dataframe(table_name: str, expected_path: Path) -> pd.DataFrame:
        if table_name in REFERENCE_TABLES:
            raise FileNotFoundError(
                f"Required reference table '{table_name}' was not found at {expected_path}"
            )
        return pd.DataFrame(columns=TABLE_COLUMNS[table_name])

    @staticmethod
    def _validate_table_name(table_name: str) -> None:
        if table_name not in TABLE_COLUMNS:
            raise ValueError(f"Unknown table name: '{table_name}'")
