# Chimenea - control de ventiladores con Raspberry Pi Pico

## Estado (30/11/2026)

- Placa: **Raspberry Pi Pico (RP2040)**, probablemente sin Wi-Fi (pendiente de confirmar).
  Se ve en Windows en modo BOOTSEL como unidad `RPI-RP2`. Aun sin firmware.
- Ventiladores: **2 x ARCTIC P14 Pro PST** (140 mm, 12 V DC, 0,35 A cada uno,
  400-2500 rpm por PWM, 0 rpm por debajo del 5 % de PWM, conector 4 pines + toma PST
  para encadenarlos).
- Sensor de temperatura: **de momento no** (decidido 30/11/2026). El PC enciende, apaga y fija
  la velocidad. El sensor DS18B20 va en GP16 con su 4k7 a 3V3 (anadido el 07/12/2026).
- Firmware previsto: MicroPython.
- Uso (hasta el 24/12/2026): la Pico iba enchufada al USB del PC. Dos modos:
  manual desde el PC (por el puerto serie) y automatico segun la temperatura.
- La fuente de 12 V la consigue Borja (no se compra en la lista).
- El ventilador mas lejano queda a ~5 m de cable del controlador: tirada con cable de
  4 hilos de 0,5 mm2 (caida de tension despreciable a 0,7 A).

## Repositorio

Privado en GitHub: https://github.com/CBorj/chimenea (cuenta CBorj). En otro PC:

```powershell
gh repo clone CBorj/chimenea
python -m pip install --user mpremote
```

## Caja impresa en 3D (bocetos)

`caja/bocetos.html` (publicado: https://claude.ai/artifact/WaDRxh79TdHjhN1JdmQCj3), generado con
`python caja/generar_bocetos.py` a partir de `caja/plantilla.html`.

Version 2 (con pantalla OLED 1,3" SH1106 y sensor DS18B20 junto al ventilador):
1. **Consola inclinada** 110x80, 50 mm detras / 22 delante (la propuesta): pantalla en la rampa,
   micro-USB, jack 12 V de panel y conector GX16 de 6 pines en el lateral derecho.
2. Compacta 88x64x32 con la pantalla en la tapa.
3. Plana 120x26x72 con imanes al lateral del PC.

Cable de 5 m de 6 hilos por el GX16: 1 GND negro, 2 +12 V rojo, 3 taco amarillo (GP14),
4 PWM azul, 5 3,3 V sensor blanco, 6 datos sensor verde (GP16). OLED: SDA GP4, SCL GP5.
Pendiente: cambiar la cesta (cable de 6 hilos, DS18B20, OLED, GX16) y actualizar esquema y
firmware (modo automatico + pantalla).

### Modelo 3D (12/12/2026)

Va en la mesita de la tele: **caja recta de 130x100x48 con tapa plana** (se descarto la consola
inclinada). Cabe la protoboard de 400 puntos con la Pico y una placa de bornas, con hueco para
trabajar. Modelada por codigo con **build123d** (MCP `build123d-mcp`):
`caja/caja.py` lleva todas las medidas como variables al principio.

- Frente: pantalla OLED 0,96" SSD1306 en vertical, ventana de 25x14 con chaflan; por dentro,
  4 postes con pivotes que se remachan con el soldador (sin tornillos). Pines de la pantalla
  hacia arriba.
- Trasera: **sin conectores de panel** (no hay GX16). Cuatro pasacables de 7 mm con chaflan
  (fuente, sensor, ventilador 2 y ventilador 1, de derecha a izquierda mirando el frente) a 12 mm
  de altura. Por dentro, bajo cada agujero, un taco con tunel para una brida de hasta 3,6 mm: la
  brida ata el cable y el tiron no llega a las bornas.
- **Placa de bornas** (placa perforada 2x8 cm del kit RUNCCI, detras de la protoboard, en 4 postes
  con pivote para remachar): 7 bornas de 2 polos de 5,08 mm en el borde trasero, una por cada par
  de hilos. Fuente (+12, GND) | sensor (3,3 V, GND, datos, libre) | ventilador 2 (GND, +12, taco,
  PWM) | ventilador 1 (igual). Por debajo, pistas de +12 V y GND que unen fuente y ventiladores
  (sustituyen a los WAGO). Delante, tira de 7 pines hacia la protoboard: +12 V, GND, PWM, taco 1,
  taco 2, 3,3 V del sensor y datos del sensor.
- Lateral izquierdo (mirando la pantalla): hueco de 13x10 para el micro-USB de la Pico (la
  protoboard va pegada a esa pared, con guias en el suelo). Lateral derecho: ranuras de entrada
  de aire abajo. En `caja.py`, x=0 es el lateral derecho.
- Las columnas de los imanes cuelgan de las esquinas desde 16 mm de altura, con una rampa de
  45 grados por debajo: dejan libre la protoboard y se imprimen sin soportes.
- Tapa plana (`caja/caja_tapa.step/.stl`, ya boca abajo para imprimir): ranuras de salida de
  aire atras a la derecha y pestanas en los cuatro lados que la centran.
- Cierre con **imanes de neodimio 6x1** del surtido: 2 apilados en cada columna de la base y 1 en
  cada esquina de la tapa (cajeras de 6,3 mm). Pegar con cianoacrilato y vigilar la polaridad.
- **Para imprimir: `caja/caja_imprimir.3mf`**, base y tapa en una sola placa de la H2D (la tapa
  ya boca abajo), laminado con los perfiles de `Impresion3D/perfiles` (PLA generico, capa 0,2):
  **3 h 2 min y 110,8 g** en total. Por separado: base 2 h 17 min y 80,5 g; tapa 46 min y 30,5 g.
  Se abre en Bambu Studio y se manda a mano. Renders en `caja/render_*.png`.
- Cableado dentro de la caja, con la placa de bornas dibujada en grande: `montaje.html`.
- Despiece animado en 3D con el orden de montaje: `caja/despiece/index.html` (publicado:
  https://claude.ai/artifact/UuCHLj23DvALTqy5a2YqZZ). Las piezas van en `caja/despiece/piezas.json`
  (STL en base64, con formas simplificadas de los componentes). Todo (STEP, STL y piezas.json) se
  regenera con `uv run --no-project --python 3.12 --with build123d python caja/exportar.py`.
  Para ver el despiece en local hace falta un servidor:
  `python -m http.server --directory caja/despiece`.
- **Medir antes de imprimir** y cambiar la variable si no cuadra: imanes, OLED (agujeros 23,3x23,8),
  placa perforada y sus agujeros (`TB_*`), alto de las bornas, grosor de los cables (`PASA_D`),
  protoboard (83x55x8,5) y la altura real del USB de la Pico (`USB_Z`).

## Alimentacion (24/12/2026)

La Pico **ya no va enchufada al PC**: se alimenta de la fuente de 12 V con un modulo
USB (ZL051LUM, 12 V -> USB 5 V, sin ajuste) y un cable USB-A a micro-USB. Parece de carga rapida:
medir 5 V antes de enchufar la Pico y usar mejor un cable de solo carga. Nunca 12 V directos.
Para programar por USB, cambiar ese cable por el del PC. Dibujado en `protoboard.html`;
`montaje.html` y la caja aun no contemplan el modulo.

## Pico W: Wi-Fi, historico y control desde otro PC (24/12/2026)

La **Pico W** (RP2040, MicroPython v1.29.0 `RPI_PICO_W`) sustituye a la Pico sin Wi-Fi. Mismos
pines, mismo cableado, sensor y pantalla. Estado: programa cargado y probado por USB, **sin nada
conectado a los pines**; Wi-Fi puesto y probado el 24/12/2026: ordenes e historico
van por red (`chimenea.local`; IP 192.168.10.133, puede cambiar).

1. **Poner el Wi-Fi** (una vez, con la Pico por USB): `python pc\configurar.py`. Pide red
   (2,4 GHz) y contrasena; se guardan solo en la Pico (`red.json`). Crea la clave de las ordenes
   en `C:\Users\<usuario>\.chimenea.json`. Ninguno de los dos ficheros va al repositorio.
2. **Historico:** `python pc\historico.py` trae las medidas que falten y termina; pensado para el
   Programador de tareas cada 5 minutos (**tarea `Chimenea historico`**, creada el 24/12/2026
   en el PC de Borja; quitarla cuando el historico pase al otro PC). La Pico mide cada minuto y
   guarda 24 h en memoria (se pierden si se apaga). Salida: `datos/temperaturas-AAAA-MM.csv`
   (`temperatura` = dentro de la chimenea, `temperatura_fuera` = fuera, ultima columna).
3. **Otro PC de la misma red:** clonar el repositorio (o `git pull` si ya esta) y copiar a mano
   `C:\Users\<usuario>\.chimenea.json` de este PC a la carpeta del usuario de alli: lleva la
   clave, no esta en el repositorio y no hay que mandarlo por chat. Para dar ordenes solo hace
   falta Python 3: `python pc\ventiladores.py --wifi estado`. Para el historico alli, crear una
   tarea que lance `pc\historico.py` cada 5 minutos (la carpeta `datos/` tampoco se sube).

`ventiladores.py` usa el USB si la Pico esta enchufada y si no el Wi-Fi. Por red cada orden va
firmada (HMAC) con la clave, por TCP 8266; el protocolo esta explicado en `pico/red.py`. Si el
Wi-Fi se cae, los ventiladores siguen y la Pico reintenta cada 30 s.

### Dos sensores de temperatura (25/12/2026)

- **Dentro** de la chimenea: GP10 (i17), con su propia 4k7 a 3V3. Es el que manda en `auto T`.
- **Fuera** de la chimenea (no de la casa): GP16. Los dos cuentan en `auto dif`.
- Hasta el 25/12/2026 a las 17:00 el programa los tenia al reves: en `datos/` de ese dia, las columnas de
  dentro y fuera estan cambiadas hasta esa hora.
- `temp` da los dos; `sondas` da el diagnostico (identificador, si llega el rojo y lectura en bruto).
- `hist2` es `hist` con la temperatura de fuera. `hist` sigue igual para un PC sin actualizar.

### Cambiar el programa por Wi-Fi

`python pc\subir.py` manda por la red lo que haya en `pico/` (menos de 1 minuto) y reinicia la
Pico: los ventiladores repiten el arranque suave y se pierden las medidas sin recoger. El programa
nuevo arranca a prueba en una segunda copia (`/a` y `/b`); si falla, se cuelga o no responde por
Wi-Fi, la Pico vuelve sola a la anterior en unos 2 minutos. Probado con un fallo y un cuelgue.

- **Desactivar al terminar el montaje:** `python pc\ventiladores.py --wifi prog off`. Las ordenes
  y el historico siguen por Wi-Fi. Se mantiene aunque se apague.
- **Reactivar:** solo con el cable USB, `python pc\ventiladores.py --usb prog on`.
- `prog` a secas dice como esta. **Ahora esta activado** (24/12/2026).
- `pico/main.py` es solo el lanzador; el programa es `pico/chimenea.py`. El lanzador y el firmware
  se cambian solo por USB (`python pc\subir.py --usb`).

## Software

- Pico anterior: **Raspberry Pi Pico (RP2040, sin Wi-Fi)** con **MicroPython v1.29.0** (flasheada el
  30/11/2026). Sale en Windows como puerto serie USB (VID 2E8A, fue COM3).
- `pico/chimenea.py`: programa de la Pico. Obedece ordenes
  de una linea por el USB: `vel N` (0-100 %), `on`, `off`, `rpm` (rpm1 y rpm2), `temp` (grados C, `--` si no hay sensor), `auto dif N`, `fija N`, `auto T`, `auto`, `manual`, `red`, `prog`, `hist N`, `estado`, `?`.
- **Automatico por diferencia (`auto dif N`, desde el 25/12/2026 con N = 3):** cuando dentro y fuera
  se llevan mas de N grados (da igual cual sea mayor), hacen el programa de arranque y se quedan a la velocidad fija
  (40 %; `fija N` la cambia y se guarda); se paran cuando la
  diferencia baja a N - 1. Se guarda en la Pico y sigue asi tras un corte de luz. Si falla un
  sensor, la velocidad no cambia.
- **Programa de arranque** (tabla `ARRANQUE`): suben de 0 a 80 % en 30 s, siguen 30 s al 80 % y bajan
  en 30 s a la velocidad fija. Al encender la Pico solo se hace si no estaba en `auto dif`. En pantalla,
  `INICIO m:ss` o `MAXIMO m:ss`. Cualquier `vel`, `on`, `off` o `auto T` lo corta.
- Modo automatico (`auto T`): parados por debajo de T - 1 C; desde T arrancan al 30 % y suben
  hasta el 100 % a T + 10 C. El modo y el umbral se guardan en `config.txt` de la Pico y
  sobreviven a un reinicio. `vel`, `on` y `off` pasan a manual. Umbral inicial: 24,3 C
  (19,3 C de la habitacion + 5), fijado el 07/12/2026.
- Pantalla OLED 0,96" SSD1306 por I2C (SDA GP4, SCL GP5, 0x3C, a 3V3), conectada el 07/12/2026.
  Muestra modo, velocidad, temperatura en grande y rpm de cada ventilador ("PARADO!" si con
  velocidad pedida marca 0 rpm mas de 5 s). Controlador propio en `pico/oled.py` (sin descargas;
  para un SH1106 de 1,3" basta `offset=2`). Orden `pantalla on|off`.
  El LED de la placa se enciende mientras giran.
- `pc/ventiladores.py`: manda las ordenes desde el PC. Busca sola la Pico.

```powershell
python pc\ventiladores.py vel 60
python pc\ventiladores.py off
python pc\ventiladores.py estado
python pc\ventiladores.py          # modo interactivo
```

Subir cambios a la Pico por USB (por Wi-Fi, sin `--usb`):

```powershell
python pc\subir.py --usb
```

Requisitos en el PC: Python 3.11 y `python -m pip install --user mpremote` (trae pyserial).
Probado el 30/11/2026 sin ventiladores: todas las ordenes responden bien; rpm=0 porque aun no
hay nada conectado.

## Cesta de Amazon (30/11/2026, sin pagar, 78,74 EUR)

| ASIN | Producto | Precio |
|---|---|---|
| B0C1V82313 | ALLECIN kit 24 transistores (incluye 2N7000, BC547) | 11,99 |
| B08FD1XVL6 | BOJACK surtido resistencias 1/4 W | 12,99 |
| B0B18G3V5T | BOJACK protoboard 2x830 + 2x400 + cables | 13,99 |
| B09SKYRB3V | Gebildet 6 alargadores ventilador 4 pines PWM (para cortar) | 6,99 |
| B0CLNPSWYC | URCIANOW cable 4 hilos 0,5 mm2, 10 m | 22,79 |
| B07R8SZ8BT | FULARR 30 clemas DC hembra 5,5x2,1 con tornillo | 9,99 |

Fuera de la cesta: fuente 12 V (la pone Borja), sensor (pendiente), tira de pines si hace falta.
Configuracion: los dos ventiladores **en estrella** (decidido el 05/12/2026, antes iban encadenados
por PST): cada uno con su cable de 4 hilos desde la caja, porque van en lados opuestos de la
chimenea. Comparten +12 V, GND y PWM (misma velocidad); tacometro del 1 a GP14 y del 2 a GP13.
Los P14 Pro no invierten el giro: para cambiar el sentido del aire, darle la vuelta al ventilador.

## Lista de compra (referencia)

| Cosa | Para que | Buscar como |
|---|---|---|
| Fuente 12 V / 2 A (mejor 3 A), clavija 5,5 x 2,1 mm | Alimentar los ventiladores (2 x 0,35 A + arranque) | "fuente alimentacion 12V 2A 5.5x2.1" |
| Adaptador hembra DC 5,5 x 2,1 a bornas de tornillo | Sacar +12 V y GND de la fuente sin cortar el cable | "conector DC hembra 5.5x2.1 bornero" |
| Convertidor reductor 12 V -> 5 V (MP1584, Mini-360 o LM2596) | Alimentar la Pico desde la misma fuente, por VSYS | "convertidor step down mini 12V 5V" |
| Diodo Schottky 1N5819 | Entre el 5 V del reductor y VSYS, para poder enchufar tambien el USB sin conflicto | "1N5819" |
| Cable alargador ventilador PWM 4 pines (para cortarlo) o conector macho 4 pines fan header (Molex KK 2,54) | Conectar el primer ventilador a la placa sin cortar su cable | "alargador ventilador 4 pin PWM" |
| Transistores 2N7000 + BC547, resistencias 4k7 y 10k | Etapa PWM con arranque seguro (ver esquema) | kit de transistores |
| Resistencia 10 kOhm (x2) | Pull-up a 3,3 V de la senal de tacometro (rpm) y del sensor | kit de resistencias |
| Placa perforada / protoboard + cables dupont | Montar todo | "kit protoboard dupont" |
| Pines macho para la Pico (si no los trae soldados) | Pinchar la Pico | "tira pines 2.54" |
| Sensor DS18B20 sumergible con cable de silicona (hasta ~125 C) | Temperatura cerca de la chimenea | "DS18B20 sumergible cable silicona" |
| Alternativa si va pegado al metal caliente: termopar tipo K + MAX31855 | Mide cientos de grados | "MAX31855 termopar K" |

Reductor y diodo son **opcionales**: la Pico tambien puede alimentarse por su micro-USB
(del PC mientras se programa; de un cargador USB de movil cuando quede instalada). Los
ventiladores necesitan los 12 V de la fuente si o si. Solo hace falta unir el GND de la
fuente con un GND de la Pico.

Muchas tiendas venden kits con resistencias, diodos y transistores surtidos; con un kit
basico sobra.

## Esquema previsto

```
Fuente 12 V ──+── +12 V ─────────────► pin 2 de los dos ventiladores (cada uno con su cable)
              +── reductor 12->5 V ──►|── VSYS (pin 39) de la Pico   (1N5819)
              |
GND ──────────+── GND reductor ── GND Pico ── pin 1 ventilador (negro)
                     (masa COMUN obligatoria)

PWM:  GP15 ── 4k7 ── base BC547; emisor ── GND; colector ── puerta 2N7000
      puerta 2N7000 ── 10k ── +12 V   (arranque seguro)
      drenador 2N7000 ── pin 4 de los dos ventiladores; fuente 2N7000 ── GND
      Sin senal de la Pico (PC apagado, reinicio, desenchufada) el 2N7000 conduce, el PWM queda
      a 0 % y los P14 Pro se paran. Con GP15 alto el BC547 apaga el 2N7000 y el ventilador ve el
      PWM. Logica NO invertida, PWM a 25 kHz.
      (Con un solo transistor, sin la Pico los ventiladores irian a tope: por eso se cambio.)
TACO: pin 3 ventilador 1 ── GP14 y pin 3 ventilador 2 ── GP13 (pin 17), cada uno con su 10 kOhm
      a 3V3 (pin 36). 2 pulsos por vuelta. Nunca unir los dos TACO.
DS18B20: rojo 3V3, negro GND, amarillo (datos) ── GP16, con 4,7-10 kOhm a 3V3.
```

Notas:
- En estrella los dos reciben el mismo PWM y cada uno manda su tacometro; la toma PST queda libre.
- Nunca meter los 12 V ni los 5 V en un GPIO: los pines de la Pico son de 3,3 V.
- Pines GP13/14/15/16 son una propuesta; se pueden cambiar en el codigo.
