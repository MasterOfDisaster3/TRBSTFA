"""Legt an, zu welcher Branche eine Aktie gehört, damit die KI sie mit ihren Wettbewerbern vergleichen kann.

    python bauen.py LISTE ZIEL.json KURSE [KURSE ...]

LISTE: equities.parquet der FinanceDatabase (github.com/JerBouma/FinanceDatabase, MIT). ZIEL: data/branchen.json des Bots, privat. KURSE: Ordner mit
Kursdateien, deren Kürzel gebraucht werden. Braucht duckdb. Es ist die Branche von heute, nicht die von damals.
"""

from __future__ import annotations

import json
import re
import sys
from collections import Counter
from pathlib import Path
from urllib.parse import unquote


def bauen(liste: Path, kurse: list[Path]) -> dict[str, str]:
    import duckdb
    symbole = {re.sub(r"\.csv(\.gz)?$", "", unquote(p.name)) for ordner in kurse for p in ordner.glob("*.csv*")}
    zeilen = duckdb.connect().execute("SELECT symbol, industry_group FROM read_parquet(?) WHERE industry_group IS NOT NULL", [str(liste)]).fetchall()
    return dict(sorted((s, g) for s, g in zeilen if s in symbole and g.strip()))


def main() -> None:
    liste, ziel, *kurse = (Path(x).expanduser() for x in sys.argv[1:])
    b = bauen(liste, kurse)
    ziel.write_text(json.dumps(b, ensure_ascii=False, indent=0), encoding="utf-8")
    zahl = Counter(b.values())
    print(f"{len(b)} Aktien in {len(zahl)} Branchen, kleinste {min(zahl.values())}, größte {max(zahl.values())}")


if __name__ == "__main__":
    main()
