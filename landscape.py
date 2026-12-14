"""Querformat-Variante des Kindle-Wetterbilds (1024x758). Nutzt die Bausteine aus render.py."""
from datetime import datetime

from PIL import Image, ImageDraw

import render as r
from render import F, icon, kind_of, short, WMO, WEEKDAYS, SHORT_DAY

LW, LH = 1024, 758
M = 24  # Aussenrand


def landscape(data, map_time=None, heute=None):
    now = datetime.fromisoformat(data["current"]["time"])
    im = Image.new("L", (LW, LH), 255)
    d = ImageDraw.Draw(im)
    cur, daily = data["current"], data["daily"]

    # Kopf
    d.text((M, 14), r.CITY, font=F(36, True), fill=0)
    d.text((LW - M, 14), f"{SHORT_DAY[now.weekday()]}, {now.day}.{now.month}.", font=F(30, True), fill=0, anchor="ra")
    d.text((LW - M, 50), f"Stand {r.jetzt().strftime('%H:%M')}", font=F(18), fill=90, anchor="ra")
    d.line([M, 78, LW - M, 78], fill=0, width=3)
    try:  # Putzplan und Gelber Sack zwischen Ort und Datum
        import haushalt
        from datetime import date as _date
        haushalt.leiste(im, heute or now.date())
    except Exception as e:
        print("haushalts-leiste fehlgeschlagen:", e)

    # links oben: aktuelles Wetter
    code = cur["weather_code"]
    im.paste(icon(kind_of(code), 92, not cur["is_day"]), (M, 92))
    d.text((M + 108, 82), f"{round(cur['temperature_2m'])}°", font=F(92, True), fill=0)
    d.text((M, 200), short(WMO.get(code, ""), 24), font=F(28, True), fill=0)
    d.text((M, 236), f"gefühlt {round(cur['apparent_temperature'])}° · heute {round(daily['temperature_2m_min'][0])}° bis {round(daily['temperature_2m_max'][0])}°",
           font=F(19), fill=60)
    head, sub, slots, wetnow = r.rain_status(data, now)
    r.pill(im, d, M, 270, 356, 36, f"{'Regen ab ' + head[-5:] if wetnow else 'Nächste 30 Min: trocken'}", wetnow)

    # links unten: Radarkarte
    mt = map_time or r.radar_zeit()
    rm, _ = r.radar_map(r.LAT, r.LON, 356, 252, caption=f"Radar {mt.strftime('%H:%M')} · © OSM, DWD")
    im.paste(rm, (M, 320))
    r.wind_marker(im, M, 320, 252, *r.cloud_wind(data, now))

    # rechts: Stundenkurve
    px0, px1 = 404, LW - M
    d.line([px0 - 14, 92, px0 - 14, 572], fill=170, width=1)
    idx, hours, temps, pops, mms, codes = r.series(data, now, n=15)
    d.text((px0, 90), "Temperatur · Niederschlag in mm · Regenrisiko", font=F(16), fill=90)
    xa, xb = px0 + 56, px1 - 14
    xs = [xa + (xb - xa) * k / 14 for k in range(15)]
    cy0, cy1 = 172, 352
    tmin, tmax = min(temps), max(temps)
    if tmax - tmin < 4:
        tmax, tmin = tmax + 2, tmin - 2
    ys = [cy1 - (t - tmin) / (tmax - tmin) * (cy1 - cy0) for t in temps]
    base, top = cy1 + 16, 120
    bw = 14
    for k in range(15):
        if mms[k] >= 0.05:
            bh = max(4, (base - top) * min(mms[k], r.MM_SCALE) / r.MM_SCALE)
            g = 215 if mms[k] < 0.5 else 170 if mms[k] < 1.5 else 120
            d.rectangle([xs[k] - bw, base - bh, xs[k] + bw, base], fill=g)
    d.line([px0 + 10, base, px1, base], fill=150, width=1)
    d.line(r.spline(list(zip(xs, ys))), fill=0, width=4, joint="curve")
    for k in range(15):
        d.ellipse([xs[k] - 6, ys[k] - 6, xs[k] + 6, ys[k] + 6], fill=0)
        d.text((xs[k], ys[k] - 32), f"{round(temps[k])}°", font=F(20, True), fill=0, anchor="ma")
        d.text((xs[k], base + 14), str(hours[k].hour), font=F(19, True), fill=0, anchor="ma")
        r.paste_drops(im, xs[k], base + 44, pops[k], 11, anchor="c")
        d.text((xs[k], base + 70), f"{pops[k]}%", font=F(12), fill=60, anchor="ma")
        d.text((xs[k], base + 92), f"{mms[k]:.1f}" if mms[k] >= 0.05 else "–", font=F(14, mms[k] >= 0.05),
               fill=0 if mms[k] >= 0.05 else 150, anchor="ma")
        if hours[k].hour == 0:
            xd = xs[k] - 20
            for yy in range(112, 560, 9):
                d.line([xd, yy, xd, yy + 4], fill=120, width=2)
            d.text((xd + 4, 112), SHORT_DAY[hours[k].weekday()], font=F(13, True), fill=60)
    d.text((px0, base + 14), "Uhr", font=F(14), fill=110)
    d.text((px0, base + 70), "Risiko", font=F(14), fill=110)
    d.text((px0, base + 92), "mm", font=F(14), fill=110)

    # unten: vier Tage als Karten
    d.line([M, 590, LW - M, 590], fill=0, width=1)
    cw = (LW - 2 * M) / 4
    for k in range(1, 5):
        x = M + (k - 1) * cw
        if k > 1:
            d.line([x, 604, x, 722], fill=170, width=1)
        dt = datetime.fromisoformat(daily["time"][k])
        name = "Morgen" if k == 1 else WEEKDAYS[dt.weekday()]
        dcode = daily["weather_code"][k]
        x += 14 if k > 1 else 0
        d.text((x, 600), name, font=F(24, True), fill=0)
        im.paste(icon(kind_of(dcode), 56), (int(x), 636))
        d.text((x + 66, 636), f"{round(daily['temperature_2m_min'][k])}° / {round(daily['temperature_2m_max'][k])}°", font=F(24), fill=0)
        d.text((x + 66, 670), f"{daily['precipitation_probability_max'][k]}% Regen", font=F(17), fill=90)
        d.text((x, 700), short(WMO.get(dcode, ""), 22), font=F(16), fill=60)
    d.text((M, 735), "Daten: Open-Meteo.com (CC BY 4.0) · Radar: DWD · Karte: © OpenStreetMap-Mitwirkende", font=F(12), fill=110)
    return im
