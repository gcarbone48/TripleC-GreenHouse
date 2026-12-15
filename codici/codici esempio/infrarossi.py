from machine import Pin
import time

def callback(pin):
    print("Cambio stato:", pin.value())

sensore = Pin(14, Pin.IN)
sensore.irq(trigger=Pin.IRQ_FALLING | Pin.IRQ_RISING, handler=callback)

while True:
    time.sleep(1)
    
    