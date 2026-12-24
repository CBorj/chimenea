"""Caja de la chimenea para build123d: caja recta con tapa plana, para la mesita de la tele.

Ejes: x = ancho, y = fondo (y=0 trasera, y=W frente), z = alto. Mirando la pantalla de frente,
x=0 queda a la DERECHA y x=L a la IZQUIERDA.
- Frente: pantalla OLED 0,96" en vertical.
- Trasera: 4 pasacables (ventilador 1, ventilador 2, sensor y fuente) con anclaje de brida por
  dentro. Los cables acaban en una placa perforada 2x8 con 7 bornas de 2 polos (5,08 mm), que
  reparte +12 V y GND y saca a una tira de pines lo que va a la protoboard.
- Lateral izquierdo: hueco del micro-USB de la Pico.
- Tapa plana arriba, cerrada con imanes de neodimio.

Uso:
  - Desde el MCP build123d: execute_file("caja/caja.py") registra "base", "tapa" (montada)
    y "tapa_imprimir" (boca abajo, como va a la cama).
  - Con build123d instalado: `python caja/exportar.py` exporta STEP, STL y el despiece.
"""
import math

from build123d import *

# ============================== MEDIDAS (mm) ==============================
# Caja
L = 130.0          # ancho (x)
W = 100.0          # fondo (y)
H = 48.0           # alto de la base (sin tapa)
T = 2.4            # grosor de paredes (6 perimetros de 0,4)
TS = 2.4           # grosor del suelo
R_EXT = 3.0        # redondeo de las aristas verticales
TAPA_E = 2.4       # grosor de la tapa
HOL = 0.3          # holgura por lado en los encajes

# Cierre con imanes de neodimio (disco 6 x 1 del surtido; medir antes de imprimir)
COL = 10.0         # columnas cuadradas de las esquinas
COL_Z0 = 16.0      # altura a la que empieza cada columna, pegada a la esquina
IMAN_D = 6.0
IMAN_E = 1.0
IMANES_BASE = 2    # discos apilados en cada columna de la base
IMANES_TAPA = 1    # discos en cada cajera de la tapa
IMAN_HOL_D = 0.3   # holgura en diametro (se pegan con una gota de cianoacrilato)
IMAN_HOL_E = 0.2   # holgura en profundidad

# Pestanas de la tapa que la centran entre las paredes
LABIO_T = 1.6
LABIO_H = 3.0

# Protoboard de 400 puntos (con la Pico pinchada, USB hacia la pared izquierda, x=L)
PB_L = 83.0
PB_W = 55.0
PB_H = 8.5
PB_HOL = 0.5                 # holgura de las guias del suelo
PB_A_PARED_IZQ = 1.0         # hueco entre la placa y la pared izquierda (x=L, lado USB)
PB_A_PARED_DEL = 6.0         # hueco entre la placa y el frente (deja sitio a la OLED)
GUIA_H = 3.0
GUIA_T = 1.2
GUIA_BRAZO = 8.0

# Micro-USB de la Pico (hueco en la pared izquierda)
PICO_ALTO_USB = 2.5 + 1.0 + 1.3   # plastico de los pines + PCB + medio conector
USB_ANCHO = 13.0                  # a lo largo de y
USB_ALTO = 10.0
USB_R = 2.0

# Placa de bornas: placa perforada 2 x 8 cm del kit RUNCCI, detras de la protoboard
TB_L, TB_W, TB_E = 80.0, 20.0, 1.6
TB_AGUJ = 2.0                    # centro de los agujeros de las esquinas al borde (medir)
TB_AGUJ_D = 2.0
TB_POSTE_D = 4.6
TB_POSTE_H = 4.0                 # deja sitio a las soldaduras por debajo
TB_X1 = 45.0
TB_Y1 = 15.0                     # borde trasero de la placa (las bornas miran a la trasera)
BORNA_PASO = 5.08                # bornas de 2 polos encadenables (KF301 / DG301)
BORNA_N = 7                      # fuente | sensor x2 | ventilador 2 x2 | ventilador 1 x2
BORNA_FONDO, BORNA_ALTO = 7.6, 10.0
BORNA_ENTRADA_Z = 4.0            # altura de la boca del cable sobre la placa

# Trasera: un pasacables por cable, alineado con sus bornas
PASA_D = 7.0                     # cable de hasta ~6 mm
PASA_CHAFLAN = 0.8
BRIDA_ANCHO, BRIDA_GRUESO = 3.8, 1.6   # tunel para bridas de hasta 3,6 x 1,2
ANCLA_X = 9.0                    # ancho del taco del anclaje
ANCLA_FONDO = 5.4                # lo que sale de la pared

# Pantalla OLED 0,96" SSD1306 en el frente (medidas tipicas del modulo; comprobar con calibre)
OLED_X = L / 2                   # centro de la ventana
OLED_Z = 25.0
OLED_AGUJ = (23.3, 23.8)         # entre centros de los agujeros (ancho, alto)
OLED_VENT = (25.0, 14.0)         # ventana visible
OLED_VENT_DZ = 0.0               # desplazamiento de la ventana hacia los pines (+ = arriba)
OLED_CRISTAL = 1.7               # alto del cristal sobre el PCB (= largo de los postes)
OLED_POSTE_D = 3.6
OLED_PIVOTE_D = 1.6              # pivotes que se remachan con el soldador
OLED_PIVOTE_L = 3.0
OLED_CHAFLAN = 1.0               # chaflan de la ventana por fuera

# Ventilacion: entra abajo por el lateral derecho (x=0) y sale por la tapa, atras a la derecha
RANURA_A = 2.5
LATERAL_RANURAS_N = 7
LATERAL_RANURA_Y0 = 40.0
LATERAL_RANURA_PASO = 6.0
LATERAL_RANURA_Z = (6.0, 14.0)
TAPA_RANURAS_N = 6
TAPA_RANURA_X0 = 18.0
TAPA_RANURA_PASO = 7.0
TAPA_RANURA_Y = (16.0, 32.0)

# ============================== DERIVADAS ==============================
PB_X2 = L - T - PB_A_PARED_IZQ
PB_X1 = PB_X2 - PB_L
PB_Y1 = W - T - PB_A_PARED_DEL - PB_W
PICO_Y = PB_Y1 + PB_W / 2
USB_Z = TS + PB_H + PICO_ALTO_USB

TB_Z = TS + TB_POSTE_H                                      # cara de abajo de la placa de bornas
BORNA_X0 = TB_X1 + 1.27 + 2.54          # primera borna: los polos caen en la rejilla de 2,54 de la placa
def _borna_cx(i0, n):
    return BORNA_X0 + (i0 + n / 2) * 2 * BORNA_PASO
# (nombre, primera borna, n bornas); de derecha a izquierda mirando el frente
CABLES = [("fuente", 0, 1), ("sensor", 1, 2), ("ventilador 2", 3, 2), ("ventilador 1", 5, 2)]
PASA_X = [_borna_cx(i0, n) for (_, i0, n) in CABLES]
PASA_Z = TB_Z + TB_E + BORNA_ENTRADA_Z

COLUMNAS = [(x, y) for x in (T + COL / 2, L - T - COL / 2) for y in (T + COL / 2, W - T - COL / 2)]
MIN3 = (Align.MIN, Align.MIN, Align.MIN)
CCMIN = (Align.CENTER, Align.CENTER, Align.MIN)
CCMAX = (Align.CENTER, Align.CENTER, Align.MAX)

# ============================== BASE ==============================
exterior = Box(L, W, H, align=MIN3)
exterior = fillet(exterior.edges().filter_by(Axis.Z), R_EXT)

hueco = Pos(T, T, TS) * Box(L - 2 * T, W - 2 * T, H, align=MIN3)
for (cx, cy) in COLUMNAS:
    # Columna colgada de las dos paredes: no llega al suelo (deja sitio a la protoboard) y por
    # debajo tiene una rampa de 45 grados desde la esquina, que se imprime sin soportes.
    ux, uy = (1 if cx < L / 2 else -1), (1 if cy < W / 2 else -1)   # hacia dentro de la caja
    xw, yw = cx - ux * COL / 2, cy - uy * COL / 2                     # esquina de las paredes
    columna = Pos(cx, cy, TS) * Box(COL, COL, H, align=CCMIN)
    corte = Plane(origin=(xw, yw, COL_Z0), x_dir=(uy, -ux, 0), z_dir=(-ux / math.sqrt(2), -uy / math.sqrt(2), 1))
    hueco -= split(columna, bisect_by=corte, keep=Keep.TOP)
base = exterior - hueco

# Cajeras de los imanes en lo alto de las columnas
for (cx, cy) in COLUMNAS:
    base -= Pos(cx, cy, H + 0.01) * Cylinder((IMAN_D + IMAN_HOL_D) / 2, IMANES_BASE * IMAN_E + IMAN_HOL_E + 0.01,
                                             align=CCMAX)

# Trasera: pasacables con anclaje de brida por dentro. El taco llega al suelo (sin voladizos) y su
# cara de arriba queda a ras del fondo del agujero: el cable apoya encima y la brida lo abraza
# pasando por el tunel.
ancla_top = PASA_Z - PASA_D / 2
for x in PASA_X:
    base += Pos(x, T - 0.5, TS - 0.2) * Box(ANCLA_X, ANCLA_FONDO + 0.5, ancla_top - TS + 0.2,
                                           align=(Align.CENTER, Align.MIN, Align.MIN))
    tz = ancla_top - 1.2 - BRIDA_GRUESO
    base -= Pos(x, T + 0.8, tz) * Box(ANCLA_X + 2, BRIDA_ANCHO, BRIDA_GRUESO,
                                      align=(Align.CENTER, Align.MIN, Align.MIN))
    base -= Pos(x, T / 2, PASA_Z) * Rot(90, 0, 0) * Cylinder(PASA_D / 2, 4 * T)
    for yc, rx in ((0.0, -90), (T, 90)):   # chaflan en las dos bocas, para no pelar el cable
        base -= Pos(x, yc, PASA_Z) * Rot(rx, 0, 0) * Cone(PASA_D / 2 + PASA_CHAFLAN, PASA_D / 2, PASA_CHAFLAN,
                                                         align=CCMIN)

# Postes de la placa de bornas, con pivote que se remacha con el soldador
for ax in (TB_X1 + TB_AGUJ, TB_X1 + TB_L - TB_AGUJ):
    for ay in (TB_Y1 + TB_AGUJ, TB_Y1 + TB_W - TB_AGUJ):
        base += Pos(ax, ay, TS - 0.2) * Cylinder(TB_POSTE_D / 2, TB_POSTE_H + 0.2, align=CCMIN)
        base += Pos(ax, ay, TB_Z - 0.1) * Cylinder((TB_AGUJ_D - 0.3) / 2, TB_E + 1.1, align=CCMIN)

# Lateral izquierdo (x=L): micro-USB
base -= extrude(Plane.YZ.offset(L - 2 * T) * Pos(PICO_Y, USB_Z) * RectangleRounded(USB_ANCHO, USB_ALTO, USB_R),
                amount=3 * T)

# Lateral derecho (x=0): ranuras de entrada de aire, abajo
zc = sum(LATERAL_RANURA_Z) / 2
zh = LATERAL_RANURA_Z[1] - LATERAL_RANURA_Z[0]
for i in range(LATERAL_RANURAS_N):
    base -= Pos(T / 2, LATERAL_RANURA_Y0 + i * LATERAL_RANURA_PASO, zc) * Box(4 * T, RANURA_A, zh)

# Frente: ventana de la OLED con chaflan por fuera, postes y pivotes por dentro
vz = OLED_Z + OLED_VENT_DZ
base -= Pos(OLED_X, W - T / 2, vz) * Box(OLED_VENT[0], 4 * T, OLED_VENT[1])
chaflan = extrude(Plane.XZ.offset(-W) * Pos(OLED_X, vz) * Rectangle(OLED_VENT[0] + 2 * OLED_CHAFLAN,
                                                                     OLED_VENT[1] + 2 * OLED_CHAFLAN),
                  amount=OLED_CHAFLAN, taper=45)
base -= chaflan
y_int = W - T
for sx in (-1, 1):
    for sz in (-1, 1):
        px, pz = OLED_X + sx * OLED_AGUJ[0] / 2, OLED_Z + sz * OLED_AGUJ[1] / 2
        base += Pos(px, y_int + 0.5, pz) * Rot(90, 0, 0) * Cylinder(OLED_POSTE_D / 2, OLED_CRISTAL + 0.5, align=CCMIN)
        base += Pos(px, y_int - OLED_CRISTAL + 0.1, pz) * Rot(90, 0, 0) * \
            Cylinder(OLED_PIVOTE_D / 2, OLED_PIVOTE_L + 0.1, align=CCMIN)

# Guias de la protoboard en el suelo (la pared izquierda, x=L, hace de tope)
bx1, bx2 = PB_X1 - PB_HOL, PB_X2 + PB_HOL
by1, by2 = PB_Y1 - PB_HOL, PB_Y1 + PB_W + PB_HOL
z0 = TS - 0.2
gh = GUIA_H + 0.2
guias = [
    Pos(bx1 - GUIA_T, by1 - GUIA_T, z0) * Box(GUIA_BRAZO, GUIA_T, gh, align=MIN3),   # lado x1, atras
    Pos(bx1 - GUIA_T, by1 - GUIA_T, z0) * Box(GUIA_T, GUIA_BRAZO, gh, align=MIN3),
    Pos(bx1 - GUIA_T, by2, z0) * Box(GUIA_BRAZO, GUIA_T, gh, align=MIN3),            # lado x1, delante
    Pos(bx1 - GUIA_T, by2 + GUIA_T - GUIA_BRAZO, z0) * Box(GUIA_T, GUIA_BRAZO, gh, align=MIN3),
    Pos(bx2 - GUIA_BRAZO, by1 - GUIA_T, z0) * Box(GUIA_BRAZO, GUIA_T, gh, align=MIN3),  # lado USB, atras
    Pos(bx2 - GUIA_BRAZO, by2, z0) * Box(GUIA_BRAZO, GUIA_T, gh, align=MIN3),           # lado USB, delante
]
for g in guias:
    base += g

# ============================== TAPA ==============================
# Coordenadas locales: z=0 es la cara que apoya en las paredes, +z hacia arriba.
tapa = Box(L, W, TAPA_E, align=MIN3)
tapa = fillet(tapa.edges().filter_by(Axis.Z), R_EXT)

# Pestanas en los cuatro lados, entre columnas
a = T + COL + 1
for x in (T + HOL, L - T - HOL - LABIO_T):
    tapa += Pos(x, a, -LABIO_H) * Box(LABIO_T, W - 2 * a, LABIO_H + 0.5, align=MIN3)
for y in (T + HOL, W - T - HOL - LABIO_T):
    tapa += Pos(a, y, -LABIO_H) * Box(L - 2 * a, LABIO_T, LABIO_H + 0.5, align=MIN3)

# Cajeras de los imanes
for (cx, cy) in COLUMNAS:
    tapa -= Pos(cx, cy, -0.01) * Cylinder((IMAN_D + IMAN_HOL_D) / 2, IMANES_TAPA * IMAN_E + IMAN_HOL_E + 0.01,
                                          align=CCMIN)

# Ranuras de salida de aire, atras a la derecha
y0, y1 = TAPA_RANURA_Y
for i in range(TAPA_RANURAS_N):
    tapa -= Pos(TAPA_RANURA_X0 + i * TAPA_RANURA_PASO, (y0 + y1) / 2, TAPA_E / 2) * Box(RANURA_A, y1 - y0, 3 * TAPA_E)

tapa_montada = Pos(0, 0, H) * tapa
tapa_imprimir = Pos(0, 0, TAPA_E) * Rot(180, 0, 0) * tapa   # cara de arriba sobre la cama

# ============================== COMPONENTES (solo para el despiece) ==============================
# Formas simplificadas, ya colocadas en su sitio, para despiece/index.html. No se imprimen.


def cil_y(d, y0, y1, x, z):
    """Cilindro a lo largo de y entre y0 e y1 (y=0 es la cara de fuera de la trasera)."""
    return Pos(x, y0, z) * Rot(-90, 0, 0) * Cylinder(d / 2, y1 - y0, align=CCMIN)


def tuerca_y(d_esquinas, y0, e, x, z):
    return Pos(x, y0, z) * Rot(-90, 0, 0) * extrude(RegularPolygon(d_esquinas / 2, 6), amount=e)


# Placa de bornas: placa perforada, 7 bornas de 2 polos en el borde trasero y tira de pines delante
placa_bornas = Pos(TB_X1, TB_Y1, TB_Z) * Box(TB_L, TB_W, TB_E, align=MIN3)
for ax in (TB_X1 + TB_AGUJ, TB_X1 + TB_L - TB_AGUJ):
    for ay in (TB_Y1 + TB_AGUJ, TB_Y1 + TB_W - TB_AGUJ):
        placa_bornas -= Pos(ax, ay, TB_Z - 1) * Cylinder(TB_AGUJ_D / 2, TB_E + 2, align=CCMIN)
bornas, pines = [], []
zb = TB_Z + TB_E
for i in range(BORNA_N):
    x0 = BORNA_X0 + i * 2 * BORNA_PASO
    b_ = Pos(x0 + 0.1, TB_Y1 - 0.4, zb) * Box(2 * BORNA_PASO - 0.2, BORNA_FONDO, BORNA_ALTO, align=MIN3)
    for k in range(2):
        cx = x0 + (k + 0.5) * BORNA_PASO
        b_ -= Pos(cx, TB_Y1 - 0.5, zb + BORNA_ENTRADA_Z) * Box(3.4, 4, 3.4, align=(Align.CENTER, Align.MIN, Align.CENTER))
        b_ -= Pos(cx, TB_Y1 + BORNA_FONDO / 2, zb + BORNA_ALTO + 0.01) * Cylinder(1.6, 1.5, align=CCMAX)
    bornas.append(b_)
PINES_N = 7                      # +12 V, GND, PWM, taco 1, taco 2, 3,3 V sensor, datos sensor
px0 = TB_X1 + TB_L / 2 - (PINES_N - 1) * 2.54 / 2
for k in range(PINES_N):
    pines.append(Pos(px0 + k * 2.54, TB_Y1 + TB_W - 3, zb) * Box(2.54, 2.54, 2.5, align=CCMIN))
    pines.append(Pos(px0 + k * 2.54, TB_Y1 + TB_W - 3, zb + 2.5) * Box(0.64, 0.64, 6, align=CCMIN))

# Cables que entran por la trasera, con su brida
cables, bridas = [], []
CABLE_D = {"fuente": 4.0, "sensor": 4.0, "ventilador 2": 5.0, "ventilador 1": 5.0}
for (nombre, _, _), x in zip(CABLES, PASA_X):
    d = CABLE_D[nombre]
    zc = ancla_top + d / 2
    cables.append(cil_y(d, -25, T + ANCLA_FONDO + 1, x, zc))
    yb, zt = T + 0.8 + BRIDA_ANCHO / 2, zc + d / 2
    br = Pos(x, yb, tz + 0.2) * Box(ANCLA_X + 2.4, BRIDA_ANCHO - 0.4, zt + 1.0 - tz - 0.2, align=CCMIN)
    br -= Pos(x, yb, tz + 1.2) * Box(ANCLA_X + 0.4, BRIDA_ANCHO, zt - tz - 1.2, align=CCMIN)
    bridas.append(br)

# Protoboard de 400 puntos con su canal central
protoboard = Pos(PB_X1, PB_Y1, TS) * Box(PB_L, PB_W, PB_H, align=MIN3)
protoboard -= Pos(PB_X1 + PB_L / 2, PB_Y1 + PB_W / 2, TS + PB_H) * Box(PB_L + 1, 2.0, 2.0)

# Raspberry Pi Pico (USB hacia la pared izquierda, x=L)
PZ = TS + PB_H + 2.5
PX = PB_X2 - 3.3 - 51
pico_pcb = Pos(PX, PICO_Y - 10.5, PZ) * Box(51, 21, 1, align=MIN3)
pico_negro = [Pos(PX, PICO_Y + s * 8.89 - 1.25, PZ - 2.5) * Box(51, 2.5, 2.5, align=MIN3) for s in (-1, 1)]
pico_negro.append(Pos(PX + 26, PICO_Y, PZ + 1) * Box(7, 7, 1, align=CCMIN))
pico_usb = Pos(PX + 51 + 1 - 5.6, PICO_Y - 4, PZ + 1) * Box(5.6, 8, 2.6, align=MIN3)

# OLED 0,96" detras de la ventana del frente (pines arriba)
y_pcb = W - T - OLED_CRISTAL - 1.2
oled_pcb = Pos(OLED_X, y_pcb, OLED_Z) * Box(27.3, 1.2, 27.8, align=(Align.CENTER, Align.MIN, Align.CENTER))
for sx in (-1, 1):
    for sz in (-1, 1):
        oled_pcb -= cil_y(2.0, y_pcb - 1, y_pcb + 2.2, OLED_X + sx * OLED_AGUJ[0] / 2, OLED_Z + sz * OLED_AGUJ[1] / 2)
oled_negro = [Pos(OLED_X, y_pcb + 1.2, OLED_Z - 0.5) * Box(26.7, OLED_CRISTAL, 19.3,
                                                           align=(Align.CENTER, Align.MIN, Align.CENTER)),
              Pos(OLED_X, y_pcb, OLED_Z + 12.5) * Box(10.2, 2.5, 2.5, align=(Align.CENTER, Align.MAX, Align.CENTER))]

# Imanes: 2 apilados en cada columna de la base, 1 en cada esquina de la tapa
iman_z0 = H - IMANES_BASE * IMAN_E - IMAN_HOL_E
imanes_base = [Pos(cx, cy, iman_z0 + k * IMAN_E + 0.05 * k) * Cylinder(IMAN_D / 2, IMAN_E * 0.95, align=CCMIN)
               for (cx, cy) in COLUMNAS for k in range(IMANES_BASE)]
imanes_tapa = [Pos(cx, cy, H + 0.1) * Cylinder(IMAN_D / 2, IMAN_E, align=CCMIN) for (cx, cy) in COLUMNAS]

DESPIECE = {
    "base": base, "tapa": tapa_montada,
    "imanes_base": Compound(imanes_base), "imanes_tapa": Compound(imanes_tapa),
    "placa_bornas": placa_bornas, "bornas": Compound(bornas), "pines": Compound(pines),
    "cables": Compound(cables), "bridas": Compound(bridas),
    "protoboard": protoboard, "pico_pcb": pico_pcb, "pico_negro": Compound(pico_negro), "pico_usb": pico_usb,
    "oled_pcb": oled_pcb, "oled_negro": Compound(oled_negro),
}

result = base
try:
    show(base, "base")
    show(tapa_montada, "tapa")
    show(tapa_imprimir, "tapa_imprimir")
    for k, v in DESPIECE.items():
        if k not in ("base", "tapa"):
            show(v, "d_" + k)
except NameError:
    pass

# Exportar STEP, STL y despiece/piezas.json: `python caja/exportar.py` (aqui no, porque el MCP de
# build123d no deja importar os ni tempfile).
