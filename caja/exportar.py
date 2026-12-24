"""Exporta la caja: STEP y STL de base y tapa en caja/, y despiece/piezas.json para el despiece 3D.

  uv run --no-project --python 3.12 --with build123d python caja/exportar.py
"""
import base64
import json
import os
import runpy
import tempfile

from build123d import export_step, export_stl

carpeta = os.path.dirname(os.path.abspath(__file__))
g = runpy.run_path(os.path.join(carpeta, "caja.py"))

for nombre, pieza in (("caja_base", g["base"]), ("caja_tapa", g["tapa_imprimir"])):
    export_step(pieza, os.path.join(carpeta, nombre + ".step"))
    export_stl(pieza, os.path.join(carpeta, nombre + ".stl"))

# Cada pieza del despiece como STL binario en base64 (lo lee despiece/index.html)
piezas = {}
with tempfile.TemporaryDirectory() as tmp:
    for nombre, pieza in g["DESPIECE"].items():
        ruta = os.path.join(tmp, nombre + ".stl")
        export_stl(pieza, ruta, tolerance=0.05, angular_tolerance=0.25, ascii_format=False)
        with open(ruta, "rb") as fh:
            piezas[nombre] = base64.b64encode(fh.read()).decode()
with open(os.path.join(carpeta, "despiece", "piezas.json"), "w") as fh:
    json.dump(piezas, fh, separators=(",", ":"))
print("Exportado a", carpeta)
