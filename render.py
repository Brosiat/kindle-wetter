#!/usr/bin/env python3
"""Rendert das Kindle-Wetterbild (758x1024, 8 Bit Graustufen) fuer einen Kindle Paperwhite 2.

Konfiguration ueber Umgebungsvariablen (GitHub: Secrets/Variablen):
  WETTER_LAT, WETTER_LON   Koordinaten (Pflicht)
  WETTER_CITY              Ortsname im Bild (Standard: Ort)
Nutzung: python3 render.py [AUSGABE.png]
"""
import io
import json
import math
import os
import sys
import urllib.request
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, "assets")
CITY = os.environ.get("WETTER_CITY", "Ort")
LAT = float(os.environ["WETTER_LAT"])
LON = float(os.environ["WETTER_LON"])
TZ = "Europe/Berlin"
W, H = 758, 1024
L, R = 40, W - 40
FONT = os.path.join(ASSETS, "DejaVuSans.ttf")
FONT_B = os.path.join(ASSETS, "DejaVuSans-Bold.ttf")
F = lambda s, b=False: ImageFont.truetype(FONT_B if b else FONT, s)
SHORT_DAY = ["Mo", "Di", "Mi", "Do", "Fr", "Sa", "So"]
MM_SCALE = 2.5  # volle Balkenhoehe = 2,5 mm Niederschlag pro Stunde
UA = {"User-Agent": "kindle-wetter-privat/1.0"}

WEEKDAYS = ["Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag", "Sonntag"]
WMO = {
    0: "Klar", 1: "Überwiegend klar", 2: "Teilweise bewölkt", 3: "Bedeckt",
    45: "Nebel", 48: "Reifnebel",
    51: "Leichter Nieselregen", 53: "Nieselregen", 55: "Starker Nieselregen",
    56: "Gefrierender Nieselregen", 57: "Gefrierender Nieselregen",
    61: "Leichter Regen", 63: "Regen", 65: "Starker Regen",
    66: "Gefrierender Regen", 67: "Gefrierender Regen",
    71: "Leichter Schneefall", 73: "Schneefall", 75: "Starker Schneefall", 77: "Schneegriesel",
    80: "Leichte Schauer", 81: "Schauer", 82: "Heftige Schauer",
    85: "Schneeschauer", 86: "Starke Schneeschauer",
    95: "Gewitter", 96: "Gewitter mit Hagel", 99: "Gewitter mit Hagel",
}


def kind_of(code):
    if code in (0, 1):
        return "clear"
    if code == 2:
        return "partly"
    if code == 3:
        return "cloud"
    if code in (45, 48):
        return "fog"
    if code in (71, 73, 75, 77, 85, 86):
        return "snow"
    if code in (95, 96, 99):
        return "thunder"
    return "rain"


def short(text, n=22):
    return text if len(text) <= n else text[: n - 1] + "…"


def icon(kind, size, night=False):
    S = 4
    n = size * S
    im = Image.new("L", (n, n), 255)
    d = ImageDraw.Draw(im)
    lw = max(2, n // 22)

    def cloud(cx, cy, w, fill=255):
        h = w * 0.55
        r1, r2, r3 = h * 0.5, h * 0.68, h * 0.46
        parts = [
            (cx - w * 0.28, cy + h * 0.10, r1),
            (cx + 0.02 * w, cy - h * 0.12, r2),
            (cx + w * 0.30, cy + h * 0.14, r3),
        ]
        base = [cx - w * 0.28, cy + h * 0.10, cx + w * 0.30, cy + h * 0.14 + r3]
        # Aussenlinie: dicke schwarze Kreise, dann innen weiss
        for ox, oy, r in parts:
            d.ellipse([ox - r - lw, oy - r - lw, ox + r + lw, oy + r + lw], fill=0)
        d.rectangle([base[0], cy + h * 0.10, base[2], base[3] + lw], fill=0)
        for ox, oy, r in parts:
            d.ellipse([ox - r, oy - r, ox + r, oy + r], fill=fill)
        d.rectangle([base[0], cy + h * 0.10, base[2], base[3]], fill=fill)
        return cy + h * 0.14 + r3  # Unterkante

    def sun(cx, cy, r, rays=True):
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=0, width=lw, fill=255)
        if rays:
            import math
            for i in range(8):
                a = i * math.pi / 4
                x1, y1 = cx + math.cos(a) * r * 1.35, cy + math.sin(a) * r * 1.35
                x2, y2 = cx + math.cos(a) * r * 1.75, cy + math.sin(a) * r * 1.75
                d.line([x1, y1, x2, y2], fill=0, width=lw)

    def moon(cx, cy, r):
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=0)
        d.ellipse([cx - r + r * 0.55, cy - r - r * 0.1, cx + r + r * 0.55, cy + r - r * 0.1], fill=255)

    c = n / 2
    if kind == "clear":
        moon(c, c, n * 0.28) if night else sun(c, c, n * 0.22)
    elif kind == "partly":
        if night:
            moon(n * 0.38, n * 0.36, n * 0.19)
        else:
            sun(n * 0.38, n * 0.36, n * 0.15)
        cloud(n * 0.55, n * 0.58, n * 0.66)
    elif kind == "cloud":
        cloud(c, c, n * 0.80)
    elif kind == "fog":
        for i, (y, a, b) in enumerate([(0.30, 0.15, 0.85), (0.46, 0.25, 0.92), (0.62, 0.10, 0.78), (0.78, 0.22, 0.88)]):
            d.line([n * a, n * y, n * b, n * y], fill=0, width=lw * 2)
    elif kind in ("rain", "snow", "thunder"):
        bottom = cloud(c, n * 0.36, n * 0.74)
        if kind == "rain":
            for x in (0.30, 0.50, 0.70):
                d.line([n * x + n * 0.04, bottom + n * 0.06, n * x - n * 0.04, bottom + n * 0.22], fill=0, width=lw)
        elif kind == "snow":
            for x, dy in ((0.30, 0.10), (0.50, 0.22), (0.70, 0.10)):
                cx, cy, r = n * x, bottom + n * dy, n * 0.035
                d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=0)
        else:
            bx, by = n * 0.50, bottom - n * 0.02
            d.polygon([(bx + n * 0.04, by), (bx - n * 0.10, by + n * 0.16), (bx - n * 0.01, by + n * 0.16),
                       (bx - n * 0.07, by + n * 0.30), (bx + n * 0.12, by + n * 0.10), (bx + n * 0.02, by + n * 0.10)],
                      fill=0)
    return im.resize((size, size), Image.LANCZOS)


def get(url, tries=4):
    """Abruf mit Wiederholungen: ein kurzer Aussetzer (z. B. beim DWD-Server) soll nicht den ganzen Lauf kippen."""
    import time
    for k in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
                return r.read()
        except Exception:
            if k == tries - 1:
                raise
            time.sleep(3 * (k + 1))


def merc(lat, lon):
    x = (lon + 180) / 360
    y = (1 - math.log(math.tan(math.radians(lat)) + 1 / math.cos(math.radians(lat))) / math.pi) / 2
    return x, y


def radar_map(lat, lon, w, h=None, zoom=9, tiles=5, src_w=768, caption="Radar aktuell · © OpenStreetMap, DWD"):
    h = h or w
    n = 2 ** zoom
    fx, fy = merc(lat, lon)
    cx, cy = int(fx * n), int(fy * n)
    half = tiles // 2
    cache = os.path.join(ASSETS, f"basemap_{zoom}_{cx}_{cy}_{tiles}.png")
    if os.path.exists(cache):
        base = Image.open(cache).convert("RGB")
    else:
        base = Image.new("RGB", (256 * tiles, 256 * tiles), "white")
        for i in range(tiles):
            for j in range(tiles):
                url = f"https://tile.openstreetmap.org/{zoom}/{cx - half + i}/{cy - half + j}.png"
                base.paste(Image.open(io.BytesIO(get(url))).convert("RGB"), (256 * i, 256 * j))
        base.save(cache)
    Rm = 20037508.342789244
    tile_to_m = lambda tx, ty: ((tx / n * 2 - 1) * Rm, (1 - ty / n * 2) * Rm)
    x0, y1 = tile_to_m(cx - half, cy - half)
    x1, y0 = tile_to_m(cx - half + tiles, cy - half + tiles)
    px = 256 * tiles
    url = ("https://maps.dwd.de/geoserver/dwd/wms?service=WMS&version=1.3.0&request=GetMap"
           f"&layers=dwd:Niederschlagsradar&styles=&crs=EPSG:3857&bbox={x0},{y0},{x1},{y1}"
           f"&width={px}&height={px}&format=image/png&transparent=true")
    try:
        radar = Image.open(io.BytesIO(get(url))).convert("RGBA")
    except Exception as e:  # DWD-Aussetzer: Karte ohne Regenschicht statt gar kein Bild
        print("radar nicht verfuegbar:", e)
        radar = None
        caption = "Radar nicht verfügbar · © OSM"
    g = base.convert("L").point(lambda v: 255 - int((255 - v) * 0.75))
    out = g.copy()
    mask = None
    if radar is not None:
        inten = radar.convert("L").point(lambda v: min(110, max(0, int(v * 0.6))))
        mask = radar.getchannel("A").point(lambda v: 255 if v > 20 else 0)
        out.paste(inten, (0, 0), mask)
    mx, my = (fx * n - (cx - half)) * 256, (fy * n - (cy - half)) * 256  # Kartenmitte = Luebeck, kein Marker
    s = w / src_w
    src_h = h / s
    crop = out.crop((int(mx - src_w / 2), int(my - src_h / 2), int(mx + src_w / 2), int(my + src_h / 2)))
    res = crop.resize((w, h), Image.LANCZOS)
    dd = ImageDraw.Draw(res)
    f = ImageFont.truetype(FONT, 14)
    tw = dd.textlength(caption, font=f)
    dd.rectangle([w - tw - 14, h - 22, w, h], fill=255)
    dd.text((w - 7, h - 20), caption, font=f, fill=70, anchor="ra")
    dd.rectangle([0, 0, w - 1, h - 1], outline=0, width=3)
    return res, mask is not None and mask.getbbox() is not None


def rain_status(data, now):
    m = data["minutely_15"]
    slots = [(datetime.fromisoformat(t), v or 0.0) for t, v in zip(m["time"], m["precipitation"])]
    slots = [(t, v) for t, v in slots if t > now - timedelta(minutes=1)][:8]
    soon = slots[:2]  # naechste ~30 Minuten
    wet = lambda v: v >= 0.1
    if any(wet(v) for _, v in soon):
        first = next(t for t, v in soon if wet(v))
        peak = max(v for _, v in soon)
        word = "leichter" if peak < 0.5 else ("mäßiger" if peak < 2.0 else "starker")
        head = f"Regen ab {first.strftime('%H:%M')}"
        sub = f"{word} Regen in den nächsten 30 Min"
        wetnow = True
    else:
        head = "Trocken"
        later = next((t for t, v in slots[2:] if wet(v)), None)
        sub = (f"nächste 30 Min kein Regen · danach ab {later.strftime('%H:%M')}" if later
               else "in den nächsten 30 Min kein Regen")
        wetnow = False
    return head, sub, slots, wetnow


def drops(level, h=18, total=3, gap=4):
    """level 0..3 gefuellte Tropfen von insgesamt 3 (Rest als Umriss)."""
    S = 4
    w = int(h * 0.72)
    img = Image.new("L", ((w * total + gap * (total - 1)) * S, h * S), 255)
    d = ImageDraw.Draw(img)
    for i in range(total):
        x0 = i * (w + gap) * S
        ww, hh = w * S, h * S
        r = ww / 2
        cy = hh - r - S
        tip = (x0 + r, S)
        pts = [tip, (x0 + 0.04 * ww, cy - r * 0.15), (x0 + 0.96 * ww, cy - r * 0.15)]
        filled = i < level
        lw = max(2, S)
        d.polygon(pts, fill=0 if filled else 255, outline=0)
        d.ellipse([x0, cy - r, x0 + ww, cy + r], fill=0 if filled else 255, outline=0, width=lw if not filled else 0)
        if not filled:  # Dreieck innen weiss ueberdecken, damit nur Umriss bleibt
            d.polygon([(tip[0], tip[1] + lw * 2), (x0 + 0.04 * ww + lw, cy), (x0 + 0.96 * ww - lw, cy)], fill=255)
            d.ellipse([x0 + lw, cy - r + lw, x0 + ww - lw, cy + r - lw], fill=255)
        else:
            pass
    return img.resize((img.width // S, img.height // S), Image.LANCZOS)


def level_of(p):
    p = p or 0
    return 0 if p < 10 else 1 if p < 40 else 2 if p < 70 else 3


def paste_drops(im, x, y, p, h=18, anchor="l", width=None):
    t = drops(level_of(p), h)
    if anchor == "c":
        x = x - t.width // 2
    im.paste(t, (int(x), int(y)))
    return t


def header(im, d, now, small=False):
    d.text((L, 20), CITY, font=F(40, True), fill=0)
    day = f"{SHORT_DAY[now.weekday()]}, {now.day}.{now.month}."
    d.text((R, 22), day, font=F(30, True), fill=0, anchor="ra")
    d.text((R, 62), f"Stand {now.strftime('%H:%M')}", font=F(20), fill=90, anchor="ra")
    d.line([L, 94, R, 94], fill=0, width=3)


def pill(im, d, x, y, w, hgt, head_text, wetnow):
    d.rounded_rectangle([x, y, x + w, y + hgt], radius=hgt // 2, fill=0 if wetnow else 255, outline=0, width=3)
    d.text((x + w / 2, y + hgt / 2), head_text, font=F(21, True), fill=255 if wetnow else 0, anchor="mm")


def day_rows(im, d, data, y0, count=3, compact=False):
    daily = data["daily"]
    for k in range(1, count + 1):
        y = y0 + (k - 1) * 48
        dt = datetime.fromisoformat(daily["time"][k])
        name = "Morgen" if k == 1 else WEEKDAYS[dt.weekday()]
        dcode = daily["weather_code"][k]
        d.text((L, y + 6), name, font=F(28, True), fill=0)
        im.paste(icon(kind_of(dcode), 40), (200, y + 2))
        d.text((255, y + 12), short(WMO.get(dcode, ""), 19), font=F(21), fill=60)
        d.text((610, y + 6), f"{round(daily['temperature_2m_min'][k])}° / {round(daily['temperature_2m_max'][k])}°",
               font=F(27), fill=0, anchor="ra")
        d.text((R, y + 11), f"{daily['precipitation_probability_max'][k]}%", font=F(22), fill=90, anchor="ra")


def hour_index(data, now):
    times = data["hourly"]["time"]
    return next(i for i, t in enumerate(times) if datetime.fromisoformat(t) >= now.replace(minute=0))


def spline(pts, n=8):
    P = [pts[0]] + pts + [pts[-1]]
    out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for j in range(n):
            t = j / n
            t2, t3 = t * t, t * t * t
            out.append(tuple(
                0.5 * ((2 * p1[c]) + (-p0[c] + p2[c]) * t + (2 * p0[c] - 5 * p1[c] + 4 * p2[c] - p3[c]) * t2
                       + (-p0[c] + 3 * p1[c] - 3 * p2[c] + p3[c]) * t3) for c in (0, 1)))
    out.append(pts[-1])
    return out


def series(data, now, n=21):
    h = data["hourly"]
    i0 = hour_index(data, now)
    idx = list(range(i0, i0 + n))
    hours = [datetime.fromisoformat(h["time"][i]) for i in idx]
    return (idx, hours, [h["temperature_2m"][i] for i in idx],
            [h["precipitation_probability"][i] or 0 for i in idx],
            [h["precipitation"][i] or 0 for i in idx], [h["weather_code"][i] for i in idx])


def shell(data, middle, map_time=None):
    """Gemeinsamer Rahmen: Kopf, Radarkarte, aktuelle Werte, Regen-Streifen, [Mitte], Tagesvorschau."""
    now = datetime.fromisoformat(data["current"]["time"])
    im = Image.new("L", (W, H), 255)
    d = ImageDraw.Draw(im)
    header(im, d, now)
    mt = map_time or now
    rm, _ = radar_map(LAT, LON, R - L, 200, caption=f"Radar {mt.strftime('%H:%M')} · © OpenStreetMap, DWD")
    im.paste(rm, (L, 104))
    wind_marker(im, L, 104, 200, *cloud_wind(data, now))
    head, sub, slots, wetnow = rain_status(data, now)
    cur, daily = data["current"], data["daily"]
    code = cur["weather_code"]
    im.paste(icon(kind_of(code), 84, not cur["is_day"]), (L, 322))
    d.text((L + 98, 304), f"{round(cur['temperature_2m'])}°", font=F(88, True), fill=0)
    d.text((300, 314), short(WMO.get(code, ""), 22), font=F(30, True), fill=0)
    d.text((300, 352), f"gefühlt {round(cur['apparent_temperature'])}° · heute {round(daily['temperature_2m_min'][0])}° bis {round(daily['temperature_2m_max'][0])}°",
           font=F(21), fill=60)
    pill(im, d, 300, 384, R - 300, 36, f"Nächste 30 Min: {'Regen ab ' + head[-5:] if wetnow else 'trocken'}", wetnow)
    d.line([L, 432, R, 432], fill=0, width=1)
    middle(im, d, data, now, 434, 768)
    d.line([L, 770, R, 770], fill=0, width=1)
    day_rows(im, d, data, 782, 4)
    return im


def mid_final(im, d, data, now, y0, y1):
    idx, hours, temps, pops, mms, codes = series(data, now, n=15)
    x0, x1 = L + 70, R - 18
    xs = [x0 + (x1 - x0) * k / 14 for k in range(15)]
    cy0, cy1 = 492, 634
    tmin, tmax = min(temps), max(temps)
    if tmax - tmin < 4:
        tmax, tmin = tmax + 2, tmin - 2
    ys = [cy1 - (t - tmin) / (tmax - tmin) * (cy1 - cy0) for t in temps]
    d.text((L, y0 + 6), "Temperatur (Linie) · Niederschlag in mm (Balken) · Regenrisiko (Tropfen, %)", font=F(17), fill=90)
    base, top = cy1 + 14, y0 + 38
    for k in range(15):  # Balken: Niederschlag in mm
        if mms[k] >= 0.05:
            bh = max(4, (base - top) * min(mms[k], MM_SCALE) / MM_SCALE)
            g = 215 if mms[k] < 0.5 else 170 if mms[k] < 1.5 else 120
            d.rectangle([xs[k] - 15, base - bh, xs[k] + 15, base], fill=g)
    d.line([x0 - 22, base, x1 + 22, base], fill=150, width=1)
    d.line(spline(list(zip(xs, ys))), fill=0, width=4, joint="curve")
    for k in range(15):
        d.ellipse([xs[k] - 6, ys[k] - 6, xs[k] + 6, ys[k] + 6], fill=0)
        d.text((xs[k], ys[k] - 34), f"{round(temps[k])}°", font=F(22, True), fill=0, anchor="ma")
        d.text((xs[k], cy1 + 30), str(hours[k].hour), font=F(20, True), fill=0, anchor="ma")
        paste_drops(im, xs[k], cy1 + 56, pops[k], 13, anchor="c")
        d.text((xs[k], cy1 + 80), f"{pops[k]}%", font=F(15), fill=60, anchor="ma")
        d.text((xs[k], cy1 + 102), f"{mms[k]:.1f}" if mms[k] >= 0.05 else "–", font=F(15, mms[k] >= 0.05), fill=0 if mms[k] >= 0.05 else 150, anchor="ma")
        if hours[k].hour == 0:  # Tageswechsel
            xd = xs[k] - 21
            for yy in range(int(y0 + 30), int(y1 - 6), 9):
                d.line([xd, yy, xd, yy + 4], fill=120, width=2)
            d.text((xd + 4, y0 + 28), SHORT_DAY[hours[k].weekday()], font=F(14, True), fill=60)
    d.text((L, cy1 + 30), "Uhr", font=F(14), fill=110, anchor="lm" if False else "la")
    d.text((L, cy1 + 80), "Risiko", font=F(14), fill=110)
    d.text((L, cy1 + 102), "mm", font=F(14), fill=110)


# ---------------------------------------------------------------- Aufweck-Plan fuer den Kindle
# Der Kindle laedt das Bild nur zu diesen Zeiten (Akku sparen). Ortszeit, Abstand in Minuten.
PLAN_WERKTAG = [("05:15", "09:30", 15), ("09:30", "15:30", 60), ("15:30", "19:00", 30), ("19:00", "23:00", 60)]
PLAN_WOCHENENDE = [("07:00", "22:00", 60)]
WAKE_MINUTE = 8  # Bild wird zu :03/:18/:33/:48 gerendert -> Kindle meldet sich 5 Min spaeter (:08/:23/:38/:53)


def _min(hhmm):
    h, m = hhmm.split(":")
    return int(h) * 60 + int(m)


def interval_at(local):
    """Abstand in Minuten zu dieser Ortszeit, oder None ausserhalb der aktiven Zeiten (Nacht)."""
    plan = PLAN_WERKTAG if local.weekday() < 5 else PLAN_WOCHENENDE
    t = local.hour * 60 + local.minute
    for a, b, iv in plan:
        if _min(a) <= t < _min(b):
            return iv
    return None


def next_wake(now_utc):
    """Naechster Aufweckzeitpunkt (Epoche, UTC) und der Abstand des Zielfensters.

    Ein Zeitpunkt zaehlt, wenn er auf dem 15-Minuten-Raster liegt, in einem aktiven Fenster steht
    und mindestens so weit in der Zukunft liegt wie der Abstand dieses Fensters.
    """
    local = now_utc.astimezone(ZoneInfo(TZ)).replace(second=0, microsecond=0)
    base = local.replace(minute=0)
    for k in range(0, 4 * 40):
        cand = base + timedelta(minutes=WAKE_MINUTE + 15 * k)
        iv = interval_at(cand)
        if iv is not None and cand >= local + timedelta(minutes=iv):
            return int(cand.timestamp()), iv
    return int((local + timedelta(minutes=60)).timestamp()), 60  # Notfall-Rueckfall


def write_schedule(path, now_utc):
    nxt, iv = next_wake(now_utc)
    loc = datetime.fromtimestamp(nxt, ZoneInfo(TZ)).strftime("%Y-%m-%d %H:%M")
    with open(path, "w") as f:
        f.write(f"render_epoch={int(now_utc.timestamp())}\nnext_epoch={nxt}\ninterval_min={iv or 0}\nnext_local={loc}\n")
    return nxt, loc


def cloud_wind(data, now):
    """Windrichtung (woher, Grad) und Geschwindigkeit (km/h) fuer den Wolkenzug.
    Der Wind in ca. 1,5 km Hoehe (850 hPa) steuert Regengebiete; der Bodenwind kann um 90 Grad und mehr abweichen."""
    h = data["hourly"]
    i = hour_index(data, now)
    for rich, sp in (("wind_direction_850hPa", "wind_speed_850hPa"), ("wind_direction_10m", "wind_speed_10m")):
        if h.get(rich) and h[rich][i] is not None and h[sp][i] is not None:
            return h[rich][i], h[sp][i]
    return None, None


def wind_marker(im, x0, y0, h, von_grad, kmh, r=25):
    """Filigraner Kompass oben links in der Karte (x0, y0 = linke obere Ecke): Pfeil zeigt, wohin die Wolken ziehen."""
    if von_grad is None:
        return
    S = 4
    cx, cy = x0 + 14 + r, y0 + 24 + r
    size = (2 * r + 6) * S
    lay = Image.new("L", (size, size), 255)
    msk = Image.new("L", (size, size), 0)
    d, m = ImageDraw.Draw(lay), ImageDraw.Draw(msk)
    c = size / 2
    m.ellipse([c - (r + 2) * S, c - (r + 2) * S, c + (r + 2) * S, c + (r + 2) * S], fill=255)
    d.ellipse([c - r * S, c - r * S, c + r * S, c + r * S], fill=255, outline=0, width=max(1, int(0.9 * S)))
    for k in range(4):  # Himmelsrichtungs-Striche
        a = math.radians(90 * k)
        d.line([c + math.sin(a) * (r - 1) * S, c - math.cos(a) * (r - 1) * S, c + math.sin(a) * (r - 6) * S, c - math.cos(a) * (r - 6) * S],
               fill=0, width=int(0.9 * S))
    nach = math.radians((von_grad + 180) % 360)  # Zugrichtung = Richtung, in die der Wind weht
    ux, uy = math.sin(nach), -math.cos(nach)
    tail, head = -0.62 * r, 0.72 * r
    d.line([c + ux * tail * S, c + uy * tail * S, c + ux * head * S, c + uy * head * S], fill=0, width=int(1.3 * S))
    for da in (150, -150):  # Pfeilspitze
        a = nach + math.radians(da)
        d.line([c + ux * head * S, c + uy * head * S, c + ux * head * S + math.sin(a) * 8 * S, c + uy * head * S - math.cos(a) * 8 * S],
               fill=0, width=int(1.3 * S))
    lay = lay.resize((2 * r + 6, 2 * r + 6), Image.LANCZOS)
    msk = msk.resize((2 * r + 6, 2 * r + 6), Image.LANCZOS)
    im.paste(lay, (cx - r - 3, cy - r - 3), msk)
    ImageDraw.Draw(im).text((cx, cy - r - 4), "N", font=F(11), fill=0, anchor="mb")


def fetch():
    url = (
        "https://api.open-meteo.com/v1/forecast"
        f"?latitude={LAT}&longitude={LON}&timezone={TZ}&forecast_days=6&wind_speed_unit=kmh"
        "&current=temperature_2m,apparent_temperature,weather_code,is_day"
        "&hourly=temperature_2m,precipitation_probability,precipitation,weather_code,wind_speed_850hPa,wind_direction_850hPa,wind_speed_10m,wind_direction_10m"
        "&daily=weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max"
        "&minutely_15=precipitation&forecast_minutely_15=12&past_minutely_15=0"
    )
    return json.loads(get(url))


def main(out):
    data = fetch()
    im = shell(data, mid_final)
    ImageDraw.Draw(im).text((L, 1004), "Daten: Open-Meteo.com (CC BY 4.0) · Radar: DWD · Karte: © OpenStreetMap-Mitwirkende",
                            font=F(13), fill=110)
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    im.convert("L").save(out, optimize=True)
    try:  # Querformat: Vorschau + zwei um 90 Grad gedrehte Fassungen fuer den Kindle
        sys.path.insert(0, HERE)
        import landscape
        pub = os.path.dirname(os.path.abspath(out))
        lim = landscape.landscape(data).convert("L")
        lim.save(os.path.join(pub, "weather_land.png"), optimize=True)
        lim.transpose(Image.ROTATE_90).save(os.path.join(pub, "weather_land_a.png"), optimize=True)
        lim.transpose(Image.ROTATE_270).save(os.path.join(pub, "weather_land_b.png"), optimize=True)
    except Exception as e:  # Hochformat soll nie am Querformat scheitern
        print("querformat fehlgeschlagen:", e)
    nxt, loc = write_schedule(os.path.join(os.path.dirname(os.path.abspath(out)), "schedule.txt"), datetime.now(timezone.utc))
    print("ok", out, im.size, "naechster Kindle-Abruf:", loc)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "public", "weather.png"))
