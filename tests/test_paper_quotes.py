import json
from datetime import datetime, timezone

from trbstfa.broker.base import Position
from trbstfa.broker.paper import PaperBroker
from trbstfa.fees import FeeModel
from trbstfa.journal import Journal
from trbstfa.models import Bar, Side
from trbstfa.paper_runner import run_paper_step


def test_leere_tageskurse_blockieren_keinen_anderen_stop(tmp_path):
    """Zuverlässigkeit im Papierdurchlauf: Fehlende Tageskurse gelten nur für die betroffene Aktie."""
    broker = PaperBroker(cash=5000, fees=FeeModel(), positions={
        "KO": Position(10, 64.50, 60, 74),
        "JPM": Position(10, 241, 232, 260),
    })
    book = tmp_path / "broker.json"
    book.write_text(json.dumps(broker.to_state()), encoding="utf-8")
    tag = datetime(2026, 12, 22, 14, 30, tzinfo=timezone.utc)
    kurse = {"KO": [], "JPM": [Bar(tag, 235.60, 236.30, 230.10, 231.20, 8_500_000)]}

    bericht = run_paper_step(tmp_path, ["KO", "JPM"], fetch=kurse.__getitem__)

    assert "KO: keine Kursdaten (keine Tageskerzen)" in bericht
    assert set(json.loads(book.read_text(encoding="utf-8"))["positions"]) == {"KO"}
    journal = Journal(tmp_path / "journal.sqlite")
    try:
        assert [(f.symbol, f.side, f.order_reason) for f in journal.fills()] == [("JPM", Side.SELL, "Stop-Loss")]
    finally:
        journal.conn.close()
