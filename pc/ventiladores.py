"""Manda ordenes a la Pico de la chimenea por USB.

Uso:
    python ventiladores.py vel 60
    python ventiladores.py off
    python ventiladores.py estado
    python ventiladores.py            (sin argumentos: modo interactivo)

Busca sola la Pico (USB VID 2E8A). Con --puerto COM3 se fuerza el puerto.
Necesita pyserial (viene con mpremote: python -m pip install --user mpremote).
"""
import sys
import time

import serial
from serial.tools import list_ports

VID_RASPBERRY = 0x2E8A


def buscar_puerto():
    for p in list_ports.comports():
        if p.vid == VID_RASPBERRY:
            return p.device
    sys.exit("No encuentro la Pico por USB. Esta enchufada?")


def enviar(ser, orden):
    ser.reset_input_buffer()
    ser.write((orden.strip() + "\n").encode())
    fin = time.time() + 2
    while time.time() < fin:
        linea = ser.readline().decode(errors="replace").strip()
        if linea.startswith(("OK", "ERR")):
            return linea
    return "ERR sin respuesta de la Pico"


def main():
    args = sys.argv[1:]
    puerto = None
    if len(args) >= 2 and args[0] == "--puerto":
        puerto, args = args[1], args[2:]
    puerto = puerto or buscar_puerto()

    # dsrdtr/rtscts apagados: abrir el puerto no reinicia la Pico
    with serial.Serial(puerto, 115200, timeout=0.3) as ser:
        if args:
            print(enviar(ser, " ".join(args)))
            return
        print("Pico en %s. Ordenes: vel N | on | off | rpm | estado | salir" % puerto)
        while True:
            try:
                orden = input("> ")
            except (EOFError, KeyboardInterrupt):
                break
            if orden.strip().lower() in ("salir", "exit", "q"):
                break
            if orden.strip():
                print(enviar(ser, orden))


if __name__ == "__main__":
    main()
