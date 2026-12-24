"""Manda ordenes a la Pico de la chimenea, por USB o por Wi-Fi.

Uso:
    python ventiladores.py vel 60
    python ventiladores.py off
    python ventiladores.py estado
    python ventiladores.py            (sin argumentos: modo interactivo)

Si la Pico esta enchufada a este PC usa el USB; si no, el Wi-Fi.
Para forzarlo: --wifi, --usb o --puerto COM3 delante de la orden.
Por Wi-Fi basta con este fichero, conexion.py y .chimenea.json (ver README).
Sale con codigo 1 si la Pico no responde o contesta ERR.
"""
import sys

from conexion import SinConexion, buscar_puerto, por_usb, por_wifi


def main():
    args = sys.argv[1:]
    via, puerto = None, None
    if args and args[0] in ("--wifi", "--usb"):
        via, args = args[0][2:], args[1:]
    elif len(args) >= 2 and args[0] == "--puerto":
        via, puerto, args = "usb", args[1], args[2:]
    if via is None:
        puerto = buscar_puerto()
        via = "usb" if puerto else "wifi"

    def enviar(orden):
        try:
            return por_wifi(orden) if via == "wifi" else por_usb(orden, puerto)
        except SinConexion as e:
            return "ERR %s" % e

    if args:
        resp = enviar(" ".join(args))
        print(resp)
        sys.exit(0 if resp.startswith("OK") else 1)
    print("Por %s. Ordenes: vel N | on | off | rpm | temp | auto T | manual | red | estado | salir" % via)
    while True:
        try:
            orden = input("> ")
        except (EOFError, KeyboardInterrupt):
            break
        if orden.strip().lower() in ("salir", "exit", "q"):
            break
        if orden.strip():
            print(enviar(orden))


if __name__ == "__main__":
    main()
