"""
Descarga el dump SQL de Sakila (jOOQ/sakila) a data/raw/. No se versiona en
git por su tamaño (~9 MB); se descarga como primer paso reproducible.
"""
import urllib.request
from pathlib import Path

RAW_DIR = Path(__file__).parent.parent / "data" / "raw"
RAW_DIR.mkdir(parents=True, exist_ok=True)

BASE_URL = "https://raw.githubusercontent.com/jOOQ/sakila/main/mysql-sakila-db"
FILES = ["mysql-sakila-schema.sql", "mysql-sakila-insert-data.sql"]
TARGET_NAMES = {"mysql-sakila-schema.sql": "sakila-schema.sql", "mysql-sakila-insert-data.sql": "sakila-insert-data.sql"}


def main():
    for filename in FILES:
        url = f"{BASE_URL}/{filename}"
        target = RAW_DIR / TARGET_NAMES[filename]
        print(f"Descargando {url} -> {target}")
        urllib.request.urlretrieve(url, target)
        size_kb = target.stat().st_size / 1024
        print(f"  OK ({size_kb:.0f} KB)")


if __name__ == "__main__":
    main()
