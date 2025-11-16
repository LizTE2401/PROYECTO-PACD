# Informe Técnico: Diversificación Productiva y Resiliencia del Crecimiento

## 1. Introducción

- **Pregunta guía**: ¿Los países con estructuras productivas más diversificadas muestran mayor resiliencia en su crecimiento del PIB durante las crisis globales de 1997-1999, 2008-2009 y 2020-2021?
- **Motivación**: La diversificación sectorial actúa como amortiguador frente a shocks. Evaluar empíricamente su relación con la resiliencia aporta evidencia para políticas industriales y de desarrollo.

## 2. Fuentes de datos

- `data/external/global_merged_all.csv`: dataset consolidado a partir de World Bank, FRED y fuentes nacionales.
- `src/api_or_scraper.py`: utilitario para volver a extraer información de World Bank (WBdata) y FRED (API REST) si se requiere actualizar la base.
- `data/reference/worldbank_countries.csv`: clasificación de países por región y nivel de ingreso.

## 3. Flujo de datos

```
dataC.csv + worldbank_data.csv + fred_data.csv
        │
        ├─ src/build_dataset.py → global_merged_all.csv
        └→ Transformaciones (src/processing.py) → SQLite (src/db.py) → Dashboard & Modelo
```

### 3.1 Construcción del dataset base (`src/build_dataset.py`)

1. Limpia `data/external/dataC.csv` (nombres, tipos, espacios en blanco).
2. Renombra columnas a un esquema uniforme (`Agriculture_value_added`, `GDP_main`, etc.).
3. Fusiona indicadores macro de World Bank (`data/external/worldbank_data.csv`) y series globales de FRED (`data/external/fred_data.csv`).
4. Genera `data/external/global_merged_all.csv` ordenado y con todas las columnas requeridas por el pipeline.

### 3.2 ETL (`src/etl_resilience.py`)

1. **Carga** (`load_global_data`): limpieza de columnas y filtrado 1990-2021.
2. **Dimensión país** (`prepare_countries`): mapeo con la referencia de países para generar `countries`.
3. **Series macro** (`prepare_macro_series`): cálculo de PIB, crecimiento, PIB per cápita, inflación e inversión (% PIB) → tabla `macro_series`.
4. **Estructura sectorial** (`prepare_sector_structure`): normalización de valor agregado ISIC → `sector_structure`.
5. **Diversificación** (`calculate_diversification_metrics`): índice HHI y terciles → `diversification_metrics`.
6. **Resiliencia** (`calculate_resilience_metrics`): métricas por crisis (caída, recuperación, volatilidad, índice compuesto) → `resilience_metrics`.
7. **Persistencia**: escritura en `data/processed/macro_resilience.db` mediante las utilidades de `src/db.py`.

Todas las funciones clave están instrumentadas con el decorador `log_execution_time` (`src/utils/logging_utils.py`) para facilitar trazabilidad y manejo de errores.

## 4. Diseño de base de datos

- **`countries`** (`country_id`, `country_name`, `region`, `income_group`)
- **`macro_series`** (`country_id`, `year`, `gdp`, `gdp_growth`, `gdp_pc`, `inflation`, `investment_share`)
- **`sector_structure`** (`country_id`, `year`, `sector_name`, `value_added_share`)
- **`diversification_metrics`** (`country_id`, `year`, `hhi_sector`, `diversification_tercile`)
- **`resilience_metrics`** (`country_id`, `crisis_period`, `max_drop_growth`, `recovery_years`, `growth_pre_crisis_avg`, `growth_post_crisis_avg`, `volatility_growth_window`, `resilience_index`)
- **`model_results`** (`model_name`, `dependent_var`, `independent_vars`, `r2`, `coef_hhi`, `p_value_hhi`, `notes`)

Relaciones destacadas:

- Las tablas fact (`macro_series`, `sector_structure`, `diversification_metrics`) enlazan con `countries` mediante `country_id`.
- `resilience_metrics` se une con `diversification_metrics` al construir el dataset analítico por país y crisis.
- `model_results` registra los metadatos del modelo econométrico ejecutado en `scripts/run_resilience_regression.py`.

## 5. Metodología de indicadores

### 5.1 Diversificación (HHI)

HHI = Σ sᵢ², donde sᵢ es la participación del sector *i* en el valor agregado total del país/año. Sectores considerados:

- Agricultura
- Manufactura
- Minería y utilities
- Construcción
- Transporte y comunicaciones
- Comercio mayorista/minorista
- Otros servicios

Los valores se estratifican en terciles para clasificar **alta**, **media** y **baja** diversificación.

### 5.2 Métricas de resiliencia

Para cada crisis y país:

- **Crecimiento precrisis**: promedio de los 3 años anteriores al inicio.
- **Crecimiento postcrisis**: promedio de los 3 años posteriores al final.
- **Caída máxima**: diferencia entre el mínimo del crecimiento durante la crisis y el promedio precrisis.
- **Recuperación**: años necesarios para recuperar el crecimiento promedio precrisis.
- **Volatilidad**: desviación estándar en la ventana ampliada (pre, crisis, post).
- **Índice de resiliencia**: `post_avg - |drop| - volatility - 0.5 * recovery_years` (si hay recuperación).

## 6. Streamlit (`src/app.py`)

Características principales:

- Filtros interactivos (país, región, income group, años, nivel de diversificación, crisis).
- KPIs (crecimiento promedio, volatilidad, HHI) calculados con `src/viz.py`.
- Visualizaciones:
  - Series temporales de crecimiento (`growth_timeseries`).
  - Áreas apiladas de estructura productiva (`sector_structure_area`).
  - Barras de caída y dispersión HHI vs caída (`resilience_bar`, `resilience_scatter`).
  - Boxplot por terciles de diversificación (`diversification_boxplot`).
- Tabla dinámica de `resilience_metrics`.
- Resultados del modelo almacenados en `model_results`.
- Exportación CSV de datos filtrados.

## 7. Modelo econométrico (`scripts/run_resilience_regression.py`)

- Lee tablas `resilience_metrics`, `diversification_metrics`, `macro_series`, `countries`.
- Calcula indicadores precrisis (HHI, inversión) y añade dummies de región e income group.
- Estima `max_drop_growth = β0 + β1·HHI + β2·Investment + d_Region + d_Income + ε` usando `statsmodels.OLS`.
- Guarda R², coeficiente/p-valor de HHI y metadata en `model_results` para consulta en el dashboard.

## 8. Resultados ilustrativos

- Los boxplots sugieren que los países más diversificados tienden a experimentar caídas más moderadas.
- Las dispersiones muestran una relación negativa (no siempre significativa) entre concentración sectorial y resiliencia.
- El índice de resiliencia integra magnitud de caída, recuperación y volatilidad, permitiendo comparar desempeño postcrisis.
- En la regresión de ejemplo, el coeficiente de HHI puede carecer de significancia estadística, mientras que la inversión precrisis suele ser relevante.

*(Los valores concretos dependen de la ejecución actualizada del ETL y del script econométrico).*

## 9. Limitaciones y mejoras

- El índice de resiliencia es ad hoc; es recomendable contrastarlo con métricas alternativas.
- El desglose sectorial es limitado; incluir más categorías o datos de productividad mejoraría la medición del HHI.
- El modelo es estático; extensiones con panel data, efectos fijos o dinámicas podrían capturar mejor la heterogeneidad.
- Falta incorporar bandas de confianza e intervalos predictivos formales.
- Integrar nuevas fuentes (OCDE, UNIDO) y variables (política fiscal, apertura) ampliaría el análisis.

## 10. Reproducibilidad

```bash
pip install -r requirements.txt
python -m src.etl_resilience
python scripts/run_resilience_regression.py
streamlit run src/app.py --server.port 8507
```

## 11. Referencias

- World Bank Open Data – World Development Indicators.
- Federal Reserve Economic Data (FRED) – St. Louis Fed.
- OCDE (2022). *Economic Resilience in Times of Crisis.*
- Hausmann, R., & Hidalgo, C. (2011). *The Atlas of Economic Complexity.*

