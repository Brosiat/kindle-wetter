#!/usr/bin/env python3
"""Aufweck-Plan fuer den Kindle und Takt der Bild-Kette auf GitHub.

Der Kindle wacht auf einem 5-Minuten-Raster auf (Minute 3, 8, 13, ...), der Abstand haengt von der Tageszeit ab.
GitHub rendert jeweils VORLAUF Minuten vorher ein frisches Bild.
Nutzung im Workflow:  python plan.py --warte   -> Sekunden bis zum naechsten Rendern
"""
import sys
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

TZ = "Europe/Berlin"
# (von, bis, Abstand in Minuten) in Ortszeit; ausserhalb davon schlaeft der Kindle.
PLAN_WERKTAG = [("06:00", "06:30", 15), ("06:30", "08:00", 5), ("08:00", "16:00", 15), ("16:00", "18:30", 10), ("18:30", "23:00", 15)]
PLAN_WOCHENENDE = [("08:00", "22:00", 10)]
RASTER_OFFSET = 3  # Kindle-Termine liegen auf Minute 3, 8, 13, ...
VORLAUF = 4  # so viele Minuten vor dem Kindle-Termin rendert GitHub
MAX_WARTEN = 5 * 3600  # ein GitHub-Lauf darf hoechstens 6 Stunden dauern


def _min(hhmm):
    h, m = hhmm.split(":")
    return int(h) * 60 + int(m)


def interval_at(local):
    """Abstand in Minuten zu dieser Ortszeit, oder None ausserhalb der aktiven Zeiten."""
    plan = PLAN_WERKTAG if local.weekday() < 5 else PLAN_WOCHENENDE
    t = local.hour * 60 + local.minute
    for a, b, iv in plan:
        if _min(a) <= t < _min(b):
            return iv
    return None


def next_wake(now_utc, min_abstand=1):
    """Naechster Kindle-Termin (Epoche UTC) und der Abstand seines Zeitfensters."""
    local = now_utc.astimezone(ZoneInfo(TZ)).replace(second=0, microsecond=0)
    base = local.replace(minute=0)
    for k in range(0, 12 * 48):
        cand = base + timedelta(minutes=RASTER_OFFSET + 5 * k)
        if cand < local + timedelta(minutes=min_abstand):
            continue
        iv = interval_at(cand)
        if iv is not None and (cand.minute - RASTER_OFFSET) % iv == 0:
            return int(cand.timestamp()), iv
    return int((local + timedelta(minutes=60)).timestamp()), 60  # Notfall-Rueckfall


def write_schedule(path, now_utc):
    # Der Kindle liest diese Datei erst bei seinem Termin, der VORLAUF Minuten nach dem Rendern liegt.
    # Deshalb steht hier schon der Termin danach, sonst laege next_epoch beim Lesen in der Vergangenheit.
    nxt, iv = next_wake(now_utc, min_abstand=VORLAUF + 1)
    loc = datetime.fromtimestamp(nxt, ZoneInfo(TZ)).strftime("%Y-%m-%d %H:%M")
    with open(path, "w") as f:
        f.write(f"render_epoch={int(now_utc.timestamp())}\nnext_epoch={nxt}\ninterval_min={iv}\nnext_local={loc}\n")
    return nxt, loc


def warte_sekunden(now_utc):
    """Sekunden bis zum naechsten Rendern (Kindle-Termin minus Vorlauf), mindestens 60, hoechstens MAX_WARTEN."""
    nxt, _ = next_wake(now_utc, min_abstand=VORLAUF + 1)
    sek = nxt - VORLAUF * 60 - int(now_utc.timestamp())
    return max(60, min(MAX_WARTEN, sek))


if __name__ == "__main__":
    if "--warte" in sys.argv:
        print(warte_sekunden(datetime.now(timezone.utc)))
