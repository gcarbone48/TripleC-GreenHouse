from machine import Pin
import time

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
        
def handler(pin):
    if(button.debounce()):
        print("OK")
        
button = BUTTON(27, mode = 1)
button.set_handler(handler)