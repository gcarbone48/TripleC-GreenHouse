from machine import Pin
import dht
from time import sleep

sensor = dht.DHT22(Pin(4))

while True:
    sensor.measure()
    print("Temperatura: ", sensor.temperature())
    print("Umidità: ", sensor.humidity())
    sleep(1)
    <3
    