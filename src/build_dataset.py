"""Construct the merged dataset from base, World Bank, and FRED sources."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Dict, Iterable, List

import pandas as pd

from .utils.logging_utils import log_execution_time

BASE_OUTPUT = Path("data/external/global_merged_all.csv")
BASE_INPUT_OPTIONS: Iterable[Path] = (Path("data/external/dataC.csv"),)
WORLD_BANK_PATH = Path("data/external/worldbank_data.csv")
FRED_PATH = Path("data/external/fred_data.csv")

BASE_RENAME_MAP: Dict[str, str] = {
    "CountryID": "CountryID",
    "Country": "Country",
    "Year": "Year",
    "AMA_exchange_rate": "AMA_exchange_rate",
    "AMA exchange rate": "AMA_exchange_rate",
    "IMF_based_exchange_rate": "IMF_exchange_rate",
    "IMF based exchange rate": "IMF_exchange_rate",
    "Population": "Population_main",
    "Population_main": "Population_main",
    "Population main": "Population_main",
    "Currency": "Currency",
    "Per_capita_GNI": "GNI_per_capita_main",
    "Per capita GNI": "GNI_per_capita_main",
    "Agriculture, hunting, forestry, fishing ISIC A-B": "Agriculture_value_added",
    "Agriculture,_hunting,_forestry,_fishing_ISIC_A-B": "Agriculture_value_added",
    "Agriculture_value_added": "Agriculture_value_added",
    "Changes_inventories": "Changes_inventories",
    "Changes in inventories": "Changes_inventories",
    "Construction_ISIC_F": "Construction_value_added",
    "Construction (ISIC F)": "Construction_value_added",
    "Construction_value_added": "Construction_value_added",
    "Exports_of_goods_and_services": "Exports_main",
    "Exports of goods and services": "Exports_main",
    "Exports_main": "Exports_main",
    "Final_consumption_expenditure": "Final_consumption_expenditure",
    "Final consumption expenditure": "Final_consumption_expenditure",
    "General_government_final_consumption_expenditure": "Government_consumption",
    "General government final consumption expenditure": "Government_consumption",
    "Government_consumption": "Government_consumption",
    "Gross_capital_formation": "Gross_capital_formation_main",
    "Gross capital formation": "Gross_capital_formation_main",
    "Gross_capital_formation_main": "Gross_capital_formation_main",
    "Gross_fixed_capital_formation_including_Acquisitions_less_disposals_of_valuables": "Gross_fixed_capital_formation",
    "Gross fixed capital formation including Acquisitions less disposals of valuables": "Gross_fixed_capital_formation",
    "Gross_fixed_capital_formation": "Gross_fixed_capital_formation",
    "Household_consumption_expenditure_including_Non-profit_institutions_serving_households": "Household_consumption",
    "Household consumption expenditure including Non-profit institutions serving households": "Household_consumption",
    "Household_consumption": "Household_consumption",
    "Imports_of_goods_and_services": "Imports_main",
    "Imports of goods and services": "Imports_main",
    "Imports_main": "Imports_main",
    "Manufacturing_ISIC_D": "Manufacturing_value_added",
    "Manufacturing (ISIC D)": "Manufacturing_value_added",
    "Manufacturing_value_added": "Manufacturing_value_added",
    "Mining,_Manufacturing,_Utilities_ISIC_C-E": "Mining_manufacturing_utilities",
    "Mining, Manufacturing, Utilities (ISIC C-E)": "Mining_manufacturing_utilities",
    "Mining_manufacturing_utilities": "Mining_manufacturing_utilities",
    "Other_Activities_ISIC_J-P": "Other_activities",
    "Other Activities (ISIC J-P)": "Other_activities",
    "Other_activities": "Other_activities",
    "Total_Value_Added": "Total_value_added",
    "Total Value Added": "Total_value_added",
    "Total_value_added": "Total_value_added",
    "Transport,_storage_and_communication_ISIC_I": "Transport_communication",
    "Transport, storage and communication (ISIC I)": "Transport_communication",
    "Transport_communication": "Transport_communication",
    "Wholesale,_retail_trade,_restaurants_and_hotels_ISIC_G-H": "Wholesale_retail_trade",
    "Wholesale, retail trade, restaurants and hotels (ISIC G-H)": "Wholesale_retail_trade",
    "Wholesale_retail_trade": "Wholesale_retail_trade",
    "Gross_National_IncomeGNI_in_USD": "GNI_total_USD",
    "Gross National Income(GNI) in USD": "GNI_total_USD",
    "GNI_total_USD": "GNI_total_USD",
    "Gross_Domestic_Product_GDP": "GDP_main",
    "Gross Domestic Product (GDP)": "GDP_main",
    "GDP_main": "GDP_main",
}

OUTPUT_COLUMNS: List[str] = [
    "CountryID",
    "Country",
    "Year",
    "AMA_exchange_rate",
    "IMF_exchange_rate",
    "Population_main",
    "Currency",
    "GNI_per_capita_main",
    "Agriculture_value_added",
    "Changes_inventories",
    "Construction_value_added",
    "Exports_main",
    "Final_consumption_expenditure",
    "Government_consumption",
    "Gross_capital_formation_main",
    "Gross_fixed_capital_formation",
    "Household_consumption",
    "Imports_main",
    "Manufacturing_value_added",
    "Mining_manufacturing_utilities",
    "Other_activities",
    "Total_value_added",
    "Transport_communication",
    "Wholesale_retail_trade",
    "GNI_total_USD",
    "GDP_main",
    "GDP_usd",
    "GDP_growth",
    "GNI_per_capita",
    "Population_wb",
    "Exports_wb",
    "Imports_wb",
    "Gross_capital_formation_percent_GDP",
    "Oil_Price_Brent",
    "Federal_Funds_Rate",
    "US_Inflation_Index",
]


def _find_base_path() -> Path:
    for candidate in BASE_INPUT_OPTIONS:
        if candidate.exists():
            return candidate
    raise FileNotFoundError(
        "No se encontró el archivo base (buscado en data/external/dataC.csv y ./dataC.csv)."
    )


def _normalize_columns(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df.columns = (
        df.columns.astype(str)
        .str.strip()
        .str.replace('"', "", regex=False)
        .str.replace("’", "'", regex=False)
        .str.replace("(", "", regex=False)
        .str.replace(")", "", regex=False)
        .str.replace("-", "_", regex=False)
        .str.replace("  ", " ", regex=False)
        .str.replace(" ", "_")
    )
    return df


@log_execution_time
def load_base_data() -> pd.DataFrame:
    path = _find_base_path()
    df = pd.read_csv(path)
    df = _normalize_columns(df)
    df = df.rename(columns=BASE_RENAME_MAP)
    unknown_cols = set(df.columns) - set(BASE_RENAME_MAP.values()) - set(BASE_RENAME_MAP.keys())
    if unknown_cols:
        logging.debug("Columnas adicionales en base sin renombrar explícitamente: %s", unknown_cols)

    object_cols = df.select_dtypes(include="object").columns
    df[object_cols] = df[object_cols].apply(lambda col: col.str.strip())

    df["Year"] = pd.to_numeric(df["Year"], errors="coerce").astype("Int64")
    df["CountryID"] = pd.to_numeric(df["CountryID"], errors="coerce")

    numeric_candidates = [
        col
        for col in df.columns
        if col not in {"Country", "Currency"} and df[col].dtype == object
    ]
    for col in numeric_candidates:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    return df


@log_execution_time
def load_worldbank_data() -> pd.DataFrame:
    wb = pd.read_csv(WORLD_BANK_PATH)
    wb["Country"] = wb["Country"].str.strip()
    wb["Year"] = pd.to_numeric(wb["Year"], errors="coerce").astype("Int64")
    rename_map = {
        "Population": "Population_wb",
        "Exports": "Exports_wb",
        "Imports": "Imports_wb",
    }
    wb = wb.rename(columns=rename_map)
    return wb


@log_execution_time
def load_fred_data() -> pd.DataFrame:
    fred = pd.read_csv(FRED_PATH)
    fred["Year"] = pd.to_numeric(fred["Year"], errors="coerce").astype("Int64")
    fred = fred.drop(columns=[col for col in fred.columns if col.lower() == "country"], errors="ignore")
    return fred


@log_execution_time
def merge_datasets() -> pd.DataFrame:
    base = load_base_data()
    wb = load_worldbank_data()
    fred = load_fred_data()

    merged = base.merge(
        wb[
            [
                "Country",
                "Year",
                "GDP_usd",
                "GDP_growth",
                "GNI_per_capita",
                "Population_wb",
                "Exports_wb",
                "Imports_wb",
                "Gross_capital_formation_percent_GDP",
            ]
        ],
        on=["Country", "Year"],
        how="left",
    )
    merged = merged.merge(fred, on="Year", how="left")

    for column in OUTPUT_COLUMNS:
        if column not in merged.columns:
            merged[column] = pd.NA

    merged = merged[OUTPUT_COLUMNS]
    merged = merged.sort_values(["Country", "Year"])
    return merged


@log_execution_time
def build_global_dataset() -> Path:
    merged = merge_datasets()
    BASE_OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    merged.to_csv(BASE_OUTPUT, index=False)
    return BASE_OUTPUT


if __name__ == "__main__":
    output_path = build_global_dataset()
    print(f"Dataset guardado en {output_path}")

