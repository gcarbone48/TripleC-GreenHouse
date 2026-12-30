from machine import Pin, PWM, I2C, ADC
from attuatori import *
from sensori import *


def reset_handler():
    machine.reset()