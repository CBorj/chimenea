# Cambio de programa por Wi-Fi (ver main.py para las dos copias y la vuelta atras).
#
#   prog              -> si esta activado, que copia corre y si esta a prueba
#   prog off          -> desactiva la programacion por Wi-Fi (por Wi-Fi o USB)
#   prog on           -> la activa; solo por USB
#   prog confirma     -> da por buena la copia que esta a prueba
#   sube ini | dat <fichero> <posicion> <hex> | fin <fichero> <sha256> | aplica
#                        los usa pc/subir.py; solo por Wi-Fi y si esta activado

import binascii
import hashlib
import os
import time

NOMBRES = ("chimenea.py", "red.py", "oled.py", "actualiza.py")
FICHERO_OFF = "prog_off.txt"        # si existe, desactivada

_listos = set()
_t_reinicio = None


def _existe(f):
    try:
        os.stat(f)
        return True
    except OSError:
        return False


def _leer(f):
    try:
        with open(f) as h:
            return h.read().split()
    except OSError:
        return []


def _escribir(f, txt):
    with open(f + ".tmp", "w") as h:
        h.write(txt)
    os.rename(f + ".tmp", f)            # cambio de una vez: un apagon no lo deja a medias


def _ranuras():
    """(la que corre, la libre)"""
    p = _leer("prueba.txt")
    r = p[0] if p else (_leer("activa.txt") or ["a"])[0]
    return r, "b" if r == "a" else "a"


def prog(args, por_red):
    if args == ["off"]:
        _escribir(FICHERO_OFF, "1")
    elif args == ["on"]:
        if por_red:
            return "ERR prog on solo por USB"
        if _existe(FICHERO_OFF):
            os.remove(FICHERO_OFF)
    elif args == ["confirma"]:
        p = _leer("prueba.txt")
        if p:
            _escribir("activa.txt", p[0])
            os.remove("prueba.txt")
    elif args:
        return "ERR prog on | off | confirma"
    return "OK prog=%s copia=%s prueba=%s" % (
        "off" if _existe(FICHERO_OFF) else "on", _ranuras()[0],
        "si" if _existe("prueba.txt") else "no")


def sube(args):
    global _t_reinicio
    if _existe(FICHERO_OFF):
        return "ERR programacion por Wi-Fi desactivada"
    if _existe("prueba.txt"):
        return "ERR hay una copia a prueba sin confirmar"
    libre = _ranuras()[1]
    que = args[0] if args else ""
    if que == "ini":
        _listos.clear()
        if not _existe(libre):
            os.mkdir(libre)
        for f in os.listdir(libre):
            os.remove(libre + "/" + f)
        return "OK copia=" + libre
    if que in ("dat", "fin") and (len(args) < 3 or args[1] not in NOMBRES):
        return "ERR fichero no admitido"
    if que == "dat" and len(args) == 4:
        f = libre + "/" + args[1]
        _listos.discard(args[1])
        tam = os.stat(f)[6] if _existe(f) else 0
        if int(args[2]) != tam:
            return "ERR posicion, hay %d" % tam
        with open(f, "ab") as h:
            h.write(binascii.unhexlify(args[3]))
        return "OK"
    if que == "fin":
        h = hashlib.sha256()
        with open(libre + "/" + args[1], "rb") as f:
            while True:
                b = f.read(512)
                if not b:
                    break
                h.update(b)
        if binascii.hexlify(h.digest()).decode() != args[2]:
            return "ERR el fichero ha llegado mal"
        _listos.add(args[1])
        return "OK"
    if que == "aplica":
        if len(_listos) != len(NOMBRES):
            return "ERR faltan ficheros"
        _escribir("prueba.txt", libre + " 0")
        _t_reinicio = time.ticks_ms()
        return "OK reiniciando con la copia " + libre
    return "ERR sube ini | dat | fin | aplica"


def atender():
    """Reinicia 1 s despues de 'aplica', cuando la respuesta ya ha salido."""
    if _t_reinicio is not None and time.ticks_diff(time.ticks_ms(), _t_reinicio) > 1000:
        import machine
        machine.reset()
