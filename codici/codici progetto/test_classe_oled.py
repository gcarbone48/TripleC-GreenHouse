from machine import Pin, PWM, I2C
import time
from time import sleep
import ssd1306
import framebuf

class OLED():
    def __init__(self, width=128, height=64, scl_pin=22, sda_pin=21, i2c_id=0):
        # risoluzione del display
        self.width = width
        self.height = height

        # inizializzo l'interfaccia i2c
        # i2c_id = 0 -> bus I2C numero 0, i2c_id = 1 -> bus I2C numero 1
        self.i2c = I2C(i2c_id, scl=Pin(scl_pin), sda=Pin(sda_pin))
        self.display = ssd1306.SSD1306_I2C(self.width, self.height, self.i2c)

        self.clear()

    def clear(self, aggiorna=True):
        # pulisce tutto lo schermo (nero)
        self.display.fill(0)
        if aggiorna:
            self.display.show()

    def show(self):
        # manda al display quello che hai disegnato
        self.display.show()

    def invert(self, stato=True):
        # inverte i colori dello schermo (True = invertito)
        self.display.invert(1 if stato else 0)

    def contrast(self, valore):
        # luminosita' da 0 a 255
        self.display.contrast(valore)

    def power(self, acceso=True):
        # accende o spegne il display
        if acceso:
            self.display.poweron()
        else:
            self.display.poweroff()


    def text(self, testo, x=0, y=0, colore=1, aggiorna=True):
        # scrive il testo a partire da (x, y). Supporta "\n" per andare a capo.
        # il font integrato e' 8x8 pixel, quindi ogni riga e' alta 10 pixel
        righe = str(testo).split("\n")
        for i, riga in enumerate(righe):
            self.display.text(riga, x, y + i * 10, colore)
        if aggiorna:
            self.display.show()

    def text_centrato(self, testo, y=None, colore=1, aggiorna=True):
        # centra il testo in orizzontale. Se y e' None lo centra anche in verticale
        righe = str(testo).split("\n")
        altezza_blocco = len(righe) * 10 - 2
        if y is None:
            y = (self.height - altezza_blocco) // 2
        for i, riga in enumerate(righe):
            x = (self.width - len(riga) * 8) // 2
            self.display.text(riga, x, y + i * 10, colore)
        if aggiorna:
            self.display.show()


    def image(self, bitmap, w, h, x=0, y=0, invertita=False, aggiorna=True):
        # disegna un bitmap MONO_HLSB (8 pixel per byte) di dimensioni w x h
        # se invertita=True scambia pixel accesi e spenti
        dati = bitmap
        if invertita:
            dati = bytearray(b ^ 0xFF for b in bitmap)
        fb = framebuf.FrameBuffer(dati, w, h, framebuf.MONO_HLSB)
        self.display.blit(fb, x, y)
        if aggiorna:
            self.display.show()

    def image_centrata(self, bitmap, w, h, invertita=False, aggiorna=True):
        # disegna il bitmap al centro dello schermo
        x = (self.width - w) // 2
        y = (self.height - h) // 2
        self.image(bitmap, w, h, x, y, invertita, aggiorna)


    def rect(self, x, y, w, h, colore=1, aggiorna=True):
        # rettangolo vuoto
        self.display.rect(x, y, w, h, colore)
        if aggiorna:
            self.display.show()

    def fill_rect(self, x, y, w, h, colore=1, aggiorna=True):
        # rettangolo pieno
        self.display.fill_rect(x, y, w, h, colore)
        if aggiorna:
            self.display.show()

    def line(self, x1, y1, x2, y2, colore=1, aggiorna=True):
        self.display.line(x1, y1, x2, y2, colore)
        if aggiorna:
            self.display.show()


LOGO = bytearray([
    # ... il tuo bitmap 64x64 ...
])

oled = OLED()                                   # 128x64, SCL=22, SDA=21, bus 0

# immagine centrata
oled.image_centrata(LOGO, 64, 64)
time.sleep_ms(2000)

# logo a sinistra + scritta a destra, mostrando tutto con un solo show()
oled.clear(aggiorna=False)
oled.image(LOGO, 64, 64, 0, 0, aggiorna=False)
oled.text("Triple\nC", 70, 24, aggiorna=False)
oled.show()
time.sleep_ms(2000)

# il tuo esempio della batteria
while True:
    for p in (25, 50, 75, 100):
        oled.clear(aggiorna=False)
        oled.barra(10, 10, 107, 43, p, aggiorna=False)
        oled.text("{}%".format(p), 11, 56, aggiorna=False)
        oled.show()
        time.sleep_ms(1000)