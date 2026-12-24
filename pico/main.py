# Lanzador de la Pico de la chimenea. El programa de verdad es chimenea.py.
#
# Hay dos copias del programa, en las carpetas /a y /b. Una actualizacion por Wi-Fi se
# escribe en la que no se usa y se arranca UNA vez a prueba. Si el PC confirma que
# responde, pasa a ser la buena; si falla, se cuelga o nadie confirma en 90 s, la Pico
# se reinicia y vuelve sola a la anterior.
#
# Este fichero no se cambia por Wi-Fi, solo por USB (pc/subir.py --usb).
import os
import sys
import machine

PLAZO_PRUEBA_MS = 90_000


def _leer(f):
    try:
        with open(f) as h:
            return h.read().split()
    except OSError:
        return []


ranura = (_leer("activa.txt") or ["a"])[0]
prueba = _leer("prueba.txt")            # "b 0" = por estrenar, "b 1" = ya se intento
a_prueba = False
if len(prueba) == 2 and prueba[1] == "0":
    with open("prueba.txt", "w") as h:
        h.write(prueba[0] + " 1")
    ranura = prueba[0]
    a_prueba = True
elif prueba:
    os.remove("prueba.txt")             # no llego a confirmarse: se queda la anterior


def _vence(_t):
    if "prueba.txt" in os.listdir("/"):
        machine.reset()


if a_prueba:
    _plazo = machine.Timer(-1)
    _plazo.init(mode=machine.Timer.ONE_SHOT, period=PLAZO_PRUEBA_MS, callback=_vence)

sys.path.insert(0, "/" + ranura)
try:
    import chimenea                     # no vuelve: se queda en su bucle
except Exception:
    if a_prueba:
        machine.reset()
    raise
