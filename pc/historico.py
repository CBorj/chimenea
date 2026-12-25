"""Recoge de la Pico las medidas que falten y las anade al historico de este PC.

Hace una pasada y termina; el Programador de tareas lo lanza cada 5 minutos.
La Pico mide cada minuto y recuerda 24 h, asi que los huecos se rellenan solos
mientras ella siga encendida.

Escribe datos/temperaturas-AAAA-MM.csv (separado por ; y con coma decimal, para Excel).
temperatura es la de dentro de la chimenea y temperatura_fuera, la de fuera.
Las columnas arranque y n identifican cada medida y evitan repetirlas.
Usa el Wi-Fi; con --usb, el cable.
"""
import sys
from datetime import datetime, timedelta
from pathlib import Path

from conexion import SinConexion, por_usb, por_wifi

DATOS = Path(__file__).resolve().parent.parent / "datos"
CABECERA = "fecha;temperatura;velocidad;rpm1;rpm2;arranque;n;temperatura_fuera\n"


def ultima_guardada():
    """(arranque, n) de la ultima medida del historico, o (None, -1)."""
    for f in sorted(DATOS.glob("temperaturas-*.csv"), reverse=True):
        campos = f.read_text(encoding="utf-8").rstrip().split("\n")[-1].split(";")
        if len(campos) >= 7 and campos[6].isdigit():
            return campos[5], int(campos[6])
    return None, -1


def poner_al_dia(f):
    """Un fichero de antes del segundo sensor: le anade la columna, vacia."""
    lineas = f.read_text(encoding="utf-8").splitlines()
    if lineas and not lineas[0].endswith(";n"):
        return
    tmp = f.with_suffix(".tmp")
    with open(tmp, "w", encoding="utf-8", newline="") as out:
        out.write(CABECERA + "".join(x + ";\n" for x in lineas[1:]))
    tmp.replace(f)


def recoger(pedir):
    arranque, n = ultima_guardada()
    desde, nuevas = n + 1, 0
    while True:
        resp = pedir("hist2 %d" % desde)
        ahora = datetime.now()
        if not resp.startswith("OK hist "):
            raise SinConexion(resp)
        partes = resp.split(" ")
        id_pico, seg, total = partes[2], int(partes[3]), int(partes[4])
        if id_pico != arranque:         # la Pico se ha reiniciado: empezar por el principio
            arranque = id_pico
            if desde:
                desde = 0
                continue
        filas = [f.split(",") for f in partes[5].split(";")] if len(partes) > 5 and partes[5] else []
        if not filas:
            return nuevas
        por_mes = {}
        for num, s, t, vel, r1, r2, fuera in filas:
            fecha = ahora - timedelta(seconds=seg - int(s))
            por_mes.setdefault(fecha.strftime("%Y-%m"), []).append(";".join(
                (fecha.strftime("%Y-%m-%d %H:%M:%S"), t.replace(".", ","), vel, r1, r2, arranque, num, fuera.replace(".", ","))))
        DATOS.mkdir(exist_ok=True)
        for mes in sorted(por_mes):
            f = DATOS / ("temperaturas-%s.csv" % mes)
            nuevo = not f.exists()
            if not nuevo:
                poner_al_dia(f)
            with open(f, "a", encoding="utf-8", newline="") as out:
                out.write((CABECERA if nuevo else "") + "\n".join(por_mes[mes]) + "\n")
        nuevas += len(filas)
        desde = int(filas[-1][0]) + 1
        if desde >= total:
            return nuevas


def main():
    try:
        nuevas = recoger(por_usb if "--usb" in sys.argv else por_wifi)
    except SinConexion as e:
        sys.exit("ERR %s" % e)
    except PermissionError as e:        # abierto en Excel: se recogera en la proxima pasada
        sys.exit("ERR fichero en uso: %s" % e.filename)
    print("OK %d medidas nuevas" % nuevas)


if __name__ == "__main__":
    main()
