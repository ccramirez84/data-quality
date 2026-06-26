"""
Tests del sistema de validación de calidad. En vez de mockear Great
Expectations (lo que probaría poco), se construyen DataFrames de prueba
pequeños y deliberadamente correctos/incorrectos, y se valida el
comportamiento real de las expectativas definidas en expectations_config.py.
"""
import sys
from pathlib import Path

import pandas as pd
import pytest
import great_expectations as gx

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

from expectations_config import build_expectations_for_table, CRITICAL, WARNING  # noqa: E402


@pytest.fixture
def gx_context():
    return gx.get_context(mode="ephemeral")


def _validate_df(context, df: pd.DataFrame, table_name: str):
    """Corre todas las expectativas configuradas para table_name contra df,
    devuelve lista de (severity, success)."""
    ds = context.data_sources.add_pandas(name=f"test_{table_name}")
    asset = ds.add_dataframe_asset(name=table_name)
    batch_def = asset.add_batch_definition_whole_dataframe(name="batch")
    batch = batch_def.get_batch(batch_parameters={"dataframe": df})

    results = []
    for expectation, severity in build_expectations_for_table(table_name):
        result = batch.validate(expectation)
        results.append((severity, result.success))
    return results


def test_dim_customer_valido_pasa_todas_las_expectativas(gx_context):
    df = pd.DataFrame(
        {
            "customer_id": [1, 2, 3],
            "email": ["a@example.com", "b@example.com", "c@example.com"],
            "country": ["Mexico", "Colombia", "Argentina"],
        }
    )
    results = _validate_df(gx_context, df, "dim_customer")
    assert all(success for _, success in results)


def test_dim_customer_con_email_invalido_falla_warning_no_critical(gx_context):
    df = pd.DataFrame(
        {
            "customer_id": [1, 2],
            "email": ["valido@example.com", "esto-no-es-un-email"],
            "country": ["Mexico", "Colombia"],
        }
    )
    results = _validate_df(gx_context, df, "dim_customer")
    critical_failures = [s for s, success in results if s == CRITICAL and not success]
    warning_failures = [s for s, success in results if s == WARNING and not success]
    assert len(critical_failures) == 0
    assert len(warning_failures) >= 1


def test_dim_customer_con_customer_id_duplicado_falla_critical(gx_context):
    df = pd.DataFrame(
        {
            "customer_id": [1, 1, 2],
            "email": ["a@example.com", "a2@example.com", "b@example.com"],
            "country": ["Mexico", "Mexico", "Colombia"],
        }
    )
    results = _validate_df(gx_context, df, "dim_customer")
    critical_failures = [s for s, success in results if s == CRITICAL and not success]
    assert len(critical_failures) >= 1


def test_dim_film_con_rental_rate_negativo_falla_critical(gx_context):
    df = pd.DataFrame(
        {
            "film_id": [1, 2],
            "release_year": [2005, 2006],
            "rental_rate": [2.99, -5.0],
            "category_name": ["Action", "Comedy"],
            "rating": ["PG", "G"],
        }
    )
    results = _validate_df(gx_context, df, "dim_film")
    critical_failures = [s for s, success in results if s == CRITICAL and not success]
    assert len(critical_failures) >= 1


def test_fct_rentals_con_return_date_anterior_a_rental_date_falla_critical(gx_context):
    df = pd.DataFrame(
        {
            "rental_id": [1, 2],
            "customer_id": [10, 20],
            "film_id": [100, 200],
            "amount_paid": [2.99, 3.99],
            "rental_date": pd.to_datetime(["2024-01-10", "2024-01-15"]),
            "return_date": pd.to_datetime(["2024-01-05", "2024-01-20"]),  # primera fila inválida
        }
    )
    results = _validate_df(gx_context, df, "fct_rentals")
    critical_failures = [s for s, success in results if s == CRITICAL and not success]
    assert len(critical_failures) >= 1


def test_mart_revenue_con_revenue_negativo_falla_critical(gx_context):
    df = pd.DataFrame(
        {
            "category_name": ["Action", "Comedy"],
            "total_revenue": [500.0, -10.0],
            "total_rentals": [100, 50],
        }
    )
    results = _validate_df(gx_context, df, "mart_revenue_by_category_month")
    critical_failures = [s for s, success in results if s == CRITICAL and not success]
    assert len(critical_failures) >= 1


def test_build_expectations_lanza_error_para_tabla_desconocida():
    with pytest.raises(ValueError):
        build_expectations_for_table("tabla_que_no_existe")
