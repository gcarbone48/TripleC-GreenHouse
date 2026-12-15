from machine import Pin, ADC

class SOIL_MOISTURE:
    def __init__(self, pin_a0=25, pin_d0=33, pin_vcc=None, dry_val=4095, wet_val=1500):
        self.adc = ADC(Pin(pin_a0))
        self.adc.atten(ADC.ATTN_11DB)      # Range 0 - 3.3V
        self.adc.width(ADC.WIDTH_12BIT)    # Risoluzione 0 - 4095
        
        self.d0 = Pin(pin_d0, Pin.IN) if pin_d0 is not None else None
        self.vcc = Pin(pin_vcc, Pin.OUT, value=0) if pin_vcc is not None else None
        
        self.dry_val = dry_val
        self.wet_val = wet_val

    def _power_on(self):
        if self.vcc is not None:
            self.vcc.value(1)

    def _power_off(self):
        if self.vcc is not None:
            self.vcc.value(0)

    def read_raw(self):
        """Legge il singolo valore analogico grezzo."""
        self._power_on()
        val = self.adc.read()
        self._power_off()
        return val

    def read_percentage(self):
        """Restituisce l'umidita' stimata in percentuale (0.0% - 100.0%)."""
        raw = self.read_raw()
        if self.dry_val == self.wet_val:
            return 0.0
        pct = (self.dry_val - raw) * 100.0 / (self.dry_val - self.wet_val)
        return round(max(0.0, min(100.0, pct)), 1)

    def is_wet(self):
        """Legge l'uscita digitale D0 (True = umido / sotto soglia trimmer)."""
        if self.d0 is None:
            return None
        self._power_on()
        stato = (self.d0.value() == 0)
        self._power_off()
        return stato

    def calibrate(self, dry_val, wet_val):
        """Aggiorna i valori di fondo scala dopo il test aria/acqua."""
        self.dry_val = dry_val
        self.wet_val = wet_val


sensore = SOIL_MOISTURE(pin_a0=25, pin_d0=33, dry_val=4095, wet_val=1500)

while True:
    grezzo = sensore.read_raw()
    umidita = sensore.read_percentage()
    soglia_superata = sensore.is_wet()

    print(f"Grezzo: {grezzo:4d} | Umidita': {umidita:5.1f}% | Umido (D0): {soglia_superata}")
    time.sleep(1)