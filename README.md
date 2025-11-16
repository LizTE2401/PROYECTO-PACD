# 🌐 Diversificación Productiva y Resiliencia del Crecimiento

## 🎯 Pregunta de investigación

> **¿Los países con estructuras productivas más diversificadas han mostrado mayor resiliencia en su crecimiento del PIB durante episodios de desaceleración económica global entre 1990 y 2021?**

Este repositorio implementa un pipeline completo que parte del dataset consolidado `data/external/global_merged_all.csv`, calcula métricas de diversificación y resiliencia, las almacena en SQLite y expone visualizaciones interactivas y resultados econométricos a través de un dashboard Streamlit y un script de regresión.

## 🏗️ Estructura

```
PAPCD_PR/
├── data/
│   ├── external/
│   │   ├── dataC.csv                    # Dataset base original (fuente principal)
│   │   ├── fred_data.csv                # Indicadores globales FRED
│   │   ├── worldbank_data.csv           # Indicadores WDI descargados
│   │   └── global_merged_all.csv        # Dataset combinado listo para el ETL
│   ├── processed/
│   │   └── macro_resilience.db          # SQLite generado por el ETL
│   └── reference/
│       └── worldbank_countries.csv      # Metadatos de país, región e ingreso
├── src/
│   ├── __init__.py
│   ├── app.py                           # Entrada Streamlit
│   ├── api_or_scraper.py                # Descargas World Bank / FRED
│   ├── db.py                            # Conexión SQLite y consultas básicas
│   ├── build_dataset.py                 # Construcción de global_merged_all.csv
│   ├── etl_resilience.py                # Orquestador ETL → SQLite
│   ├── processing.py                    # Limpieza y transformaciones (HHI, resiliencia)
│   ├── utils/
│   │   └── logging_utils.py             # Decorador log_execution_time
│   └── viz.py                           # Funciones de graficación (Plotly)
├── scripts/
│   └── run_resilience_regression.py     # Regresión OLS: resiliencia vs diversificación
├── docs/
│   ├── parcial.md                       # Avance preliminar (convertir a PDF si es necesario)
│   └── final.md                         # Documento técnico completo (≤10 páginas)
├── requirements.txt
└── README.md                            # Este archivo
```

## 🔄 Flujo ETL y métricas calculadas

1. **Construcción del dataset base** (`src/build_dataset.py`): fusiona `dataC.csv`, `worldbank_data.csv` y `fred_data.csv` para generar `global_merged_all.csv`.
2. **Carga de datos** (`load_global_data`): lectura y filtrado 1990-2021.
3. **Dimensión país** (`prepare_countries`): región e income group via `worldbank_countries.csv`.
4. **Series macro** (`prepare_macro_series`): PIB, crecimiento, PIB per cápita, inflación, inversión.
5. **Estructura productiva** (`prepare_sector_structure`): participación sectorial ISIC.
6. **Diversificación** (`calculate_diversification_metrics`): índice HHI y terciles.
7. **Resiliencia** (`calculate_resilience_metrics`): caída máxima, recuperación, promedios pre/post, volatilidad e índice compuesto.
8. **Persistencia**: inserción en `data/processed/macro_resilience.db` vía `src/db.py`.

Crisis analizadas: **1997-1999**, **2008-2009**, **2020-2021**.

## 📊 Dashboard Streamlit (`src/app.py`)

- Filtros por país, región, income group, nivel de diversificación, rango de años y crisis.
- KPIs (crecimiento promedio, volatilidad, HHI medio).
- Series de crecimiento del PIB y áreas apiladas de estructura productiva.
- Caída máxima por país, dispersión HHI vs caída y boxplot por terciles.
- Tabla detallada de `resilience_metrics`.
- Resultados econométricos (`model_results`) + exportación a CSV.

## 📈 Modelo econométrico

`scripts/run_resilience_regression.py` ejecuta:

- Lectura de tablas `resilience_metrics`, `diversification_metrics`, `macro_series`, `countries`.
- Cálculo de HHI e inversión promedio en la ventana precrisis.
- Ajuste `max_drop_growth = β0 + β1·HHI + β2·Investment + dummies(region, income_group)`.
- Persistencia de R², coeficiente y p-value en `model_results`.

## 🔐 Configuración de credenciales

Antes de reconstruir los datasets externos crea un archivo `.env` en la raíz del proyecto con tu clave de FRED:

```
FRED_API_KEY=TU_API_KEY_DE_FRED
```

Puedes obtener la clave gratuita registrándote en [https://fred.stlouisfed.org/](https://fred.stlouisfed.org/). El script cargará automáticamente la variable mediante `python-dotenv`.

## 🛰️ Actualizar fuentes externas

Si necesitas refrescar los datos desde las APIs:

```bash
python -m src.api_or_scraper --sources worldbank   # solo World Bank (WDI)
python -m src.api_or_scraper --sources fred        # solo FRED
python -m src.api_or_scraper --sources all         # ambos (equivalente por defecto)
```

Los CSV actualizados se guardarán en `data/external/`.

## 🚀 Cómo ejecutar

```bash
pip install -r requirements.txt
python -m src.build_dataset        # Genera data/external/global_merged_all.csv (requiere .env y CSV externos)
python -m src.etl_resilience       # Calcula métricas y las persiste en SQLite
python scripts/run_resilience_regression.py
streamlit run src/app.py --server.port 8507
```

## 📄 Documentación

- `docs/parcial.md`: guía para la entrega parcial (convertir a PDF cuando corresponda).
- `docs/final.md`: reporte técnico completo (≤10 páginas) con flujo de datos, esquema SQL, metodología, hallazgos, limitaciones y referencias.

## ✅ Requisitos cubiertos

| Requisito                                      | Implementación                                      |
| ---------------------------------------------- | --------------------------------------------------- |
| Datos externos (API/CSV)                       | World Bank & FRED gestionados en `src/api_or_scraper.py` |
| Persistencia SQL                               | `macro_resilience.db` con tablas relacionadas       |
| Procesamiento / modelo                         | ETL + métricas + OLS (`run_resilience_regression.py`) |
| Dashboard Streamlit                            | `src/app.py`                                        |
| Decorador + manejo de errores                  | `log_execution_time` en `src/utils/logging_utils.py` |
| Documento técnico (≤10 págs.)                  | `docs/final.md`                                     |
| README + instrucciones                         | Este archivo (setup, ETL, dashboard, modelo)        |

---

**Última actualización:** noviembre 2025. Contribuciones y sugerencias son bienvenidas. En caso de dudas, revisa la documentación técnica y abre un issue en el repositorio. ¡Explora cómo la diversificación productiva puede mitigar los impactos de las crisis globales! 💪🌍

