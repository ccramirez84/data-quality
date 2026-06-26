"""
Orquesta el flujo completo: descarga Sakila, construye el warehouse
(extracción -> carga -> dbt build) y corre las validaciones de calidad
sobre el resultado.

Uso: python scripts/run_full_pipeline.py [--alert]
"""
import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).parent.parent


def run_step(description: str, command: list[str], cwd: Path | None = None) -> None:
    print(f"\n{'=' * 70}\n{description}\n{'=' * 70}")
    result = subprocess.run(command, cwd=cwd or ROOT)
    if result.returncode != 0:
        print(f"\nFALLÓ: {description}", file=sys.stderr)
        sys.exit(result.returncode)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--alert", action="store_true", help="Enviar alerta si hay fallos críticos")
    parser.add_argument("--skip-download", action="store_true", help="Omitir descarga de Sakila")
    args = parser.parse_args()

    if not args.skip_download:
        run_step("Paso 1/5: Descargando dataset Sakila", [sys.executable, "scripts/download_sakila.py"])
    else:
        print("Omitiendo descarga (--skip-download)")

    run_step("Paso 2/5: Extrayendo tablas a CSV", [sys.executable, "scripts/extract_all_tables.py"])
    run_step("Paso 3/5: Cargando CSV a DuckDB", [sys.executable, "scripts/load_to_duckdb.py"])

    print(f"\n{'=' * 70}\nPaso 4/5: Construyendo modelos dbt\n{'=' * 70}")
    dbt_result = subprocess.run(["dbt", "build"], cwd=ROOT / "dbt_project")
    if dbt_result.returncode != 0:
        print("FALLÓ: dbt build", file=sys.stderr)
        return dbt_result.returncode

    print(f"\n{'=' * 70}\nPaso 5/5: Validando calidad de datos\n{'=' * 70}")
    quality_cmd = [sys.executable, "scripts/run_quality_checks.py"]
    if args.alert:
        quality_cmd.append("--alert")
    quality_result = subprocess.run(quality_cmd, cwd=ROOT)

    if quality_result.returncode == 2:
        print("\nPipeline detenido: hay fallos CRÍTICOS de calidad de datos.", file=sys.stderr)
        return 2
    if quality_result.returncode == 1:
        print("\nPipeline completado con advertencias de calidad (no crítico).")
        return 0

    return 0


if __name__ == "__main__":
    sys.exit(main())
