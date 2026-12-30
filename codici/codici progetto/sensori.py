from machine import ADC, Pin, Timer
import time
from time import ticks_us, ticks_diff, ticks_ms
from dht import DHT22
import struct

class AIR_QUALITY():

    def __init__(self, pin):
        self.adc = ADC(Pin(pin))
        self.adc.atten(ADC.ATTN_11DB)
        self.adc.width(ADC.WIDTH_12BIT)

    def read(self, campioni=20):
        return self.adc.read()
    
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
            
class SOIL_MOISTURE:
    def __init__(self, pin_a0=25, pin_d0=33, pin_vcc=None, dry_val=4095, wet_val=1500):
        self.adc = ADC(Pin(pin_a0))
        self.adc.atten(ADC.ATTN_11DB)      # Range 0 - 3.3V
        self.adc.width(ADC.WIDTH_12BIT)    # Risoluzione 0 - 4095
        
        self.d0 = Pin(pin_d0, Pin.IN) if pin_d0 is not None else None
        self.vcc = Pin(pin_vcc, Pin.OUT, value=0) if pin_vcc is not None else None
        
        self.dry_val = dry_val
        self.wet_val = wet_val

    def _power_on(self):
        if self.vcc is not None:
            self.vcc.value(1)

    def _power_off(self):
        if self.vcc is not None:
            self.vcc.value(0)

    def read_raw(self):
        """Legge il singolo valore analogico grezzo."""
        self._power_on()
        val = self.adc.read()
        self._power_off()
        return val

    def read_percentage(self):
        """Restituisce l'umidita' stimata in percentuale (0.0% - 100.0%)."""
        raw = self.read_raw()
        if self.dry_val == self.wet_val:
            return 0.0
        pct = (self.dry_val - raw) * 100.0 / (self.dry_val - self.wet_val)
        return round(max(0.0, min(100.0, pct)), 1)

    def is_wet(self):
        """Legge l'uscita digitale D0 (True = umido / sotto soglia trimmer)."""
        if self.d0 is None:
            return None
        self._power_on()
        stato = (self.d0.value() == 0)
        self._power_off()
        return stato

    def calibrate(self, dry_val, wet_val):
        """Aggiorna i valori di fondo scala dopo il test aria/acqua."""
        self.dry_val = dry_val
        self.wet_val = wet_val            


class POTENZIOMETRO:

    def __init__(self, pin, min_value=0, max_value=4095):

        if min_value >= max_value:
            raise Exception('Il valore minimo deve essere inferiore al massimo')

        self.adc = ADC(Pin(pin))
        self.adc.atten(ADC.ATTN_11DB)
        self.min_value = min_value
        self.max_value = max_value

    def read(self):
        return self.adc.read()

    def value(self):
              return self.min_value + ((self.max_value - self.min_value) * self.read() / 4095)
            
class BUTTON():
    def __init__(self, pin, debounce_time = 0, mode = 0):
        #se mode = 0, pulsante classico
        #mode > 0, pulsante in PULL_UP
        #mode < 0, pulsante in PULL_DOWN
        if mode == 0:
            self._btn = Pin(pin, Pin.IN)
        elif mode > 0:
            self._btn = Pin(pin, Pin.IN, Pin.PULL_UP)
        elif mode < 0:
            self._btn = Pin(pin, Pin.IN, Pin.PULL_DOWN)
        self._last_on = 0
        self._debounce_time = debounce_time
        
    def set_handler(self, handler_func, triggerAction = Pin.IRQ_RISING):
        self.btn.irq(trigger = triggerAction, handler = handler_func)
        
    def debounce(self):
        time_ms = time.ticks_ms() # Ottiene il tempo attuale in millisecondi.
        delay = time.ticks_diff(time_ms, self._last_on) # Calcola la differenza tra il tempo corrente e l'ultima attivazione.
        if (delay < self.debounce_time): # Se la differenza è inferiore a 200ms (tempo di debounce), ignora l'input.
            return False
    
        self._last_on = time_ms # Aggiorna `last_on` con il tempo corrente.
        return True
    
    
    @property
    def btn(self):
        return self._btn
    
    @property
    def last_on(self):
        return self._last_on
    
    @property
    def debounce_time(self):
        return self._debounce_time
    
    @debounce_time.setter
    def debounce_time(self, debounce_time):
        self._debounce_time = debounce_time
        


class TSL2561:
    ADDR = 0x39
    _CMD = 0x80
    _WORD = 0x20
    _REG_CONTROL = 0x00
    _REG_TIMING = 0x01
    _REG_ID = 0x0A
    _REG_DATA0 = 0x0C
    _REG_DATA1 = 0x0E

    # tempi di integrazione
    INT_13MS = 0
    INT_101MS = 1
    INT_402MS = 2

    # durata (ms) di un ciclo di misura, con un po' di margine
    _INT_MS = (20, 110, 410)

    def __init__(self, i2c, address=ADDR, gain=1, integration=INT_402MS):
        self.i2c = i2c
        self.addr = address
        self._gain = 1
        self._int = self.INT_402MS
        self._ready_at = 0
        self.power(True)
        self.set_timing(gain, integration)

    def _write(self, reg, val):
        self.i2c.writeto_mem(self.addr, self._CMD | reg, bytes([val]))

    def _read8(self, reg):
        return self.i2c.readfrom_mem(self.addr, self._CMD | reg, 1)[0]

    def _read16(self, reg):
        data = self.i2c.readfrom_mem(self.addr, self._CMD | self._WORD | reg, 2)
        return struct.unpack("<H", data)[0]

    def _restart_timer(self):
        # da questo istante serve un intero ciclo di integrazione
        self._ready_at = time.ticks_add(time.ticks_ms(), self._INT_MS[self._int])

    def power(self, on=True):
        self._write(self._REG_CONTROL, 0x03 if on else 0x00)
        if on:
            self._restart_timer()

    def chip_id(self):
        return self._read8(self._REG_ID)

    def set_timing(self, gain=1, integration=INT_402MS):
        """gain: 1 o 16; integration: INT_13MS, INT_101MS, INT_402MS"""
        self._gain = 16 if gain == 16 else 1
        self._int = integration
        self._write(self._REG_TIMING,
                    (0x10 if self._gain == 16 else 0x00) | integration)
        self._restart_timer()

    def ready(self):
        """True se la misura nei registri usa la configurazione attuale."""
        return time.ticks_diff(time.ticks_ms(), self._ready_at) >= 0

    def read_raw(self):
        """Ritorna (ch0, ch1): ch0 = visibile+IR, ch1 = IR. Non blocca."""
        return self._read16(self._REG_DATA0), self._read16(self._REG_DATA1)

    def lux(self):
        """Lux (int), oppure None se il dato non è pronto o il sensore è saturo."""
        if not self.ready():
            return None

        ch0, ch1 = self.read_raw()

        # soglia di saturazione per tempo di integrazione
        sat = (5047, 37177, 65535)[self._int]
        if ch0 >= sat or ch1 >= sat:
            return None  # sensore saturo: riduci gain o tempo

        if self._int == self.INT_13MS:
            scale = 0x7517
        elif self._int == self.INT_101MS:
            scale = 0x0FE7
        else:
            scale = 1 << 10
        if self._gain == 1:
            scale <<= 4

        c0 = (ch0 * scale) >> 10
        c1 = (ch1 * scale) >> 10

        ratio = 0
        if c0 != 0:
            ratio = (((c1 << 10) // c0) + 1) >> 1

        # coefficienti per package T/FN/CL
        if ratio <= 0x40:
            b, m = 0x01F2, 0x01BE
        elif ratio <= 0x80:
            b, m = 0x0214, 0x02D1
        elif ratio <= 0xC0:
            b, m = 0x023F, 0x037B
        elif ratio <= 0x100:
            b, m = 0x0270, 0x03FE
        elif ratio <= 0x138:
            b, m = 0x016F, 0x01FC
        elif ratio <= 0x19A:
            b, m = 0x00D2, 0x00FB
        elif ratio <= 0x29A:
            b, m = 0x0018, 0x0012
        else:
            b, m = 0, 0

        temp = c0 * b - c1 * m
        if temp < 0:
            temp = 0
        temp += 1 << 13
        return temp >> 14
