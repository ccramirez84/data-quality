# Calidad de Datos y Observabilidad — Data Warehouse Sakila

Capa de validación y monitoreo sobre el [data warehouse dimensional de
Sakila](../proyecto2-sakila-dwh): valida la calidad real de los datos con
**Great Expectations**, genera reportes estructurados, dispara alertas ante
fallos críticos, y expone un dashboard de observabilidad en **Streamlit**.

Los tests de `dbt` (proyecto anterior) verifican estructura: `unique`,
`not_null`, `relationships`. Este proyecto va un nivel más allá y verifica
**reglas de negocio**: ¿una tarifa de renta de -$5 tiene sentido? ¿un email
sin `@` es válido? ¿un rating "XXX" es una categoría MPAA real?

## Por qué este proyecto

La mayoría de portafolios de ingeniería de datos terminan en "construí un
pipeline que corre". Pocos muestran qué pasa **cuando los datos llegan
mal** — que es el escenario que realmente ocurre en producción. Este
proyecto responde explícitamente a eso:

- **24 validaciones de calidad** con severidad diferenciada (`critical` /
  `warning`), no solo "pasa o no pasa".
- **Códigos de salida semánticos**: 0 = todo bien, 1 = solo advertencias
  (el pipeline continúa), 2 = fallo crítico (el pipeline se detiene). Esto
  es lo que un orquestador real (Airflow, cron, GitHub Actions) necesita
  para decidir automáticamente si continuar o no.
- **Alertas reales, no solo loggeadas**: el sistema de alertas usa el
  formato estándar de Slack Incoming Webhooks. Sin credenciales
  configuradas, simula el envío imprimiendo el payload exacto — el mismo
  código que hablaría con un webhook real en producción.
- **Probado contra un fallo real, no solo contra el caso feliz**: durante
  el desarrollo se inyectó deliberadamente un registro con `rental_rate
  = -10.0` y `rating = 'XXX'` para confirmar que el sistema realmente
  detecta y clasifica el problema (ver sección de bugs abajo).

## Arquitectura

```
sakila.duckdb (warehouse del proyecto 2)
        │
        ▼
scripts/run_quality_checks.py
        │
        ├─► lee cada tabla de main_marts.* como pandas DataFrame
        │
        ├─► valida con Great Expectations (expectations_config.py)
        │     ├─ dim_customer: email válido, customer_id único
        │     ├─ dim_film: rental_rate en rango, rating en {G,PG,PG-13,R,NC-17}
        │     ├─ dim_date: date_day único, day_of_week en [0,6]
        │     ├─ fct_rentals: return_date >= rental_date, amount_paid en rango
        │     └─ mart_revenue_by_category_month: total_revenue >= 0
        │
        ├─► reports/latest_quality_report.json  (reporte estructurado)
        │
        └─► si hay fallos críticos → scripts/alerting.py → webhook (o simulación)

dashboard/app.py (Streamlit)
        │
        └─► lee sakila.duckdb + el último reporte de calidad
              → métricas de frescura, completitud, duplicados
```

## Decisión de diseño: por qué GX sobre pandas y no sobre SQL directo

Great Expectations 1.x soporta conectar directamente a una base SQL via
SQLAlchemy (`context.data_sources.add_sql(...)`). Se evaluó esa ruta
primero, pero presenta un `IndexError` interno no resuelto en la
combinación específica GX 1.x + `duckdb-engine`
([issue abierto #10738](https://github.com/great-expectations/great_expectations/issues/10738),
relacionado con el dialecto de DuckDB faltando en
`_PERSISTED_CONNECTION_DIALECTS` de GX).

En vez de depender de un bug no resuelto de una librería externa, las
tablas se materializan a `pandas.DataFrame` antes de validar
(`con.execute("SELECT * FROM ...").df()`). Es la ruta de integración más
madura del ecosistema GX y funciona de forma idéntica para warehouses de
cualquier tamaño razonable (Sakila completo son ~16K filas en la tabla más
grande).

## Severidad: `critical` vs `warning`

| Severidad | Significado | Ejemplos en este proyecto |
|---|---|---|
| `critical` | Rompe la confianza en los datos; el pipeline debe detenerse | `rental_id` duplicado, `rental_rate` negativo, `return_date` anterior a `rental_date` |
| `warning` | Anomalía a revisar, pero no invalida el dataset | Email sin formato válido, `rating` fuera del set MPAA estándar |

La distinción está codificada explícitamente en
`scripts/expectations_config.py`, junto a un comentario explicando el
razonamiento de cada elección (por ejemplo, por qué `film_id` nulo en
`fct_rentals` es `warning` y no `critical`).

## Requisitos

- Python 3.11+

No requiere Docker. DuckDB corre embebido; Streamlit corre localmente.

## Cómo correrlo

```bash
# 1. Instalar dependencias
pip install -r requirements.txt

# 2. Construir el warehouse + validar calidad, todo en un comando
export DBT_PROFILES_DIR=./dbt_project
python scripts/run_full_pipeline.py

# 3. Ver el dashboard de observabilidad
streamlit run dashboard/app.py
```

Para simular una alerta real, define la variable de entorno con la URL de
un webhook de Slack (o cualquier endpoint compatible) antes de correr:

```bash
export QUALITY_ALERT_WEBHOOK_URL="https://hooks.slack.com/services/..."
python scripts/run_quality_checks.py --alert
```

## Tests

```bash
pytest tests/ -v
```

10 tests, todos contra comportamiento real de Great Expectations (no
mocks): construyen DataFrames deliberadamente válidos e inválidos y
verifican que cada expectativa clasifique correctamente el resultado.

## Bug real encontrado y caso de prueba con datos corruptos

Durante el desarrollo se insertó manualmente un registro corrupto en
`dim_film` (`rental_rate = -10.0`, `rating = 'XXX'`) para confirmar que el
sistema de validación realmente detecta problemas y no solo reporta éxito
por una falla silenciosa en la lógica:

```
Fallos críticos:       1   ->  dim_film.rental_rate [ExpectColumnValuesToBeBetween]
Fallos de advertencia: 1   ->  dim_film.rating [ExpectColumnValuesToBeInSet]
Código de salida: 2
```

Esto también expuso un detalle de integración real: GX 1.18 expone los
parámetros de una expectativa como atributos Pydantic directos
(`expectation.column`), no como un diccionario `.kwargs` heredado de
versiones anteriores de la librería — una API que cambió entre mayores
versiones y que rompía el runner hasta corregirlo.

## Estructura del repo

```
.
├── scripts/
│   ├── download_sakila.py        # Descarga el SQL crudo de Sakila
│   ├── extract_all_tables.py      # Parsea el SQL a CSV
│   ├── load_to_duckdb.py           # Carga los CSV a DuckDB
│   ├── expectations_config.py       # Define las expectativas y su severidad
│   ├── run_quality_checks.py         # Ejecuta las validaciones, genera reporte
│   ├── alerting.py                    # Envía (o simula) alertas a un webhook
│   └── run_full_pipeline.py            # Orquesta todo: build + validación
├── dbt_project/                  # Modelos dimensionales (ver proyecto 2)
├── dashboard/
│   └── app.py                    # Dashboard de observabilidad en Streamlit
├── tests/
│   ├── test_expectations.py      # Tests de las reglas de calidad
│   └── test_alerting.py           # Tests del sistema de alertas
└── reports/                       # Reportes de calidad generados (no versionados)
```

## Fuente de datos

[Sakila Sample Database](https://github.com/jOOQ/sakila) — base de datos
de ejemplo de MySQL AB, licencia BSD.
