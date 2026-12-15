from machine import ADC, Pin
import time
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