"""Universe reset, Excel workbook export/import, and CSV ZIP bundle export/import."""

import io
import zipfile
from typing import TypeVar

import pandas as pd
from pydantic import BaseModel

from wwe_tracker.models import (
    Match,
    MatchType,
    ShowEvent,
    ShowTemplate,
    Title,
    TitleAdjustment,
    Wrestler,
)
from wwe_tracker.services.sync_service import sync_derived_tables
from wwe_tracker.storage.base import BaseRepository
from wwe_tracker.storage.schemas import ALL_TABLES, REFERENCE_TABLES, TABLE_COLUMNS


def reset_universe(repo: BaseRepository) -> None:
    """Clear all show events, matches, and title adjustments while keeping reference data."""
    repo.save_show_events([])
    repo.save_matches([])
    repo.save_title_adjustments([])
    sync_derived_tables(repo)


def export_universe_excel_bytes(repo: BaseRepository) -> bytes:
    """Export all canonical tables into an in-memory .xlsx workbook."""
    tables = repo.export_all_tables()
    buffer = io.BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl", mode="w") as writer:
        for table_name in ALL_TABLES:
            df = tables[table_name].reindex(columns=TABLE_COLUMNS[table_name])
            df.to_excel(writer, sheet_name=table_name, index=False)
    return buffer.getvalue()


def export_universe_csv_zip_bytes(repo: BaseRepository) -> bytes:
    """Export all canonical tables into an in-memory .zip archive of CSV files."""
    tables = repo.export_all_tables()
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, mode="w", compression=zipfile.ZIP_DEFLATED) as archive:
        for table_name in ALL_TABLES:
            df = tables[table_name].reindex(columns=TABLE_COLUMNS[table_name])
            archive.writestr(f"{table_name}.csv", df.to_csv(index=False))
    return buffer.getvalue()


def import_universe_excel_bytes(
    repo: BaseRepository,
    raw_bytes: bytes,
    *,
    include_reference: bool = False,
) -> dict[str, int]:
    """Validate and restore universe state from an uploaded .xlsx workbook."""
    tables: dict[str, pd.DataFrame] = {}
    with pd.ExcelFile(io.BytesIO(raw_bytes), engine="openpyxl") as workbook:
        for sheet_name in workbook.sheet_names:
            if sheet_name in TABLE_COLUMNS:
                tables[sheet_name] = pd.read_excel(
                    workbook,
                    sheet_name=sheet_name,
                    keep_default_na=True,
                )
    return _import_tables(repo, tables, include_reference=include_reference)


def import_universe_csv_zip_bytes(
    repo: BaseRepository,
    raw_bytes: bytes,
    *,
    include_reference: bool = False,
) -> dict[str, int]:
    """Validate and restore universe state from an uploaded .zip of CSV tables."""
    tables: dict[str, pd.DataFrame] = {}
    with zipfile.ZipFile(io.BytesIO(raw_bytes), mode="r") as archive:
        for member in archive.namelist():
            if not member.lower().endswith(".csv") or member.startswith("__MACOSX/"):
                continue
            table_name = member.rsplit("/", 1)[-1][:-4]
            if table_name in TABLE_COLUMNS:
                with archive.open(member) as handle:
                    tables[table_name] = pd.read_csv(handle, keep_default_na=True)
    return _import_tables(repo, tables, include_reference=include_reference)


def _import_tables(
    repo: BaseRepository,
    tables: dict[str, pd.DataFrame],
    *,
    include_reference: bool,
) -> dict[str, int]:
    if "show_events" not in tables and "matches" not in tables:
        raise ValueError(
            "Uploaded file must contain at least 'show_events' or 'matches' table data."
        )

    # Validate all records before writing anything to storage
    validated_shows = _validate_records(tables.get("show_events"), ShowEvent)
    validated_matches = _validate_records(tables.get("matches"), Match)
    validated_adjustments = _validate_records(tables.get("title_adjustments"), TitleAdjustment)

    validated_ref: dict[str, pd.DataFrame] = {}
    if include_reference:
        ref_models = {
            "roster": Wrestler,
            "shows": ShowTemplate,
            "match_types": MatchType,
            "titles": Title,
        }
        for table_name in REFERENCE_TABLES:
            if table_name in tables:
                df = tables[table_name]
                _validate_records(df, ref_models[table_name])
                validated_ref[table_name] = df.reindex(columns=TABLE_COLUMNS[table_name])

    for table_name, df in validated_ref.items():
        repo.write_table(table_name, df)

    repo.save_show_events(validated_shows)
    repo.save_matches(validated_matches)
    repo.save_title_adjustments(validated_adjustments)
    sync_derived_tables(repo)

    return {
        "show_events": len(validated_shows),
        "matches": len(validated_matches),
        "title_adjustments": len(validated_adjustments),
    }


ModelT = TypeVar("ModelT", bound=BaseModel)


def _validate_records(df: pd.DataFrame | None, model_cls: type[ModelT]) -> list[ModelT]:
    if df is None or df.empty:
        return []
    return [model_cls.model_validate(record) for record in df.to_dict(orient="records")]
