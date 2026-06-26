"""
Extrae tablas completas del dump SQL de Sakila (formato INSERT INTO ... VALUES)
directamente a CSV, sin necesitar un servidor MySQL corriendo.

A diferencia de un extractor que depende de comentarios "-- table X" como
delimitadores de bloque, este parser agrupa los statements directamente por
el nombre de tabla que aparece en cada "Insert into <tabla>", lo que lo hace
robusto frente a inconsistencias de formato en el dump (algunas tablas del
archivo original no llevan comentario delimitador).

Fuente: https://github.com/jOOQ/sakila (BSD License, MySQL AB / jOOQ)
"""
from __future__ import annotations

import re
import csv
from pathlib import Path

RAW_DIR = Path(__file__).parent.parent / "data" / "raw"
OUT_DIR = Path(__file__).parent.parent / "data" / "seeds"
OUT_DIR.mkdir(parents=True, exist_ok=True)

INSERT_DATA_SQL = RAW_DIR / "sakila-insert-data.sql"

# Tablas necesarias para el modelo dimensional (dimensiones + hechos de rentas)
TABLES_TO_EXTRACT = [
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


def parse_values_tuple(raw_values: str) -> list[str | None]:
    """Convierte el contenido entre paréntesis de un VALUES(...) en una lista
    de strings, respetando comas dentro de comillas simples y NULL literal."""
    fields: list[str] = []
    current = ""
    in_quotes = False
    i = 0
    while i < len(raw_values):
        ch = raw_values[i]
        if ch == "'" and not in_quotes:
            in_quotes = True
            i += 1
            continue
        if ch == "'" and in_quotes:
            if i + 1 < len(raw_values) and raw_values[i + 1] == "'":
                current += "'"
                i += 2
                continue
            in_quotes = False
            i += 1
            continue
        if ch == "," and not in_quotes:
            fields.append(current.strip())
            current = ""
            i += 1
            continue
        current += ch
        i += 1
    if current.strip() != "":
        fields.append(current.strip())
    return [None if f == "NULL" else f for f in fields]


def extract_table(sql_text: str, table_name: str) -> list[dict]:
    """Encuentra todos los statements 'Insert into <table_name> (cols) Values (...)'
    en cualquier parte del archivo y los convierte en una lista de dicts."""
    pattern = (
        rf"Insert into {table_name}\s*\(([^)]+)\)\s*Values\s*\(([^;]+?)\)\s*;"
    )
    statements = re.findall(pattern, sql_text, re.IGNORECASE | re.DOTALL)

    rows = []
    for cols_raw, vals_raw in statements:
        cols = [c.strip().strip("`") for c in cols_raw.split(",")]
        values = parse_values_tuple(vals_raw)
        if len(values) != len(cols):
            continue
        rows.append(dict(zip(cols, values)))
    return rows


def write_csv(rows: list[dict], table_name: str) -> Path:
    out_path = OUT_DIR / f"{table_name}.csv"
    with open(out_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    return out_path


def main():
    sql_text = INSERT_DATA_SQL.read_text(encoding="utf-8", errors="ignore")

    summary = []
    for table_name in TABLES_TO_EXTRACT:
        rows = extract_table(sql_text, table_name)
        if not rows:
            print(f"ADVERTENCIA: no se extrajo ninguna fila de '{table_name}'")
            continue
        out_path = write_csv(rows, table_name)
        summary.append((table_name, len(rows), out_path))

    print(f"\n{'Tabla':<20}{'Filas':>10}  Archivo")
    print("-" * 60)
    for table_name, count, out_path in summary:
        print(f"{table_name:<20}{count:>10}  {out_path}")


if __name__ == "__main__":
    main()
