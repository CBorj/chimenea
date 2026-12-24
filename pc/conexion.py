"""Habla con la Pico de la chimenea, por Wi-Fi o por USB.

Por Wi-Fi solo hace falta Python (nada que instalar) y el fichero .chimenea.json
en la carpeta del usuario, con la clave. Lo crea configurar.py.
"""
import hashlib
import hmac
import json
import socket
import time
from pathlib import Path

VID_RASPBERRY = 0x2E8A
PUERTO = 8266
FICHERO = Path.home() / ".chimenea.json"


class SinConexion(Exception):
    pass


def leer_config():
    try:
        return json.loads(FICHERO.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def guardar_config(cfg):
    FICHERO.write_text(json.dumps(cfg), encoding="utf-8")


def _orden_tcp(ip, clave, orden, espera):
    with socket.create_connection((ip, PUERTO), timeout=espera) as s:
        with s.makefile("rb") as f:
            saludo = f.readline().decode().split()
            if len(saludo) != 2 or saludo[0] != "CHIMENEA":
                raise SinConexion("%s no es la Pico de la chimenea" % ip)
            firma = hmac.new(clave.encode(), ("%s %s" % (saludo[1], orden)).encode(), hashlib.sha256)
            s.sendall(("%s %s\n" % (firma.hexdigest(), orden)).encode())
            resp = f.readline().decode().strip()
    if not resp:
        raise SinConexion("la Pico ha cortado sin responder")
    return resp


def por_wifi(orden, espera=5):
    cfg = leer_config()
    if not cfg.get("clave"):
        raise SinConexion("falta %s con la clave (lo crea configurar.py)" % FICHERO)
    orden = " ".join(orden.split())
    fallos = []
    # primero la ultima IP que funciono; si el router la ha cambiado, por nombre
    for destino in (cfg.get("ip"), "chimenea.local"):
        if not destino:
            continue
        try:
            ip = socket.gethostbyname(destino)
            resp = _orden_tcp(ip, cfg["clave"], orden, espera)
        except (OSError, SinConexion) as e:
            fallos.append("%s: %s" % (destino, e))
            continue
        if ip != cfg.get("ip"):
            cfg["ip"] = ip
            guardar_config(cfg)
        return resp
    raise SinConexion("la Pico no responde por Wi-Fi (%s)" % "; ".join(fallos))


def buscar_puerto():
    try:
        from serial.tools import list_ports
    except ImportError:
        return None
    for p in list_ports.comports():
        if p.vid == VID_RASPBERRY:
            return p.device
    return None


def por_usb(orden, puerto=None, espera=3):
    puerto = puerto or buscar_puerto()
    if not puerto:
        raise SinConexion("no encuentro la Pico por USB")
    import serial
    try:
        with serial.Serial(puerto, 115200, timeout=0.3, write_timeout=2) as ser:
            ser.reset_input_buffer()
            ser.write((orden.strip() + "\n").encode())
            fin = time.time() + espera
            linea = b""
            while time.time() < fin:
                linea += ser.readline()
                if linea.endswith(b"\n"):
                    txt = linea.decode(errors="replace").strip()
                    if txt.startswith(("OK", "ERR")):
                        return txt
                    linea = b""
    except serial.SerialException as e:
        raise SinConexion("fallo del USB: %s" % e)
    raise SinConexion("la Pico no responde por USB")
