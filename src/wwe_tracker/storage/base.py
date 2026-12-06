"""Abstract repository interface with shared model-to-DataFrame serialization."""

from abc import ABC, abstractmethod
from collections.abc import Sequence
from typing import TypeVar

import pandas as pd
from pydantic import BaseModel

from wwe_tracker.models import (
    ChampionRecord,
    Match,
    MatchType,
    RosterStat,
    ShowEvent,
    ShowTemplate,
    Title,
    TitleAdjustment,
    Wrestler,
)
from wwe_tracker.storage.schemas import ALL_TABLES, TABLE_COLUMNS

ModelT = TypeVar("ModelT", bound=BaseModel)


class BaseRepository(ABC):
    """Abstract persistence contract implemented by CSV, Excel, and Google Sheets backends."""

    @abstractmethod
    def read_table(self, table_name: str) -> pd.DataFrame:
        """Read a table into a DataFrame with canonical column headers."""

    @abstractmethod
    def write_table(self, table_name: str, df: pd.DataFrame) -> None:
        """Persist a DataFrame to the named table or worksheet."""

    def load_roster(self) -> list[Wrestler]:
        """Load all wrestlers from the roster table."""
        return self._load_models("roster", Wrestler)

    def load_shows(self) -> list[ShowTemplate]:
        """Load available show templates."""
        return self._load_models("shows", ShowTemplate)

    def load_match_types(self) -> list[MatchType]:
        """Load available match types."""
        return self._load_models("match_types", MatchType)

    def load_titles(self) -> list[Title]:
        """Load available championships and MitB briefcases."""
        return self._load_models("titles", Title)

    def load_show_events(self) -> list[ShowEvent]:
        """Load recorded show events ordered by Show Order."""
        events = self._load_models("show_events", ShowEvent)
        return sorted(events, key=lambda event: event.show_order)

    def save_show_events(self, events: Sequence[ShowEvent]) -> None:
        """Persist show events ordered by Show Order."""
        ordered = sorted(events, key=lambda event: event.show_order)
        self._save_models("show_events", ordered)

    def load_matches(self) -> list[Match]:
        """Load recorded matches."""
        return self._load_models("matches", Match)

    def save_matches(self, matches: Sequence[Match]) -> None:
        """Persist recorded matches."""
        rows = [self._match_to_row(match) for match in matches]
        df = self._rows_to_dataframe("matches", rows)
        self.write_table("matches", df)

    def load_title_adjustments(self) -> list[TitleAdjustment]:
        """Load initial champion and manual title adjustment records."""
        return self._load_models("title_adjustments", TitleAdjustment)

    def save_title_adjustments(self, adjustments: Sequence[TitleAdjustment]) -> None:
        """Persist title adjustments."""
        rows = [self._adjustment_to_row(adj) for adj in adjustments]
        df = self._rows_to_dataframe("title_adjustments", rows)
        self.write_table("title_adjustments", df)

    def load_current_champions(self) -> list[ChampionRecord]:
        """Load current champions snapshot."""
        return self._load_models("current_champions", ChampionRecord)

    def save_current_champions(self, records: Sequence[ChampionRecord]) -> None:
        """Persist recomputed current champions snapshot."""
        rows = [self._champion_to_row(record) for record in records]
        df = self._rows_to_dataframe("current_champions", rows)
        self.write_table("current_champions", df)

    def load_roster_stats(self) -> list[RosterStat]:
        """Load roster statistics snapshot."""
        return self._load_models("roster_stats", RosterStat)

    def save_roster_stats(self, stats: Sequence[RosterStat]) -> None:
        """Persist recomputed roster statistics snapshot."""
        self._save_models("roster_stats", stats)

    def export_all_tables(self) -> dict[str, pd.DataFrame]:
        """Read every canonical table into a mapping of table_name -> DataFrame."""
        return {table_name: self.read_table(table_name) for table_name in ALL_TABLES}

    def _load_models(self, table_name: str, model_cls: type[ModelT]) -> list[ModelT]:
        df = self.read_table(table_name)
        if df.empty:
            return []
        records = df.to_dict(orient="records")
        return [model_cls.model_validate(record) for record in records]

    def _save_models(self, table_name: str, models: Sequence[BaseModel]) -> None:
        rows = [model.model_dump(by_alias=True) for model in models]
        df = self._rows_to_dataframe(table_name, rows)
        self.write_table(table_name, df)

    @staticmethod
    def _rows_to_dataframe(table_name: str, rows: list[dict[str, object]]) -> pd.DataFrame:
        columns = TABLE_COLUMNS[table_name]
        if not rows:
            return pd.DataFrame(columns=columns)
        df = pd.DataFrame(rows)
        return df.reindex(columns=columns)

    @staticmethod
    def _match_to_row(match: Match) -> dict[str, object]:
        row = match.model_dump(by_alias=True)
        row["Teams JSON"] = match.teams_json
        row["Winner Team"] = "" if match.winner_team is None else match.winner_team
        return row

    @staticmethod
    def _adjustment_to_row(adjustment: TitleAdjustment) -> dict[str, object]:
        row = adjustment.model_dump(by_alias=True)
        row["Holders"] = ", ".join(adjustment.holders)
        return row

    @staticmethod
    def _champion_to_row(record: ChampionRecord) -> dict[str, object]:
        row = record.model_dump(by_alias=True)
        row["Holders"] = ", ".join(record.holders)
        return row
