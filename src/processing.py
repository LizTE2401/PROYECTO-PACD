"""Data loading and transformation utilities for diversification-resilience analysis."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

from .utils.logging_utils import log_execution_time

CRISIS_WINDOWS: Dict[str, Tuple[int, int]] = {
    "1997_1999": (1997, 1999),
    "2008_2009": (2008, 2009),
    "2020_2021": (2020, 2021),
}

SECTOR_COLUMNS = {
    "Agriculture_value_added": "Agriculture",
    "Manufacturing_value_added": "Manufacturing",
    "Mining_manufacturing_utilities": "Mining_and_Utilities",
    "Construction_value_added": "Construction",
    "Transport_communication": "Transport_and_Communication",
    "Wholesale_retail_trade": "Wholesale_and_Retail",
    "Other_activities": "Other_Activities",
}

GLOBAL_CSV_PATH = Path("data/external/global_merged_all.csv")
COUNTRY_REFERENCE_PATH = Path("data/reference/worldbank_countries.csv")


@log_execution_time
def load_global_data(path: str | Path = GLOBAL_CSV_PATH) -> pd.DataFrame:
    df = pd.read_csv(path)
    df.columns = (
        df.columns.str.strip()
        .str.replace(" ", "_")
        .str.replace("(", "", regex=False)
        .str.replace(")", "", regex=False)
    )
    df = df.rename(columns={"Year": "year", "Country": "country_name"})
    df = df[df["year"].between(1990, 2021)]
    numeric_cols = [
        "GDP_usd",
        "GDP_growth",
        "GNI_per_capita",
        "Population_wb",
        "Inflation",
        "Gross_capital_formation_percent_GDP",
        "Total_value_added",
        *SECTOR_COLUMNS.keys(),
    ]
    for col in numeric_cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")
    if "GDP_growth" not in df.columns or df["GDP_growth"].isna().all():
        df["GDP_growth"] = (
            df.sort_values(["country_name", "year"])
            .groupby("country_name")["GDP_usd"]
            .pct_change()
            * 100
        )
    df["country_name"] = df["country_name"].str.strip()
    df = df.dropna(subset=["country_name"])
    return df


@log_execution_time
def prepare_countries(df: pd.DataFrame) -> Tuple[pd.DataFrame, pd.DataFrame]:
    reference = pd.read_csv(COUNTRY_REFERENCE_PATH)
    reference = reference.rename(
        columns={
            "ISO": "country_id",
            "Name": "country_name",
            "Region": "region",
            "IncomeLevel": "income_group",
        }
    )
    reference["country_name"] = reference["country_name"].str.strip()
    countries = (
        df[["country_name"]]
        .drop_duplicates()
        .merge(reference, on="country_name", how="left")
        .copy()
    )
    missing_mask = countries["country_id"].isna()
    if missing_mask.any():
        logging.warning("Countries without ISO code: %s", countries.loc[missing_mask, "country_name"].tolist())
        countries.loc[missing_mask, "country_id"] = (
            countries.loc[missing_mask, "country_name"].str.upper().str.replace(r"[^A-Z]", "_", regex=True)
        )
        countries.loc[missing_mask, "region"] = countries.loc[missing_mask, "region"].fillna("Unknown")
        countries.loc[missing_mask, "income_group"] = countries.loc[missing_mask, "income_group"].fillna("Unknown")

    df = df.merge(countries[["country_name", "country_id"]], on="country_name", how="left")
    df = df.dropna(subset=["country_id"])
    countries = countries[["country_id", "country_name", "region", "income_group"]]
    return countries, df


@log_execution_time
def prepare_macro_series(df: pd.DataFrame) -> pd.DataFrame:
    columns = {
        "GDP_usd": "gdp",
        "GDP_growth": "gdp_growth",
        "GNI_per_capita": "gdp_pc",
        "Inflation": "inflation",
        "Gross_capital_formation_percent_GDP": "investment_share",
    }
    available_cols = ["country_id", "year"] + [col for col in columns if col in df.columns]
    macro = df[available_cols].rename(columns=columns)
    macro = macro.dropna(subset=["gdp"]).drop_duplicates(subset=["country_id", "year"])
    return macro


@log_execution_time
def prepare_sector_structure(df: pd.DataFrame) -> pd.DataFrame:
    required_cols = ["country_id", "year", "Total_value_added", *SECTOR_COLUMNS.keys()]
    missing = [col for col in required_cols if col not in df.columns]
    if missing:
        raise ValueError(f"Missing sector columns in dataset: {missing}")

    sector_df = df[required_cols].copy()
    sector_df = sector_df[sector_df["Total_value_added"] > 0]

    records: List[Dict[str, object]] = []
    for _, row in sector_df.iterrows():
        total = row["Total_value_added"]
        for col, name in SECTOR_COLUMNS.items():
            value = row[col]
            share = value / total if pd.notna(value) and total else np.nan
            if pd.notna(share):
                records.append(
                    {
                        "country_id": row["country_id"],
                        "year": row["year"],
                        "sector_name": name,
                        "value_added_share": share,
                    }
                )
    return pd.DataFrame.from_records(records)


@log_execution_time
def calculate_diversification_metrics(sector_structure: pd.DataFrame) -> pd.DataFrame:
    pivot = (
        sector_structure.pivot_table(
            index=["country_id", "year"],
            columns="sector_name",
            values="value_added_share",
            aggfunc="first",
        )
        .fillna(0)
    )
    hhi = (pivot**2).sum(axis=1).reset_index(name="hhi_sector")
    hhi["diversification_tercile"] = pd.qcut(
        hhi["hhi_sector"],
        q=3,
        labels=[1, 2, 3],
        duplicates="drop",
    )
    hhi["diversification_tercile"] = hhi["diversification_tercile"].astype(float).astype("Int64")
    return hhi


def _compute_recovery_years(series: pd.Series, crisis_end: int, threshold: float) -> Optional[int]:
    after = series[series.index > crisis_end]
    for year, growth in after.items():
        if pd.notna(growth) and growth >= threshold:
            return int(year - crisis_end)
    return None


@log_execution_time
def calculate_resilience_metrics(macro: pd.DataFrame) -> pd.DataFrame:
    macro = macro.sort_values(["country_id", "year"])
    macro = macro.dropna(subset=["gdp_growth"])
    records: List[Dict[str, object]] = []
    grouped = macro.groupby("country_id")

    for country_id, group in grouped:
        growth_series = group.set_index("year")["gdp_growth"]
        for crisis_name, (start, end) in CRISIS_WINDOWS.items():
            pre = growth_series.loc[(growth_series.index >= start - 3) & (growth_series.index < start)]
            crisis = growth_series.loc[(growth_series.index >= start) & (growth_series.index <= end)]
            post = growth_series.loc[(growth_series.index > end) & (growth_series.index <= end + 3)]

            if pre.empty or crisis.empty or post.empty:
                continue

            pre_avg = pre.mean()
            post_avg = post.mean()
            min_crisis = crisis.min()
            max_drop = min_crisis - pre_avg
            window = growth_series.loc[(growth_series.index >= start - 3) & (growth_series.index <= end + 3)]
            volatility = window.std(ddof=0)
            recovery_years = _compute_recovery_years(growth_series, end, pre_avg)

            resilience_index = post_avg - abs(max_drop) - (volatility if pd.notna(volatility) else 0)
            if recovery_years is not None:
                resilience_index -= 0.5 * recovery_years

            records.append(
                {
                    "country_id": country_id,
                    "crisis_period": crisis_name,
                    "max_drop_growth": max_drop,
                    "recovery_years": recovery_years,
                    "growth_pre_crisis_avg": pre_avg,
                    "growth_post_crisis_avg": post_avg,
                    "volatility_growth_window": volatility,
                    "resilience_index": resilience_index,
                }
            )

    return pd.DataFrame.from_records(records)


__all__ = [
    "CRISIS_WINDOWS",
    "GLOBAL_CSV_PATH",
    "load_global_data",
    "prepare_countries",
    "prepare_macro_series",
    "prepare_sector_structure",
    "calculate_diversification_metrics",
    "calculate_resilience_metrics",
]


