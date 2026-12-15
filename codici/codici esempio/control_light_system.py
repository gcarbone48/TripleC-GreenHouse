from machine import Pin, PWM, ADC
from time import sleep_ms
import utime
import time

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

def leggi_sensori():
    """
    La funzione legge i valori da fotoresistore e potenziometro e li restituisce
    """
    global ldr
    global ptn
    return ldr.value(), ptn.value()

def controlla_led(ldr_value, threshold):
    """
    Funzione che controlla il led in base al valore letto dal fotoresistore
    e dal valore corrente della soglia
    """
    global led
    diff = threshold - ldr_value
    if diff > 800:
        led.duty(1023)
    elif diff > 400:
        led.duty(716)
    elif diff > 100:
        led.duty(307)
    else:
        led.duty(0)

def controlla_servo(limit):
    """
    La funzione modella il controllo del servomotore in modo che il suo movimento sia graduale
    ma non bloccante. Per farlo sono fondamentali le variabili globali last_movement e angle.
    last_movement rappresenta l'istante temporale in cui è stato eseguito l'ultimo movimento
    angle rappresenta l'angolo corrente del servomotore. La logica per implementare la rotazione
    non bloccante è simile a quella di debouncing, dove il tempo di isteresi è 20ms poichè la
    frequenza di lavoro del servo è 50Hz.
    La funzione prende in ingresso l'angolo target, ossia limit. Se l'angolo attuale è minore
    di limit, allora il servo incrementa l'angolo di 5 gradi ad ogni iterazione
    Se invece l'angolo è maggiore di limit, il servo decrementa l'angolo ad ogni iterazione
    """
    
    global last_movement
    global angle
    time_ms = time.ticks_ms()
    diff = time.ticks_diff(time_ms, last_movement)
    if diff < 20:
        return
    
    last_movement = time_ms
    if angle < limit:
        servo.set_angle(5 + angle)
        angle = 5 + angle
    elif angle > limit:
        servo.set_angle(angle - 5)
        angle = angle - 5
        
def controlla_stepper(direction):
    """
    La logica di questa funzione è identica al caso precedente. La finestra di isteresi
    è 5ms, in quanto velocità massima a cui può muoversi lo step motor rimanendo stabile
    Anche in questo caso serve una variabile globale steps, che contiene il numero di
    passi rimanenti da compiere, e last_step, che contiene l'istante in cui è stato
    eseguito l'ultimo passo
    """
    global steps, last_step
    if steps <= 0:
        return

    time_ms = time.ticks_ms()
    if time.ticks_diff(time_ms, last_step) < 5:
        return
    last_step = time_ms
    step_motor.step(direction, 1, 0)
    steps = steps - 1

def gestisci_pulsante(btn):
    """
    La funzione gestisci_pulsante rappresente l'handler dell'interrupt
    Usa le variabili globali auto, auto_to_man, man_to_auto per segnalare
    la transizione di stato che si sta eseguendo.
    inoltre se si passa da automatico a manuale, steps viene fissato a 256,
    in modo che lo step motor possa eseguire 256 passi
    """
    global auto
    global auto_to_man
    global man_to_auto
    global steps
    print("Ok")
    if button.debounce():
        if auto:
            auto_to_man = True
            steps = 256
        else:
            man_to_auto = True
            
        auto = not auto

def gestisci_buzzer():
    """
    Questa funzione è la più complessa di quelle presentate, in quanto per realizzarla
    non bloccante sono necessarie diverse variabili aggiuntive.
    buzzer_start rappresenta l'istante temporale in cui il buzzer ha iniziato a suonare
    buzzer_mode è una variabile che rappresenta lo stato attuale del buzzer:
    0 -> buzzer libero
    1 -> buzzer sta eseguendo la melodia di first_on
    2 -> buzzer sta eseguendo la melodia di auto_to_man
    3 -> buzzer sta eseguendo la melodia di man_to_auto
    4 -> buzzer sta eseguendo la melodia di low_light
    la flag new consente di eseguire la melodia di low_light solo se è un nuovo evento
    di luce bassa. Per le altre flag non è necessaria, in quanto vengono settate a false
    o a true ad ogni evento specifico, non legato temporalmente agli altri
    Anche in questo caso è stata poi necessaria una logica di isteresi simil debounce,
    dove la dimensione della finestra dipende dalla melodia da eseguire     
    """
    global buzzer_start, buzzer_mode
    global first_on, auto_to_man, man_to_auto, low_light, new

    now = time.ticks_ms()

    #buzzer libero: parte il primo suono richiesto, identificato in base alla flag
    #attualmente attiva
    if buzzer_mode == 0:
        if first_on:
            first_on = False
            buzzer_mode = 1
            buzzer_start = now
            buzzer.start(1000)
        elif auto_to_man:
            auto_to_man = False
            buzzer_mode = 2
            buzzer_start = now
            buzzer.start(1500)
        elif man_to_auto:
            man_to_auto = False
            buzzer_mode = 3
            buzzer_start = now
            buzzer.start(2000)
        elif low_light and new:
            low_light = False
            new = False
            buzzer_mode = 4
            buzzer_start = now
            buzzer.start(800)
        return

    #buzzer occupato: guardo da quanto tempo è iniziato
    t = time.ticks_diff(now, buzzer_start)

    if buzzer_mode == 1:                 # 1 beep da 200 ms
        if t >= 200:
            buzzer.stop()
            buzzer_mode = 0

    elif buzzer_mode == 2:               # beep 100 - pausa 100 - beep 100
        if t < 100:
            pass
        elif t < 200:
            buzzer.stop()
        elif t < 300:
            buzzer.start(1500)
        else:
            buzzer.stop()
            buzzer_mode = 0

    elif buzzer_mode == 3:               # 1 beep da 300 ms
        if t >= 300:
            buzzer.stop()
            buzzer_mode = 0

    elif buzzer_mode == 4:               # 3 beep da 150, pause da 100
        if t < 150:
            pass
        elif t < 250:
            buzzer.stop()
        elif t < 400:
            buzzer.start(800)
        elif t < 500:
            buzzer.stop()
        elif t < 650:
            buzzer.start(800)
        else:
            buzzer.stop()
            buzzer_mode = 0
            
        
#istanzio i componenti mediante i rispettivi costruttori
led = PWM(Pin(17, Pin.OUT))
led.freq(5000)
ldr = LDR(32, 0, 4095)
button = BUTTON(19, 400, -1)
button.set_handler(gestisci_pulsante) #setto la funzione handler
ptn = POTENZIOMETRO(4, 1000, 3000)
step_motor = STEP_MOTOR(2, 15, 25, 26, -1)
buzzer = BUZZER(22)
servo = SERVO(27)

#variabili ausiliarie
buzzer_mode = 0 #contiene lo stato attuale del led
buzzer_start = 0 #contiene l'istante in cui il led ha iniziato a suonare
last_step = 0 #istante di ultimo step del motore stepper

#flag per l'esecuzione dei suoni

first_on = True  #first_on parte a True, si esegue melodia e torna a False
auto_to_man = False #pressione da automatico a manuale
man_to_auto = False #pressione da manuale ad automatico
low_light = False #luce bassa
new = True #nuovo evento
steps = 0 #step rimanenti
angle = 0 #angolo spazzato dal servo
last_movement = 0 #ultimo movimento del servo
auto = True #modalità di controllo del sistema

#flag ausiliaria che consente di differenziare il controllo in base alla relazione d'ordine tra soglia e luminosità

low_lum = False 

while True:
    #modalità automatica 
    if auto:
        lum, soglia = leggi_sensori() #leggo i valori dai sensori
        controlla_led(lum, soglia) #accendo il led di conseguenza
        #caso 1: luminosità < soglia
        if lum < soglia:
            if not low_lum: #se si passa da alta luminosità a bassa luminosità:
                
                start = time.ticks_ms() #salvo l'istante in cui inizia la bassa luminosità
                steps = 512 #segnalo che lo stepper deve eseguire 512 step
                low_lum = True #segnalo che ci si trova in stato di bassa luminosità
                
            #se si è rimasti in bassa luminosità per più di 5 secondi:
            if time.ticks_diff(time.ticks_ms(), start) >= 5000:
                low_light = True #riproduco la melodia per bassa luminosità
                
            controlla_stepper(-1) #lo stepper ruota di un passo in senso orario
            controlla_servo(0) #il servo deve andare a 0°
        #alta luminosità:
        else:
            if low_lum: #se si passa da bassa luminosità ad alta:
                low_lum = False #resetto low_lum e low_light
                low_light = False
                new = True           # riarma l'allarme
                steps = 512          # una sola volta al cambio di stato
            controlla_stepper(1) #lo stepper ruota in senso antiorario
            #il servo raggiunge l'angolo specificato da progetto
            controlla_servo(45 if lum < soglia + 500 else 90)
    else:
        #modalità manuale:
        controlla_stepper(-1) #stepper ruota in senso orario per 256 passi (settati dal pulsante)
        controlla_servo(90) #servo raggiunge i 90°
        led.duty(int(ptn.read()/4)) #led controllato dal potenziometro
        
    gestisci_buzzer() #faccio suonare il buzzer
        