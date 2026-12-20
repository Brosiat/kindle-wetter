"""Haushalts-Leiste fuer den Kopf des Panels: Putzplan (drei Personen, woechentlicher Wechsel) und naechster Gelber Sack."""
import os
from datetime import date, timedelta

from PIL import ImageDraw

import haushalt_icons as hi
from render import F, HERE

PERSONEN = [("F", lambda z: hi.avatar_buchstabe("F", z)), ("K", lambda z: hi.avatar_buchstabe("K", z)), ("J", lambda z: hi.avatar_buchstabe("J", z))]
AUFGABEN = [("Bad", hi.icon_dusche), ("Küche", hi.icon_topf), ("frei", hi.pause_katze)]
REF_MONTAG = date(2026, 12, 7)  # Startwoche; danach rotiert es jede Woche weiter
START = [2, 0, 1]  # Aufgabe (0 Bad, 1 Küche, 2 frei) von F, K, J in der Startwoche, zufällig gewürfelt
WD = ["Mo", "Di", "Mi", "Do", "Fr", "Sa", "So"]


def putzplan(heute):
    montag = heute - timedelta(days=heute.weekday())
    wochen = (montag - REF_MONTAG).days // 7
    return [(PERSONEN[i], AUFGABEN[(START[i] + wochen) % 3]) for i in range(3)]


ICONS = {"sack": hi.icon_sack, "bio": hi.icon_bio, "papier": hi.icon_papier, "rest": hi.icon_rest}


def abfuhr_termine():
    """Liste (Datum, [Tonnen]) aus daten/abfuhr_J.txt."""
    pfad = os.path.join(HERE, "daten", "abfuhr_J.txt")
    out = []
    if os.path.exists(pfad):
        for z in open(pfad, encoding="utf-8"):
            z = z.split("#")[0].replace("*", "").split()
            if len(z) >= 2:
                out.append((date.fromisoformat(z[0]), [t for t in z[1:] if t in ICONS]))
    return sorted(out)


def naechste_abfuhr(heute):
    return next(((t, ts) for t, ts in abfuhr_termine() if t >= heute), (None, []))


def abfuhr_icons(tonnen, h=64):
    """1 Symbol gross, 2 nebeneinander, 3-4 im 2x2-Raster. Gibt (Bild, Breite) zurueck."""
    from PIL import Image
    n = len(tonnen)
    if n == 1:
        return ICONS[tonnen[0]](48), 48
    z = 36 if n == 2 else 32
    w = 2 * z + 2
    im = Image.new("L", (w, h), 255)
    for i, t in enumerate(tonnen):
        if n == 2:
            x, y = i * (z + 2), (h - z) // 2
        else:
            reihe, spalte = divmod(i, 2)
            x = spalte * (z + 2) + (z // 2 if reihe == 1 and n == 3 else 0)
            y = reihe * z
        im.paste(ICONS[t](z), (x, y))
    return im, w


def leiste(im, heute, x0=196, x1=820, y0=6, y1=76):
    """Zeichnet die Leiste mittig in den Bereich x0..x1, y0..y1."""
    d = ImageDraw.Draw(im)
    av, sym, gap, pair_gap = 58, 44, 2, 28
    pair_w = av + gap + sym
    group_w = 3 * pair_w + 2 * pair_gap
    termin, tonnen = naechste_abfuhr(heute)
    sack_w = 0
    if termin:
        tage = (termin - heute).days
        bild, iw = abfuhr_icons(tonnen)
        sack_w = iw + 10 + 112
    total = group_w + (30 + sack_w if termin else 0)
    x = x0 + (x1 - x0 - total) // 2
    cy = (y0 + y1) // 2
    for (pname, pfn), (aname, afn) in putzplan(heute):
        im.paste(pfn(av), (x, cy - av // 2))
        im.paste(afn(sym), (x + av + gap, cy - sym // 2 + 2))
        x += pair_w + pair_gap
    if termin:
        x += 30 - pair_gap
        d.line([x - 15, y0 + 8, x - 15, y1 - 8], fill=150, width=2)
        eilig = tage <= 1
        if eilig:
            d.rounded_rectangle([x - 6, y0 + 2, x + sack_w + 4, y1 - 2], radius=12, outline=0, width=4)
        im.paste(bild, (x, cy - bild.height // 2))
        tx = x + iw + 10
        wort = "heute" if tage == 0 else "morgen" if tage == 1 else f"in {tage} Tagen"
        d.text((tx, cy - 14), f"{WD[termin.weekday()]} {termin.day}.{termin.month}.", font=F(20, True), fill=0, anchor="lm")
        d.text((tx, cy + 12), wort, font=F(17, eilig), fill=0 if eilig else 70, anchor="lm")
