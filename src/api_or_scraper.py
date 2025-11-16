"""Utilities for retrieving external data sources (World Bank, FRED)."""

from __future__ import annotations

import os
import time
import warnings
import logging
from pathlib import Path
from typing import Dict, Iterable, List

import pandas as pd
import requests
import wbdata
from dotenv import load_dotenv

warnings.filterwarnings("ignore")
logging.getLogger().setLevel(logging.CRITICAL)
for name in logging.root.manager.loggerDict:
    logging.getLogger(name).setLevel(logging.CRITICAL)

API_SAVE_DIR = Path("data/external")


def fetch_worldbank_data(
    countries: Iterable[str],
    save_path: Path = API_SAVE_DIR / "worldbank_data.csv",
    start_year: int = 1970,
) -> pd.DataFrame:
    indicators: Dict[str, str] = {
        "NY.GDP.MKTP.CD": "GDP_usd",
        "NY.GDP.MKTP.KD.ZG": "GDP_growth",
        "NY.GNP.PCAP.CD": "GNI_per_capita",
        "SP.POP.TOTL": "Population",
        "NE.EXP.GNFS.CD": "Exports",
        "NE.IMP.GNFS.CD": "Imports",
        "FP.CPI.TOTL.ZG": "Inflation",
        "FR.INR.RINR": "Interest_rate_real",
        "NE.GDI.FTOT.ZS": "Gross_capital_formation_percent_GDP",
    }

    start_date = pd.Timestamp(start_year, 1, 1)
    end_date = pd.Timestamp.today()
    data_frames: List[pd.DataFrame] = []
    step = 50

    for i in range(0, len(countries), step):
        subset = list(countries)[i : i + step]
        try:
            df_temp = wbdata.get_dataframe(indicators, country=subset, date=(start_date, end_date))
        except Exception as exc:
            print(f"❌ Error al procesar bloque {i // step + 1}: {exc}")
            continue

        if df_temp is None or df_temp.empty:
            print(f"⚠️ Bloque {i // step + 1} sin datos válidos.")
            continue

        df_temp = df_temp.reset_index().rename(columns={"country": "Country", "date": "Year"})
        df_temp["Year"] = pd.to_datetime(df_temp["Year"]).dt.year
        data_frames.append(df_temp)
        time.sleep(1.5)

    if not data_frames:
        raise RuntimeError("No se descargaron datos desde el Banco Mundial.")

    df = pd.concat(data_frames, ignore_index=True)
    save_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(save_path, index=False)
    return df


def fetch_fred_data(save_path: Path = API_SAVE_DIR / "fred_data.csv") -> pd.DataFrame:
    load_dotenv()
    api_key = os.getenv("FRED_API_KEY")
    if not api_key:
        raise ValueError("No se encontró FRED_API_KEY en el archivo .env")

    series = {
        "DCOILBRENTEU": "Oil_Price_Brent",
        "FEDFUNDS": "Federal_Funds_Rate",
        "CPIAUCSL": "US_Inflation_Index",
    }

    frames: List[pd.DataFrame] = []
    base_url = "https://api.stlouisfed.org/fred/series/observations"

    for code, name in series.items():
        params = {
            "series_id": code,
            "api_key": api_key,
            "file_type": "json",
            "observation_start": "1970-01-01",
        }
        response = requests.get(base_url, params=params, timeout=30)
        response.raise_for_status()
        data = response.json().get("observations", [])
        if not data:
            print(f"⚠️ {code} sin datos válidos.")
            continue
        df = pd.DataFrame(data)[["date", "value"]]
        df["value"] = pd.to_numeric(df["value"], errors="coerce")
        df["date"] = pd.to_datetime(df["date"], errors="coerce")
        df.dropna(subset=["date", "value"], inplace=True)
        df["Year"] = df["date"].dt.year
        df = df.groupby("Year")["value"].mean().reset_index()
        df.rename(columns={"value": name}, inplace=True)
        frames.append(df)

    if not frames:
        raise RuntimeError("No se pudo descargar ninguna serie válida desde FRED.")

    combined = frames[0]
    for other in frames[1:]:
        combined = combined.merge(other, on="Year", how="outer")

    combined["Country"] = "Global"
    save_path.parent.mkdir(parents=True, exist_ok=True)
    combined.to_csv(save_path, index=False)
    return combined


def _load_country_codes() -> List[str]:
    reference_path = Path("data/reference/worldbank_countries.csv")
    if not reference_path.exists():
        raise FileNotFoundError("No se encontró data/reference/worldbank_countries.csv con los códigos de país.")
    df = pd.read_csv(reference_path)
    return df["ISO"].dropna().astype(str).str.strip().unique().tolist()


def _run_worldbank() -> None:
    countries = _load_country_codes()
    print(f"Descargando indicadores del Banco Mundial para {len(countries)} países...")
    fetch_worldbank_data(countries)
    print("Archivo generado: data/external/worldbank_data.csv")


def _run_fred() -> None:
    print("Descargando series de FRED...")
    fetch_fred_data()
    print("Archivo generado: data/external/fred_data.csv")


def main(sources: Iterable[str]) -> None:
    tasks = set(source.lower() for source in sources)
    if "worldbank" in tasks:
        _run_worldbank()
    if "fred" in tasks:
        _run_fred()
    if "all" in tasks or not tasks:
        _run_worldbank()
        _run_fred()


__all__ = ["fetch_worldbank_data", "fetch_fred_data", "main"]


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Descarga datasets externos (World Bank, FRED).")
    parser.add_argument(
        "--sources",
        nargs="+",
        default=["all"],
        choices=["worldbank", "fred", "all"],
        help="Fuentes a descargar (por defecto: all).",
    )
    args = parser.parse_args()
    main(args.sources)

