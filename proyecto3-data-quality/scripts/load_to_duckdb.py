"""
Carga los CSV extraídos de Sakila a un archivo DuckDB local, que actúa
como la "base de datos fuente" sobre la que dbt construye los modelos.

DuckDB infiere tipos automáticamente al leer CSV, pero se fuerzan los tipos
de fecha explícitamente porque el formato de Sakila ('YYYY-MM-DD HH:MM:SS.mmm')
no siempre coincide con el ISO 8601 estricto que algunas heurísticas esperan.
"""
from pathlib import Path
import duckdb

SEEDS_DIR = Path(__file__).parent.parent / "data" / "seeds"
DB_PATH = Path(__file__).parent.parent / "sakila.duckdb"

TABLES = [
    "customer",
    "address",
    "city",
    "country",
    "store",
    "rental",
    "payment",
    "inventory",
    "film",
    "category",
    "film_category",
    "actor",
    "film_actor",
]


def main():
    if DB_PATH.exists():
        DB_PATH.unlink()

    con = duckdb.connect(str(DB_PATH))
    con.execute("CREATE SCHEMA IF NOT EXISTS raw;")

    for table in TABLES:
        csv_path = SEEDS_DIR / f"{table}.csv"
        con.execute(
            f"""
            CREATE TABLE raw.{table} AS
            SELECT * FROM read_csv('{csv_path}', header=true, all_varchar=false)
            """
        )
        count = con.execute(f"SELECT COUNT(*) FROM raw.{table}").fetchone()[0]
        print(f"raw.{table:<16} {count:>6} filas")

    print("\nVerificación de integridad referencial básica:")
    orphan_rentals = con.execute(
        """
        SELECT COUNT(*) FROM raw.rental r
        LEFT JOIN raw.customer c ON r.customer_id = c.customer_id
        WHERE c.customer_id IS NULL
        """
    ).fetchone()[0]
    print(f"  Rentas sin cliente asociado: {orphan_rentals}")

    orphan_payments = con.execute(
        """
        SELECT COUNT(*) FROM raw.payment p
        LEFT JOIN raw.rental r ON p.rental_id = r.rental_id
        WHERE r.rental_id IS NULL
        """
    ).fetchone()[0]
    print(f"  Pagos sin renta asociada: {orphan_payments}")

    con.close()
    print(f"\nBase de datos creada en: {DB_PATH}")


if __name__ == "__main__":
    main()
