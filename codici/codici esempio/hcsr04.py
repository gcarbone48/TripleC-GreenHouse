from machine import Pin, Timer
from time import ticks_us, ticks_diff, ticks_ms

class HCSR04:
    def __init__(self, trig, echo, intervallo_ms=60, timeout_ms=40, timer_id=0):
        self.trig = Pin(trig, Pin.OUT, value=0)
        self.echo = Pin(echo, Pin.IN)
        self.intervallo = intervallo_ms
        self.timeout = timeout_ms

        self._t_inizio = 0
        self._durata = None
        self._in_attesa = False
        self._t_trigger = ticks_ms()
        self.distanza = None

        self._timer = Timer(timer_id)

        self.echo.irq(trigger=Pin.IRQ_RISING | Pin.IRQ_FALLING, handler=self._on_echo)
        

    def _on_echo(self, pin):
        if pin.value():
            self._t_inizio = ticks_us()
        else:
            self._durata = ticks_diff(ticks_us(), self._t_inizio)

    def _fine_trigger(self, t):
        self.trig.value(0)

    def update(self):
        ora = ticks_ms()

        if self._in_attesa and self._durata is not None:
            self.distanza = self._durata * 0.0343 / 2
            self._durata = None
            self._in_attesa = False

        elif self._in_attesa and ticks_diff(ora, self._t_trigger) > self.timeout:
            self.distanza = None
            self._in_attesa = False

        if not self._in_attesa and ticks_diff(ora, self._t_trigger) >= self.intervallo:
            self._durata = None
            self.trig.value(1)
            # Spegne TRIG dopo 10 µs, senza bloccare
            self._timer.init(
                mode=Timer.ONE_SHOT,
                period=10,
                callback=self._fine_trigger
            )
            self._t_trigger = ora
            self._in_attesa = True

sensore = HCSR04(trig=5, echo=18)
led = Pin(2, Pin.OUT)

t_led = ticks_ms()
t_print = ticks_ms()

while True:
    # 1) Aggiorna il sensore (veloce, non blocca)
    sensore.update()
    # 2) Compito A: LED lampeggiante ogni 200 ms
    if ticks_diff(ticks_ms(), t_led) >= 200:
        led.value(not led.value())
        t_led = ticks_ms()
    # 3) Compito B: stampa ogni 500 ms
    if ticks_diff(ticks_ms(), t_print) >= 500:
        d = sensore.distanza
        if d is None:
            print("Fuori portata")
        else:
            print("Distanza: {:.1f} cm".format(d))
        t_print = ticks_ms()
    # 4) Compito C: allarme se l'oggetto è vicino
    d = sensore.distanza
    if d is not None and d < 10:
        pass  # qui puoi accendere un buzzer, un relè, ecc.