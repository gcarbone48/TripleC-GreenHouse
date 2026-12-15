from machine import Pin
import time

#pin connesso a IN del relè
PIN_RELE = 32

# Impostiamo subito value=1 (HIGH) perché la maggior parte dei relè è Active-LOW (spento a 1)
rele = Pin(PIN_RELE, Pin.OUT, value=1)

print("Test relè/pompa avviato...")
time.sleep(1)

while True:
    print("start")
    rele.value(0)  # Scatta su NO (pompa ON)
    time.sleep(3)
    print("STOP")
    rele.value(1)
    time.sleep(3)
    
    