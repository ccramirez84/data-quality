"""
Dashboard de observabilidad del warehouse Sakila.

Muestra tres familias de métricas que un equipo de datos real revisa:
1. Frescura: hace cuánto se actualizaron los datos por última vez.
2. Completitud: % de nulos en columnas clave de cada tabla.
3. Duplicados: filas que violan la unicidad esperada de la llave primaria.

Corre con: streamlit run dashboard/app.py
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import duckdb
import pandas as pd
import plotly.express as px
import streamlit as st

DB_PATH = Path(__file__).parent.parent / "sakila.duckdb"
REPORT_PATH = Path(__file__).parent.parent / "reports" / "latest_quality_report.json"

st.set_page_config(page_title="Observabilidad — Sakila DWH", layout="wide")


@st.cache_resource
def get_connection():
    return duckdb.connect(str(DB_PATH), read_only=True)


def load_quality_report() -> dict | None:
    if not REPORT_PATH.exists():
        return None
    return json.loads(REPORT_PATH.read_text(encoding="utf-8"))


# --- Frescura ---

def compute_freshness(con) -> pd.DataFrame:
    rows = []
    checks = [
        ("fct_rentals", "rental_date", "Última renta registrada"),
        ("fct_rentals", "rental_date_day", "Última fecha de renta (día)"),
    ]
    for table, column, label in checks:
        max_value = con.execute(f"SELECT MAX({column}) FROM main_marts.{table}").fetchone()[0]
        rows.append({"métrica": label, "tabla": table, "última_fecha": str(max_value)})
    return pd.DataFrame(rows)


# --- Completitud ---

COMPLETENESS_CHECKS = [
    ("dim_customer", "email"),
    ("dim_customer", "country"),
    ("dim_film", "category_name"),
    ("dim_film", "rating"),
    ("fct_rentals", "film_id"),
    ("fct_rentals", "amount_paid"),
]


def compute_completeness(con) -> pd.DataFrame:
    rows = []
    for table, column in COMPLETENESS_CHECKS:
        total = con.execute(f"SELECT COUNT(*) FROM main_marts.{table}").fetchone()[0]
        nulls = con.execute(
            f"SELECT COUNT(*) FROM main_marts.{table} WHERE {column} IS NULL"
        ).fetchone()[0]
        pct_complete = 100 * (total - nulls) / total if total else 0
        rows.append(
            {
                "tabla": table,
                "columna": column,
                "total_filas": total,
                "nulos": nulls,
                "pct_completitud": round(pct_complete, 2),
            }
        )
    return pd.DataFrame(rows)


# --- Duplicados ---

DUPLICATE_CHECKS = [
    ("dim_customer", "customer_id"),
    ("dim_film", "film_id"),
    ("dim_date", "date_day"),
    ("fct_rentals", "rental_id"),
]


def compute_duplicates(con) -> pd.DataFrame:
    rows = []
    for table, key_column in DUPLICATE_CHECKS:
        dup_count = con.execute(
            f"""
            SELECT COUNT(*) FROM (
                SELECT {key_column} FROM main_marts.{table}
                GROUP BY {key_column} HAVING COUNT(*) > 1
            )
            """
        ).fetchone()[0]
        rows.append({"tabla": table, "llave": key_column, "valores_duplicados": dup_count})
    return pd.DataFrame(rows)


# --- UI ---

st.title("Observabilidad del Data Warehouse — Sakila")
st.caption(
    "Métricas calculadas en vivo sobre `sakila.duckdb`. "
    "Los datos de Sakila son históricos (2005-2006), por lo que la frescura "
    "se mide contra la última fecha presente en los datos, no contra 'hoy'."
)

con = get_connection()

quality_report = load_quality_report()
if quality_report:
    st.subheader("Última corrida de validación de calidad")
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Validaciones totales", quality_report["total_checks"])
    col2.metric("Pasaron", quality_report["passed_checks"])
    col3.metric("Fallos críticos", quality_report["critical_failures"])
    col4.metric("Advertencias", quality_report["warning_failures"])
    st.caption(f"Ejecutado: {quality_report['run_timestamp']}")
else:
    st.warning(
        "No se encontró un reporte de calidad. Corre "
        "`python scripts/run_quality_checks.py` primero."
    )

st.divider()

st.subheader("Frescura de datos")
freshness_df = compute_freshness(con)
st.dataframe(freshness_df, width='stretch', hide_index=True)

st.divider()

st.subheader("Completitud (% de valores no nulos)")
completeness_df = compute_completeness(con)
fig = px.bar(
    completeness_df,
    x="pct_completitud",
    y=[f"{t}.{c}" for t, c in zip(completeness_df["tabla"], completeness_df["columna"])],
    orientation="h",
    range_x=[0, 100],
    labels={"x": "% completitud", "y": ""},
    color="pct_completitud",
    color_continuous_scale=["#d62728", "#2ca02c"],
    range_color=[90, 100],
)
fig.update_layout(showlegend=False, height=350)
st.plotly_chart(fig, width='stretch')
st.dataframe(completeness_df, width='stretch', hide_index=True)

st.divider()

st.subheader("Duplicados en llaves primarias")
duplicates_df = compute_duplicates(con)
total_dups = duplicates_df["valores_duplicados"].sum()
if total_dups == 0:
    st.success("No se encontraron valores duplicados en ninguna llave primaria verificada.")
else:
    st.error(f"Se encontraron {total_dups} valores duplicados. Revisar antes de publicar.")
st.dataframe(duplicates_df, width='stretch', hide_index=True)
