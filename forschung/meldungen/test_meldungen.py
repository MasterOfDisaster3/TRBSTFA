"""Selbsttest: python test_meldungen.py. Baut kleine Dateien im Format der Quellen und liest sie zurück."""

import gzip
import json
import tempfile
from datetime import date
from pathlib import Path

import bauen
import duckdb

from trbstfa import rules, werkstatt


def main() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        ordner = Path(tmp)
        for name in ("kurse", "meldungen", "vorstand/data/insider_filings"):
            (ordner / name).mkdir(parents=True)
        for s in ("AA", "BRK-B", "LEER"):
            (ordner / "kurse" / f"{s}.csv.gz").touch()
        with gzip.open(ordner / "berichte.json.gz", "wt") as fh:
            json.dump({"AA": {"cik": 7}}, fh)
        db = duckdb.connect()
        db.execute(f"""COPY (SELECT * FROM (VALUES ('0000000007', 'AA', 'as_of', DATE '2012-06-02', '5.02'), ('0000000007', 'AA', 'as_of', DATE '2012-05-02', '2.02'),
            ('0000000007', 'AA', 'as_of', DATE '2012-05-02', '9.01'), ('0000000007', 'AA', 'as_of', DATE '2003-05-02', '12'), ('0000000099', 'ZZ', 'as_of', DATE '2012-05-02', '2.02'))
            t(cik, ticker, ticker_confidence, filed_date, item)) TO '{ordner}/meldungen/a.parquet' (FORMAT parquet)""")
        db.execute(f"""COPY (SELECT * FROM (VALUES ('a', '0000000101', true, false, false), ('b', '0000000102', false, true, false), ('c', '0000000101', true, false, false))
            t(accession, ownerCik, isDirector, isOfficer, aff10b5One)) TO '{ordner}/vorstand/data/insider_filings/2020.parquet' (FORMAT parquet)""")
        kauf = lambda acc, tag, stueck: (f"('{acc}', '0000000099', 'BRK.B', NULL, '4', 'P', 'nonderiv', 'A', TIMESTAMP '{tag} 20:00:00', DATE '2020-03-02', {stueck}, 50.0, {stueck})")
        db.execute(f"""COPY (SELECT * FROM (VALUES {kauf('a', '2020-03-04', 150.0)}, {kauf('a', '2020-03-04', 60.0)}, {kauf('b', '2020-03-05', 100.0)}, {kauf('c', '2020-03-06', 201.0)})
            t(accession, issuerCik, resolvedTicker, issuerTicker, formType, transactionCode, rowKind, acquiredDisposed, availableAt, transactionDate, shares, pricePerShare,
            sharesOwnedFollowing)) TO '{ordner}/vorstand/2020.parquet' (FORMAT parquet)""")
        ziel = ordner / "meldungen.json"
        ziel.write_text(json.dumps(bauen.bauen(ordner)))
        m = werkstatt.meldungen(ziel)
        (ordner / "kurse-neu").mkdir()
        (ordner / "kurse-neu" / "ZZ.csv.gz").touch()
        (ordner / "neu.json").write_text(json.dumps({"ZZ": 99, "OHNE": 5}))
        neu = bauen.bauen(ordner, "kurse-neu")
        assert "101" not in ziel.read_text()  # keine Nummern von Personen
    # Zwei Käufe einer Meldung zählen zusammen (10.500 $), 5.000 $ sind zu wenig, dieselbe Person behält ihre Nummer
    leer, andrang = {name: [] for name in rules.INHALTE}, {date(2012, 5, 2): 1}
    assert m == {"AA": {"bericht": [date(2012, 5, 2)], "meldung": [date(2012, 5, 2), date(2012, 6, 2)], "vorstand": [], "andrang": andrang,
                        "inhalt": {**leer, "spitze": [date(2012, 6, 2)]}},
                 "BRK-B": {"bericht": [], "meldung": [], "vorstand": [(date(2020, 3, 4), 0), (date(2020, 3, 6), 0)], "andrang": andrang, "inhalt": leer}}
    assert list(neu) == ["ZZ"] and neu["ZZ"]["bericht"] == ["2012-05-02"] and len(neu["ZZ"]["vorstand"]) == 2
    print("Selbsttest bestanden")


if __name__ == "__main__":
    main()
