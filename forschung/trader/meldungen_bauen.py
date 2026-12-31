"""Macht aus allen 13F-Meldungen zwei kleine Dateien für folgen.py. Rechnet keine Renditen.

    python meldungen_bauen.py QUELLE ZIEL

QUELLE enthält institutional_holdings/*.parquet und institutional_filings/*.parquet (Hugging Face, austin-starks/sec-ownership-disclosures). Braucht duckdb.
"""

from __future__ import annotations

import sys
from pathlib import Path

import duckdb

KERNE, SPEICHER = 4, "26GB"
MIN_MELDER = 5                                   # so viele Verwalter braucht ein Kurs
WENIGSTENS, HOECHSTENS, MIN_DEPOT = 10, 100, 1e8  # Aktien im Depot und Wert in Dollar, damit ein Verwalter als Auswähler zählt
MAX_FONDS = 0.10
SPY = "78462F103"
FONDS = (r"ISHARES|VANGUARD|SPDR|\bETFS?\b|PROSHARES|POWERSHARES|INVESCO (EXCH|QQQ|ACTIV|DB|INDIA|CURR|UNIT)|WISDOMTREE|SCHWAB STRATEGIC|FIRST TR|SELECT SECTOR|DIREXION|"
         r"VANECK|GLOBAL X|DIMENSIONAL ETF|EXCHANGE[- ]TRADED|\bINDEX\b|MARKET VECTORS|GUGGENHEIM (EXCH|SPEC)|RYDEX|BARCLAYS B|\bFDS?\b|\bFUNDS?\b|GOLD T(R|RUST)\b|PIMCO")

SQL = f"""
create temp table meldung as
with f as (
  -- isAmendment ist bei alten Meldungen leer, submissionType nie. 13F-NT enthält keine Positionen.
  select accession, lpad(cik, 10, '0') cik, cast(periodOfReport as date) period, cast(filingDate as date) gemeldet,
         coalesce(upper(amendmentType), '') art, submissionType = '13F-HR/A' nachtrag
  from filings where submissionType in ('13F-HR', '13F-HR/A')
), rechtzeitig as (
  -- Gehandelt wird am Ende des nächsten Quartals. Was später kam, kannte dann niemand.
  select * from f where period = last_day(period) and month(period) % 3 = 0 and gemeldet > period and gemeldet <= last_day(period + interval 3 month)
), voll as (
  select * from rechtzeitig where not nachtrag or art like '%RESTATEMENT%'
  qualify row_number() over (partition by cik, period order by gemeldet desc, accession desc) = 1
)
select accession, cik, period from voll
union
select r.accession, r.cik, r.period from rechtzeitig r semi join voll using (cik, period) where r.nachtrag and r.art like '%NEW%';

create temp table bestand as
select m.cik, m.period, lpad(upper(trim(h.cusip)), 9, '0') cusip, sum(h.sharesAmount::double) stueck, sum(h.value::double) wert, any_value(upper(h.issuerName)) firma
from holdings h join meldung m using (accession)
where coalesce(trim(cast(h.putCall as varchar)), '') = '' and upper(h.sharesType) = 'SH' and h.sharesAmount > 0 and h.value > 0 and length(trim(h.cusip)) in (8, 9) and trim(h.cusip) != '000000000'
group by all;

-- value steht im Datensatz durchgehend in Dollar, ältere Werte sind auf Tausend gerundet. Kleine Positionen verraten deshalb keinen genauen Kurs.
-- Manche Verwalter melden tausendfach zu hohe Werte. Bei Papieren unter einem Dollar wären das die einzigen großen Positionen. Deshalb gilt zuerst der Median
-- aller Meldungen als Anker, und genau gerechnet wird nur mit Meldungen in seiner Nähe.
create temp table anker as
select period, cusip, median(wert / stueck) anker from bestand group by all having count(*) >= {MIN_MELDER};
create temp table roh as
select b.period, b.cusip, coalesce(median(b.wert / b.stueck) filter (b.stueck * a.anker >= 100000), median(b.wert / b.stueck)) preis, count(*) melder
from bestand b join anker a using (period, cusip) where b.wert / b.stueck between a.anker / 2 and a.anker * 2 group by all;

create temp table wechsel as
select a.period, a.cusip, median(a.stueck / b.stueck) stueck, quantile_cont(a.stueck / b.stueck, 0.75) / quantile_cont(a.stueck / b.stueck, 0.25) streuung, count(*) gemeinsame
from bestand a join bestand b on a.cik = b.cik and a.cusip = b.cusip and b.period = last_day(a.period - interval 3 month)
group by all;

create temp table preise as
select r.period, r.cusip, r.preis, w.stueck, w.streuung, coalesce(w.gemeinsame, 0) gemeinsame, r.melder from roh r left join wechsel w using (period, cusip);

create temp table fonds as
select cusip, avg(regexp_matches(firma, '{FONDS}')::int) > 0.5 ist_fonds from bestand group by cusip;

create temp table positionen as
with b as (
  -- Wert aus Stückzahl mal Kurs, damit falsche Einheiten einzelner Verwalter nichts verschieben
  select b.cik, b.period, b.cusip, b.stueck * p.preis wert, f.ist_fonds from bestand b join preise p using (period, cusip) join fonds f using (cusip)
), v as (
  select cik, period, sum(wert) gesamt, sum(wert) filter (ist_fonds) in_fonds, count(*) filter (not ist_fonds) aktien from b group by all
), gut as (
  select * from v where aktien between {WENIGSTENS} and {HOECHSTENS} and gesamt >= {MIN_DEPOT} and coalesce(in_fonds, 0) <= {MAX_FONDS} * gesamt
)
select b.cik, b.period, b.cusip, row_number() over (partition by b.cik, b.period order by b.wert desc, b.cusip) rang, g.aktien positionen
from b join gut g using (cik, period) where not b.ist_fonds;
"""


def bauen(quelle: Path, ziel: Path) -> list[tuple]:
    ziel.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect()
    con.execute(f"set threads = {KERNE}; set memory_limit = '{SPEICHER}'; set temp_directory = '{ziel / 'tmp'}'")
    for name in ("holdings", "filings"):
        con.execute(f"create view {name} as select * from read_parquet('{quelle}/institutional_{name}/**/*.parquet', union_by_name = true)")
    con.execute(SQL)
    con.execute(f"copy (select cusip, period, preis, stueck, streuung, gemeinsame from preise order by all) to '{ziel / 'preise.csv.gz'}' (header, compression gzip)")
    con.execute(f"copy (select * from positionen order by cik, period, rang) to '{ziel / 'positionen.csv.gz'}' (header, compression gzip)")
    return con.execute("select period, count(*), (select count(distinct cik) from positionen q where q.period = p.period), "
                       f"max(preis) filter (cusip = '{SPY}'), median(gemeinsame) from preise p group by period order by period").fetchall()


if __name__ == "__main__":
    print("Quartal, Wertpapiere mit Kurs, Verwalter mit Auswahl, Kurs des SPY, gemeinsame Halter im Median")
    for reihe in bauen(Path(sys.argv[1]).expanduser(), Path(sys.argv[2]).expanduser()):
        print(*reihe, sep=", ")
