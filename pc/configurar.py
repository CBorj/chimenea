"""Pone el Wi-Fi en la Pico. Se lanza una vez, con la Pico enchufada por USB.

Pregunta el nombre de la red (de 2,4 GHz) y la contrasena, que no se ve al
escribirla y solo se guarda en la Pico. Crea ademas la clave con la que los PC
firman las ordenes, en .chimenea.json de la carpeta del usuario.
"""
import getpass
import secrets
import sys
import time

from conexion import SinConexion, guardar_config, leer_config, por_usb, por_wifi


def main():
    try:
        por_usb("estado")
    except SinConexion as e:
        sys.exit("No puedo hablar con la Pico: %s" % e)
    ssid = input("Nombre de la red Wi-Fi (2,4 GHz): ").strip()
    if not ssid:
        sys.exit("Sin nombre de red no hago nada.")
    password = getpass.getpass("Contrasena (no se ve al escribir): ")
    cfg = leer_config()
    cfg.setdefault("clave", secrets.token_hex(24))      # si ya habia, vale la misma
    campos = [c.encode().hex() or "-" for c in (ssid, password, cfg["clave"])]
    resp = por_usb("wifi " + " ".join(campos), espera=8)
    if not resp.startswith("OK"):
        sys.exit(resp)
    guardar_config(cfg)
    print("Guardado. Esperando a que se conecte...")
    fin = time.time() + 40
    while time.time() < fin:
        time.sleep(2)
        estado = por_usb("red")
        if "ip=" in estado:
            cfg["ip"] = estado.split("ip=")[1].split()[0]
            guardar_config(cfg)
            print(estado)
            print("Prueba por Wi-Fi:", por_wifi("estado"))
            return
    sys.exit("No se ha conectado (%s). Revisa nombre, contrasena y que la red sea de 2,4 GHz." % estado)


if __name__ == "__main__":
    try:
        main()
    except SinConexion as e:
        sys.exit("Fallo: %s" % e)
