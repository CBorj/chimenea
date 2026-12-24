# Controlador minimo para pantallas OLED I2C de 128x64 (SSD1306 y SH1106).
#
# Escribe por paginas (8 filas de pixeles cada una), modo que entienden los dos
# chips. La unica diferencia practica es que el SH1106 tiene 132 columnas y la
# imagen empieza en la columna 2: para ese chip, offset=2.

import framebuf


class OLED(framebuf.FrameBuffer):
    def __init__(self, i2c, addr=0x3C, ancho=128, alto=64, offset=0):
        self.i2c = i2c
        self.addr = addr
        self.ancho = ancho
        self.alto = alto
        self.offset = offset
        self.buf = bytearray(ancho * alto // 8)
        super().__init__(self.buf, ancho, alto, framebuf.MONO_VLSB)
        for c in (
            0xAE,               # pantalla apagada mientras se configura
            0xD5, 0x80,         # reloj
            0xA8, alto - 1,     # numero de filas
            0xD3, 0x00,         # sin desplazamiento vertical
            0x40,               # primera fila = 0
            0x8D, 0x14,         # bomba de carga (SSD1306; el SH1106 la ignora)
            0x20, 0x02,         # modo por paginas
            0xA1,               # columnas de izquierda a derecha
            0xC8,               # filas de arriba a abajo
            0xDA, 0x12,         # cableado de filas para 128x64
            0x81, 0xCF,         # contraste
            0xD9, 0xF1,         # precarga
            0xDB, 0x40,         # VCOMH
            0xA4,               # mostrar lo que hay en memoria
            0xA6,               # normal (no invertida)
            0xAF,               # encender
        ):
            self._cmd(c)

    def _cmd(self, c):
        self.i2c.writeto(self.addr, bytes((0x80, c)))

    def contraste(self, n):
        self._cmd(0x81)
        self._cmd(max(0, min(255, n)))

    def encendida(self, si):
        self._cmd(0xAF if si else 0xAE)

    def show(self):
        col = self.offset
        for p in range(self.alto // 8):
            self._cmd(0xB0 + p)
            self._cmd(col & 0x0F)
            self._cmd(0x10 | (col >> 4))
            ini = p * self.ancho
            self.i2c.writeto(self.addr, b"\x40" + self.buf[ini:ini + self.ancho])
