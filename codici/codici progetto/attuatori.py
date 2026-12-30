from machine import Pin, PWM, I2C
import time
from time import sleep
import ssd1306
import framebuf

class WATER_PUMP():
    """Pompa comandata da relè, gestita a impulsi in modo NON bloccante.

    Va chiamato update() ad ogni giro del loop principale.
    """

    # Stati interni della macchina a stati (appartengono alla classe)
    IDLE = 0
    ON = 1
    PAUSA = 2

    def __init__(self, pin, active_low=True, impulsi=4, t_on=300, t_off=500, cooldown=60000):
        """
        pin        : numero GPIO collegato a IN del relè
        active_low : True se il relè si attiva con livello basso (0)
        impulsi    : numero di impulsi di default per ogni start()
        t_on       : durata di ogni impulso in ms
        t_off      : pausa tra un impulso e l'altro in ms
        cooldown   : tempo minimo in ms tra la fine di una sequenza e l'avvio
                     della successiva (sicurezza: evita erogazioni continue)
        """
        self._active_low = active_low
        self._livello_on = 0 if active_low else 1
        self._livello_off = 1 - self._livello_on
        # Parte subito spenta
        self._rele = Pin(pin, Pin.OUT, value=self._livello_off)

        self.impulsi = impulsi
        self.t_on = t_on
        self.t_off = t_off
        self.cooldown = cooldown

        self._t_fine = None  # istante di fine dell'ultima sequenza
        self._stato = Pompa.IDLE
        self._restanti = 0
        self._t_inizio = 0

    # ---------- comandi ----------
    def start(self, impulsi=None, t_on=None, t_off=None):
        """Avvia una sequenza di impulsi.

        Ignorato (restituisce False) se la sequenza è già in corso
        oppure se il cooldown dall'ultima sequenza non è ancora trascorso.
        """
        if not self.pronta:
            return False
        if impulsi is not None:
            self.impulsi = impulsi
        if t_on is not None:
            self.t_on = t_on
        if t_off is not None:
            self.t_off = t_off

        self._restanti = self.impulsi
        self._accendi()
        return True

    def stop(self):
        """Ferma subito la pompa e annulla la sequenza."""
        self._spegni()
        self._stato = Pompa.IDLE
        self._restanti = 0

    @property
    def busy(self):
        """True se la sequenza è in corso."""
        return self._stato != Pompa.IDLE

    @property
    def pronta(self):
        """True se può partire una nuova sequenza (non busy e cooldown trascorso)."""
        if self._stato != Pompa.IDLE:
            return False
        if self._t_fine is None:
            return True
        return time.ticks_diff(time.ticks_ms(), self._t_fine) >= self.cooldown

    @property
    def attiva(self):
        """True se il relè è in questo momento eccitato (pompa ON)."""
        return self._stato == Pompa.ON

    #metodo che implementa la macchina a stati della pompa
    def update(self):
        """Da chiamare di continuo nel loop. Non blocca mai."""
        if self._stato == Pompa.IDLE:
            return

        trascorso = time.ticks_diff(time.ticks_ms(), self._t_inizio)

        if self._stato == Pompa.ON:
            if trascorso >= self.t_on:
                self._spegni()
                self._restanti -= 1
                if self._restanti > 0:
                    self._stato = Pompa.PAUSA
                    self._t_inizio = time.ticks_ms()
                else:
                    self._stato = Pompa.IDLE  # sequenza finita
                    self._t_fine = time.ticks_ms()

        elif self._stato == Pompa.PAUSA:
            if trascorso >= self.t_off:
                self._accendi()

    # metodi interni di utilità
    def _accendi(self):
        self._rele.value(self._livello_on)
        self._stato = Pompa.ON
        self._t_inizio = time.ticks_ms()

    def _spegni(self):
        self._rele.value(self._livello_off)

class DC_MOTOR():
    """DC motor with L293D driver. All methods are instantaneous."""

    FORWARD = 1
    REVERSE = -1

    def __init__(self, pin_in1, pin_in2, pin_en, freq=1000):
        self._in1 = Pin(pin_in1, Pin.OUT, value=0)
        self._in2 = Pin(pin_in2, Pin.OUT, value=0)
        self._en = PWM(Pin(pin_en), freq=freq)
        self._speed = 0
        self._direction = DC_MOTOR.FORWARD
        self._apply()

    def set_speed(self, speed):
        """Speed from 0 to 100 (%)."""
        self._speed = max(0, min(100, speed))
        self._apply()

    def set_direction(self, direction):
        """DC_MOTOR.FORWARD or DC_MOTOR.REVERSE."""
        self._direction = DC_MOTOR.FORWARD if direction >= 0 else DC_MOTOR.REVERSE
        self._apply()

    def stop(self):
        """Coast: the motor is disconnected and stops on its own."""
        self.set_speed(0)

    def brake(self):
        """Active braking: motor terminals are shorted."""
        self._in1.value(1)
        self._in2.value(1)
        self._duty(100)

    @property
    def speed(self):
        return self._speed

    @property
    def direction(self):
        return self._direction

    def _apply(self):
        self._in1.value(1 if self._direction == DC_MOTOR.FORWARD else 0)
        self._in2.value(1 if self._direction == DC_MOTOR.REVERSE else 0)
        self._duty(self._speed)

    def _duty(self, percent):
        self._en.duty(int(percent * 1023 / 100))

class SERVO():

    def __init__(self, pin):
        self.pwm = PWM(Pin(pin), freq=50)
        self.posizione = 0
        self.set_angle(0)

    def set_angle(self, angle): 
        angle = max(0, min(180, angle))
        
        duty = int(26 + (angle / 180) * (128 - 26))
        self.pwm.duty(duty)
    
class BUZZER():
    """
    classe che modella un buzzer passivo. Il costruttore prende in ingresso un pin,
    che viene inizializzato come pwm e usato per controllare il buzzer. è presente
    il metodo play, che riproduce una melodia passata in ingresso, con duty cycle duty
    e attesa wait tra le note. è stato aggiunto il metodo start che consente di "inizializzare"
    il buzzer all'esecuzione di una nota. Questo metodo è fondamentale per la funzione
    gestisci_buzzer. Infine c'è il metodo stop che spegne il buzzer
    L'unico attributo della classe è il pin pwm
    """
    def __init__(self, sig_pin):
        self.pwm = PWM(Pin(sig_pin, Pin.OUT))
        self.pwm.duty(0)  # Inizialmente spento
        
    def play(self, melodies, wait, duty):
        for note in melodies:
            if note == 0:
                self.pwm.duty(0) # Pausa
            else:
                self.pwm.freq(note)
                self.pwm.duty(duty) 
            sleep_ms(wait) # Durata della nota
        self.stop() # Ferma il suono alla fine
    
    def start(self, freq, duty=512):
        if freq == 0:
            self.pwm.duty(0)
        else:
            self.pwm.freq(freq)
            self.pwm.duty(duty)
        
    def stop(self):
        self.pwm.duty(0)  # Spegne il suono
        
class RGB():
    def __init__(self, pin_r, pin_g, pin_b, freq=1000, common_anode=True):
        self.common_anode = common_anode
        self.r = PWM(Pin(pin_r), freq=freq)
        self.g = PWM(Pin(pin_g), freq=freq)
        self.b = PWM(Pin(pin_b), freq=freq)
        self.off()

    def _to_duty(self, val):
        if val < 0:
            val = 0
        elif val > 255:
            val = 255
        if self.common_anode:
            val = 255 - val
        return val * 1023 // 255

    def set_colore(self, r, g, b):
        self.r.duty(self._to_duty(r))
        self.g.duty(self._to_duty(g))
        self.b.duty(self._to_duty(b))

    def off(self):
        self.set_colore(0, 0, 0)

    def deinit(self):
        self.r.deinit()
        self.g.deinit()
        self.b.deinit()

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
