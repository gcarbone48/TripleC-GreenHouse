
from machine import Pin, PWM
from time import sleep

class SERVO:

    def __init__(self, pin):
        self.pwm = PWM(Pin(pin), freq=50)
        self.posizione = 0
        self.set_angle(0)

    def set_angle(self, angle): 
        angle = max(0, min(180, angle))
        
        duty = int(26 + (angle / 180) * (128 - 26))
        self.pwm.duty(duty)
    
