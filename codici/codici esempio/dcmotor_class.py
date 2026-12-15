from machine import Pin, PWM


class DC_MOTOR:
    """DC motor with L293D driver. All methods are instantaneous."""

    FORWARD = 1
    REVERSE = -1

    def __init__(self, pin_in1, pin_in2, pin_en, freq=1000):
        self._in1 = Pin(pin_in1, Pin.OUT, value=0)
        self._in2 = Pin(pin_in2, Pin.OUT, value=0)
        self._en = PWM(Pin(pin_en), freq=freq)
        self._speed = 0
        self._direction = DC_MOTOR.FORWARD
        self._apply()

    def set_speed(self, speed):
        """Speed from 0 to 100 (%)."""
        self._speed = max(0, min(100, speed))
        self._apply()

    def set_direction(self, direction):
        """DC_MOTOR.FORWARD or DC_MOTOR.REVERSE."""
        self._direction = DC_MOTOR.FORWARD if direction >= 0 else DC_MOTOR.REVERSE
        self._apply()

    def stop(self):
        """Coast: the motor is disconnected and stops on its own."""
        self.set_speed(0)

    def brake(self):
        """Active braking: motor terminals are shorted."""
        self._in1.value(1)
        self._in2.value(1)
        self._duty(100)

    @property
    def speed(self):
        return self._speed

    @property
    def direction(self):
        return self._direction

    def _apply(self):
        self._in1.value(1 if self._direction == DC_MOTOR.FORWARD else 0)
        self._in2.value(1 if self._direction == DC_MOTOR.REVERSE else 0)
        self._duty(self._speed)

    def _duty(self, percent):
        self._en.duty(int(percent * 1023 / 100))

