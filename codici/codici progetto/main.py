from machine import Pin, PWM, I2C, ADC, reset
from attuatori import *
from sensori import *


def reset_handler():
    reset()