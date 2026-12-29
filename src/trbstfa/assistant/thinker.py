"""Der Denker ohne Gespräch. Beim Rundgang sieht er sich das ganze System an und stellt es besser ein, beim Forschen entwickelt er
Strategien und lernt aus seinen Versuchen.

Zwei Wege, beide nur auf Wunsch des Anwenders:
- `trbstfa think` startet einen Rundgang sofort, `trbstfa think forschen` eine Forschungsrunde.
- `[thinker] enabled = true` in config.toml startet beides einmal am Tag nach Börsenschluss, direkt vor dem Labor. So
  werden seine Ideen noch am selben Abend getestet.

Dürfen darf er dabei dasselbe wie im Gespräch. Risikostufe, Horizont und Verlustgrenze kann er nur vorschlagen; der
Vorschlag wartet auf `trbstfa confirm`. Was er getan hat, steht in data/denker.jsonl und in der CLI unter „Verlauf“.
"""

from __future__ import annotations

import tomllib
from pathlib import Path

from .. import view
from . import forscher, forschung, memory, versuchsbuch
from .home import Home
from .anbieter import Anbieter
from .providers import ChatConfig, create
from .session import Failure, Provider, ProposalReady, ProviderError, Session, Text, ToolFinished
from .tools import CHANGING, Toolbox, save_pending

TASK = """\
Zeit für meinen Rundgang. Gerade sitzt niemand davor, Rückfragen beantwortet mir also keiner.
Ich nehme mir das System vor wie am Ende eines Börsentags: Was ist passiert, was hat funktioniert, was nicht, und woran \
lag es? Wo verschenkt der Bot Rendite, wo geht er ein Risiko ein, das sich nicht lohnt? Was weiß ich heute, das ich beim \
letzten Mal nicht wusste, und haben meine letzten Änderungen bewirkt, was ich erwartet habe?
Danach handle ich, wenn es etwas zu tun gibt: Strategien testen und vormerken, die kleineren Modelle besser anweisen, \
Stellschrauben drehen, offene Notizen beantworten, mir etwas merken. Lieber eine Änderung, deren Wirkung ich später \
ablesen kann, als fünf auf einmal. Gibt es keinen guten Grund, lasse ich alles, wie es ist.
Zum Schluss schreibe ich in höchstens zehn Sätzen, was ich gesehen, getan und bewusst gelassen habe. Das liest der Mensch, \
und ich lese es beim nächsten Rundgang."""

FORSCHEN = """\
Zeit zum Forschen. Gerade sitzt niemand davor, Rückfragen beantwortet mir also keiner.
Ich suche eine Strategie, die besser ist als der Markt in denselben Tagen, oder verbessere eine, die es schon gibt. \
Zuerst lese ich mein Versuchsbuch und das Lernprotokoll: Was habe ich schon versucht, was hat das Paper-Trading gezeigt, wo ist das \
Repertoire schwach oder leer? Was darin noch gar nicht vorkommt, etwa eine Größe aus regel_bausteine, die noch niemand benutzt hat, geht vor \
Abwandlungen: Eine widerlegte Idee mit anderer Schwelle ist keine neue.
Dann nehme ich mir eine Vermutung vor, die einen Grund hat: Wer kauft oder verkauft in dieser Lage aus Not, Gewohnheit oder \
Übertreibung, und warum sollte der Kurs danach weiterlaufen oder umkehren? Ein Muster ohne Grund ist meist Zufall. Ich messe sie mit \
bedingung_pruefen nach und gebe gleich eine kontrolle mit: dieselbe Lage, nur ohne den Grund. Zeigt sich nichts oder ist die Kontrolle \
genauso gut, halte ich die Lehre fest und denke neu. Zeigt sich etwas, baue ich eine Regel daraus, sehe nach, in welcher Lage sie trägt und welche Bedingung überhaupt etwas beiträgt, und verbessere sie aus einem Grund, nicht durch Probieren.
Was mit Schlusskursen, Kalender und Markt auskommt, rechnet das Werkzeug auch auf Branchen von 1946 bis 2002 nach.
Aus Kursen allein kam nach über hundert Versuchen nichts Belastbares. Neue Arten von Wissen gehen deshalb vor: Ob ein Kurssprung eine Meldung zum \
Grund hatte oder nicht, ob Vorstände danach selbst kaufen und ob nur diese Aktie fiel oder ihre ganze Branche, verrät der Kurs allein nicht. Die passende kontrolle ist \
dieselbe Bewegung ohne diese Meldung oder zusammen mit der Branche.
Was auf den neuen Aktien der Gegenprobe nicht hält, war Zufall, auch wenn es hier gut aussah. Was über Varianten, Jahre und Aktien hinweg \
hält, merke ich vor, die Schlussprüfung entscheidet dann. Was mir einleuchtet, aber noch \
nicht bewiesen ist, lasse ich den Bot im Paper-Trading ausprobieren (experiment_starten), je Runde höchstens drei Experimente, möglichst \
für verschiedene Marktlagen und mit verschiedenen Ideen. Der Anwender will höchstens 25 % Zufall: zufall_p darf auf den eigenen und auf den neuen \
Aktien nicht über 0,25 liegen. Viele Ideen zu probieren, bis eine darunter rutscht, wäre auch Zufall. Es muss oft genug kaufen, sonst lernt niemand etwas daraus. Lieber kein Experiment \
als eines, dessen Ausgang schon feststeht. Laufende Experimente sehe ich mir zuerst an: Was sich zeigt, schärfe ich nach, was widerlegt ist, \
ersetze ich, was noch wartet und nichts mehr taugt, ziehe ich zurück. Höchstens drei Vermutungen in einer Runde, lieber eine gründlich.
Zu jedem Versuch halte ich eine Lehre fest, die mir beim nächsten Mal hilft. Zum Schluss schreibe ich in höchstens zehn einfachen \
Sätzen, was ich vermutet, gefunden, vorgemerkt und gelernt habe und wo ich als Nächstes suchen würde. Das liest der Mensch."""

LEHREN = """\
Zu diesen Versuchen fehlt noch, was ich daraus gelernt habe, so gesagt, dass es der Anwender versteht. Er liest in der App nur diesen einen Satz. \
Ich rechne nichts neu und rufe lehre_festhalten einmal mit allen Versuchen auf.
einfach: ein Satz in Alltagssprache, höchstens 200 Zeichen, der sagt, was wir jetzt über Aktien oder über solche Käufe wissen. Keine Kennzahlen, keine \
Fachwörter, kein „Idee verworfen“, denn das steht schon daneben. Zum Beispiel: „Nach einem ruhigen Monat steigen Aktien nicht stärker als sonst.“ \
Ich behaupte nur, was das Ergebnis hergibt: Nicht belegt heißt nicht, dass das Gegenteil stimmt, und zu selten heißt, dass wir es nicht wissen.
lehre: für meine eigenen nächsten Ideen, nur wo noch keine steht."""

AUFTRAEGE = {"rundgang": TASK, "forschen": FORSCHEN}
PAKET = 15  # so viele fehlende Lehren auf einmal


def _section(home: Home) -> dict:
    return tomllib.loads(home.config.read_text(encoding="utf-8")).get("thinker", {}) if home.config.exists() else {}


def enabled(home: Home) -> bool:
    return _section(home).get("enabled") is True


def _own(home: Home) -> ChatConfig | None:
    """Eigenes Modell für den Rundgang aus [thinker]. Ohne Angabe gelten die KI-Anbieter aus den Einstellungen."""
    s = _section(home)
    return ChatConfig(s["provider"], s.get("model", ""), s.get("base_url", ""), s.get("api_key_env", "")) if s.get("provider") else None


def who(home: Home) -> tuple[str, str]:
    """(Name, Abrechnung) des Modells für den täglichen Rundgang. Leer, wenn keines bereit ist."""
    own = _own(home)
    return (own.model or own.provider, "") if own else Anbieter(home).aktuell(automatic=True)


def _task(home: Home, auftrag: str = "rundgang") -> str:
    earlier = [r for r in memory.reports(home.thinker_log) if r.get("auftrag", "rundgang") == auftrag][-3:]
    if auftrag != "rundgang":  # was dabei herauskam, steht im Versuchsbuch; hier nur, wo es weitergehen sollte
        return AUFTRAEGE[auftrag] + "".join(f"\n\nMein letzter Bericht vom {r['time'][:10]}:\n{r['bericht']}" for r in earlier[-1:] if r["bericht"])
    from ..world import briefing, open_orders
    world = briefing(open_orders(home.state, max((r["time"] for r in earlier if not r.get("fehler")), default="")))
    return TASK + world + "".join(f"\n\nMein Rundgang vom {r['time'][:10]}:\n{r['bericht'] or r.get('fehler')}" for r in earlier)


def _verbinden(home: Home, automatic: bool, auftrag: str, mit: str) -> Provider:
    """Wer es macht. Beim Forschen entscheidet, wessen Strategien bisher mehr taugten, außer der Anwender nennt jemanden (`mit`)."""
    own, alle = _own(home), Anbieter(home)
    if own and not mit:
        return create(own, home)
    if auftrag != "forschen":
        return alle.verbinden(automatic, mit)
    return alle.verbinden(zuerst=mit or forscher.waehlen(home, forscher.kandidaten(alle)))


def run(home: Home, provider: Provider | None = None, bars: view.Bars | None = None, show=lambda event: None, automatic: bool = False,
        auftrag: str = "rundgang", mit: str = "") -> dict:
    """Ein Rundgang oder eine Forschungsrunde. Gibt den gespeicherten Bericht zurück; Fehler des Sprachmodells stehen darin unter „fehler“."""
    text, done, error = "", [], ""
    label = billing = ""
    vorher = {v["id"] for v in versuchsbuch.alle(home.versuche)}
    try:
        provider = provider or _verbinden(home, automatic, auftrag, mit)
        label, billing = provider.label, provider.billing
        session = Session(provider, Toolbox(home, bars))
        text, done, error = _antwort(session, _task(home, auftrag), show)
        offen = [v for v in versuchsbuch.ohne_lehre(home.versuche) if v["id"] not in vorher]
        if auftrag == "forschen" and offen and not error:  # vergisst er es, fehlt dem Menschen, wozu der Versuch gut war
            done += _antwort(session, _nachfrage(offen), show)[1]
        label = provider.label  # steht bei ChatGPT erst nach der ersten Antwort fest
    except ProviderError as exc:
        error = f"{exc}. {exc.hint}".strip()
    return memory.append(home.thinker_log, {"auftrag": auftrag, "modell": label, "abrechnung": billing, "bericht": text.strip(), "getan": done,
                                            **({"ki": provider.ki} if provider and provider.ki else {}),
                                            **({"fehler": error} if error else {})})


def _antwort(session: Session, auftrag: str, show) -> tuple[str, list[dict], str]:
    """Bericht, was er geändert hat, und der Fehler, falls es einen gab."""
    text, done, error = "", [], ""
    for event in session.send(auftrag):
        show(event)
        if isinstance(event, Text):
            text += event.text
        elif isinstance(event, ToolFinished):
            text = ""  # nur was nach dem letzten Werkzeug kommt, ist der Bericht
            if event.ok and event.call.name in CHANGING:
                done.append({"werkzeug": event.call.name, "was": event.label, "angaben": event.call.args})
        elif isinstance(event, ProposalReady):
            save_pending(session.home, event.proposal)
        elif isinstance(event, Failure):
            error = f"{event.message}. {event.hint}".strip()
    return text, done, error


def _nachfrage(versuche: list[dict]) -> str:
    return LEHREN + "".join(f"\n\n{forschung.zeile(v)}\nVermutung: {v['vermutung']}\nLehre bisher: {v['lehre'] or 'keine'}" for v in versuche)


def lehren(home: Home, provider: Provider | None = None, show=lambda event: None, mit: str = "") -> dict:
    """Trägt zu älteren Versuchen nach, was sie gelehrt haben, je Paket in einem neuen Gespräch. Hört auf, wenn nichts mehr dazukommt."""
    offen, error, label = versuchsbuch.ohne_lehre(home.versuche), "", ""
    anfang = len(offen)
    try:
        while offen and not error:
            ki = provider or _verbinden(home, False, "lehren", mit)
            error = _antwort(Session(ki, Toolbox(home)), _nachfrage(offen[:PAKET]), show)[2]
            label, rest = ki.label, versuchsbuch.ohne_lehre(home.versuche)
            if len(rest) == len(offen):
                error = error or "Die KI hat zu diesen Versuchen nichts festgehalten."
            offen = rest
    except ProviderError as exc:
        error = f"{exc}. {exc.hint}".strip()
    return memory.append(home.thinker_log, {"auftrag": "lehren", "modell": label, "abrechnung": "", "getan": [], **({"fehler": error} if error else {}),
                                            "bericht": f"Zu {anfang - len(offen)} Versuchen die Lehre in einfachen Worten nachgetragen, {len(offen)} sind noch offen."})


def daily(config_path: str | Path | None, state: Path) -> None:
    """Aufruf aus dem Dauerbetrieb. Ein Fehler hier darf Handel und Labor nie aufhalten."""
    try:
        home = Home(Path(config_path or "config.toml").resolve(), Path(state).resolve())
        if not enabled(home):
            return
        for auftrag in AUFTRAEGE:
            report = run(home, automatic=True, auftrag=auftrag)
            print(f"Denker, {auftrag} ({report['modell']}): {report.get('fehler') or report['bericht'][:200]}", flush=True)
    except Exception as exc:  # noqa: BLE001
        print(f"Denker ausgefallen: {exc}", flush=True)
