"""
Ejecuta las validaciones de calidad de datos definidas en
expectations_config.py contra el warehouse DuckDB, y genera un reporte
estructurado (JSON) con el resultado de cada expectativa.

Código de salida:
  0 -> todo pasó
  1 -> solo fallaron expectativas WARNING (el pipeline puede continuar)
  2 -> falló al menos una expectativa CRITICAL (debe detener el pipeline)

Uso:
    python scripts/run_quality_checks.py [--db-path sakila.duckdb] [--alert]
"""
from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

import duckdb
import great_expectations as gx

from expectations_config import TABLES_TO_VALIDATE, build_expectations_for_table, CRITICAL

REPORT_DIR = Path(__file__).parent.parent / "reports"
REPORT_DIR.mkdir(exist_ok=True)


@dataclass
class CheckResult:
    table: str
    expectation_type: str
    column: str | None
    severity: str
    success: bool
    error: str | None = None


@dataclass
class QualityReport:
    run_timestamp: str
    results: list[CheckResult] = field(default_factory=list)

    @property
    def critical_failures(self) -> list[CheckResult]:
        return [r for r in self.results if r.severity == CRITICAL and not r.success]

    @property
    def warning_failures(self) -> list[CheckResult]:
        return [r for r in self.results if r.severity != CRITICAL and not r.success]

    @property
    def total_checks(self) -> int:
        return len(self.results)

    @property
    def passed_checks(self) -> int:
        return sum(1 for r in self.results if r.success)

    def to_dict(self) -> dict:
        return {
            "run_timestamp": self.run_timestamp,
            "total_checks": self.total_checks,
            "passed_checks": self.passed_checks,
            "critical_failures": len(self.critical_failures),
            "warning_failures": len(self.warning_failures),
            "results": [
                {
                    "table": r.table,
                    "expectation_type": r.expectation_type,
                    "column": r.column,
                    "severity": r.severity,
                    "success": r.success,
                    "error": r.error,
                }
                for r in self.results
            ],
        }


def load_table_as_dataframe(db_path: str, schema: str, table_name: str):
    con = duckdb.connect(db_path, read_only=True)
    try:
        return con.execute(f"SELECT * FROM {schema}.{table_name}").df()
    finally:
        con.close()


def run_quality_checks(db_path: str, schema: str = "main_marts") -> QualityReport:
    context = gx.get_context(mode="ephemeral")
    data_source = context.data_sources.add_pandas(name="quality_check_source")

    report = QualityReport(run_timestamp=datetime.now(timezone.utc).isoformat())

    for table_name in TABLES_TO_VALIDATE:
        df = load_table_as_dataframe(db_path, schema, table_name)

        asset = data_source.add_dataframe_asset(name=table_name)
        batch_def = asset.add_batch_definition_whole_dataframe(name=f"{table_name}_batch")
        batch = batch_def.get_batch(batch_parameters={"dataframe": df})

        for expectation, severity in build_expectations_for_table(table_name):
            column = getattr(expectation, "column", None) or getattr(
                expectation, "column_A", None
            )
            try:
                result = batch.validate(expectation)
                success = bool(result.success)
                error = None
            except Exception as exc:  # noqa: BLE001 - se registra cualquier fallo de ejecución
                success = False
                error = str(exc)

            report.results.append(
                CheckResult(
                    table=table_name,
                    expectation_type=type(expectation).__name__,
                    column=column,
                    severity=severity,
                    success=success,
                    error=error,
                )
            )

    return report


def print_summary(report: QualityReport) -> None:
    print(f"\n{'=' * 70}")
    print(f"Reporte de calidad de datos — {report.run_timestamp}")
    print(f"{'=' * 70}")
    print(f"Total de validaciones: {report.total_checks}")
    print(f"Pasaron:               {report.passed_checks}")
    print(f"Fallos críticos:       {len(report.critical_failures)}")
    print(f"Fallos de advertencia: {len(report.warning_failures)}")

    if report.critical_failures:
        print("\n[CRÍTICO] Las siguientes validaciones fallaron:")
        for r in report.critical_failures:
            detail = f" ({r.error})" if r.error else ""
            print(f"  - {r.table}.{r.column} [{r.expectation_type}]{detail}")

    if report.warning_failures:
        print("\n[ADVERTENCIA] Las siguientes validaciones fallaron:")
        for r in report.warning_failures:
            detail = f" ({r.error})" if r.error else ""
            print(f"  - {r.table}.{r.column} [{r.expectation_type}]{detail}")


def save_report(report: QualityReport) -> Path:
    out_path = REPORT_DIR / "latest_quality_report.json"
    out_path.write_text(json.dumps(report.to_dict(), indent=2), encoding="utf-8")
    return out_path


def main() -> int:
    parser = argparse.ArgumentParser(description="Valida la calidad de datos del warehouse Sakila")
    parser.add_argument(
        "--db-path",
        default=str(Path(__file__).parent.parent / "sakila.duckdb"),
        help="Ruta al archivo DuckDB del warehouse",
    )
    parser.add_argument(
        "--schema",
        default="main_marts",
        help="Esquema donde viven las tablas a validar",
    )
    parser.add_argument(
        "--alert",
        action="store_true",
        help="Envía una alerta (simulada) si hay fallos críticos",
    )
    args = parser.parse_args()

    report = run_quality_checks(args.db_path, args.schema)
    print_summary(report)
    report_path = save_report(report)
    print(f"\nReporte guardado en: {report_path}")

    if report.critical_failures:
        if args.alert:
            from alerting import send_alert

            send_alert(report)
        return 2

    if report.warning_failures:
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
