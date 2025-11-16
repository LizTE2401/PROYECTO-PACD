"""Run a simple OLS regression to evaluate diversification vs resilience."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Dict, List, Tuple

import pandas as pd
import statsmodels.api as sm

import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.db import DB_PATH, get_connection, insert_dataframe
from src.processing import CRISIS_WINDOWS
from src.utils.logging_utils import log_execution_time

MODEL_NAME = "OLS_Resilience_vs_HHI"


@log_execution_time
def _load_tables() -> Dict[str, pd.DataFrame]:
    with get_connection(DB_PATH) as conn:
        tables = {
            "resilience_metrics": pd.read_sql("SELECT * FROM resilience_metrics", conn),
            "diversification_metrics": pd.read_sql("SELECT * FROM diversification_metrics", conn),
            "macro_series": pd.read_sql("SELECT country_id, year, investment_share FROM macro_series", conn),
            "countries": pd.read_sql("SELECT country_id, region, income_group FROM countries", conn),
        }
    return tables


def _aggregate_pre_crisis(
    df: pd.DataFrame,
    crisis_map: Dict[str, Tuple[int, int]],
    column: str,
    agg: str = "mean",
) -> pd.DataFrame:
    records: List[pd.DataFrame] = []
    for crisis_name, (start, _) in crisis_map.items():
        pre_years = range(start - 3, start)
        subset = df[df["year"].isin(pre_years)].copy()
        if subset.empty:
            continue
        subset["crisis_period"] = crisis_name
        grouped = subset.groupby(["country_id", "crisis_period"])[column]
        if agg == "mode":
            aggregated = grouped.apply(lambda x: x.mode().iloc[0] if not x.mode().empty else x.median())
        else:
            aggregated = getattr(grouped, agg)()
        aggregated = aggregated.reset_index()
        aggregated = aggregated.rename(columns={column: f"{column}_{agg}_pre"})
        records.append(aggregated)
    if not records:
        return pd.DataFrame()
    return pd.concat(records, ignore_index=True)


@log_execution_time
def prepare_dataset() -> pd.DataFrame:
    tables = _load_tables()
    resilience = tables["resilience_metrics"]
    diversification = tables["diversification_metrics"]
    macro = tables["macro_series"]
    countries = tables["countries"]

    hhi_pre = _aggregate_pre_crisis(diversification, CRISIS_WINDOWS, "hhi_sector", agg="mean").rename(
        columns={"hhi_sector_mean_pre": "hhi_pre_crisis"}
    )
    tercile_pre = _aggregate_pre_crisis(diversification, CRISIS_WINDOWS, "diversification_tercile", agg="mode").rename(
        columns={"diversification_tercile_mode_pre": "diversification_tercile_pre"}
    )
    investment_pre = _aggregate_pre_crisis(macro, CRISIS_WINDOWS, "investment_share", agg="mean").rename(
        columns={"investment_share_mean_pre": "investment_share_pre"}
    )

    dataset = (
        resilience.merge(hhi_pre, on=["country_id", "crisis_period"], how="left")
        .merge(tercile_pre, on=["country_id", "crisis_period"], how="left")
        .merge(investment_pre, on=["country_id", "crisis_period"], how="left")
        .merge(countries, on="country_id", how="left")
    )

    dataset = dataset.dropna(
        subset=[
            "max_drop_growth",
            "hhi_pre_crisis",
            "investment_share_pre",
            "region",
            "income_group",
        ]
    )
    return dataset


@log_execution_time
def run_model(data: pd.DataFrame) -> sm.regression.linear_model.RegressionResultsWrapper:
    y = data["max_drop_growth"]
    X = data[
        [
            "hhi_pre_crisis",
            "investment_share_pre",
        ]
    ]
    categorical = pd.get_dummies(
        data[["region", "income_group"]],
        drop_first=True,
        dtype=float,
    )
    X = pd.concat([X, categorical], axis=1)
    X = sm.add_constant(X)
    model = sm.OLS(y, X, missing="drop")
    results = model.fit()
    return results


@log_execution_time
def store_results(results: sm.regression.linear_model.RegressionResultsWrapper) -> None:
    params = results.params
    pvalues = results.pvalues
    row = pd.DataFrame(
        [
            {
                "model_name": MODEL_NAME,
                "dependent_var": "max_drop_growth",
                "independent_vars": ", ".join(results.model.exog_names),
                "r2": results.rsquared,
                "coef_hhi": params.get("hhi_pre_crisis"),
                "p_value_hhi": pvalues.get("hhi_pre_crisis"),
                "notes": "OLS with region and income_group dummies",
            }
        ]
    )
    with get_connection(DB_PATH) as conn:
        conn.execute("DELETE FROM model_results WHERE model_name = ?", (MODEL_NAME,))
        insert_dataframe(conn, "model_results", row, if_exists="append")


@log_execution_time
def main() -> None:
    data = prepare_dataset()
    if data.empty:
        logging.warning("No data available for regression. Run ETL first.")
        return
    results = run_model(data)
    logging.info("Model summary:\n%s", results.summary())
    store_results(results)


if __name__ == "__main__":
    main()

