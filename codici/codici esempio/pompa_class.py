from machine import Pin
import time

class WATER_PUMP:
    """Pompa comandata da relè, gestita a impulsi in modo NON bloccante.

    Va chiamato update() ad ogni giro del loop principale.
    """

    # Stati interni della macchina a stati (appartengono alla classe)
    IDLE = 0
    ON = 1
    PAUSA = 2

    def __init__(self, pin, active_low=True, impulsi=4, t_on=300, t_off=500, cooldown=60000):
        """
        pin        : numero GPIO collegato a IN del relè
        active_low : True se il relè si attiva con livello basso (0)
        impulsi    : numero di impulsi di default per ogni start()
        t_on       : durata di ogni impulso in ms
        t_off      : pausa tra un impulso e l'altro in ms
        cooldown   : tempo minimo in ms tra la fine di una sequenza e l'avvio
                     della successiva (sicurezza: evita erogazioni continue)
        """
        self._active_low = active_low
        self._livello_on = 0 if active_low else 1
        self._livello_off = 1 - self._livello_on
        # Parte subito spenta
        self._rele = Pin(pin, Pin.OUT, value=self._livello_off)

        self.impulsi = impulsi
        self.t_on = t_on
        self.t_off = t_off
        self.cooldown = cooldown

        self._t_fine = None  # istante di fine dell'ultima sequenza
        self._stato = Pompa.IDLE
        self._restanti = 0
        self._t_inizio = 0

    # ---------- comandi ----------
    def start(self, impulsi=None, t_on=None, t_off=None):
        """Avvia una sequenza di impulsi.

        Ignorato (restituisce False) se la sequenza è già in corso
        oppure se il cooldown dall'ultima sequenza non è ancora trascorso.
        """
        if not self.pronta:
            return False
        if impulsi is not None:
            self.impulsi = impulsi
        if t_on is not None:
            self.t_on = t_on
        if t_off is not None:
            self.t_off = t_off

        self._restanti = self.impulsi
        self._accendi()
        return True

    def stop(self):
        """Ferma subito la pompa e annulla la sequenza."""
        self._spegni()
        self._stato = Pompa.IDLE
        self._restanti = 0

    @property
    def busy(self):
        """True se la sequenza è in corso."""
        return self._stato != Pompa.IDLE

    @property
    def pronta(self):
        """True se può partire una nuova sequenza (non busy e cooldown trascorso)."""
        if self._stato != Pompa.IDLE:
            return False
        if self._t_fine is None:
            return True
        return time.ticks_diff(time.ticks_ms(), self._t_fine) >= self.cooldown

    @property
    def attiva(self):
        """True se il relè è in questo momento eccitato (pompa ON)."""
        return self._stato == Pompa.ON

    #metodo che implementa la macchina a stati della pompa
    def update(self):
        """Da chiamare di continuo nel loop. Non blocca mai."""
        if self._stato == Pompa.IDLE:
            return

        trascorso = time.ticks_diff(time.ticks_ms(), self._t_inizio)

        if self._stato == Pompa.ON:
            if trascorso >= self.t_on:
                self._spegni()
                self._restanti -= 1
                if self._restanti > 0:
                    self._stato = Pompa.PAUSA
                    self._t_inizio = time.ticks_ms()
                else:
                    self._stato = Pompa.IDLE  # sequenza finita
                    self._t_fine = time.ticks_ms()

        elif self._stato == Pompa.PAUSA:
            if trascorso >= self.t_off:
                self._accendi()

    # metodi interni di utilità
    def _accendi(self):
        self._rele.value(self._livello_on)
        self._stato = Pompa.ON
        self._t_inizio = time.ticks_ms()

    def _spegni(self):
        self._rele.value(self._livello_off)


PIN_RELE = 13
PIN_SENSORE = 14  # esempio: sensore digitale, LOW = serve acqua

sensore = Pin(PIN_SENSORE, Pin.IN, Pin.PULL_UP)
pompa = Pompa(PIN_RELE, active_low=True, impulsi=4, t_on=300, t_off=500,
                  cooldown=60000)  # al massimo una sequenza al minuto

era_busy = False
print("Controllo pompa da sensore avviato...")

while True:
    # La pompa parte SOLO se il sensore lo richiede e la pompa è pronta
    if sensore.value() == 0 and pompa.pronta:
        print("Sensore attivo: avvio sequenza")
        pompa.start()

    pompa.update()

    if era_busy and not pompa.busy:
        print("Sequenza completata")
    era_busy = pompa.busy

    # Qui puoi leggere altri sensori, gestire wifi, display...
    time.sleep_ms(5)
