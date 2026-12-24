# Wi-Fi y ordenes por red para la Pico W. Sin Wi-Fi (o en una Pico normal) no hace nada
# y los ventiladores siguen igual.
#
# Protocolo (TCP, puerto 8266, una orden por conexion):
#   Pico -> PC:  CHIMENEA <reto>
#   PC -> Pico:  <firma> <orden>      firma = HMAC-SHA256(clave, "<reto> <orden>") en hex
#   Pico -> PC:  OK ... | ERR ...     y se cierra
# La clave nunca viaja por la red y cada reto vale para una sola orden.
#
# red.json (solo en la Pico, lo escribe pc/configurar.py por USB): ssid, password, clave.

import binascii
import hashlib
import json
import os
import socket
import time

PUERTO = 8266
NOMBRE = "chimenea"             # -> chimenea.local
FICHERO = "red.json"
REINTENTO_MS = 30_000           # si no hay Wi-Fi, vuelve a intentarlo cada 30 s
PLAZO_CLIENTE_MS = 3000         # quien se conecte tiene 3 s para mandar la orden
MAX_ORDEN = 1500                # cabe un trozo de programa

_cfg = {}
_wlan = None
_srv = None
_cli = None
_buf = b""
_reto = ""
_t_cli = 0
_t_con = 0


def hmac_hex(clave, texto):
    k = clave.encode()
    if len(k) > 64:
        k = hashlib.sha256(k).digest()
    k = k + b"\0" * (64 - len(k))
    h = hashlib.sha256(bytes([b ^ 0x36 for b in k]))
    h.update(texto.encode())
    h2 = hashlib.sha256(bytes([b ^ 0x5C for b in k]))
    h2.update(h.digest())
    return binascii.hexlify(h2.digest()).decode()


def _iguales(a, b):
    if len(a) != len(b):
        return False
    d = 0
    for x, y in zip(a.encode(), b.encode()):
        d |= x ^ y
    return d == 0


def iniciar():
    global _cfg, _wlan
    try:
        with open(FICHERO) as f:
            _cfg = json.load(f)
    except (OSError, ValueError):
        _cfg = {}
    if not (_cfg.get("ssid") and _cfg.get("clave")):
        return
    try:
        import network
        network.country("ES")
        network.hostname(NOMBRE)
        _wlan = network.WLAN(network.STA_IF)
        _wlan.active(True)
        _wlan.config(pm=0xA11140)       # sin ahorro de energia: responde antes
        _conectar()
    except Exception:
        _wlan = None


def _conectar():
    global _t_con
    _t_con = time.ticks_ms()
    try:
        _wlan.disconnect()
        _wlan.connect(_cfg["ssid"], _cfg.get("password") or None)
    except Exception:
        pass


def configurar(ssid, password, clave):
    with open(FICHERO, "w") as f:
        json.dump({"ssid": ssid, "password": password, "clave": clave}, f)
    _cerrar_servidor()
    iniciar()


def estado():
    if _wlan is None:
        return "red=sin-configurar"
    if not _wlan.isconnected():
        return "red=desconectada codigo=%d" % _wlan.status()
    return "red=conectada ip=%s rssi=%d" % (_wlan.ifconfig()[0], _wlan.status("rssi"))


def _cerrar_cliente():
    global _cli
    if _cli is not None:
        try:
            _cli.close()
        except Exception:
            pass
        _cli = None


def _cerrar_servidor():
    global _srv
    _cerrar_cliente()
    if _srv is not None:
        try:
            _srv.close()
        except Exception:
            pass
        _srv = None


def _abrir_servidor():
    global _srv
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        s.bind(socket.getaddrinfo("0.0.0.0", PUERTO)[0][-1])
        s.listen(2)
        s.setblocking(False)
        _srv = s
    except Exception:
        s.close()


def atender(ejecutar):
    """Se llama en cada vuelta del bucle; no espera a nadie."""
    global _cli, _buf, _reto, _t_cli
    if _wlan is None:
        return
    if not _wlan.isconnected():
        if _srv is not None:
            _cerrar_servidor()
        if time.ticks_diff(time.ticks_ms(), _t_con) >= REINTENTO_MS:
            _conectar()
        return
    if _srv is None:
        _abrir_servidor()
        return
    if _cli is None:
        try:
            _cli = _srv.accept()[0]
        except OSError:
            return
        _buf = b""
        _t_cli = time.ticks_ms()
        _reto = binascii.hexlify(os.urandom(16)).decode()
        try:
            _cli.settimeout(1)
            _cli.sendall(("CHIMENEA %s\n" % _reto).encode())
            _cli.setblocking(False)
        except OSError:
            _cerrar_cliente()
        return
    try:
        b = _cli.recv(1500)
        if not b:
            _cerrar_cliente()
            return
        _buf += b
    except OSError:
        pass                            # todavia no ha llegado nada
    if b"\n" in _buf:
        try:
            firma, orden = _buf.split(b"\n")[0].decode().strip().split(" ", 1)
            valida = _iguales(firma, hmac_hex(_cfg["clave"], _reto + " " + orden))
        except Exception:
            valida = False
        resp = ejecutar(orden) if valida else "ERR clave incorrecta"
        try:
            _cli.settimeout(2)
            _cli.sendall((resp + "\n").encode())
        except OSError:
            pass
        _cerrar_cliente()
    elif len(_buf) > MAX_ORDEN or time.ticks_diff(time.ticks_ms(), _t_cli) > PLAZO_CLIENTE_MS:
        _cerrar_cliente()
