from machine import ADC, Pin
import time


class AIR_QUALITY():

    def __init__(self, pin):
        self.adc = ADC(Pin(pin))
        self.adc.atten(ADC.ATTN_11DB)
        self.adc.width(ADC.WIDTH_12BIT)

    def read(self, campioni=20):
        if campioni < 1:
            raise ValueError("Serve almeno un campione")

        somma = 0
        for _ in range(campioni):
            somma += self.adc.read()
            time.sleep_ms(5)
        return somma // campioni


if __name__ == "__main__":
    sensore = AIR_QUALITY(34)

    print("Attesa iniziale di 10 secondi...")
    time.sleep(10)

    baseline = sensore.read(50)
    print("Valore di riferimento:", baseline)

    while True:
        valore = sensore.read()
        variazione = valore - baseline
        print("Valore:{}  Variazione:{:+d}".format(valore, variazione))
        time.sleep(0.5)
