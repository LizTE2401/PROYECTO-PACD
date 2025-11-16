"""Streamlit application: Diversificación productiva y resiliencia macroeconómica."""

from __future__ import annotations

import io
from typing import Dict, List, Tuple

import pandas as pd
import sqlite3
import streamlit as st

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src import db
from src.processing import CRISIS_WINDOWS
from src.viz import (
    compute_kpis,
    diversification_boxplot,
    growth_timeseries,
    resilience_bar,
    resilience_scatter,
    sector_structure_area,
)

st.set_page_config(page_title="Diversificación y Resiliencia", layout="wide", page_icon="🌐")


@st.cache_data(show_spinner=False)
def load_table(name: str) -> pd.DataFrame:
    with sqlite3.connect(db.DB_PATH) as conn:
        return pd.read_sql(f"SELECT * FROM {name}", conn)


def load_all_data() -> Dict[str, pd.DataFrame]:
    tables = ["countries", "macro_series", "sector_structure", "diversification_metrics", "resilience_metrics", "model_results"]
    return {name: load_table(name) for name in tables}


def label_tercile(tercile: float | int | None) -> str:
    mapping = {1: "Alta diversificación", 2: "Diversificación media", 3: "Baja diversificación"}
    return mapping.get(int(tercile), "Sin dato") if pd.notna(tercile) else "Sin dato"


def filter_countries(countries: pd.DataFrame, diversification: pd.DataFrame, years: Tuple[int, int], levels: List[str]) -> pd.DataFrame:
    subset = diversification[diversification["year"].between(years[0], years[1])]
    if subset.empty:
        countries["diversification_level"] = "Sin dato"
        return countries
    agg = (
        subset.groupby("country_id")["diversification_tercile"]
        .median()
        .reset_index()
        .rename(columns={"diversification_tercile": "div_level"})
    )
    agg["diversification_level"] = agg["div_level"].apply(label_tercile)
    merged = countries.merge(agg[["country_id", "diversification_level"]], on="country_id", how="left")
    merged["diversification_level"] = merged["diversification_level"].fillna("Sin dato")
    if levels and "Todos" not in levels:
        merged = merged[merged["diversification_level"].isin(levels)]
    return merged


def download_button(label: str, df: pd.DataFrame, filename: str) -> None:
    buffer = io.StringIO()
    df.to_csv(buffer, index=False)
    st.download_button(label=label, data=buffer.getvalue(), file_name=filename, mime="text/csv")


def main() -> None:
    st.title("Diversificación productiva y resiliencia macroeconómica")
    st.write(
        "Explora cómo la estructura productiva se relaciona con la resiliencia del crecimiento del PIB "
        "durante las crisis globales de 1997-1999, 2008-2009 y 2020-2021."
    )

    data = load_all_data()
    countries = data["countries"]
    macro = data["macro_series"].merge(countries, on="country_id", how="left")
    sectors = data["sector_structure"].merge(countries, on="country_id", how="left")
    diversification = data["diversification_metrics"]
    resilience = data["resilience_metrics"].merge(countries, on="country_id", how="left")
    model_results = data["model_results"]

    st.sidebar.header("Filtros")
    years = st.sidebar.slider("Período de análisis", 1990, 2021, (1990, 2021))
    crisis_options = list(CRISIS_WINDOWS.keys())
    selected_crisis = st.sidebar.selectbox("Crisis a analizar", crisis_options, index=1)
    regions = ["Todas"] + sorted(countries["region"].dropna().unique().tolist())
    selected_regions = st.sidebar.multiselect("Regiones", regions, default=["Todas"])
    incomes = ["Todos"] + sorted(countries["income_group"].dropna().unique().tolist())
    selected_income = st.sidebar.multiselect("Income group", incomes, default=["Todos"])
    diversification_levels = ["Todos", "Alta diversificación", "Diversificación media", "Baja diversificación"]
    selected_diversification = st.sidebar.multiselect("Nivel de diversificación", diversification_levels, default=["Todos"])

    filtered_countries = countries.copy()
    if "Todas" not in selected_regions:
        filtered_countries = filtered_countries[filtered_countries["region"].isin(selected_regions)]
    if "Todos" not in selected_income:
        filtered_countries = filtered_countries[filtered_countries["income_group"].isin(selected_income)]

    filtered_countries = filter_countries(filtered_countries, diversification, years, selected_diversification)
    country_ids = filtered_countries["country_id"].unique().tolist()

    macro_filtered = macro[(macro["country_id"].isin(country_ids)) & (macro["year"].between(years[0], years[1]))]
    sectors_filtered = sectors[(sectors["country_id"].isin(country_ids)) & (sectors["year"].between(years[0], years[1]))]
    diversification_filtered = diversification[
        (diversification["country_id"].isin(country_ids)) & (diversification["year"].between(years[0], years[1]))
    ].merge(filtered_countries[["country_id", "diversification_level"]], on="country_id", how="left")
    resilience_filtered = resilience[
        (resilience["country_id"].isin(country_ids)) & (resilience["crisis_period"] == selected_crisis)
    ].merge(filtered_countries[["country_id", "diversification_level"]], on="country_id", how="left")

    st.subheader("Resumen general")
    if macro_filtered.empty or diversification_filtered.empty:
        st.warning("No hay datos disponibles con los filtros seleccionados. Ajusta la configuración en la barra lateral.")
        return

    kpis = compute_kpis(macro_filtered, diversification_filtered)
    col1, col2, col3 = st.columns(3)
    col1.metric("Crecimiento promedio", f"{kpis['growth_mean']:.2f}%")
    col2.metric("Volatilidad (desv. estándar)", f"{kpis['growth_volatility']:.2f} pp")
    col3.metric("HHI promedio", f"{kpis['hhi_mean']:.3f}")

    st.subheader("Evolución del crecimiento")
    st.plotly_chart(growth_timeseries(macro_filtered), use_container_width=True)

    st.subheader("Estructura productiva")
    st.plotly_chart(sector_structure_area(sectors_filtered), use_container_width=True)

    st.subheader("Resiliencia durante la crisis seleccionada")
    col_left, col_right = st.columns(2)
    col_left.plotly_chart(resilience_bar(resilience_filtered), use_container_width=True)
    resilience_scatter_df = resilience_filtered.merge(
        diversification_filtered[["country_id", "hhi_sector"]].drop_duplicates(),
        on="country_id",
        how="left",
    )
    col_right.plotly_chart(resilience_scatter(resilience_scatter_df), use_container_width=True)

    st.markdown("### Tabla de resiliencia")
    st.dataframe(
        resilience_filtered[
            [
                "country_name",
                "diversification_level",
                "crisis_period",
                "max_drop_growth",
                "recovery_years",
                "growth_pre_crisis_avg",
                "growth_post_crisis_avg",
                "volatility_growth_window",
                "resilience_index",
            ]
        ],
        use_container_width=True,
    )

    st.subheader("Comparación por nivel de diversificación")
    st.plotly_chart(diversification_boxplot(resilience_filtered), use_container_width=True)

    st.subheader("Resultados del modelo")
    if model_results.empty:
        st.info("Ejecuta `python scripts/run_resilience_regression.py` para generar los resultados.")
    else:
        st.dataframe(model_results, use_container_width=True)

    st.subheader("Exportar datos filtrados")
    download_button("Descargar macro_series filtrado", macro_filtered, "macro_filtered.csv")
    download_button("Descargar métricas de diversificación", diversification_filtered, "diversification_filtered.csv")
    download_button("Descargar métricas de resiliencia", resilience_filtered, "resilience_filtered.csv")


if __name__ == "__main__":
    main()

