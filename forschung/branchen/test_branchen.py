"""Selbsttest: python test_branchen.py"""

import tempfile
from pathlib import Path

import bauen
import duckdb


def main() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        ordner = Path(tmp)
        for name in ("a/AA.csv.gz", "a/BB.csv.gz", "b/CC.csv", "b/ab.json"):
            (ordner / name).parent.mkdir(exist_ok=True)
            (ordner / name).touch()
        duckdb.connect().execute(f"""COPY (SELECT * FROM (VALUES ('AA', 'Banks'), ('BB', NULL), ('CC', 'Energy'), ('DD', 'Energy')) t(symbol, industry_group))
            TO '{ordner}/liste.parquet' (FORMAT parquet)""")
        assert bauen.bauen(ordner / "liste.parquet", [ordner / "a", ordner / "b"]) == {"AA": "Banks", "CC": "Energy"}
    print("Selbsttest bestanden")


if __name__ == "__main__":
    main()
