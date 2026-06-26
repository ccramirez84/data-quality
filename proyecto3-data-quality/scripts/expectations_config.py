"""
Define las expectativas de calidad de datos para cada tabla del warehouse
Sakila. Cada expectativa se etiqueta con una severidad ("critical" o
"warning") que el runner usa para decidir si el pipeline debe fallar o
solo alertar.

Arquitectura: GX 1.x sobre pandas DataFrames leídos desde DuckDB.

Nota de diseño: se evaluó la integración nativa de GX con SQLAlchemy/DuckDB
(`context.data_sources.add_sql`), pero presenta un IndexError interno
conocido en la combinación GX 1.x + duckdb-engine (ver
https://github.com/great-expectations/great_expectations/issues/10738,
relacionado con el dialecto de DuckDB faltando en
_PERSISTED_CONNECTION_DIALECTS). Por eso las tablas se materializan a
pandas antes de validar: es la ruta de integración más madura del
ecosistema GX y evita depender de un bug no resuelto en una librería
externa.
"""
from __future__ import annotations

import great_expectations as gx

CRITICAL = "critical"
WARNING = "warning"


def build_expectations_for_table(table_name: str) -> list[tuple[object, str]]:
    """Devuelve [(expectation, severity), ...] para una tabla dada."""

    if table_name == "dim_customer":
        return [
            (gx.expectations.ExpectColumnValuesToNotBeNull(column="customer_id"), CRITICAL),
            (gx.expectations.ExpectColumnValuesToBeUnique(column="customer_id"), CRITICAL),
            (gx.expectations.ExpectColumnValuesToNotBeNull(column="email"), CRITICAL),
            (
                gx.expectations.ExpectColumnValuesToMatchRegex(
                    column="email", regex=r"^[^@\s]+@[^@\s]+\.[^@\s]+$"
                ),
                WARNING,
            ),
            (gx.expectations.ExpectColumnValuesToNotBeNull(column="country"), WARNING),
        ]

    if table_name == "dim_film":
        return [
            (gx.expectations.ExpectColumnValuesToNotBeNull(column="film_id"), CRITICAL),
            (gx.expectations.ExpectColumnValuesToBeUnique(column="film_id"), CRITICAL),
            (
                gx.expectations.ExpectColumnValuesToBeBetween(
                    column="release_year", min_value=1900, max_value=2100
                ),
                CRITICAL,
            ),
            (
                gx.expectations.ExpectColumnValuesToBeBetween(
                    column="rental_rate", min_value=0, max_value=100
                ),
                CRITICAL,
            ),
            (gx.expectations.ExpectColumnValuesToNotBeNull(column="category_name"), WARNING),
            (
                gx.expectations.ExpectColumnValuesToBeInSet(
                    column="rating", value_set=["G", "PG", "PG-13", "R", "NC-17"]
                ),
                WARNING,
            ),
        ]

    if table_name == "dim_date":
        return [
            (gx.expectations.ExpectColumnValuesToNotBeNull(column="date_day"), CRITICAL),
            (gx.expectations.ExpectColumnValuesToBeUnique(column="date_day"), CRITICAL),
            (
                gx.expectations.ExpectColumnValuesToBeBetween(
                    column="day_of_week", min_value=0, max_value=6
                ),
                CRITICAL,
            ),
            (
                gx.expectations.ExpectColumnValuesToBeBetween(
                    column="quarter", min_value=1, max_value=4
                ),
                CRITICAL,
            ),
        ]

    if table_name == "fct_rentals":
        return [
            (gx.expectations.ExpectColumnValuesToNotBeNull(column="rental_id"), CRITICAL),
            (gx.expectations.ExpectColumnValuesToBeUnique(column="rental_id"), CRITICAL),
            (gx.expectations.ExpectColumnValuesToNotBeNull(column="customer_id"), CRITICAL),
            (
                gx.expectations.ExpectColumnValuesToBeBetween(
                    column="amount_paid", min_value=0, max_value=200
                ),
                CRITICAL,
            ),
            (
                gx.expectations.ExpectColumnValuesToNotBeNull(column="film_id"),
                # WARNING, no CRITICAL: el left join contra inventory en
                # fct_rentals.sql puede dejar film_id nulo si una renta
                # apunta a un inventory_id huérfano. No debería pasar con
                # los datos actuales, pero no es un error de integridad
                # tan grave como un rental_id o customer_id nulo.
                WARNING,
            ),
            (
                gx.expectations.ExpectColumnPairValuesAToBeGreaterThanB(
                    column_A="return_date",
                    column_B="rental_date",
                    or_equal=True,
                    ignore_row_if="either_value_is_missing",
                ),
                CRITICAL,
            ),
        ]

    if table_name == "mart_revenue_by_category_month":
        return [
            (gx.expectations.ExpectColumnValuesToNotBeNull(column="category_name"), CRITICAL),
            (
                gx.expectations.ExpectColumnValuesToBeBetween(
                    column="total_revenue", min_value=0, max_value=1_000_000
                ),
                CRITICAL,
            ),
            (
                gx.expectations.ExpectColumnValuesToBeBetween(
                    column="total_rentals", min_value=0
                ),
                CRITICAL,
            ),
        ]

    raise ValueError(f"No hay expectativas definidas para la tabla '{table_name}'")


TABLES_TO_VALIDATE = [
    "dim_customer",
    "dim_film",
    "dim_date",
    "fct_rentals",
    "mart_revenue_by_category_month",
]
