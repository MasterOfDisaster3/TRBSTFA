"""Profil, Einstellungen, Zugänge und Handelsplattformen für die App. Kein HTTP und keine Darstellung, nur Daten.

Hier ändert der Mensch selbst, deshalb gilt es sofort. Die KI geht denselben Weg über einen Vorschlag, den er bestätigt
(assistant/tools.py). An die Zugänge kommt sie gar nicht. Alles Persönliche bleibt in data/ auf diesem Rechner.
"""

from __future__ import annotations

import json
import math
import os
import threading
from collections.abc import Callable

from . import settings, vault, view
from .assistant import memory, present, thinker
from .assistant.home import Home
from .assistant.session import ProviderError
from .broker import accounts, profiles
from .broker.base import PackageMissing
from .odds import level_risk
from .paths import broker_of
from .risk_profile import profile

NAMES = ("sehr vorsichtig", "vorsichtig", "vorsichtig", "eher vorsichtig", "ausgewogen", "eher mutig", "mutig", "spekulativ",
         "sehr spekulativ", "höchstes Risiko")
WARN_FROM = 7
FIELDS = {"risikostufe": "risk_level", "horizont_tage": "horizon_days", "verlustgrenze_pct": "max_loss_pct", "startkapital": "starting_cash"}
SOON = "Gilt ab dem nächsten Durchlauf des Bots, also in höchstens fünf Minuten."


def _ok(text: str, hint: str = "") -> dict:
    return {"ok": True, "text": text, "hinweis": hint}


def _no(text: str, hint: str = "") -> dict:
    return {"ok": False, "text": text, "hinweis": hint}


def level_text(level: int) -> str:
    p = profile(level)
    return (f"Höchstens {p.max_position_pct:.0f} % je Aktie, {p.cash_reserve_pct:.0f} % bleiben frei. "
            f"Das Depot schwankt etwa {level_risk(level).volatility_pct:.0f} % im Jahr.")


class Account:
    def __init__(self, home: Home):
        self.home, self._lock = home, threading.RLock()

    @property
    def _profile(self):
        return self.home.data / "profil.json"

    # Lesen

    def lesen(self) -> dict:
        s, cfg = view.snapshot(self.home.state), settings.read(self.home.config)
        return {
            "profil": {"name": str(view.load(self._profile, {}).get("name", "")), "seit": s.start_date or ""},
            "handel": {"risikostufe": cfg.risk_level,
                       "stufen": [{"stufe": i, "name": name, "text": level_text(i)} for i, name in enumerate(NAMES, 1)],
                       "horizont_tage": cfg.horizon_days, "horizont_ende": cfg.horizon_end or "", "verlustgrenze_pct": cfg.max_loss_pct,
                       "startkapital": s.start if s.exists else cfg.starting_cash, "startkapital_fest": s.exists, "warnung_ab": WARN_FROM},
            "denker": self._thinker(),
            "zugaenge": [self._access(a) for a in vault.ACCESS.values()],
            "plattformen": profiles.platforms(broker_of(self.home.state)),
            "gedaechtnis": [{"id": e["id"], "zeit": e["time"], "text": e["text"]} for e in memory.entries(self.home.memory)][::-1],
        }

    def _thinker(self) -> dict:
        name, billing = thinker.who(self.home)
        last = next(iter(memory.reports(self.home.thinker_log)[::-1]), None)
        return {"taeglich": thinker.enabled(self.home), "modell": name,
                "hinweis": f"Prüft das System und entwickelt Strategien, einmal am Tag nach Börsenschluss mit {name}. {billing}".strip() if name else "Schalte zuerst eine KI ein.",
                "letzter": {"zeit": last["time"], "bericht": last["bericht"] or last.get("fehler", "")} if last else None}

    def _access(self, a: vault.Access) -> dict:
        source, note = "", ""
        value = os.environ.get(a.env) or None
        if value:
            source, note = "Umgebungsvariable", f"Kommt aus {a.env} und hat Vorrang."
        else:
            try:
                value = vault.saved(a.env)
                source = vault.place() if value else ""
            except vault.VaultError as exc:
                note = f"{exc}"
        # Das Thema bei ntfy ist selbst das Geheimnis und kurz, davon zeigt schon das Ende zu viel.
        return {"id": a.id, "name": a.name, "wofuer": a.purpose, "gesetzt": bool(value), "ende": value[-4:] if value and a.check else "",
                "quelle": source, "link": a.link, "pruefbar": bool(a.check), "hinweis": note}

    # Ändern

    def _try(self, change: Callable[[], dict]) -> dict:
        with self._lock:
            try:
                return change()
            except (OSError, ValueError, vault.VaultError, ProviderError) as exc:
                return _no(f"{exc}".rstrip(".") + ".", getattr(exc, "hint", ""))

    def profil_aendern(self, werte: dict) -> dict:
        def change() -> dict:
            name = " ".join(str(werte.get("name", "")).split())
            if len(name) > 60:
                raise ValueError("Höchstens 60 Zeichen")
            self._profile.parent.mkdir(parents=True, exist_ok=True)
            tmp = self._profile.with_suffix(".neu")
            tmp.write_text(json.dumps({"name": name}, ensure_ascii=False), encoding="utf-8")
            tmp.chmod(0o600)
            os.replace(tmp, self._profile)
            return _ok("Gespeichert.", "Der Name bleibt auf diesem Rechner, auch die KI erfährt ihn nicht.")
        return self._try(change)

    def handel_aendern(self, werte: dict, risiko_bestaetigt: bool = False) -> dict:
        """Nur die genannten Werte. Ab Stufe 7 beim ersten Mal nur die Warnung, geändert wird erst mit der Bestätigung."""
        def change() -> dict:
            if unknown := set(werte) - set(FIELDS):
                raise ValueError(f"Unbekannte Einstellung: {', '.join(sorted(unknown))}")
            try:
                new = {FIELDS[k]: float(str(v).replace(",", ".")) for k, v in werte.items()}
            except ValueError:
                raise ValueError("Bitte eine Zahl eingeben") from None
            if not all(math.isfinite(v) for v in new.values()):
                raise ValueError("Bitte eine Zahl eingeben")
            if any(new.get(k, 0) != int(new.get(k, 0)) for k in ("risk_level", "horizon_days")):
                raise ValueError("Bitte eine ganze Zahl eingeben")
            old, s = settings.read(self.home.config), view.snapshot(self.home.state)
            if "starting_cash" in new and s.exists and new["starting_cash"] != s.start:
                raise ValueError("Das Startkapital steht fest, sobald das Depot eröffnet ist")
            p = settings.propose(old, **new)
            if p.new == old:
                return _ok("Das ist schon so eingestellt.")
            raised = p.new.risk_level >= WARN_FROM and p.new.risk_level > old.risk_level
            if raised and not risiko_bestaetigt:
                return _no("Bitte bestätige das Risiko.") | {"warnung": present.risk_warning(p.new.risk_level)}
            settings.apply(self.home.config, p, risk_ack=True)
            return _ok("Gespeichert.", SOON)
        return self._try(change)

    def broker_wechseln(self, id: str, verkaufen: bool = False, bestaetigt: bool = False) -> dict:
        """Ohne Bestätigung nur die Rückfrage. `verkaufen` gilt für das Portfolio beim bisherigen Broker."""
        def change() -> dict:
            cfg = accounts.config(self.home.config)
            if id not in profiles.ready():
                raise ValueError("Dieser Broker ist noch nicht angebunden")
            if id == cfg.broker:
                return _ok(f"{profiles.get(id).name} ist schon ausgewählt.")
            try:
                accounts.check(id, cfg)  # ohne Verbindung stünde der Bot nach dem Wechsel still
            except PackageMissing:
                return _no("Dafür fehlt noch ein Zusatzpaket.", "Es wird einmal aus dem Internet geladen, etwa 1 MB.") | {"paket_fehlt": True}
            if not bestaetigt:
                return _no("Bitte bestätige den Wechsel.") | {"warnung": accounts.notice(self.home.state, cfg.broker, id, verkaufen)}
            accounts.switch(self.home.config, self.home.state, id, verkaufen)
            return _ok(f"Gewechselt zu {profiles.get(id).name}.", SOON)
        return self._try(change)

    def broker_paket(self, id: str) -> dict:
        """Installiert, was die Anbindung an diesen Broker zusätzlich braucht."""
        def change() -> dict:
            accounts.install(id)
            return _ok("Zusatzpaket installiert.", "Du kannst jetzt wechseln.")
        return self._try(change)

    def denker_aendern(self, werte: dict) -> dict:
        def change() -> dict:
            on = werte.get("taeglich")
            if not isinstance(on, bool):
                raise ValueError("Es fehlt: taeglich")
            name, billing = thinker.who(self.home)
            if on and not name:
                raise ValueError("Schalte zuerst eine KI ein. Das Claude-Abo zählt hier nicht, automatische Läufe gehen nicht darüber")
            settings.set_values(self.home.config, [("thinker", "enabled", "true" if on else "false")])
            return _ok("Der tägliche Rundgang ist an." if on else "Der tägliche Rundgang ist aus.", f"Mit {name}. {billing}".strip() if on else "")
        return self._try(change)

    def merken(self, text: str) -> dict:
        """Ein Wunsch des Anwenders, der ab jetzt für jedes Gespräch und jeden Rundgang gilt."""
        def change() -> dict:
            if vault.contains_secret(text):
                raise ValueError("Das sieht nach einem Schlüssel aus. Er gehört unter Zugänge")
            memory.remember(self.home.memory, text)
            return _ok("Gemerkt.", "Gilt ab dem nächsten Gespräch.")
        return self._try(change)

    def vergessen(self, id: str) -> dict:
        def change() -> dict:
            memory.forget(self.home.memory, id)
            return _ok("Vergessen.")
        return self._try(change)

    # Zugänge: Schlüssel gehen nur hinein, nie wieder heraus

    @staticmethod
    def _find(id: str) -> vault.Access:
        if id not in vault.ACCESS:
            raise ValueError("Diesen Zugang gibt es nicht")
        return vault.ACCESS[id]

    def schluessel_setzen(self, id: str, wert: str) -> dict:
        """Prüft beim Anbieter und legt ab. Einen abgelehnten Schlüssel speichert er nicht."""
        def change() -> dict:
            a = self._find(id)
            value = vault.clean(a, str(wert))
            works = vault.test(a, value) if a.check else None
            if works is False:
                return _no(f"{a.name} lehnt diesen Schlüssel ab. Er ist nicht gespeichert.", "Bitte noch einmal kopieren oder einen neuen anlegen.")
            vault.store(a, value)
            note = f"Es gilt aber weiter {a.env} aus der Umgebung. " if os.environ.get(a.env) else ""
            if a.check:
                note += "Geprüft, er funktioniert." if works else f"{a.name} war gerade nicht erreichbar, der Schlüssel ist noch ungeprüft."
            else:
                note += "Schick dir zur Probe eine Meldung."
            return _ok(f"Gespeichert: {vault.place()}.", note)
        return self._try(change)

    def schluessel_loeschen(self, id: str) -> dict:
        def change() -> dict:
            a = self._find(id)
            removed = vault.remove(a)
            note = f"{a.env} aus der Umgebung gilt weiter." if os.environ.get(a.env) else ""
            return _ok("Gelöscht." if removed else "Hier war kein Schlüssel gespeichert.", note)
        return self._try(change)

    def schluessel_pruefen(self, id: str) -> dict:
        """Fragt den Anbieter. Bei ntfy geht stattdessen eine Probemeldung hinaus."""
        def change() -> dict:
            a = self._find(id)
            value = vault.lookup(a.env)
            if not value:
                raise ValueError("Hier ist noch nichts eingetragen")
            if a.id == "ntfy":
                from .notify import push
                return _ok("Probemeldung abgeschickt.", "Kommt nichts an, prüfe den Namen in der App ntfy.") if push(
                    "TRB-STFA", "Probe: Meldungen kommen an.") else _no("ntfy ist nicht erreichbar.")
            works = vault.test(a, value)
            if works is None:
                return _no(f"{a.name} ist gerade nicht erreichbar.")
            return _ok("Funktioniert.") if works else _no(f"{a.name} lehnt den Schlüssel ab.", "Bitte einen neuen eintragen.")
        return self._try(change)
