"""Genera caja/bocetos.html: bocetos isometricos (v2, con pantalla y sensor) de la caja imprimible.

Uso:  python caja/generar_bocetos.py
Medidas en mm. Ejes: x = largo (derecha-abajo), y = fondo (izquierda-abajo), z = alto.
Caras visibles: arriba (o rampa), frente (y=W) y lado derecho (x=L).
"""
import math
from pathlib import Path

C30 = math.cos(math.radians(30))

# Pantalla OLED 1,3" (SH1106): placa ~35,5 x 34 mm, zona visible ~30 x 15 mm
OLED_VENTANA = (32, 17)
OLED_PLACA = (36, 35)
GX16_D = 16          # agujero del conector de aviacion GX16 (rosca M16)


class Iso:
    def __init__(self, L, W, H, s, ml=240, mt=40):
        self.L, self.W, self.H, self.s = L, W, H, s
        self.ox = ml + W * C30 * s
        self.oy = mt + H * s

    def p(self, x, y, z):
        s = self.s
        return (self.ox + (x - y) * C30 * s, self.oy + (x + y) * 0.5 * s - z * s)

    def face(self, f, u, v):
        L, W, H = self.L, self.W, self.H
        if f == "frente":
            return self.p(u, W, v)
        if f == "derecha":
            return self.p(L, u, v)
        if f == "arriba":
            return self.p(u, v, H)
        raise ValueError(f)

    def size(self, mr=240, mb=60):
        w = self.ox + self.L * C30 * self.s + mr
        h = self.oy + (self.L + self.W) * 0.5 * self.s + mb
        return w, h


class Cuna(Iso):
    """Caja en cuna: trasera (y=0) de alto Hb, frente (y=W) de alto Hf, tapa en rampa."""

    def __init__(self, L, W, Hb, Hf, s, **kw):
        super().__init__(L, W, Hb, s, **kw)
        self.Hb, self.Hf = Hb, Hf
        self.S = math.hypot(W, Hb - Hf)        # largo real de la rampa

    def face(self, f, u, v):
        if f == "rampa":   # u a lo largo, v subiendo por la rampa desde el borde delantero
            return self.p(u, self.W - v * self.W / self.S, self.Hf + v * (self.Hb - self.Hf) / self.S)
        return super().face(f, u, v)


def pts(lst):
    return " ".join("%.1f,%.1f" % q for q in lst)


def poly(lst, cls):
    return '<polygon class="%s" points="%s"/>' % (cls, pts(lst))


def line(a, b, cls="ln"):
    return '<line class="%s" x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f"/>' % (cls, a[0], a[1], b[0], b[1])


def circle_on(iso, f, cu, cv, r, n=28):
    return [iso.face(f, cu + r * math.cos(t), cv + r * math.sin(t))
            for t in (2 * math.pi * i / n for i in range(n))]


def rect_on(iso, f, u0, v0, w, h):
    return [iso.face(f, u0, v0), iso.face(f, u0 + w, v0), iso.face(f, u0 + w, v0 + h), iso.face(f, u0, v0 + h)]


def rect_c(iso, f, cu, cv, w, h):
    return rect_on(iso, f, cu - w / 2, cv - h / 2, w, h)


def slot_on(iso, f, cu, cv, w, h, n=10):
    """Ranura con extremos redondos centrada en (cu, cv); el eje largo es el mayor de w y h."""
    out = []
    if w >= h:
        r = h / 2
        for cx, a0 in ((cu + w / 2 - r, -90), (cu - w / 2 + r, 90)):
            for i in range(n + 1):
                t = math.radians(a0 + 180 * i / n)
                out.append(iso.face(f, cx + r * math.cos(t), cv + r * math.sin(t)))
    else:
        r = w / 2
        for cy, a0 in ((cv + h / 2 - r, 0), (cv - h / 2 + r, 180)):
            for i in range(n + 1):
                t = math.radians(a0 + 180 * i / n)
                out.append(iso.face(f, cu + r * math.cos(t), cy + r * math.sin(t)))
    return out


def centroid(ps):
    return (sum(q[0] for q in ps) / len(ps), sum(q[1] for q in ps) / len(ps))


def pantalla(iso, f, cu, cv, rot=False):
    """Hueco de la placa (discontinuo) + ventana visible con dos lineas de 'texto'."""
    pw, ph = OLED_PLACA
    vw, vh = OLED_VENTANA
    if rot:
        pw, ph, vw, vh = ph, pw, vh, vw
    out = [poly(rect_c(iso, f, cu, cv, pw, ph), "ln thin dash")]
    win = rect_c(iso, f, cu, cv, vw, vh)
    out.append(poly(win, "screen"))
    for dv, w in ((3.5, 18), (-3.5, 12)):
        out.append(poly(rect_c(iso, f, cu - (vw - w) / 2 + 3, cv + dv, w, 2.2), "glyph"))
    return out, win


def gx16(iso, f, cu, cv):
    out = [poly(circle_on(iso, f, cu, cv, GX16_D / 2 + 2.5), "hole"),
           poly(circle_on(iso, f, cu, cv, GX16_D / 2 - 1), "hole2")]
    for k in range(6):
        a = 2 * math.pi * k / 6
        out.append(poly(circle_on(iso, f, cu + 3.3 * math.cos(a), cv + 3.3 * math.sin(a), 0.8, 10), "pin"))
    return out, circle_on(iso, f, cu, cv, GX16_D / 2)


def caja(iso, lid_gap=None):
    L, W, H = iso.L, iso.W, iso.H
    p = iso.p
    s = [poly([p(0, 0, H), p(L, 0, H), p(L, W, H), p(0, W, H)], "f-top"),
         poly([p(0, W, 0), p(L, W, 0), p(L, W, H), p(0, W, H)], "f-front"),
         poly([p(L, 0, 0), p(L, W, 0), p(L, W, H), p(L, 0, H)], "f-side")]
    if lid_gap:
        z = H - lid_gap
        s.append(line(p(0, W, z), p(L, W, z), "ln thin"))
        s.append(line(p(L, W, z), p(L, 0, z), "ln thin"))
    return s


def cuna(c):
    L, W, Hb, Hf = c.L, c.W, c.Hb, c.Hf
    p = c.p
    return [poly([p(0, 0, Hb), p(L, 0, Hb), p(L, W, Hf), p(0, W, Hf)], "f-top"),
            poly([p(0, W, 0), p(L, W, 0), p(L, W, Hf), p(0, W, Hf)], "f-front"),
            poly([p(L, 0, 0), p(L, W, 0), p(L, W, Hf), p(L, 0, Hb)], "f-side"),
            line(p(0, W, 3), p(L, W, 3), "ln thin"), line(p(L, W, 3), p(L, 0, 3), "ln thin")]


def cota(a, b, txt, dx, dy, anchor="middle"):
    m = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    return [line(a, b, "dim"),
            '<text class="dimt" x="%.1f" y="%.1f" text-anchor="%s">%s</text>' % (m[0] + dx, m[1] + dy, anchor, txt)]


def dims(iso, H_front, H_back=None, off=9):
    L, W = iso.L, iso.W
    p = iso.p
    out = []
    out += cota(p(0, W + off, 0), p(L, W + off, 0), "%d mm" % L, -6, 16, "end")
    for q in (0, L):
        out.append(line(p(q, W + 2, 0), p(q, W + off + 2, 0), "dim"))
    out += cota(p(L + off, 0, 0), p(L + off, W, 0), "%d mm" % W, 8, 16, "start")
    for q in (0, W):
        out.append(line(p(L + 2, q, 0), p(L + off + 2, q, 0), "dim"))
    a, b = p(0, W, 0), p(0, W, H_front)
    a, b = (a[0] - 14, a[1]), (b[0] - 14, b[1])
    out += cota(a, b, "%d mm" % H_front, -6, 4, "end")
    if H_back:
        a, b = p(L, 0, 0), p(L, 0, H_back)
        a, b = (a[0] + 14, a[1]), (b[0] + 14, b[1])
        out += cota(a, b, "%d mm" % H_back, 6, 4, "start")
    return out


def callouts(iso, items):
    """items: (punto_xy, texto con | para saltos, lado 'l'|'r'). Etiquetas en columnas laterales."""
    w, _ = iso.size()
    out = []
    for side in ("l", "r"):
        its = sorted([i for i in items if i[2] == side], key=lambda i: i[0][1])
        x_lab = 14 if side == "l" else w - 14
        y = 30
        for (pt, txt, _s) in its:
            y = max(y, pt[1] - 6)
            ty = y
            xa = x_lab + (215 if side == "l" else -215)
            xe = x_lab + (205 if side == "l" else -205)
            out.append('<polyline class="lead" points="%.1f,%.1f %.1f,%.1f %.1f,%.1f"/>' % (pt[0], pt[1], xa, ty - 4, xe, ty - 4))
            out.append('<circle class="leaddot" cx="%.1f" cy="%.1f" r="2.6"/>' % pt)
            anchor = "start" if side == "l" else "end"
            parts = txt.split("|")
            for k, part in enumerate(parts):
                out.append('<text class="note" x="%d" y="%.1f" text-anchor="%s">%s</text>' % (x_lab, ty + 13 * k, anchor, part))
            y = ty + 13 * len(parts) + 14
    return out


_N = [0]


def sketch_svg(w, h, aria, body, labels):
    """SVG con su propio filtro de trazo a lapiz (id unico dentro del mismo fragmento)."""
    _N[0] += 1
    fid = "sk%d" % _N[0]
    defs = ('<defs><filter id="%s" x="-2%%" y="-2%%" width="104%%" height="104%%">'
            '<feTurbulence type="fractalNoise" baseFrequency="0.035" numOctaves="2" seed="7"/>'
            '<feDisplacementMap in="SourceGraphic" scale="2.2"/></filter></defs>') % fid
    return ('<svg viewBox="0 0 %d %d" role="img" aria-label="%s">%s'
            '<g filter="url(#%s)">%s</g>%s</svg>') % (w, h, aria, defs, fid, "".join(body), "".join(labels))


def svg_iso(iso, body, labels, aria):
    w, h = iso.size()
    return sketch_svg(w, h, aria, body, labels)


# ------------------------------------------------------------- 1: consola inclinada
def consola():
    c = Cuna(L=110, W=80, Hb=50, Hf=22, s=2.4)
    b = cuna(c)
    S = c.S
    scr, win = pantalla(c, "rampa", 55, S * 0.52)
    b += scr
    led = circle_on(c, "rampa", 92, S * 0.52, 1.7)
    b.append(poly(led, "hole acc"))
    rot = rect_c(c, "rampa", 55, 10, 56, 8)
    b.append(poly(rot, "ln thin dash"))
    for i in range(6):
        b.append(poly(slot_on(c, "rampa", 25 + i * 12, S - 8, 8, 3), "hole"))
    usb = slot_on(c, "derecha", 19, 14, 12, 7)
    b.append(poly(usb, "hole"))
    dc = circle_on(c, "derecha", 44, 12, 4)
    b.append(poly(dc, "hole"))
    b.append(poly(circle_on(c, "derecha", 44, 12, 1.2), "hole2"))
    gx, gxc = gx16(c, "derecha", 64, 12)
    b += gx
    b += dims(c, c.Hf, c.Hb)
    lab = callouts(c, [
        (centroid(win), "Pantalla OLED 1,3 pulgadas|ventana de 32×17 mm", "l"),
        (centroid(rot), "Rótulo grabado CHIMENEA", "l"),
        (c.face("rampa", 40, S - 8), "Ventilación", "l"),
        (centroid(led), "LED: ventiladores girando", "r"),
        (centroid(usb), "Micro-USB al PC", "r"),
        (centroid(dc), "12 V: jack 5,5×2,1 de panel", "r"),
        (centroid(gxc), "Conector GX16 de 6 pines:|ventiladores + sensor|(cable de 5 m)", "r"),
    ])
    return svg_iso(c, b, lab, "Boceto 1: consola inclinada de 110 por 80 mm, 50 mm detras y 22 delante, con la pantalla en la rampa, LED, rotulo y ranuras; en el lateral derecho micro-USB, jack de 12 V y conector GX16 de 6 pines para ventiladores y sensor.")


def consola_interior():
    s = 3.0
    ox, oy = 16, 26
    W, H = 110 * s + 32, 80 * s + 50

    def R(x, y, w, h, cls, rx=2):
        return '<rect class="%s" x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="%d"/>' % (cls, ox + x * s, oy + y * s, w * s, h * s, rx)

    def T(x, y, t, cls="small", anchor="middle"):
        return '<text class="%s" x="%.1f" y="%.1f" text-anchor="%s">%s</text>' % (cls, ox + x * s, oy + y * s, anchor, t)

    g = [R(0, 0, 110, 80, "f-top", 4)]
    g.append(R(37, 4, 71, 30, "pcb", 1))
    for (x, y) in ((40, 7), (105, 7), (40, 31), (105, 31)):
        g.append('<circle class="hole" cx="%.1f" cy="%.1f" r="%.1f"/>' % (ox + x * s, oy + y * s, 1.6 * s))
    g.append(R(57, 8.5, 51, 21, "part acc"))
    g.append(R(104, 14.5, 6, 8, "part"))
    g.append(R(43, 12, 5, 4, "part"))
    g.append(R(50, 12, 5, 4, "part"))
    g.append(R(43, 22, 11, 6, "part"))
    g.append(R(94, 39, 16, 10, "part"))
    g.append('<circle class="part" cx="%.1f" cy="%.1f" r="%.1f"/>' % (ox + 101 * s, oy + 64 * s, 9 * s))
    g.append(R(37, 20, 36, 35, "ln dash", 2))
    txt = [T(82, 21, "Raspberry Pi Pico"), T(48, 10.5, "BC547 · 2N7000"), T(48.5, 32, "bornas"),
           T(86, 45.5, "jack 12 V", "small", "end"), T(88, 66, "GX16", "small", "end"),
           T(55, 50, "OLED en la tapa"), T(55, -3, "placa perforada 70 × 30 sobre 4 torretas M3")]
    return sketch_svg(W, H, "Interior de la consola visto desde arriba: placa perforada de 70 por 50 con la Pico junto al lateral del USB, los transistores, el jack de 12 V y el conector GX16 en el lateral; la pantalla va atornillada a la tapa encima de la placa.", g, txt)


# ------------------------------------------------------------- 2: caja B con pantalla
def caja_b():
    iso = Iso(L=88, W=64, H=32, s=2.8)
    b = caja(iso, lid_gap=4)
    screws = []
    for (u, v) in ((6, 6), (82, 6), (82, 58), (6, 58)):
        cc = circle_on(iso, "arriba", u, v, 2.6)
        b.append(poly(cc, "hole"))
        b.append(poly(circle_on(iso, "arriba", u, v, 1.2), "hole2"))
        screws.append(cc)
    scr, win = pantalla(iso, "arriba", 44, 34, rot=False)
    b += scr
    led = circle_on(iso, "arriba", 72, 34, 1.6)
    b.append(poly(led, "hole acc"))
    usb = slot_on(iso, "frente", 16, 14, 12, 7)
    b.append(poly(usb, "hole"))
    dc = circle_on(iso, "frente", 38, 14, 4)
    b.append(poly(dc, "hole"))
    b.append(poly(circle_on(iso, "frente", 38, 14, 1.2), "hole2"))
    gx, gxc = gx16(iso, "derecha", 32, 13)
    b += gx
    b += dims(iso, iso.H)
    lab = callouts(iso, [
        (centroid(win), "Pantalla OLED 1,3 pulgadas|en la tapa", "l"),
        (centroid(usb), "Micro-USB al PC", "l"),
        (centroid(dc), "12 V: jack 5,5×2,1 de panel", "l"),
        (centroid(screws[1]), "Tapa con 4 tornillos M3|e insertos de latón", "r"),
        (centroid(led), "LED", "r"),
        (centroid(gxc), "GX16 de 6 pines:|ventiladores + sensor", "r"),
    ])
    return svg_iso(iso, b, lab, "Boceto 2: caja de 88 por 64 por 32 mm con la pantalla en la tapa atornillada, micro-USB y jack de 12 V en el frente y conector GX16 de 6 pines en el lateral.")


# ------------------------------------------------------------- 3: plana con imanes
def caja_c():
    iso = Iso(L=120, W=26, H=72, s=2.3)
    b = caja(iso)
    scr, win = pantalla(iso, "frente", 44, 40)
    b += scr
    strip = slot_on(iso, "frente", 96, 40, 6, 44)
    b.append(poly(strip, "hole acc"))
    for i in range(5):
        b.append(poly(slot_on(iso, "arriba", 20 + i * 18, 13, 10, 3), "hole"))
    comb = []
    for cu in (7, 15):
        sl = slot_on(iso, "derecha", cu, 10, 4, 12)
        b.append(poly(sl, "hole"))
        comb.append(sl)
    gx, gxc = gx16(iso, "derecha", 13, 46)
    b += gx
    b += dims(iso, iso.H, off=7)
    lab = callouts(iso, [
        (centroid(win), "Pantalla OLED 1,3 pulgadas|en el frente", "l"),
        (centroid(strip), "Franja de luz vertical", "l"),
        (iso.face("arriba", 56, 13), "Ranuras de ventilación", "r"),
        (centroid(gxc), "GX16 de 6 pines:|ventiladores + sensor", "r"),
        (centroid(comb[1]), "Salida de USB y 12 V", "r"),
        (iso.p(120, 0, 30), "Trasera con 4 imanes de|10×3 mm, contra la chapa", "r"),
    ])
    return svg_iso(iso, b, lab, "Boceto 3: caja plana de 120 por 26 por 72 mm sujeta con imanes al lateral del PC, con pantalla y franja de luz en el frente, GX16 en el lateral y salida de USB y 12 V por abajo.")


def main():
    here = Path(__file__).parent
    plantilla = (here / "plantilla.html").read_text(encoding="utf-8")
    html = (plantilla.replace("{{CONSOLA}}", consola())
            .replace("{{CONSOLA_INT}}", consola_interior())
            .replace("{{B}}", caja_b())
            .replace("{{C}}", caja_c()))
    (here / "bocetos.html").write_text(html, encoding="utf-8")
    print("ok", len(html))


if __name__ == "__main__":
    main()
