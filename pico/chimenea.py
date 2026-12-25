# Control de los ventiladores de la chimenea - Raspberry Pi Pico (MicroPython)
#
# AL ENCENDER:
#   - si se quedo en "auto dif", sigue en ese modo: parados hasta que haga falta;
#   - si no, hacen el programa de arranque y se quedan a la velocidad fija.
#   Programa de arranque: suben poco a poco de 0 a 80 % en 30 s, siguen 30 s al 80 % y
#   bajan en 30 s a la velocidad fija (40 %, se cambia con "fija N"). El modo "auto T" NO arranca solo aunque estuviera guardado.
#   Cualquier orden vel/on/off/auto T cancela el programa de arranque.
#
# Ordenes por el puerto serie USB (una por linea):
#   vel N    -> velocidad 0..100 %   (por debajo de 5 % el P14 Pro se para)
#   on       -> vuelve a la ultima velocidad distinta de 0 (o 50 %)
#   off      -> para los ventiladores
#   rpm      -> rpm medidas en los dos ventiladores
#   temp     -> grados C dentro y fuera de la chimenea ("--" si no hay sensor)
#   sondas   -> diagnostico de los dos sensores
#   estado   -> modo, velocidad, rpm, temperatura y uptime
#   auto T   -> modo automatico: arrancan al llegar a T grados (se guarda en la Pico)
#   auto dif N -> automatico por diferencia: arrancan si dentro y fuera se llevan mas
#               de N grados, da igual cual sea mayor (se guarda en la Pico; "auto dif" usa el N guardado)
#   fija N   -> velocidad en la que se quedan tras el arranque, 10..80 % (se guarda)
#   auto     -> vuelve al modo automatico con el umbral guardado
#   manual   -> deja el modo automatico (tambien vel, on y off pasan a manual)
#   pantalla on|off -> enciende o apaga la OLED (sigue todo funcionando)
#   pantalla -> diagnostico de la OLED: si se detecta y que cable falla
#   red      -> estado del Wi-Fi e IP
#   hist2 N  -> como hist, con la temperatura de fuera al final de cada medida
#   hist N   -> hasta 60 medidas guardadas a partir de la numero N (una por minuto, 24 h)
#   prog on|off -> permite o no cambiar el programa por Wi-Fi (ver actualiza.py)
#   wifi ... -> guarda red y clave; solo por USB, la manda pc/configurar.py
#
# Las mismas ordenes llegan por Wi-Fi, firmadas con una clave (ver red.py).
#
# Modo "auto dif N": al pasar de N la diferencia entre dentro y fuera, programa de arranque y se quedan
# a la velocidad fija; se paran cuando la diferencia baja a N - 1. Si falla un sensor, no cambia nada.
#
# Modo "auto T": por debajo de T - 1 C, parados. Desde T, al 30 %, y subiendo
# hasta el 100 % a T + 10 C. Entre T - 1 y T se quedan como esten (histeresis),
# para que no arranquen y paren cada pocos segundos. Si el sensor falla, la
# velocidad no cambia hasta que vuelva a leer.
#   ?        -> ayuda
# Cada respuesta es una linea que empieza por "OK " o "ERR ".
#
# Hardware (ver ../esquema.html):
#   GP15 -> etapa de 2 transistores NO inversora -> pin 4 (PWM) del ventilador.
#           Si la Pico no tiene corriente, la etapa deja el PWM a 0 % = ventiladores parados.
#   GP14 <- pin 3 (tacometro) del ventilador 1, con 10k a 3V3. 2 pulsos por vuelta.
#   GP13 <- pin 3 (tacometro) del ventilador 2, con su propia 10k a 3V3.
#   Los dos ventiladores van en estrella: comparten +12 V, GND y PWM.
#   GP16 <> DQ del DS18B20 de fuera de la chimenea (1-Wire), con 4k7 a 3V3. VDD a 3V3, GND a GND.
#           Si no esta conectado, el programa sigue funcionando y temp sale "--".
#   GP10 <> DQ del DS18B20 de dentro de la chimenea, con su propia 4k7 a 3V3.
#   GP4/GP5 -> SDA/SCL de la pantalla OLED 0,96" SSD1306 (I2C, 0x3C), a 3V3.
#           Muestra modo, temperatura, velocidad y rpm. Sin pantalla, todo sigue igual.
#   LED de la placa: encendido mientras giran (en la Pico W va por el chip Wi-Fi, no por GP25).

import sys
import select
import time
import os
import struct
import binascii
from machine import Pin, PWM, I2C
import onewire
import ds18x20
import red
import actualiza

PIN_PWM = 15
PINES_TACO = (14, 13)       # ventilador 1, ventilador 2
FREQ_PWM = 25_000          # especificacion Intel para ventiladores de 4 pines
PULSOS_POR_VUELTA = 2
VEL_POR_DEFECTO = 50
PIN_SENSOR = 10             # dentro de la chimenea: es el que manda en el modo auto
PIN_FUERA = 16              # fuera de la chimenea; cuenta en "auto dif"
CADA_TEMP_MS = 2000         # una lectura cada 2 s
ESPERA_CONV_MS = 800        # el DS18B20 tarda 750 ms en convertir a 12 bits
BUSCAR_SENSOR_MS = 10_000   # si no hay sensor, vuelve a buscarlo cada 10 s
VEL_AUTO_MIN = 30           # velocidad al llegar al umbral
RANGO_AUTO = 10.0           # grados por encima del umbral para llegar al 100 %
HISTERESIS = 1.0            # se paran al bajar de umbral - 1 C
VEL_PICO = 80               # % maximo del programa de arranque
FIJA_VEL = 40               # % al acabar el arranque; se cambia con "fija N"
# programa de arranque: (segundo, %). Entre dos puntos la velocidad cambia poco a poco
ARRANQUE = ((0, 0), (30, VEL_PICO), (60, VEL_PICO), (90, None))    # None = vel_fija
FICHERO_CONFIG = "config.txt"   # "modo umbral diferencia fija"; modo 0 manual, 1 auto T, 2 auto dif
CADA_PANTALLA_MS = 1000     # refresco de la OLED
CADA_HIST_S = 60            # una medida por minuto
MAX_HIST = 1440             # 24 h
PAGINA_HIST = 60            # medidas por respuesta
AVISO_PARADO_MS = 5000      # rpm 0 con vel > 0 durante 5 s = ventilador parado

pwm = PWM(Pin(PIN_PWM), freq=FREQ_PWM, duty_u16=0)   # arranca parado
led = Pin("LED", Pin.OUT, value=0)

_pulsos = [0, 0]

def _cuenta1(_pin):
    _pulsos[0] += 1

def _cuenta2(_pin):
    _pulsos[1] += 1

# pull-up interno ademas del de 10k externo
tacos = [Pin(n, Pin.IN, Pin.PULL_UP) for n in PINES_TACO]
tacos[0].irq(trigger=Pin.IRQ_FALLING, handler=_cuenta1)
tacos[1].irq(trigger=Pin.IRQ_FALLING, handler=_cuenta2)

vel = 0
ultima_vel = VEL_POR_DEFECTO
rpm = [0, 0]
_t_rpm = time.ticks_ms()

modo_auto = False
umbral = 25.0
modo_dif = False            # automatico por diferencia entre dentro y fuera
dif_min = 3.0
vel_fija = FIJA_VEL
dif_activo = False          # True desde que la diferencia los arranca hasta que los para
arranque = False            # True mientras dura el programa de arranque
_t_arranque = 0


def cargar_config():
    global modo_auto, umbral, modo_dif, dif_min, vel_fija
    try:
        with open(FICHERO_CONFIG) as f:
            v = f.read().split()
        umbral = float(v[1])
        if len(v) > 2:
            dif_min = float(v[2])
        if len(v) > 3:
            vel_fija = int(v[3])
        modo_auto = v[0] == "1"
        modo_dif = v[0] == "2"
    except Exception:
        pass        # sin fichero: manual y umbral por defecto


def guardar_config():
    try:
        with open(FICHERO_CONFIG, "w") as f:
            f.write("%d %.1f %.1f %d" % (2 if modo_dif else 1 if modo_auto else 0, umbral, dif_min, vel_fija))
    except Exception:
        pass

temp = None                 # grados C dentro, o None si no hay lectura valida
temp_fuera = None           # lo mismo, fuera de la chimenea


def poner_vel(n):
    global vel, ultima_vel, _t_vel
    n = max(0, min(100, int(n)))
    if vel == 0 and n > 0:
        _t_vel = time.ticks_ms()    # arranque: dar tiempo antes de avisar de parado
    vel = n
    if n > 0:
        ultima_vel = n
    pwm.duty_u16(n * 65535 // 100)
    led.value(1 if n > 0 else 0)


def actualizar_rpm():
    """Recalcula las rpm cada segundo a partir de los pulsos contados."""
    global _t_rpm
    ahora = time.ticks_ms()
    dt = time.ticks_diff(ahora, _t_rpm)
    if dt >= 1000:
        for i in (0, 1):
            n = _pulsos[i]
            _pulsos[i] = 0
            rpm[i] = n * 60_000 // (PULSOS_POR_VUELTA * dt)
        _t_rpm = ahora


class Sonda:
    """Un DS18B20 en su propio pin. Se lee sin bloquear: pide la conversion y,
    800 ms despues, recoge el resultado."""

    def __init__(self, pin):
        self.bus = ds18x20.DS18X20(onewire.OneWire(Pin(pin)))
        self.sondas = []
        self.temp = None
        self.convirtiendo = False
        self.fallos = 0             # lecturas fallidas seguidas
        self.t_temp = time.ticks_ms()
        self.t_buscar = time.ticks_add(time.ticks_ms(), -BUSCAR_SENSOR_MS)

    def actualizar(self):
        ahora = time.ticks_ms()
        try:
            if not self.sondas:
                self.temp = None
                if time.ticks_diff(ahora, self.t_buscar) >= BUSCAR_SENSOR_MS:
                    self.t_buscar = ahora
                    self.sondas = self.bus.scan()
                return self.temp
            if not self.convirtiendo:
                if time.ticks_diff(ahora, self.t_temp) >= CADA_TEMP_MS:
                    self.bus.convert_temp()
                    self.convirtiendo = True
                    self.t_temp = ahora
            elif time.ticks_diff(ahora, self.t_temp) >= ESPERA_CONV_MS:
                self.convirtiendo = False
                b = self.bus.read_scratch(self.sondas[0])   # comprueba el CRC
                if not any(b):
                    # todo ceros pasa el CRC: es el bus sin pull-up, no una medida
                    raise OSError("bus 1-Wire sin respuesta")
                t = b[1] << 8 | b[0]
                if t & 0x8000:
                    t -= 0x10000
                t /= 16
                # 85.0 es el valor de arranque del DS18B20, no una medida real
                if t != 85.0:
                    self.temp = t
                self.fallos = 0
        except Exception:
            # un fallo suelto (ruido, CRC) no borra la ultima lectura;
            # 3 seguidos = sensor desconectado, se vuelve a buscar
            self.convirtiendo = False
            self.fallos += 1
            if self.fallos >= 3:
                self.fallos = 0
                self.sondas = []
                self.temp = None
        return self.temp


    def diagnostico(self):
        """Identificacion, si le llegan los 3,3 V por el cable rojo y lectura en bruto."""
        try:
            roms = self.bus.scan()
            if not roms:
                return "no-detectado"
            ow = self.bus.ow
            ow.reset()
            ow.writebyte(0xCC)
            ow.writebyte(0xB4)          # un sensor sin alimentacion propia contesta 0
            alim = ow.readbit()
            return "%s,rojo=%s,bruto=%s" % (
                "+".join([binascii.hexlify(r).decode() for r in roms]),
                "ok" if alim else "sin-3V3",
                binascii.hexlify(self.bus.read_scratch(roms[0])).decode())
        except Exception as e:
            return "error:%s" % e


sonda = Sonda(PIN_SENSOR)
sonda_fuera = Sonda(PIN_FUERA)


def actualizar_temp():
    global temp, temp_fuera
    temp = sonda.actualizar()
    temp_fuera = sonda_fuera.actualizar()


def vel_arranque(ms):
    """Velocidad que toca a los ms milisegundos del encendido."""
    for (s0, v0), (s1, v1) in zip(ARRANQUE, ARRANQUE[1:]):
        if v1 is None:
            v1 = vel_fija
        if ms < s1 * 1000:
            return v0 + (v1 - v0) * (ms - s0 * 1000) // ((s1 - s0) * 1000)
    return vel_fija


def quedan_arranque():
    """Segundos que faltan para acabar el programa de arranque."""
    return max(0, ARRANQUE[-1][0] - time.ticks_diff(time.ticks_ms(), _t_arranque) // 1000)


def empezar_arranque():
    global arranque, _t_arranque
    arranque = True
    _t_arranque = time.ticks_ms()


def programa_arranque():
    """Sigue las rampas de ARRANQUE y al final se queda en vel_fija."""
    global arranque
    if not arranque:
        return
    t = time.ticks_diff(time.ticks_ms(), _t_arranque)
    n = vel_arranque(t)
    if n != vel:
        poner_vel(n)
    if t >= ARRANQUE[-1][0] * 1000:
        arranque = False


def txt_cabecera():
    if arranque:
        quedan = quedan_arranque()
        return "%s %d:%02d" % ("MAXIMO" if vel == VEL_PICO else "INICIO", quedan // 60, quedan % 60)
    if modo_dif:
        return "AUTO dif%.1f" % dif_min
    if modo_auto:
        return "AUTO %.1fC" % umbral
    return "FIJO" if vel == vel_fija else "MANUAL"


def regular_dif():
    """Arranca si dentro y fuera se llevan mas de dif_min y para cuando baja 1 C de ahi."""
    global dif_activo
    if arranque or temp is None or temp_fuera is None:
        return
    d = abs(temp - temp_fuera)
    if not dif_activo and d > dif_min:
        dif_activo = True
        empezar_arranque()
    elif dif_activo and d <= dif_min - HISTERESIS:
        dif_activo = False
        poner_vel(0)


def regular():
    """Modos automaticos: fijan la velocidad segun la temperatura."""
    if modo_dif:
        regular_dif()
        return
    if not modo_auto or temp is None:
        return
    if temp >= umbral:
        n = VEL_AUTO_MIN + (temp - umbral) * (100 - VEL_AUTO_MIN) / RANGO_AUTO
        n = int(min(100, n))
    elif temp <= umbral - HISTERESIS:
        n = 0
    else:
        return          # zona de histeresis: sin cambios
    if n != vel:
        poner_vel(n)


# ---- pantalla OLED ----
pantalla = None
pantalla_on = True
_t_pant = time.ticks_ms()
_t_buscar_pant = _t_pant
_t_vel = time.ticks_ms()        # cuando se cambio la velocidad por ultima vez
_desde_cero = [None, None]      # desde cuando marca 0 rpm cada ventilador


def lineas_i2c():
    """Nivel de SDA y SCL: la pantalla las mantiene a 1 si tiene corriente. Buscarla con
    una linea a 0 bloquearia el bucle varios segundos."""
    pines = [Pin(n, Pin.IN, Pin.PULL_DOWN) for n in (4, 5)]
    time.sleep_ms(1)
    return [p.value() for p in pines]


def iniciar_pantalla():
    global pantalla, _t_buscar_pant
    _t_buscar_pant = time.ticks_ms()
    try:
        from oled import OLED
        if lineas_i2c() != [1, 1]:
            return
        i2c = I2C(0, sda=Pin(4), scl=Pin(5), freq=400_000)
        if 0x3C in i2c.scan():
            p = OLED(i2c)
            p.contraste(80)             # menos brillo, la OLED dura mas
            pantalla = p
    except Exception:
        pantalla = None


def diag_pantalla():
    """Por que no se ve: nivel de cada linea y direcciones, tambien con SDA y SCL cruzados."""
    if pantalla is not None:
        return "detectada"
    n = lineas_i2c()
    txt = "no-detectada sda=%d scl=%d" % (n[0], n[1])
    if n == [1, 1]:
        from machine import SoftI2C
        for nombre, sda, scl in (("normal", 4, 5), ("cruzados", 5, 4)):
            b = SoftI2C(sda=Pin(sda), scl=Pin(scl), freq=100_000, timeout=1000)
            txt += " %s=%s" % (nombre, "+".join([hex(x) for x in b.scan()]) or "nada")
    return txt


def texto_grande(txt, x, y, k=2):
    """Texto de 8x8 ampliado k veces."""
    import framebuf
    w = 8 * len(txt)
    b = bytearray(w)
    fb = framebuf.FrameBuffer(b, w, 8, framebuf.MONO_VLSB)
    fb.text(txt, 0, 0, 1)
    for i in range(w):
        col = b[i]
        for j in range(8):
            if col >> j & 1:
                pantalla.fill_rect(x + i * k, y + j * k, k, k, 1)


def ventilador_parado(i):
    """True si con velocidad pedida lleva mas de 5 s a 0 rpm."""
    ahora = time.ticks_ms()
    if vel < 10 or time.ticks_diff(ahora, _t_vel) < AVISO_PARADO_MS or rpm[i] > 0:
        _desde_cero[i] = None
        return False
    if _desde_cero[i] is None:
        _desde_cero[i] = ahora
    return time.ticks_diff(ahora, _desde_cero[i]) >= AVISO_PARADO_MS


def txt_oled(t):
    """Como mucho 4 letras, para que quepan dos temperaturas."""
    if t is None:
        return "--.-"
    return "%.1f" % t if -9.9 <= t < 99.9 else "%d" % t


def actualizar_pantalla():
    global _t_pant, pantalla
    ahora = time.ticks_ms()
    if pantalla is None and pantalla_on and time.ticks_diff(ahora, _t_buscar_pant) >= BUSCAR_SENSOR_MS:
        iniciar_pantalla()      # se puede enchufar en marcha o volver tras un mal contacto
    if pantalla is None or not pantalla_on:
        return
    if time.ticks_diff(ahora, _t_pant) < CADA_PANTALLA_MS:
        return
    _t_pant = ahora
    try:
        p = pantalla
        p.fill(0)
        p.text(txt_cabecera(), 0, 0, 1)
        p.text("%3d%%" % vel, 96, 0, 1)
        p.hline(0, 10, 128, 1)
        if temp_fuera is None:
            t = txt_oled(temp)
            texto_grande(t, 0, 15, 3)
            p.text("C", 8 * 3 * len(t) + 4, 15, 1)
        else:
            p.text("DENTRO", 0, 14, 1)
            p.text("FUERA", 66, 14, 1)
            texto_grande(txt_oled(temp), 0, 25, 2)
            texto_grande(txt_oled(temp_fuera), 64, 25, 2)
        for i in (0, 1):
            y = 44 + i * 10
            if ventilador_parado(i):
                p.text("V%d  PARADO!" % (i + 1), 0, y, 1)
            else:
                p.text("V%d %5d rpm" % (i + 1, rpm[i]), 0, y, 1)
        p.show()
    except Exception:
        pantalla = None     # se ha desconectado: seguir sin ella


def txt_modo():
    if arranque:
        return "arranque(%d%% %ds)%s" % (vel, quedan_arranque(), "+auto-dif(%.1f)" % dif_min if modo_dif else "")
    if modo_dif:
        return "auto-dif(%.1f)" % dif_min
    return ("auto(%.1f)" % umbral) if modo_auto else "manual"


def txt_temp(t):
    return "--" if t is None else "%.1f" % t


_captura = None             # lista mientras se atiende una orden que llega por Wi-Fi


def responder(txt):
    if _captura is None:
        sys.stdout.write(txt + "\n")
    else:
        _captura.append(txt)


def ejecutar_red(linea):
    """Atiende una orden llegada por Wi-Fi y devuelve la respuesta."""
    global _captura
    if linea.startswith("sube "):
        try:
            return actualiza.sube(linea.split()[1:])
        except Exception as e:
            return "ERR " + str(e)
    _captura = []
    try:
        atender(linea)
        return _captura[0] if _captura else "ERR orden vacia"
    except Exception as e:
        return "ERR " + str(e)
    finally:
        _captura = None


# ---- historico en memoria: las ultimas 24 h ----
# La Pico no sabe la hora: guarda segundos desde el encendido y el PC pone la fecha.
FMT_HIST = "<IhBHHh"        # segundos, dentro x10, vel, rpm1, rpm2, fuera x10
TAM_HIST = struct.calcsize(FMT_HIST)
SIN_TEMP = -32768
ARRANQUE_ID = binascii.hexlify(os.urandom(4)).decode()   # distinto en cada encendido
_hist = bytearray(TAM_HIST * MAX_HIST)
_n_hist = 0                 # medidas guardadas desde el encendido
_seg = 0                    # segundos encendida (ticks_ms da la vuelta a los 12 dias)
_t_seg = time.ticks_ms()
_prox_hist = CADA_HIST_S


def actualizar_hist():
    global _n_hist, _seg, _t_seg, _prox_hist
    d = time.ticks_diff(time.ticks_ms(), _t_seg) // 1000
    if d <= 0:
        return
    _seg += d
    _t_seg = time.ticks_add(_t_seg, d * 1000)
    if _seg >= _prox_hist:
        _prox_hist = _seg + CADA_HIST_S
        t, f = [SIN_TEMP if x is None else round(x * 10) for x in (temp, temp_fuera)]
        struct.pack_into(FMT_HIST, _hist, (_n_hist % MAX_HIST) * TAM_HIST,
                         _seg, t, vel, min(rpm[0], 65535), min(rpm[1], 65535), f)
        _n_hist += 1


def txt_hist(desde, con_fuera):
    """OK hist <arranque> <segundos ahora> <total> n,seg,temp,vel,rpm1,rpm2;...
    hist2 anade ",fuera"; hist se queda como estaba para los PC sin actualizar."""
    desde = max(desde, _n_hist - MAX_HIST, 0)
    filas = []
    for n in range(desde, min(_n_hist, desde + PAGINA_HIST)):
        s, t, v, r1, r2, f = struct.unpack_from(FMT_HIST, _hist, (n % MAX_HIST) * TAM_HIST)
        fila = "%d,%d,%s,%d,%d,%d" % (n, s, "" if t == SIN_TEMP else "%.1f" % (t / 10), v, r1, r2)
        if con_fuera:
            fila += "," + ("" if f == SIN_TEMP else "%.1f" % (f / 10))
        filas.append(fila)
    return "OK hist %s %d %d %s" % (ARRANQUE_ID, _seg, _n_hist, ";".join(filas))


def pasar_a_manual():
    global modo_auto, modo_dif, dif_activo
    if modo_auto or modo_dif:
        modo_auto = modo_dif = dif_activo = False
        guardar_config()


def poner_auto_dif(args):
    global modo_auto, modo_dif, dif_min, dif_activo, arranque
    if args:
        try:
            d = float(args[0])
        except ValueError:
            responder("ERR auto dif necesita los grados de diferencia, p. ej. auto dif 3")
            return
        if not 1.5 <= d <= 80:
            responder("ERR diferencia fuera de 1.5..80")
            return
        dif_min = d
    if not modo_dif:            # si ya estaba, solo cambia la diferencia
        modo_auto = dif_activo = arranque = False
        modo_dif = True
        poner_vel(0)
    guardar_config()
    regular()
    responder("OK modo=%s temp=%s fuera=%s vel=%d" % (txt_modo(), txt_temp(temp), txt_temp(temp_fuera), vel))


def atender(linea):
    global modo_auto, modo_dif, dif_activo, umbral, pantalla_on, arranque, vel_fija
    partes = linea.strip().lower().replace(",", ".").split()
    if not partes:
        return
    cmd, args = partes[0], partes[1:]
    if cmd == "auto" and args[:1] == ["dif"] and len(args) <= 2:
        poner_auto_dif(args[1:])
        return
    if cmd in ("vel", "v", "on", "off", "auto"):
        arranque = False        # una orden a mano manda sobre el programa de arranque
    if cmd in ("vel", "v", "on", "off"):
        pasar_a_manual()
    if cmd in ("vel", "v") and len(args) == 1:
        try:
            poner_vel(args[0])
            responder("OK vel=%d" % vel)
        except ValueError:
            responder("ERR vel necesita un numero 0..100")
    elif cmd == "on":
        poner_vel(ultima_vel)
        responder("OK vel=%d" % vel)
    elif cmd == "off":
        poner_vel(0)
        responder("OK vel=0")
    elif cmd == "fija" and len(args) <= 1:
        if args:
            try:
                n = int(args[0])
            except ValueError:
                n = 0
            if not 10 <= n <= 80:
                responder("ERR fija necesita un numero 10..80")
                return
            vel_fija = n
            guardar_config()
            if dif_activo and not arranque:
                poner_vel(n)
        responder("OK fija=%d vel=%d" % (vel_fija, vel))
    elif cmd == "rpm":
        responder("OK rpm1=%d rpm2=%d" % (rpm[0], rpm[1]))
    elif cmd == "temp":
        responder("OK temp=%s fuera=%s" % (txt_temp(temp), txt_temp(temp_fuera)))
    elif cmd == "sondas":
        responder("OK dentro=%s fuera=%s" % (sonda.diagnostico(), sonda_fuera.diagnostico()))
    elif cmd == "auto" and len(args) <= 1:
        if args and args[0] == "off":
            pasar_a_manual()
            responder("OK modo=manual vel=%d" % vel)
            return
        if args:
            try:
                t = float(args[0])
            except ValueError:
                responder("ERR auto necesita una temperatura, p. ej. auto 25")
                return
            if not -20 <= t <= 120:
                responder("ERR umbral fuera de -20..120")
                return
            umbral = t
        modo_auto = True
        modo_dif = dif_activo = False
        guardar_config()
        regular()
        responder("OK modo=%s temp=%s vel=%d" % (txt_modo(), txt_temp(temp), vel))
    elif cmd == "pantalla" and len(args) == 1 and args[0] in ("on", "off"):
        pantalla_on = args[0] == "on"
        if pantalla is not None:
            try:
                pantalla.encendida(pantalla_on)
            except Exception:
                pass
        responder("OK pantalla=%s%s" % (args[0], "" if pantalla else " (no detectada)"))
    elif cmd == "pantalla" and not args:
        responder("OK pantalla=" + diag_pantalla())
    elif cmd == "red":
        responder("OK " + red.estado())
    elif cmd == "prog":
        responder(actualiza.prog(args, _captura is not None))
    elif cmd in ("hist", "hist2") and len(args) <= 1:
        try:
            responder(txt_hist(int(args[0]) if args else 0, cmd == "hist2"))
        except ValueError:
            responder("ERR hist necesita un numero")
    elif cmd == "wifi" and len(args) == 3:
        if _captura is not None:
            responder("ERR wifi solo por USB")
            return
        try:                    # en hexadecimal: admite espacios, mayusculas y acentos
            red.configurar(*[binascii.unhexlify(a if a != "-" else "").decode() for a in args])
            responder("OK wifi guardado")
        except Exception:
            responder("ERR no se ha podido guardar el wifi")
    elif cmd == "manual":
        pasar_a_manual()
        responder("OK modo=manual vel=%d" % vel)
    elif cmd == "estado":
        responder("OK modo=%s vel=%d rpm1=%d rpm2=%d temp=%s fuera=%s uptime=%ds"
                  % (txt_modo(), vel, rpm[0], rpm[1], txt_temp(temp), txt_temp(temp_fuera), _seg))
    elif cmd in ("?", "ayuda", "help"):
        responder("OK ordenes: vel N | on | off | rpm | temp | sondas | auto dif N | fija N | auto T | auto | manual | pantalla on/off | red | prog on/off | hist N | estado")
    else:
        responder("ERR orden desconocida: " + linea.strip())


def bucle():
    poll = select.poll()
    poll.register(sys.stdin, select.POLLIN)
    buf = ""
    while True:
        actualizar_rpm()
        actualizar_temp()
        programa_arranque()
        regular()
        actualizar_pantalla()
        actualizar_hist()
        red.atender(ejecutar_red)
        actualiza.atender()
        if poll.poll(50):
            c = sys.stdin.read(1)
            if c in ("\n", "\r"):
                if buf:
                    atender(buf)
                buf = ""
            elif len(buf) < 400:
                buf += c


poner_vel(0)
cargar_config()
modo_auto = False           # "auto T" no se reanuda solo; "auto dif" si
iniciar_pantalla()
if not modo_dif:
    empezar_arranque()      # sube poco a poco desde 0, ver ARRANQUE
red.iniciar()               # despues de los ventiladores: el Wi-Fi tarda un poco
bucle()
