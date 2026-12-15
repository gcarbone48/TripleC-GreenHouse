from machine import Pin, PWM, ADC, I2C
from time import sleep_ms
import utime
import time
import ssd1306
import framebuf
import dht

class STEP_MOTOR:
    
    """classe che modella lo step motor
    3 attributi:
    1) step_pins: lista dei pin che comandano il motore
    2) step_index: indice di passo, utile al metodo step
    3) sequence: sequenza di bobine da attivare (full step o half step)
    Le sequenze sono definite come variabili di classe. Oltre al costruttore
    c'è il metodo switch_sequence, che consente di passare da full step a half
    step e viceversa, in base al valore del parametro mode passato:
    mode > 0 -> full step
    mode < 0 -> half step
    è poi presente il metodo step, che consente di eseguire steps passi con un
    certo delay. La direzione è antioraria se il parametro direction > 0, oraria
    se direction < 0. Viene poi utilizzato lo specificatore property per modellare
    i getter della classe
    """
    
    HALF_STEP_SEQ = [
        [1,0,0,1],  # IN1+IN4
        [1,0,0,0],  # solo IN1
        [1,1,0,0],  # IN1+IN2
        [0,1,0,0],  # solo IN2
        [0,1,1,0],  # IN2+IN3
        [0,0,1,0],  # solo IN3
        [0,0,1,1],  # IN3+IN4
        [0,0,0,1],  # solo IN4
    ]
    
    FULL_STEP_SEQ = [
        [1,0,0,1], [1,1,0,0],
        [0,1,1,0], [0,0,1,1]
    ]

    def __init__(self, pin1, pin2, pin3, pin4, mode = 0):
        self._step_index = 0
        
        self._step_pins = [
            Pin(pin1, Pin.OUT),
            Pin(pin2, Pin.OUT),
            Pin(pin3, Pin.OUT),
            Pin(pin4, Pin.OUT)
        ]
        
        self.switch_sequence(mode)

    def switch_sequence(self, mode):
        #cambai la modalità di rotazione
        if mode < 0:
            self._sequence = self.HALF_STEP_SEQ
        else:
            self._sequence = self.FULL_STEP_SEQ

        self._step_index %= len(self._sequence)

    def step(self, direction, steps, delay):
        if direction > 0:
            step_dir = 1
        else:
            step_dir = -1
            
        seq_len = len(self._sequence)

        for i in range(steps):
            self._step_index = (self._step_index + step_dir) % seq_len

            for pin_index in range(len(self.step_pins)):
                pin_value = self.sequence[self.step_index][pin_index]
                self.step_pins[pin_index].value(pin_value)
            utime.sleep(delay)

    @property
    def sequence(self):
        return self._sequence
    
    @property
    def step_pins(self):
        return self._step_pins
    
    @property
    def step_index(self):
        return self._step_index
    
class LDR:
    """This class read a value from a light dependent resistor (LDR)"""

    def __init__(self, pin, min_value=0, max_value=100):
        """
        Initializes a new instance.
        :parameter pin A pin that's connected to an LDR.
        :parameter min_value A min value that can be returned by value() method.
        :parameter max_value A max value that can be returned by value() method.
        """
        if min_value >= max_value:
            raise Exception('Min value is greater or equal to max value')

        # initialize ADC (analog to digital conversion)
        # create an object ADC
        self.adc = ADC(Pin(pin))
        self.adc.atten(ADC.ATTN_11DB)
        self.min_value = min_value
        self.max_value = max_value

    def read(self):
        """
        Read a raw value from the LDR.
        :return a value from 0 to 4095.
        """
        return self.adc.read()

    def value(self):
        """
        Read a value from the LDR in the specified range.
        :return a value from the specified [min, max] range.
        """
        return (self.max_value - self.min_value) * self.read() / 4095

class BUZZER:
    """
    classe che modella un buzzer passivo. Il costruttore prende in ingresso un pin,
    che viene inizializzato come pwm e usato per controllare il buzzer. è presente
    il metodo play, che riproduce una melodia passata in ingresso, con duty cycle duty
    e attesa wait tra le note. è stato aggiunto il metodo start che consente di "inizializzare"
    il buzzer all'esecuzione di una nota. Questo metodo è fondamentale per la funzione
    gestisci_buzzer. Infine c'è il metodo stop che spegne il buzzer
    L'unico attributo della classe è il pin pwm
    """
    def __init__(self, sig_pin):
        self.pwm = PWM(Pin(sig_pin, Pin.OUT))
        self.pwm.duty(0)  # Inizialmente spento
        
    def play(self, melodies, wait, duty):
        for note in melodies:
            if note == 0:
                self.pwm.duty(0) # Pausa
            else:
                self.pwm.freq(note)
                self.pwm.duty(duty) 
            sleep_ms(wait) # Durata della nota
        self.stop() # Ferma il suono alla fine
    
    def start(self, freq, duty=512):
        if freq == 0:
            self.pwm.duty(0)
        else:
            self.pwm.freq(freq)
            self.pwm.duty(duty)
        
    def stop(self):
        self.pwm.duty(0)  # Spegne il suono
        
        
class BUTTON():
    """
    classe che modella un pulsante. Il costruttore prende in ingresso 3 parametri,
    il pin a cui è collegato il pulsante, il tempo di debounce e la modalità PULL_UP
    o PULL_DOWN.
    mode > 0 -> pull up
    mode < 0 -> pull down
    mode = 0 -> nessun modificatore
    L'attributo set_handler prende in ingresso una funzione e un trigger e consente
    di associare una interrupt al pulsante. La funzione passata viene eseguita quando
    si verifica un trigger, che di default è IRQ_RISING, cioè il fronte di salita
    del pulsante. La classe contiene gli attributi btn, che indica il pin a cui è connesso
    il pulsante, last_on e debounce_time, utili al metodo di debounce. è poi presente appunto
    un metodo che implementa il debouncing e restituisce true se eseguire il comando e false
    se non eseguirlo. è poi usato @property per getter e setter
    """
    def __init__(self, pin, debounce_time = 200, mode = 0):
        #se mode = 0, pulsante classico
        #mode > 0, pulsante in PULL_UP
        #mode < 0, pulsante in PULL_DOWN
        if mode == 0:
            self._btn = Pin(pin, Pin.IN)
        elif mode > 0:
            self._btn = Pin(pin, Pin.IN, Pin.PULL_UP)
        elif mode < 0:
            self._btn = Pin(pin, Pin.IN, Pin.PULL_DOWN)
        self._last_on = 0
        self._debounce_time = debounce_time
        
    def set_handler(self, handler_func, triggerAction = Pin.IRQ_FALLING):
        self.btn.irq(trigger = triggerAction, handler = handler_func)
        
    def debounce(self):
        time_ms = time.ticks_ms() 
        delay = time.ticks_diff(time_ms, self._last_on) 
        if (delay < self.debounce_time):
            return False
    
        self._last_on = time_ms 
        return True
    
    
    @property
    def btn(self):
        return self._btn
    
    @property
    def last_on(self):
        return self._last_on
    
    @property
    def debounce_time(self):
        return self._debounce_time
    
    @debounce_time.setter
    def debounce_time(self, debounce_time):
        self._debounce_time = debounce_time

class SERVO:
    """
    classe che modella un srvo motore. Il suo unico attributo è un pin
    pwm. i metodi sono il costruttore e set_angle, che consente di settare un angolo
    a piacere per il servomotore
    """
    def __init__(self, pin):
        self.pwm = PWM(Pin(pin), freq=50)
        self.posizione = 0
        self.set_angle(0)

    def set_angle(self, angle): 
        angle = max(0, min(180, angle))
        
        duty = int(26 + (angle / 180) * (128 - 26))
        self.pwm.duty(duty)
    
class POTENZIOMETRO:
    """
    classe che modella il potenziometro, equivalente alla LDR
    """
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
            
def read_sensor():
    #funzione che legge i valori dei sensori e li inserisce nelle variabili globali
    global last_dht, dht_delay, temp, hum, time_ms, soglia, light, new
    if time.ticks_diff(time_ms, last_dht) >= dht_delay:
        last_dht = time_ms
        dht22.measure()
        temp = dht22.temperature()
        hum = dht22.humidity()
        #temp = 40
        #hum = 25
        light = ldr.value()
        soglia = pot.value()
        new = True #la flag segnala che sono pronti nuovi valori
        """
        print("Temperatura", temp)
        print("Umidità", hum)
        print("Luce", light)
        print("Soglia scelta", soglia)
        """
    else:
        new = False

def vent_control():
    global soglia, temp
    #transizione istantanea in base alla relazione tra soglia e stato
    if temp > soglia:
        servo.set_angle(90)
    elif temp < soglia - 2:
        servo.set_angle(0)

def tent_control():
    #controllo non bloccante dello step motor
    global step, step_position, time_ms, last_step
    
    #se la posizione attuale è minore della posizione obiettivo, ruoto in senso antiorario
    if step_position < step:
        direction = 1
    else:
        #altrimenti orario
        direction = -1
        
    #esco se la posizione attuale è uguale a quella obiettivo
    if step_position == step:
        return
    
    #se è passato tempo sufficiente dall'ultimo step ne eseguo un altro
    if time.ticks_diff(time_ms, last_step) > step_delay:
        stepper.step(direction, 1, 0) #delay nullo non è un problema perchè si esegue un passo solo
        step_position += direction #aggiorno la posizione attuale
        last_step = step #aggiorno l'istante di ultimo passo

def led_blink():
    global crit_t, crit_h, last_blink, al_delay, time_ms
    if crit_t or crit_h: #stato critico
        green.off()
        if time.ticks_diff(time_ms, last_blink) > al_delay: #se è passato sufficiente tempo dall'ultimo cambio di stato 
            red.value(not red.value()) #cambio stato del led
            last_blink = time_ms #aggiorno last blink
    else:
        red.off() #stato non critico-> rosso spento, verde accesi
        green.on()
        
def buzzer_control():
    #count e temp servono solo per il debug
    global crit_t, crit_h, last_al, time_ms, al_delay, count, temp, buzzer_stop
    if crit_t or crit_h:
        #stato critico: il buzzer suona a tempo con il led che lampeggia
        #se è passato abbastanza tempo dall'ultimo suono E la flag impostata dalla modalità operativa
        #è su false, suono
        if time.ticks_diff(time_ms, last_al) < al_delay and not buzzer_stop:
            buzzer.start(2000)
        else:
            """test di passaggio stato critico -> stato regolare
            count += 1
            if count == 10:
                temp = 20
            """
            #altrimenti fermo il suono e aggiorno variabile di ultimo suono
            buzzer.stop()
            last_al = time_ms
    else:
        #stato non critico, buzzer silenzioso
        buzzer.stop()      

def switch_mode(pin):
    #passaggio di modalità
    global auto, step, step_position
    if op_button.debounce():
        auto = not auto
        if auto:
            print("Da manuale ad automatico")
        else:
            #passando da automatico a manuale, il controllo automatico dello stepper deve fermarsi, quindi la sua posizione
            #obiettivo deve combaciare con quella attuale
            step = step_position 
            buzzer.stop() #spengo il buzzer e i led
            green.off()
            red.off()
            #print("Da automatico a manuale") #debug

def multi_command(pin):
    global auto, tenda, step, buzzer_stop
    #cambio di modalità operativa
    if c_button.debounce():
        #print("MODALITA OPERATIVA") #debug
        if auto:
            #se in modalità automatica, disattivo o attivo il buzzer
            buzzer_stop = not buzzer_stop
        else:
            #in modalità manuale cambio lo stato dello stepper nell'ordine:
            #aperto->intermedio->chiuso->aperto
            #ad ogni pressione
            if tenda == 2:
                step = 512 #cambio la posizione obiettivo
                tenda = 1 #aggiorno lo stato
            elif tenda == 1:
                step = 0 #cambio la posizione obiettivo
                tenda = 0 #aggiorno lo stato
            elif tenda == 0:
                tenda = 2 #cambio la posizione obiettivo
                step = 1024 #aggiorno lo stato
                
#funzioni di utiliità per pulire il main                
def update_critical():
    global crit_t, crit_h, temp, hum #aggiorna le variabili critiche
    crit_t = temp > 35
    crit_h = hum < 35

def update_display():
    display.fill(0)  # evita testo sovrapposto ai refresh precedenti
    display.text("CCC GreenHouse", 8, 1)
    display.text("Temp: {:.1f} C".format(temp), 8, 14)
    display.text("Umid: {:.1f} %".format(hum), 8, 25)
    display.text("Luce: {:.1f} %".format(light), 8, 36)

    display.fill_rect(0, 52, 128, 12, 1)
    if crit_t and crit_h:
        msg = "TEMP E HUM CRIT"
    elif crit_t:
        msg = "TEMP CRIT"
    elif crit_h:
        msg = "HUM CRIT"
    else:
        msg = "Sistema OK"
    display.text(msg, 4, 54, 0)
    display.show()

def update_tent_target():
    global tenda, step, light
    if light < 30:
        tenda, step = 2, 0
    elif light < 70:
        tenda, step = 1, 512
    else:
        tenda, step = 0, 1024


#instanzio i componenti
ldr = LDR(34)
pot = POTENZIOMETRO(35, 22, 32)
dht22 = dht.DHT22(Pin(4))
servo = SERVO(18)
stepper = STEP_MOTOR(16, 17, 19, 23)
buzzer = BUZZER(27)
red = Pin(26, Pin.OUT)
green = Pin(25, Pin.OUT)

op_button = BUTTON(32, 50, 1) #da auto a manuale e viceversa, pull up con debounce di 50ms
op_button.set_handler(switch_mode)

c_button = BUTTON(13, 50, 1) #gestore di modalità operativa
c_button.set_handler(multi_command)

#in auto: silenzia e riattiva gli allarmi
#in manuale: sposta lo step motor ad ogni pressione: aperta->intermedia->chiusa->aperta...

#informazioni per l'uso dell'oled
WIDTH = 128
HEIGHT = 64
SCL_PIN = 22
SDA_PIN = 21

i2c = I2C(0, scl=Pin(SCL_PIN), sda=Pin(SDA_PIN))
display = ssd1306.SSD1306_I2C(WIDTH, HEIGHT, i2c)


#flag per la macchina a stati finiti:
auto = True #modalità
new = False  #nuova lettura
tenda = 0 #stato di apertura della tenda

#0: chiusa, 1: intermedia, 2: aperta
vent = False #0 chiusa, 1 aperta
crit_t = False #temperatura superiore ai 35°
crit_h = False #umidità inferiore al 35%
buzzer_stop = False #buzzer silenziato


#intervalli temporali
dht_delay = 2000 #delay tra le letture dei sensori
last_dht = 0 #ultima lettura
al_delay = 200 #delay lampeggio e suono buzzer 
last_blink = 0 #ultimo lampeggio
step_delay = 5 #delay tra i passi dello stepper
last_step = 0 #ultimo passo eseguito
last_al = 0 #ultimo suono del buzzer

#variabili di controllo
time_ms = 0 #tempo attuale
temp = 0 #temperatura letta
hum = 0 #umidità letta
light = 0 #luminosità letta da ldr
soglia = 0 #soglia impostata da potenziometro 
step = 0 #posizione obiettivo
step_position = 0 #passi eseguiti (posizione)
count = 0 #variabile di debug dell'allarme

while True:
    time_ms = time.ticks_ms() #tempo attuale
    read_sensor() #leggo i sensori

    if new:
        #nuovi dati, aggiorno tutto
        update_critical() 
        update_display()
        if auto:
            update_tent_target()

    if auto:
        #stato automatico, controllo automatico della ventola
        vent_control()
    else:
        #stato manuale, controllo della ventola mediante potenziometro
        angle = (soglia - pot.min_value) * 180 / (pot.max_value - pot.min_value)
        servo.set_angle(int(angle))

    led_blink()
    buzzer_control()
    tent_control() #se manuale, i valori di step vengono aggiornati solo dalla modalità operativa