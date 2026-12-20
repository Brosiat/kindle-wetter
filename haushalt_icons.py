"""Kleine Symbole fuers Panel (Gelber Sack, Dusche, Topf) als 8-Bit-Graustufenbilder, weisser Hintergrund.
Zeichnung im 64er-Raster, mit 8-fachem Supersampling geglaettet. Nutzung: icon_sack(48), icon_dusche(48), icon_topf(48)."""
from PIL import Image, ImageDraw, ImageFont

S = 8  # Supersampling


def _q(p0, p1, p2, n=12):
    return [((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0],
             (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]) for t in [i / n for i in range(n + 1)]]


def _c(p0, p1, p2, p3, n=16):
    out = []
    for i in range(n + 1):
        t = i / n
        a, b, c, d = (1 - t) ** 3, 3 * (1 - t) ** 2 * t, 3 * (1 - t) * t * t, t ** 3
        out.append((a * p0[0] + b * p1[0] + c * p2[0] + d * p3[0], a * p0[1] + b * p1[1] + c * p2[1] + d * p3[1]))
    return out


class _Canvas:
    def __init__(self, size):
        self.k = size * S / 64
        self.sz = size
        self.im = Image.new("L", (size * S, size * S), 255)
        self.d = ImageDraw.Draw(self.im)

    def _pt(self, p):
        return (p[0] * self.k, p[1] * self.k)

    def _w(self, w):
        return max(2.0, w * self.sz / 64) * S

    def line(self, pts, w=3, fill=0):
        pts = [self._pt(p) for p in pts]
        lw = self._w(w)
        self.d.line(pts, fill=fill, width=int(lw), joint="curve")
        r = lw / 2
        for x, y in (pts[0], pts[-1]) + tuple(pts[1:-1]):
            self.d.ellipse([x - r, y - r, x + r, y + r], fill=fill)

    def poly(self, pts, fill=255, outline=0, w=3):
        p = [self._pt(q) for q in pts]
        self.d.polygon(p, fill=fill)
        if outline is not None:
            self.line(pts + [pts[0]], w, outline)

    def rect(self, x0, y0, x1, y1, fill, outline=None, w=2):
        self.d.rectangle([x0 * self.k, y0 * self.k, x1 * self.k, y1 * self.k], fill=fill)
        if outline is not None:
            self.line([(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)], w, outline)

    def ellipse(self, box, fill=255, outline=None, w=2):
        x0, y0, x1, y1 = [v * self.k for v in box]
        self.d.ellipse([x0, y0, x1, y1], fill=fill, outline=outline, width=int(self._w(w)) if outline is not None else 0)

    def chord(self, box, a0, a1, fill):
        x0, y0, x1, y1 = [v * self.k for v in box]
        self.d.chord([x0, y0, x1, y1], a0, a1, fill=fill)

    def text(self, xy, txt, size, fill=0, bold=True):
        import os
        fp = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf")
        f = ImageFont.truetype(fp, int(size * self.k))
        self.d.text(self._pt(xy), txt, font=f, fill=fill, anchor="mm")

    def done(self):
        return self.im.resize((self.sz, self.sz), Image.LANCZOS)


def icon_sack(size=48, grau=150):
    c = _Canvas(size)
    body = ([(22, 5), (42, 5), (38, 15)] + _c((38, 15), (52, 20), (57, 36), (54, 50))[1:] + _q((54, 50), (52, 60), (42, 60))[1:]
            + [(22, 60)] + _q((22, 60), (12, 60), (10, 50))[1:] + _c((10, 50), (7, 36), (12, 20), (26, 15))[1:])
    c.poly(body, fill=grau, outline=0, w=3)
    c.line([(22, 5), (26, 10), (30, 5), (34, 10), (38, 5), (42, 5)], 2)  # gekraeuselter Rand
    c.line([(25, 15), (39, 15)], 3)  # Zubindung
    c.rect(18, 26, 46, 48, 255, 0, 2)  # Etikett
    c.rect(18, 26, 46, 35, 0)  # schwarzer Balken
    c.line([(22, 40), (42, 40)], 2)
    c.line([(22, 44), (36, 44)], 2)
    return c.done()


def icon_dusche(size=48):
    c = _Canvas(size)
    c.poly(_q((14, 24), (32, 6), (50, 24)), fill=255, outline=0, w=3)
    c.line([(32, 12), (32, 6), (48, 6)], 3)
    for a, b in [((20, 32), (17, 40)), ((32, 32), (32, 42)), ((44, 32), (47, 40)), ((26, 46), (24, 56)), ((38, 46), (40, 56))]:
        c.line([a, b], 3)
    return c.done()


def icon_topf(size=48):
    c = _Canvas(size)
    body = [(12, 32), (52, 32), (52, 50)] + _q((52, 50), (52, 56), (46, 56))[1:] + [(18, 56)] + _q((18, 56), (12, 56), (12, 50))[1:]
    c.poly(body, fill=255, outline=0, w=3)
    c.line([(12, 38), (5, 38)], 3)
    c.line([(52, 38), (59, 38)], 3)
    c.line(_q((14, 32), (32, 20), (50, 32)), 3)
    c.line([(32, 20), (32, 15)], 3)
    c.line(_q((24, 12), (20, 8), (24, 4)), 2)
    c.line(_q((40, 12), (36, 8), (40, 4)), 2)
    return c.done()


HAAR = 45


def _avatar(size, buchstabe, typ, shirt):
    c = _Canvas(size)
    face = size >= 44
    if typ == "F":  # lange Haare
        c.ellipse((15, 8, 49, 48), fill=HAAR)
    if typ == "K":  # Dutt
        c.ellipse((17, 9, 47, 33), fill=HAAR)
        c.ellipse((26, 1, 38, 13), fill=HAAR)
    sh = [(9, 64), (9, 54)] + _q((9, 54), (10, 44), (22, 42))[1:] + [(42, 42)] + _q((42, 42), (54, 44), (55, 54))[1:] + [(55, 64)]
    c.poly(sh, fill=shirt, outline=0, w=3)
    c.ellipse((19, 11, 45, 37), fill=255, outline=0, w=2.5)
    if typ == "J":  # Bartschatten
        c.chord((19, 11, 45, 37), 25, 155, 200)
    c.chord((19, 11, 45, 37), 190, 350, HAAR)  # Pony / Haaransatz
    if typ == "K":
        c.ellipse((22, 21, 31, 30), fill=255, outline=0, w=1.5)
        c.ellipse((33, 21, 42, 30), fill=255, outline=0, w=1.5)
        c.line([(31, 25), (33, 25)], 1.5)
    if face:
        c.ellipse((25.5, 24.5, 28.5, 27.5), fill=0)
        c.ellipse((35.5, 24.5, 38.5, 27.5), fill=0)
        c.line(_q((27, 31), (32, 34), (37, 31)), 1.5)
    c.text((32, 54), buchstabe, 16)
    return c.done()


def avatar_f(size=48):
    return _avatar(size, "F", "F", 215)


def avatar_k(size=48):
    return _avatar(size, "K", "K", 175)


def avatar_j(size=48):
    return _avatar(size, "J", "J", 140)


def frei_haengematte(size=48):
    c = _Canvas(size)
    c.line([(10, 12), (10, 58)], 3)
    c.line([(54, 12), (54, 58)], 3)
    c.line([(4, 59), (60, 59)], 2)
    unten = _q((10, 24), (32, 54), (54, 24), 16)
    oben = _q((10, 24), (32, 40), (54, 24), 16)
    c.poly(unten + oben[::-1], fill=170, outline=None)
    c.line(unten, 3)
    c.text((36, 22), "z", 12)
    c.text((44, 13), "Z", 14)
    c.text((53, 5), "Z", 10)
    return c.done()


def frei_schlafend(size=48):
    c = _Canvas(size)
    c.rect(6, 48, 58, 61, 190, 0, 2.5)  # Kissen
    c.ellipse((16, 20, 44, 52), fill=255, outline=0, w=2.5)
    c.chord((16, 20, 44, 52), 190, 350, HAAR)
    c.line(_q((22, 38), (25, 42), (28, 38)), 2)
    c.line(_q((32, 38), (35, 42), (38, 38)), 2)
    c.line(_q((26, 46), (30, 48), (34, 46)), 1.5)
    c.text((46, 24), "z", 12)
    c.text((52, 14), "Z", 14)
    c.text((58, 5), "Z", 9)
    return c.done()


def frei_tasse(size=48):
    c = _Canvas(size)
    body = [(14, 26), (46, 26), (46, 44)] + _q((46, 44), (46, 54), (36, 54))[1:] + [(24, 54)] + _q((24, 54), (14, 54), (14, 44))[1:]
    c.poly(body, fill=255, outline=0, w=3)
    c.line(_c((46, 31), (58, 31), (58, 45), (46, 45)), 3)
    c.line([(8, 59), (52, 59)], 3)
    c.line(_q((24, 20), (20, 15), (24, 10)), 2)
    c.line(_q((36, 20), (32, 15), (36, 10)), 2)
    return c.done()


def _anime(size, buchstabe, typ, shirt):
    """Anime-/Chibi-Stil: grosser Kopf, grosse Augen mit Glanzpunkten, Wangenroete."""
    c = _Canvas(size)
    if typ == "F":  # lange Haare, hinter dem Kopf
        c.ellipse((10, 3, 54, 48), fill=HAAR)
    if typ == "K":  # Dutt
        c.ellipse((13, 4, 51, 30), fill=HAAR)
        c.ellipse((25, -2, 39, 10), fill=HAAR)
    sh = [(10, 64), (10, 56)] + _q((10, 56), (11, 43), (24, 40))[1:] + [(40, 40)] + _q((40, 40), (53, 43), (54, 56))[1:] + [(54, 64)]
    c.poly(sh, fill=shirt, outline=0, w=3)
    c.ellipse((15, 5, 49, 39), fill=255, outline=0, w=2.5)
    if typ == "J":  # Stachelhaare
        sp = [(15, 17), (13, 8), (19, 10), (21, 1), (27, 8), (32, -1), (37, 8), (43, 1), (45, 10), (51, 8), (49, 17)]
        c.poly(sp, fill=HAAR, outline=None)
    c.chord((15, 5, 49, 39), 200, 340, HAAR)  # Ponyansatz
    if typ == "F":  # Seitenstraehnen
        c.poly([(15, 14), (21, 14), (19, 32), (15, 36)], fill=HAAR, outline=None)
        c.poly([(49, 14), (43, 14), (45, 32), (49, 36)], fill=HAAR, outline=None)
    big = 1.0 if typ != "J" else 0.88
    for cx in (24.5, 39.5):  # grosse Augen
        w, h = 5.0 * big, 7.5 * big
        c.ellipse((cx - w, 24 - h, cx + w, 24 + h), fill=0)
        c.ellipse((cx - w * 0.2 - 1.5, 24 - h * 0.65, cx + w * 0.2 + 0.5, 24 - h * 0.15), fill=255)
        c.ellipse((cx + w * 0.1, 24 + h * 0.2, cx + w * 0.55, 24 + h * 0.55), fill=255)
    if typ == "K":  # runde Brille
        c.ellipse((17, 15, 32, 33), fill=None, outline=0, w=1.5)
        c.ellipse((32, 15, 47, 33), fill=None, outline=0, w=1.5)
    c.ellipse((16, 31, 22, 34.5), fill=190)  # Wangenroete
    c.ellipse((42, 31, 48, 34.5), fill=190)
    c.line(_q((29.5, 35), (32, 37), (34.5, 35)), 1.5)
    c.text((32, 53), buchstabe, 14)
    return c.done()


def anime_f(size=48):
    return _anime(size, "F", "F", 215)


def anime_k(size=48):
    return _anime(size, "K", "K", 175)


def anime_j(size=48):
    return _anime(size, "J", "J", 140)


def pause_liegestuhl(size=48):
    c = _Canvas(size)
    c.ellipse((40, 3, 52, 15), fill=255, outline=0, w=2.5)
    for a, b in [((46, 0), (46, 1)), ((57, 9), (60, 9)), ((53, 17), (56, 20)), ((39, 17), (36, 20)), ((35, 9), (32, 9))]:
        c.line([a, b], 2)
    c.poly([(8, 22), (14, 17), (32, 40), (26, 45)], fill=170, outline=0, w=2.5)
    c.poly([(26, 45), (32, 40), (58, 42), (58, 48), (26, 48)], fill=255, outline=0, w=2.5)
    c.line([(32, 48), (26, 60)], 3)
    c.line([(54, 48), (58, 60)], 3)
    return c.done()


def pause_sofa(size=48):
    c = _Canvas(size)
    c.poly([(12, 22)] + _q((12, 22), (12, 16), (18, 16))[1:] + [(46, 16)] + _q((46, 16), (52, 16), (52, 22))[1:] + [(52, 40), (12, 40)], fill=170, outline=0, w=3)
    c.rect(10, 36, 54, 50, 255, 0, 3)
    c.ellipse((3, 28, 17, 54), fill=255, outline=0, w=3)
    c.ellipse((47, 28, 61, 54), fill=255, outline=0, w=3)
    c.line([(14, 54), (14, 60)], 3)
    c.line([(50, 54), (50, 60)], 3)
    c.line(_q((22, 30), (32, 34), (42, 30)), 2)
    return c.done()


def pause_kopfhoerer(size=48):
    c = _Canvas(size)
    c.line(_c((13, 38), (13, 6), (51, 6), (51, 38)), 4)
    c.rect(7, 32, 19, 54, 90, 0, 3)
    c.rect(45, 32, 57, 54, 90, 0, 3)
    c.text((32, 44), "♪", 18)
    c.text((40, 24), "♫", 11, bold=False)
    return c.done()


def pause_palme(size=48):
    c = _Canvas(size)
    c.chord((4, 46, 60, 76), 180, 360, 200)
    c.line([(4, 61), (60, 61)], 2)
    c.line(_q((32, 50), (36, 34), (30, 18)), 3.5)
    for q in [_q((30, 18), (20, 6), (8, 15)), _q((30, 18), (24, 2), (12, 4)), _q((30, 18), (42, 4), (56, 12)), _q((30, 18), (42, 14), (50, 26)), _q((30, 18), (18, 18), (12, 28))]:
        c.line(q, 3)
    c.ellipse((28, 17, 33, 22), fill=0)
    return c.done()


def pause_katze(size=48):
    c = _Canvas(size)
    c.ellipse((14, 26, 58, 56), fill=200, outline=0, w=3)
    c.line(_q((56, 48), (62, 62), (36, 58)), 3)
    c.ellipse((4, 30, 28, 54), fill=255, outline=0, w=3)
    c.poly([(6, 36), (8, 24), (15, 32)], fill=255, outline=0, w=2.5)
    c.poly([(17, 32), (23, 24), (27, 36)], fill=255, outline=0, w=2.5)
    c.line(_q((9, 43), (12, 46), (15, 43)), 2)
    c.line(_q((18, 43), (21, 46), (24, 43)), 2)
    c.text((40, 16), "z", 11)
    c.text((48, 8), "Z", 13)
    return c.done()


def vorschau_neu(pfad_a, pfad_p):
    f = ImageFont.load_default()
    try:
        f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 15)
    except Exception:
        pass
    zeilen = [("bisher", [avatar_f, avatar_k, avatar_j]), ("Anime", [anime_f, anime_k, anime_j])]
    im = Image.new("L", (760, 2 * 170 + 10), 255)
    d = ImageDraw.Draw(im)
    for r, (t, fns) in enumerate(zeilen):
        y = 10 + r * 170
        d.text((10, y + 60), t, font=f, fill=0)
        for i, fn in enumerate(fns):
            x = 110 + i * 215
            im.paste(fn(128), (x, y))
            im.paste(fn(48), (x + 140, y + 5))
            im.paste(fn(36), (x + 140, y + 70))
    im.save(pfad_a)
    pz = [("Hängematte", frei_haengematte), ("Liegestuhl", pause_liegestuhl), ("Sofa", pause_sofa), ("Kopfhörer", pause_kopfhoerer),
          ("Palme", pause_palme), ("Katze", pause_katze), ("Schlafend", frei_schlafend), ("Kaffee", frei_tasse)]
    im = Image.new("L", (4 * 190 + 10, 2 * 200 + 10), 255)
    d = ImageDraw.Draw(im)
    for i, (n, fn) in enumerate(pz):
        x, y = 10 + (i % 4) * 190, 10 + (i // 4) * 200
        im.paste(fn(112), (x, y))
        im.paste(fn(40), (x + 118, y + 8))
        im.paste(fn(32), (x + 118, y + 60))
        d.text((x + 4, y + 130), n, font=f, fill=0)
    im.save(pfad_p)


SHIRT = {"F": 215, "K": 175, "J": 140}


def stil_piktogramm(size, b):
    """Dunkle Silhouette ohne Gesicht, weisser Buchstabe auf den Schultern."""
    c = _Canvas(size)
    if b == "F":
        c.ellipse((16, 6, 48, 48), fill=40)
    if b == "K":
        c.ellipse((26, 0, 38, 12), fill=40)
    c.ellipse((21, 8, 43, 34), fill=40)
    if b == "J":
        c.chord((21, 8, 43, 34), 195, 345, 0)
    c.poly([(6, 64), (6, 56)] + _q((6, 56), (8, 38), (24, 36))[1:] + [(40, 36)] + _q((40, 36), (56, 38), (58, 56))[1:] + [(58, 64)], fill=40, outline=None)
    c.text((32, 52), b, 17, fill=255)
    return c.done()


def stil_emoji(size, b):
    """Runder Smiley-Kopf mit Punktaugen, Buchstabe im Abzeichen unten rechts."""
    c = _Canvas(size)
    if b == "K":
        c.ellipse((24, 0, 40, 14), fill=45)
    c.ellipse((6, 5, 58, 57), fill=255, outline=0, w=3)
    if b == "F":
        c.chord((6, 5, 58, 57), 190, 350, 45)
        c.poly([(6, 24), (14, 24), (12, 46), (7, 46)], fill=45, outline=None)
        c.poly([(58, 24), (50, 24), (52, 46), (57, 46)], fill=45, outline=None)
    elif b == "K":
        c.chord((6, 5, 58, 57), 200, 340, 45)
    else:
        c.chord((6, 5, 58, 57), 205, 335, 45)
        c.chord((6, 5, 58, 57), 30, 150, 200)
    c.ellipse((20, 26, 27, 34), fill=0)
    c.ellipse((37, 26, 44, 34), fill=0)
    c.line(_q((22, 42), (32, 49), (42, 42)), 3)
    c.ellipse((38, 38, 64, 64), fill=SHIRT[b] if SHIRT[b] > 100 else 100, outline=0, w=2.5)
    c.text((51, 51), b, 17)
    return c.done()


def stil_badge(size, b):
    """Graue Scheibe mit weisser Silhouette und Buchstabe (wie ein Profilbild)."""
    c = _Canvas(size)
    c.ellipse((3, 3, 61, 61), fill=SHIRT[b] if SHIRT[b] < 200 else 190, outline=0, w=3)
    if b == "F":
        c.ellipse((18, 10, 46, 44), fill=0)
    if b == "K":
        c.ellipse((27, 6, 37, 16), fill=0)
    c.ellipse((23, 12, 41, 34), fill=255, outline=0, w=2)
    if b == "J":
        c.chord((23, 12, 41, 34), 195, 345, 0)
    c.chord((13, 36, 51, 78), 180, 360, 255)
    c.text((32, 49), b, 13)
    return c.done()


_GL = {"F": ["###", "#..", "##.", "#..", "#.."], "K": ["#.#", "#.#", "##.", "#.#", "#.#"], "J": ["..#", "..#", "..#", "#.#", "###"]}


def stil_pixel(size, b):
    """16x16-Pixel-Figur, hart hochskaliert."""
    im = Image.new("L", (16, 16), 255)
    d = ImageDraw.Draw(im)
    H = 40
    if b == "F":
        d.rectangle((2, 1, 13, 11), fill=H)
    d.rectangle((2, 9, 13, 15), fill=SHIRT[b])
    for xy in [(2, 9), (13, 9)]:
        d.point(xy, fill=255 if b != "F" else H)
    d.rectangle((4, 1, 11, 8), fill=255, outline=0)
    if b == "F":
        d.rectangle((4, 1, 11, 3), fill=H)
    if b == "K":
        d.rectangle((4, 1, 11, 2), fill=H)
        d.rectangle((4, 3, 4, 6), fill=H)
        d.rectangle((11, 3, 11, 6), fill=H)
        d.point((7, 0), fill=H)
        d.point((8, 0), fill=H)
    if b == "J":
        d.rectangle((4, 1, 11, 2), fill=H)
        for x in (5, 8, 10):
            d.point((x, 0), fill=H)
        d.rectangle((5, 8, 10, 8), fill=190)
    d.point((6, 5), fill=0)
    d.point((9, 5), fill=0)
    d.point((7, 7), fill=0)
    d.point((8, 7), fill=0)
    for r, row in enumerate(_GL[b]):
        for cx, ch in enumerate(row):
            if ch == "#":
                d.point((6 + cx, 10 + r), fill=0)
    return im.resize((size, size), Image.NEAREST)


def vorschau_stile(pfad):
    f = ImageFont.load_default()
    try:
        f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 15)
    except Exception:
        pass
    zeilen = [("Piktogramm", stil_piktogramm), ("Emoji", stil_emoji), ("Badge", stil_badge), ("Pixel-Art", stil_pixel)]
    im = Image.new("L", (760, len(zeilen) * 130 + 10), 255)
    d = ImageDraw.Draw(im)
    for r, (t, fn) in enumerate(zeilen):
        y = 10 + r * 130
        d.text((10, y + 50), t, font=f, fill=0)
        for i, b in enumerate("FKJ"):
            x = 130 + i * 210
            im.paste(fn(112, b), (x, y))
            im.paste(fn(48, b), (x + 125, y + 5))
            im.paste(fn(36, b), (x + 125, y + 65))
    im.save(pfad)


def stil_mumin(size, b):
    """Weisses, rundes Trollwesen mit Ruessel und Punktaugen (Mumin-inspiriert, eigene Zeichnung)."""
    c = _Canvas(size)
    c.ellipse((13, 36, 51, 72), fill=SHIRT[b], outline=0, w=3)  # Bauch mit Buchstabe
    c.ellipse((12, 2, 24, 14), fill=255, outline=0, w=2.5)  # Ohren
    c.ellipse((40, 2, 52, 14), fill=255, outline=0, w=2.5)
    c.ellipse((8, 6, 56, 46), fill=255, outline=0, w=3)  # Kopf
    c.ellipse((18, 24, 46, 43), fill=255, outline=0, w=2)  # Ruessel
    if b == "F":  # Pony mit Schleife
        c.chord((8, 6, 56, 46), 200, 340, 190)
        c.poly([(46, 8), (56, 4), (56, 14)], fill=0, outline=None)
        c.poly([(46, 8), (36, 4), (36, 14)], fill=0, outline=None)
    if b == "K":  # kleiner wilder Haarschopf
        c.poly([(26, 8), (24, -1), (31, 6), (34, -3), (37, 6), (42, 0), (40, 9)], fill=70, outline=None)
    if b == "J":  # Hut mit Feder
        c.ellipse((6, 5, 58, 15), fill=70, outline=0, w=2)
        c.poly([(18, 10), (21, -1), (43, -1), (46, 10)], fill=70, outline=0, w=2)
        c.line(_q((44, 2), (56, -2), (58, 8)), 2)
    c.ellipse((20.5, 19, 24.5, 23), fill=0)
    c.ellipse((39.5, 19, 43.5, 23), fill=0)
    c.ellipse((27, 29, 29.5, 32), fill=0)
    c.ellipse((34.5, 29, 37, 32), fill=0)
    c.line(_q((27, 36), (32, 39), (37, 36)), 1.5)
    c.text((32, 54), b, 14)
    return c.done()


def stil_simpsons(size, b):
    """Grosse Glubschaugen, Ueberbiss, Hautton als Grau (Simpsons-inspiriert, eigene Zeichnung)."""
    c = _Canvas(size)
    HT = 228  # "gelb" wird auf E-Ink zu hellem Grau
    if b == "F":  # hohe Turmfrisur
        c.ellipse((18, -2, 46, 26), fill=90, outline=0, w=2.5)
    sh = [(8, 64), (8, 58)] + _q((8, 58), (10, 47), (22, 45))[1:] + [(42, 45)] + _q((42, 45), (54, 47), (56, 58))[1:] + [(56, 64)]
    c.poly(sh, fill=SHIRT[b] if b != "F" else 150, outline=0, w=3)
    c.ellipse((13, 12, 51, 48), fill=HT, outline=0, w=3)  # Kopf
    c.ellipse((7, 29, 15, 39), fill=HT, outline=0, w=2)  # Ohren
    c.ellipse((49, 29, 57, 39), fill=HT, outline=0, w=2)
    if b == "K":  # Zackenfrisur
        sp = [(14, 22), (10, 12), (18, 14), (18, 4), (26, 10), (32, 0), (38, 10), (46, 4), (46, 14), (54, 12), (50, 22)]
        c.poly(sp, fill=170, outline=0, w=2)
        c.chord((13, 12, 51, 48), 205, 335, 170)
    if b == "J":  # Halbglatze, zwei Haare, Bartschatten
        c.line([(30, 12), (28, 6)], 2)
        c.line([(35, 12), (37, 6)], 2)
        c.chord((13, 12, 51, 48), 30, 150, 190)
    if b == "F":
        c.chord((13, 12, 51, 48), 200, 340, 90)
    c.ellipse((16, 17, 32, 33), fill=255, outline=0, w=2.5)  # Glubschaugen
    c.ellipse((32, 17, 48, 33), fill=255, outline=0, w=2.5)
    c.ellipse((23, 23, 27, 27), fill=0)
    c.ellipse((38, 23, 42, 27), fill=0)
    c.ellipse((29, 28, 37, 36), fill=HT, outline=0, w=2)  # Nase
    c.line(_q((20, 41), (30, 44), (44, 40)), 2.5)  # Mund mit Ueberbiss
    c.ellipse((36, 38, 46, 43), fill=HT, outline=0, w=2)
    c.text((32, 56), b, 11)
    return c.done()


def vorschau_stile2(pfad):
    f = ImageFont.load_default()
    try:
        f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 15)
    except Exception:
        pass
    zeilen = [("Mumin-Stil", stil_mumin), ("Simpsons-Stil", stil_simpsons)]
    im = Image.new("L", (760, len(zeilen) * 150 + 10), 255)
    d = ImageDraw.Draw(im)
    for r, (t, fn) in enumerate(zeilen):
        y = 10 + r * 150
        d.text((6, y + 60), t, font=f, fill=0)
        for i, b in enumerate("FKJ"):
            x = 140 + i * 205
            im.paste(fn(128, b), (x, y))
            im.paste(fn(48, b), (x + 138, y + 5))
            im.paste(fn(36, b), (x + 138, y + 70))
    im.save(pfad)


def _mumin_troll(size, b):
    """Mumintroll frontal: runder Kopf, kleine spitze Ohren, grosser Ruessel, Augen mit seitlichem Blick."""
    c = _Canvas(size)
    c.ellipse((14, 38, 50, 76), fill=255, outline=0, w=3)  # Bauch
    for pts in ([(15, 18), (17, 9), (24, 13)], [(49, 18), (47, 9), (40, 13)]):
        c.poly(pts, fill=255, outline=0, w=2.5)
    c.ellipse((9, 10, 55, 46), fill=255, outline=0, w=3)  # Kopf
    c.ellipse((16, 28, 48, 49), fill=255, outline=0, w=2.5)  # Ruessel
    for cx in (26, 40):  # Augen
        c.ellipse((cx - 5, 19, cx + 5, 29), fill=255, outline=0, w=2)
        c.ellipse((cx + 0.2, 21.5, cx + 4, 27), fill=0)
    c.text((32, 59), b, 13)
    return c.done()


def _schnueff(size, b):
    """Schnueff: schmaler Kopf, lange Schlappohren, grosse Augen, spitze Schnauze mit Schnurrhaaren."""
    c = _Canvas(size)
    c.ellipse((14, 44, 50, 82), fill=205, outline=0, w=3)  # Koerper
    for sx in (-1, 1):  # Schlappohren hinter dem Kopf
        x = lambda v: 32 + sx * (v - 32) * -1 if False else 32 + sx * v
        pts = [(x(10), 12)] + _q((x(10), 12), (x(27), 10), (x(25), 36))[1:] + _q((x(25), 36), (x(22), 46), (x(17), 36))[1:] + [(x(12), 24)]
        c.poly(pts, fill=185, outline=0, w=2.8)
    c.ellipse((20, 10, 44, 43), fill=255, outline=0, w=2.8)  # Kopf
    c.ellipse((26, 31, 38, 48), fill=255, outline=0, w=2.5)  # Schnauze
    c.ellipse((29.3, 42.5, 34.7, 47.5), fill=0)  # Nase
    for cx in (27.5, 36.5):  # grosse Augen, Blick nach oben
        c.ellipse((cx - 4, 17, cx + 4, 28), fill=255, outline=0, w=2)
        c.ellipse((cx - 2, 18.5, cx + 2, 23.5), fill=0)
        c.line([(cx - 4, 17), (cx + 4, 17)], 2)  # Lid
    for dy, dx in ((37, 9), (41, 8)):
        c.line([(26, dy), (26 - dx, dy - 1)], 1.5)
        c.line([(38, dy), (38 + dx, dy - 1)], 1.5)
    c.text((32, 61), b, 12)
    return c.done()


def _schnupferich(size, b):
    """Snufkin: spitzer Hut mit Perlenband, sichtbare Augen unter der Krempe, Pfeife, Halstuch."""
    c = _Canvas(size)
    sh = [(6, 64), (6, 58)] + _q((6, 58), (8, 47), (22, 44))[1:] + [(42, 44)] + _q((42, 44), (56, 47), (58, 58))[1:] + [(58, 64)]
    c.poly(sh, fill=150, outline=0, w=3)
    c.ellipse((20, 22, 44, 47), fill=255, outline=0, w=2.5)  # Gesicht
    c.ellipse((3, 13, 61, 28), fill=80, outline=0, w=2.5)  # Hutkrempe
    c.poly([(23, 19), (30, 3), (35, 0), (41, 19)], fill=80, outline=0, w=2.5)  # Hut
    for x in (26, 30, 34, 38):
        c.ellipse((x - 1.3, 15.3, x + 1.3, 17.9), fill=255)  # Perlenband
    for cx in (27.5, 36.5):
        c.ellipse((cx - 3, 30, cx + 3, 36), fill=255, outline=0, w=1.6)  # Augen
        c.ellipse((cx - 0.5, 31.5, cx + 2, 34.5), fill=0)
    c.line([(32, 35), (35, 41), (31.5, 41)], 1.6)  # Nase
    c.line(_q((28, 44), (32, 45.5), (36, 44)), 1.5)
    c.line([(37, 43), (51, 37)], 2)  # Pfeife
    c.ellipse((50, 32, 57, 39), fill=0)
    c.poly([(22, 45), (42, 45), (32, 63)], fill=255, outline=0, w=2)  # Halstuch
    c.text((32, 52), b, 11)
    return c.done()


def _little_my(size, b):
    c = _Canvas(size)
    sh = [(8, 64), (8, 58)] + _q((8, 58), (10, 47), (22, 44))[1:] + [(42, 44)] + _q((42, 44), (54, 47), (56, 58))[1:] + [(56, 64)]
    c.poly(sh, fill=185, outline=0, w=3)
    c.ellipse((26, 0, 38, 11), fill=255, outline=0, w=3)  # Haarknoten-Schleife
    c.line([(32, 11), (32, 15)], 3)
    c.ellipse((13, 12, 51, 46), fill=255, outline=0, w=3)  # Kopf
    c.poly([(13, 28)] + _q((13, 28), (16, 12), (32, 12))[1:] + _q((32, 12), (48, 12), (51, 28))[1:] + [(44, 22), (38, 26), (30, 21), (22, 26), (17, 22)], fill=0, outline=None)  # Pony
    for sx in (-1, 1):  # grimmige Schlitzaugen
        cx = 32 + sx * 9
        c.ellipse((cx - 5, 28, cx + 5, 35), fill=255, outline=0, w=1.8)
        c.ellipse((cx - 2, 29, cx + 2, 34), fill=0)
        c.line([(cx - sx * 6, 27), (cx + sx * 2, 29.5)] if sx == -1 else [(cx - sx * 6, 27), (cx + sx * 2, 29.5)], 2.2)
    c.line(_q((24, 40), (32, 44), (42, 38)), 2)  # Schmunzeln
    c.poly([(24, 44), (40, 44), (32, 54)], fill=255, outline=0, w=2)  # Halstuch
    c.text((32, 59), b, 9)
    return c.done()


def stil_muminfiguren(size, b):
    return {"F": _mumin_troll, "K": _schnueff, "J": _schnupferich}[b](size, b)


def vorschau_figuren(pfad):
    f = ImageFont.load_default()
    try:
        f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 15)
    except Exception:
        pass
    im = Image.new("L", (760, 200), 255)
    d = ImageDraw.Draw(im)
    for i, b in enumerate("FKJ"):
        x = 20 + i * 245
        im.paste(stil_muminfiguren(144, b), (x, 10))
        im.paste(stil_muminfiguren(48, b), (x + 160, 20))
        im.paste(stil_muminfiguren(36, b), (x + 160, 90))
    im.save(pfad)


def avatar_bild(name, size=48):
    """Avatar aus assets/avatar_<name>.png (game-icons.net, CC BY 3.0, mit Buchstaben-Abzeichen)."""
    import os
    pfad = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", f"avatar_{name}.png")
    return Image.open(pfad).convert("L").resize((size, size), Image.LANCZOS)


def avatar_buchstabe(b, size=48):
    """Nur ein Buchstabe im Kreis; jede Person hat einen eigenen Grauton."""
    fill = {"F": 255, "K": 205, "J": 90}[b]
    c = _Canvas(size)
    c.ellipse((4, 4, 60, 60), fill=fill, outline=0, w=4)
    c.text((32, 34), b, 40, fill=255 if b == "J" else 0)
    return c.done()


def vorschau_avatare(path):
    f = ImageFont.load_default()
    try:
        f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 15)
    except Exception:
        pass
    items = [("Avatare", [("F", avatar_f), ("K", avatar_k), ("J", avatar_j)]),
             ("Frei", [("Hängematte", frei_haengematte), ("Schlafend", frei_schlafend), ("Kaffeepause", frei_tasse)])]
    im = Image.new("L", (760, 2 * 200 + 20), 255)
    d = ImageDraw.Draw(im)
    for r, (titel, lst) in enumerate(items):
        y = 10 + r * 200
        d.text((10, y + 70), titel, font=f, fill=0)
        for i, (n, fn) in enumerate(lst):
            x = 110 + i * 215
            im.paste(fn(128), (x, y))
            im.paste(fn(40), (x + 140, y + 10))
            im.paste(fn(32), (x + 140, y + 60))
            d.text((x + 10, y + 140), n, font=f, fill=0)
    im.save(path)


def vorschau(path):
    sizes = [32, 40, 56, 96]
    names = [("Gelber Sack", icon_sack), ("Dusche", icon_dusche), ("Topf", icon_topf)]
    W = 150 + sum(s + 28 for s in sizes) + 20
    im = Image.new("L", (W, 3 * 120 + 40), 255)
    d = ImageDraw.Draw(im)
    f = ImageFont.load_default()
    try:
        f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 16)
    except Exception:
        pass
    for r, (n, fn) in enumerate(names):
        y = 20 + r * 120
        d.text((12, y + 40), n, font=f, fill=0)
        x = 150
        for s in sizes:
            im.paste(fn(s), (x, y + (96 - s) // 2))
            x += s + 28
    im.save(path)


if __name__ == "__main__":
    import sys
    vorschau(sys.argv[1] if len(sys.argv) > 1 else "vorschau_symbole.png")


def _tonne(c, grau):
    """Muelltonne: Korpus, Deckel, Griff."""
    c.poly([(14, 18), (50, 18), (46, 56), (18, 56)], fill=grau, outline=0, w=3)
    c.rect(10, 11, 54, 18, 0)  # Deckel
    c.line([(24, 7), (40, 7)], 3)  # Griff


def icon_bio(size=48):
    """Biotonne: mittelgrau mit weissem Blatt."""
    c = _Canvas(size)
    _tonne(c, 120)
    blatt = _q((22, 46), (22, 26), (42, 26))[:] + _q((42, 26), (42, 46), (22, 46))[1:]
    c.poly(blatt, fill=255, outline=0, w=2)
    c.line([(22, 46), (36, 32)], 2)
    return c.done()


def icon_papier(size=48):
    """Papiertonne: hell mit P."""
    c = _Canvas(size)
    _tonne(c, 215)
    c.text((32, 37), "P", 28, fill=0)
    return c.done()


def icon_rest(size=48):
    """Restmuelltonne: fast schwarz mit weissem R."""
    c = _Canvas(size)
    _tonne(c, 40)
    c.text((32, 37), "R", 28, fill=255)
    return c.done()
