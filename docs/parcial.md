# Informe Parcial (Borrador)

Este documento resume los avances preliminares del proyecto antes de la entrega final:

1. **Definición de problemática**: analizar la relación entre diversificación productiva y resiliencia del crecimiento del PIB.
2. **Revisión de fuentes**: integración de World Bank, FRED y dataset consolidado existente.
3. **Plan de arquitectura**:
   - Reconstrucción del dataset base (`src/build_dataset.py`).
   - Persistencia en SQLite (`macro_resilience.db`) vía `src/etl_resilience.py`.
   - Dashboard Streamlit (`src/app.py`).
4. **Próximos pasos**:
   - Finalizar cálculos de HHI y métricas de resiliencia.
   - Ejecutar el modelo OLS y validar supuestos.
   - Documentar hallazgos y preparar visualizaciones finales.

> Nota: este archivo sirve como guía para la entrega parcial; reemplázalo por una versión en PDF con evidencias cuando corresponda.

