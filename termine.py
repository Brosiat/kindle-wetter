#!/usr/bin/env python3
"""Rendert ein Termine-Bild (758x1024, 8 Bit Graustufen) mit den naechsten Veranstaltungen
ausgewaehlter Luebecker Locations, Quelle: wasgehtapp.de.

Nur die Seiten /location.php und /termin_details.php werden abgerufen; diese sind laut
robots.txt der Seite fuer normale Crawler erlaubt (nur /ical.php, /map.php, /medien.php,
/ajax_*.php und /export*.php sind gesperrt, die wir nicht nutzen). Abruf max. ein paar
mal taeglich, mit eigener User-Agent-Kennung.

Nutzung: python3 termine.py [AUSGABE.png]
"""
import html
import os
import re
import sys
import time
import urllib.request
from datetime import date, datetime

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, "assets")
FONT = os.path.join(ASSETS, "DejaVuSans.ttf")
FONT_B = os.path.join(ASSETS, "DejaVuSans-Bold.ttf")
F = lambda s, b=False: ImageFont.truetype(FONT_B if b else FONT, s)
UA = {"User-Agent": "kindle-termine-privat/1.0 (persoenliches Bastelprojekt, nicht kommerziell)"}

W, H = 758, 1024
L, R = 28, W - 28

VENUES = [
    (524, "Theater Combinale"),
    (659, "Tonfink"),
    (518, "Kommunales Kino"),
    (476, "Theater Lübeck"),
    (470, "MuK"),
    (16239, "Kulturwerft Gollan"),
]
MAX_PRO_VENUE = 4
MONATE = ["", "Jan", "Feb", "Mär", "Apr", "Mai", "Jun", "Jul", "Aug", "Sep", "Okt", "Nov", "Dez"]

TERMIN_START_RE = re.compile(r'<div class="termin inline"')
DATUM_RE = re.compile(
    r'<span class="dow">[^<]*</span><span class="dom">(?P<dom>[^<]*)</span>'
    r'<span class="mon">(?P<mon>[^<]*)</span><span class="year">(?P<year>[^<]*)</span>',
    re.S,
)
TITEL_RE = re.compile(r'<h3 class="titel">\s*<a[^>]*class="target"[^>]*>(?P<titel>[^<]*)</a>', re.S)
ZEIT_RE = re.compile(r'<span class="zeit">\s*(?P<zeit>[0-9:]+)\s*Uhr\s*</span>', re.S)


def hole(venue_id):
    url = f"https://www.wasgehtapp.de/location.php?id={venue_id}"
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=25) as r:
        return r.read().decode("utf-8", errors="replace")


def parse_termine(raw_html, heute):
    starts = [m.start() for m in TERMIN_START_RE.finditer(raw_html)]
    starts.append(len(raw_html))
    out = []
    for i in range(len(starts) - 1):
        block = raw_html[starts[i]:starts[i + 1]]
        dm = DATUM_RE.search(block)
        tm = TITEL_RE.search(block)
        if not dm or not tm:
            continue
        try:
            tag = date(int(dm["year"]), MONATE_INDEX[dm["mon"]], int(dm["dom"]))
        except (KeyError, ValueError):
            continue
        if tag < heute:
            continue
        titel = html.unescape(tm["titel"]).strip()
        if not titel:
            continue
        zm = ZEIT_RE.search(block)
        zeit = zm["zeit"] if zm else ""
        out.append((tag, zeit, titel))
    out.sort(key=lambda t: (t[0], t[1]))
    return out


MONATE_INDEX = {m: i for i, m in enumerate(MONATE) if m}


def lade_alle():
    ergebnis = []
    heute = date.today()
    for vid, name in VENUES:
        try:
            raw = hole(vid)
            termine = parse_termine(raw, heute)
        except Exception as e:
            print(f"warnung: {name} ({vid}) fehlgeschlagen: {e}", file=sys.stderr)
            termine = []
        ergebnis.append((name, termine[:MAX_PRO_VENUE]))
        time.sleep(1)  # keine Lastspitzen erzeugen
    return ergebnis


def zeile_text(tag, zeit, titel, heute):
    tage = (tag - heute).days
    if tage == 0:
        tagtext = "Heute"
    elif tage == 1:
        tagtext = "Morgen"
    else:
        wd = ["Mo", "Di", "Mi", "Do", "Fr", "Sa", "So"][tag.weekday()]
        tagtext = f"{wd} {tag.day}.{tag.month}."
    zeitteil = f" {zeit}" if zeit else ""
    return f"{tagtext}{zeitteil}", titel


def kuerze(draw, text, font, maxw):
    if draw.textlength(text, font=font) <= maxw:
        return text
    while text and draw.textlength(text + "…", font=font) > maxw:
        text = text[:-1]
    return text + "…"


def render(ausgabe):
    daten = lade_alle()
    heute = date.today()

    im = Image.new("L", (W, H), 255)
    d = ImageDraw.Draw(im)

    f_titel = F(34, True)
    f_datum = F(20)
    f_venue = F(26, True)
    f_zeit = F(20, True)
    f_eintrag = F(21)
    f_fuss = F(16)

    y = 22
    d.text((L, y), "Termine Lübeck", font=f_titel, fill=0)
    stand = datetime.now().strftime("Stand %d.%m. %H:%M")
    wtxt = d.textlength(stand, font=f_datum)
    d.text((R - wtxt, y + 10), stand, font=f_datum, fill=0)
    y += 50
    d.line([L, y, R, y], fill=0, width=2)
    y += 14

    n = len(daten)
    verfuegbar = H - y - 36  # Platz fuer Fusszeile reservieren
    hoehe_pro_venue = verfuegbar // n

    for name, termine in daten:
        y0 = y
        d.text((L, y), name, font=f_venue, fill=0)
        y += 34
        if not termine:
            d.text((L + 6, y), "keine bekannten Termine", font=f_eintrag, fill=90)
            y += 26
        else:
            for tag, zeit, titel in termine:
                links, rechts = zeile_text(tag, zeit, titel, heute)
                d.text((L + 6, y), links, font=f_zeit, fill=0)
                lw = d.textlength(links, font=f_zeit)
                titel_x = L + 6 + lw + 14
                titel_kurz = kuerze(d, rechts, f_eintrag, R - titel_x)
                d.text((titel_x, y + 2), titel_kurz, font=f_eintrag, fill=20)
                y += 27
        y = y0 + hoehe_pro_venue
        d.line([L, y - 6, R, y - 6], fill=180, width=1)

    fuss = "Quelle: wasgehtapp.de  ·  Lübeck"
    d.text((L, H - 26), fuss, font=f_fuss, fill=90)

    im.save(ausgabe, optimize=True)
    print(f"gespeichert: {ausgabe}")


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "termine.png"
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    render(out)
