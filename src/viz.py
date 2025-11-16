"""Plotting helpers for the Streamlit dashboard."""

from __future__ import annotations

from typing import Dict

import pandas as pd
import plotly.express as px


def compute_kpis(macro: pd.DataFrame, diversification: pd.DataFrame) -> Dict[str, float]:
    return {
        "growth_mean": float(macro["gdp_growth"].mean()),
        "growth_volatility": float(macro["gdp_growth"].std(ddof=0)),
        "hhi_mean": float(diversification["hhi_sector"].mean()),
    }


def growth_timeseries(macro: pd.DataFrame) -> px.line:
    fig = px.line(
        macro,
        x="year",
        y="gdp_growth",
        color="country_name",
        markers=True,
        title="Evolución del crecimiento del PIB",
        labels={"gdp_growth": "Crecimiento del PIB (%)", "year": "Año"},
    )
    return fig


def sector_structure_area(sectors: pd.DataFrame) -> px.area:
    pivot = (
        sectors.pivot_table(
            index=["year", "country_name"],
            columns="sector_name",
            values="value_added_share",
            aggfunc="mean",
        )
        .reset_index()
    )
    melted = pivot.melt(
        id_vars=["year", "country_name"],
        var_name="Sector",
        value_name="Participación",
    )
    fig = px.area(
        melted,
        x="year",
        y="Participación",
        color="Sector",
        line_group="country_name",
        title="Estructura productiva promedio",
    )
    fig.update_layout(legend_title="Sector")
    return fig


def resilience_bar(resilience: pd.DataFrame) -> px.bar:
    fig = px.bar(
        resilience,
        x="country_name",
        y="max_drop_growth",
        title="Caída máxima del crecimiento (pp)",
        color="max_drop_growth",
        color_continuous_scale="Reds",
        labels={"max_drop_growth": "Caída máxima (pp)", "country_name": "País"},
    )
    fig.update_layout(xaxis_tickangle=-45)
    return fig


def resilience_scatter(resilience: pd.DataFrame) -> px.scatter:
    fig = px.scatter(
        resilience,
        x="hhi_sector",
        y="max_drop_growth",
        color="country_name",
        trendline="ols",
        title="HHI pre-crisis vs caída del crecimiento",
        labels={"hhi_sector": "HHI pre-crisis", "max_drop_growth": "Caída máxima (pp)"},
    )
    return fig


def diversification_boxplot(resilience: pd.DataFrame) -> px.box:
    fig = px.box(
        resilience,
        x="diversification_level",
        y="max_drop_growth",
        color="diversification_level",
        title="Caída del PIB por nivel de diversificación",
        labels={"diversification_level": "Nivel de diversificación", "max_drop_growth": "Caída máxima (pp)"},
    )
    fig.update_layout(showlegend=False)
    return fig


__all__ = [
    "compute_kpis",
    "growth_timeseries",
    "sector_structure_area",
    "resilience_bar",
    "resilience_scatter",
    "diversification_boxplot",
]


