# Chimenea - control de ventiladores con Raspberry Pi Pico

## Estado (30/11/2026)

- Placa: **Raspberry Pi Pico (RP2040)**, probablemente sin Wi-Fi (pendiente de confirmar).
  Se ve en Windows en modo BOOTSEL como unidad `RPI-RP2`. Aun sin firmware.
- Ventiladores: **2 x ARCTIC P14 Pro PST** (140 mm, 12 V DC, 0,35 A cada uno,
  400-2500 rpm por PWM, 0 rpm por debajo del 5 % de PWM, conector 4 pines + toma PST
  para encadenarlos).
- Sensor de temperatura: **de momento no** (decidido 30/11/2026). El PC enciende, apaga y fija
  la velocidad. El hueco del sensor (GP16 + 4k7) queda reservado para mas adelante.
- Firmware previsto: MicroPython.
- Uso: la Pico va **siempre enchufada al USB del PC** (de ahi se alimenta). Dos modos:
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

## Software

- Pico: **Raspberry Pi Pico (RP2040, sin Wi-Fi)** con **MicroPython v1.29.0** (flasheada el
  30/11/2026). Sale en Windows como puerto serie USB (VID 2E8A, fue COM3).
- `pico/main.py`: programa de la Pico. Arranca con los ventiladores parados y obedece ordenes
  de una linea por el USB: `vel N` (0-100 %), `on`, `off`, `rpm`, `estado`, `?`.
  El LED de la placa se enciende mientras giran.
- `pc/ventiladores.py`: manda las ordenes desde el PC. Busca sola la Pico.

```powershell
python pc\ventiladores.py vel 60
python pc\ventiladores.py off
python pc\ventiladores.py estado
python pc\ventiladores.py          # modo interactivo
```

Subir cambios de `main.py` a la Pico:

```powershell
python -m mpremote connect auto cp pico\main.py :main.py + reset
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
Configuracion: los dos ventiladores encadenados por PST (misma velocidad); decidido asi.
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
Fuente 12 V ──+── +12 V ─────────────► pin 2 ventilador 1 (amarillo)
              |                         (ventilador 2 enchufado en la toma PST del 1)
              +── reductor 12->5 V ──►|── VSYS (pin 39) de la Pico   (1N5819)
              |
GND ──────────+── GND reductor ── GND Pico ── pin 1 ventilador (negro)
                     (masa COMUN obligatoria)

PWM:  GP15 ── 4k7 ── base BC547; emisor ── GND; colector ── puerta 2N7000
      puerta 2N7000 ── 10k ── +12 V   (arranque seguro)
      drenador 2N7000 ── pin 4 ventilador; fuente 2N7000 ── GND
      Sin senal de la Pico (PC apagado, reinicio, desenchufada) el 2N7000 conduce, el PWM queda
      a 0 % y los P14 Pro se paran. Con GP15 alto el BC547 apaga el 2N7000 y el ventilador ve el
      PWM. Logica NO invertida, PWM a 25 kHz.
      (Con un solo transistor, sin la Pico los ventiladores irian a tope: por eso se cambio.)
TACO: pin 3 ventilador (verde) ── GP14, con 10 kOhm a 3V3 (pin 36). 2 pulsos por vuelta.
DS18B20: rojo 3V3, negro GND, amarillo (datos) ── GP16, con 4,7-10 kOhm a 3V3.
```

Notas:
- Con PST ambos ventiladores reciben el mismo PWM; el tacometro que llega es el del primero.
- Nunca meter los 12 V ni los 5 V en un GPIO: los pines de la Pico son de 3,3 V.
- Pines GP14/15/16 son una propuesta; se pueden cambiar en el codigo.
