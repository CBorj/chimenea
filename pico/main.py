# Control de los ventiladores de la chimenea - Raspberry Pi Pico (MicroPython)
#
# Ordenes por el puerto serie USB (una por linea):
#   vel N    -> velocidad 0..100 %   (por debajo de 5 % el P14 Pro se para)
#   on       -> vuelve a la ultima velocidad distinta de 0 (o 50 %)
#   off      -> para los ventiladores
#   rpm      -> rpm medidas en el ventilador 1
#   estado   -> velocidad, rpm y uptime
#   ?        -> ayuda
# Cada respuesta es una linea que empieza por "OK " o "ERR ".
#
# Hardware (ver ../esquema.html):
#   GP15 -> etapa de 2 transistores NO inversora -> pin 4 (PWM) del ventilador.
#           Si la Pico no tiene corriente, la etapa deja el PWM a 0 % = ventiladores parados.
#   GP14 <- pin 3 (tacometro) con 10k a 3V3. 2 pulsos por vuelta.
#   GP25 -  LED de la placa: encendido mientras giran.

import sys
import select
import time
from machine import Pin, PWM

PIN_PWM = 15
PIN_TACO = 14
FREQ_PWM = 25_000          # especificacion Intel para ventiladores de 4 pines
PULSOS_POR_VUELTA = 2
VEL_POR_DEFECTO = 50

pwm = PWM(Pin(PIN_PWM), freq=FREQ_PWM, duty_u16=0)   # arranca parado
led = Pin(25, Pin.OUT, value=0)

_pulsos = 0
def _cuenta(_pin):
    global _pulsos
    _pulsos += 1

taco = Pin(PIN_TACO, Pin.IN, Pin.PULL_UP)   # pull-up interno ademas del de 10k externo
taco.irq(trigger=Pin.IRQ_FALLING, handler=_cuenta)

vel = 0
ultima_vel = VEL_POR_DEFECTO
rpm = 0
_t_rpm = time.ticks_ms()


def poner_vel(n):
    global vel, ultima_vel
    n = max(0, min(100, int(n)))
    vel = n
    if n > 0:
        ultima_vel = n
    pwm.duty_u16(n * 65535 // 100)
    led.value(1 if n > 0 else 0)


def actualizar_rpm():
    """Recalcula las rpm cada segundo a partir de los pulsos contados."""
    global _pulsos, rpm, _t_rpm
    ahora = time.ticks_ms()
    dt = time.ticks_diff(ahora, _t_rpm)
    if dt >= 1000:
        n = _pulsos
        _pulsos = 0
        _t_rpm = ahora
        rpm = n * 60_000 // (PULSOS_POR_VUELTA * dt)


def responder(txt):
    sys.stdout.write(txt + "\n")


def atender(linea):
    partes = linea.strip().lower().split()
    if not partes:
        return
    cmd, args = partes[0], partes[1:]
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
    elif cmd == "rpm":
        responder("OK rpm=%d" % rpm)
    elif cmd == "estado":
        responder("OK vel=%d rpm=%d uptime=%ds" % (vel, rpm, time.ticks_ms() // 1000))
    elif cmd in ("?", "ayuda", "help"):
        responder("OK ordenes: vel N | on | off | rpm | estado")
    else:
        responder("ERR orden desconocida: " + linea.strip())


def bucle():
    poll = select.poll()
    poll.register(sys.stdin, select.POLLIN)
    buf = ""
    while True:
        actualizar_rpm()
        if poll.poll(50):
            c = sys.stdin.read(1)
            if c in ("\n", "\r"):
                if buf:
                    atender(buf)
                buf = ""
            elif len(buf) < 64:
                buf += c


poner_vel(0)
bucle()
