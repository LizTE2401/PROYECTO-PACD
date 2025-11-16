"""ETL pipeline that persists diversification and resilience metrics into SQLite."""

from __future__ import annotations

from . import db
from .processing import (
    GLOBAL_CSV_PATH,
    calculate_diversification_metrics,
    calculate_resilience_metrics,
    load_global_data,
    prepare_countries,
    prepare_macro_series,
    prepare_sector_structure,
)
from .utils.logging_utils import log_execution_time


@log_execution_time
def run_etl() -> None:
    raw_df = load_global_data(GLOBAL_CSV_PATH)
    countries_df, enriched_df = prepare_countries(raw_df)
    macro_df = prepare_macro_series(enriched_df)
    sector_df = prepare_sector_structure(enriched_df)
    diversification_df = calculate_diversification_metrics(sector_df)
    resilience_df = calculate_resilience_metrics(macro_df)

    with db.get_connection(db.DB_PATH) as conn:
        db.initialize_database(conn)
        db.clear_tables(
            conn,
            [
                "diversification_metrics",
                "resilience_metrics",
                "sector_structure",
                "macro_series",
                "countries",
            ],
        )
        db.insert_dataframe(conn, "countries", countries_df)
        db.insert_dataframe(conn, "macro_series", macro_df)
        db.insert_dataframe(conn, "sector_structure", sector_df)
        db.insert_dataframe(conn, "diversification_metrics", diversification_df)
        db.insert_dataframe(conn, "resilience_metrics", resilience_df)


if __name__ == "__main__":
    run_etl()

