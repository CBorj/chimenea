"""Carga en la Pico el programa de la carpeta pico/.

    python subir.py          por Wi-Fi: comprueba que arranca y, si no, la Pico vuelve
                             sola a la version anterior
    python subir.py --usb    por cable (la primera vez, para rescatarla o si cambia main.py)

Al cargar, la Pico se reinicia: los ventiladores repiten el arranque suave y se pierden
las medidas que aun no haya recogido historico.py.
"""
import hashlib
import subprocess
import sys
import time
from pathlib import Path

from conexion import SinConexion, buscar_puerto, por_wifi

PICO = Path(__file__).resolve().parent.parent / "pico"
FICHEROS = ("chimenea.py", "red.py", "oled.py", "actualiza.py")
TROZO = 512


def pedir(orden):
    resp = por_wifi(orden)
    if not resp.startswith("OK"):
        raise SinConexion(resp)
    return resp


def subir_wifi(carpeta):
    for f in FICHEROS:                  # un error de sintaxis se ve ya aqui
        compile((carpeta / f).read_bytes(), f, "exec")
    copia = pedir("sube ini").split("copia=")[1]
    for f in FICHEROS:
        datos = (carpeta / f).read_bytes()
        for i in range(0, len(datos), TROZO):
            pedir("sube dat %s %d %s" % (f, i, datos[i:i + TROZO].hex()))
        pedir("sube fin %s %s" % (f, hashlib.sha256(datos).hexdigest()))
        print("  %s: %d bytes" % (f, len(datos)))
    print(pedir("sube aplica"))
    fin = time.time() + 75              # la Pico espera la confirmacion 90 s
    time.sleep(6)
    while time.time() < fin:
        try:
            estado = por_wifi("prog", espera=3)
            if "copia=%s " % copia in estado:
                pedir("estado")
                print(pedir("prog confirma"))
                return
            if "prueba=no" in estado:
                break
        except SinConexion:
            pass
        time.sleep(2)
    raise SinConexion("el programa nuevo no ha respondido; la Pico vuelve sola al anterior (hasta 2 minutos)")


def subir_usb(carpeta):
    puerto = buscar_puerto()
    if not puerto:
        raise SinConexion("no encuentro la Pico por USB")

    def mp(*args, obligatorio=True):
        r = subprocess.run([sys.executable, "-m", "mpremote", "connect", puerto, *args],
                           capture_output=True, text=True)
        if r.returncode and obligatorio:
            raise SinConexion(r.stderr.strip() or r.stdout.strip())

    mp("mkdir", ":a", obligatorio=False)            # puede existir ya
    mp("cp", *[str(carpeta / f) for f in FICHEROS], ":a/")
    mp("cp", str(carpeta / "main.py"), ":main.py")
    mp("exec", "import os\nfor f in ('activa.txt','prueba.txt'):\n if f in os.listdir('/'): os.remove(f)")
    mp("reset")
    print("OK cargado por USB")


if __name__ == "__main__":
    try:
        (subir_usb if "--usb" in sys.argv else subir_wifi)(PICO)
    except (SinConexion, SyntaxError) as e:
        sys.exit("ERR %s" % e)
