import network                       # Libreria per la gestione delle connessioni WiFi
import time                          # Libreria per la gestione delle temporizzazioni
from machine import Pin              # Classe per la configurazione dei pin GPIO
import dht                           # Libreria per la gestione dei sensori DHT
import ujson                         # Libreria per la serializzazione e deserializzazione JSON
from umqtt.simple import MQTTClient  # Classe per la comunicazione mediante il protocollo MQTT
import ubinascii                     # Classe per convertire dati da rappresentazioni binarie ad ascii
import machine

#publisher mqtt, è il microcontrollore
# Parametri di configurazione MQTT
MQTT_CLIENT_ID = b"esp32_" + ubinascii.hexlify(machine.unique_id())        # Identificativo univoco del client MQTT
MQTT_BROKER = "broker.hivemq.com"         # Indirizzo del broker MQTT
MQTT_USER = ""                           # Username per l'autenticazione (non utilizzato)
MQTT_PASSWORD = ""                       # Password per l'autenticazione (non utilizzata)

# Topic sul quale pubblicare i dati acquisiti dal sensore DHT22
MQTT_TOPIC = "unisa_iot/p01/wk-weather"

# Topic al quale sottoscriversi per ricevere i comandi di controllo del LED.
# Il prefisso b indica che il dato è di tipo bytes anziché str.
MQTT_LED = b'unisa_iot/p01/wk-setLed'


# Inizializzazione dei dispositivi

# Creazione di un oggetto DHT22 associato al GPIO 15
sensor = dht.DHT22(Pin(15))

# Configurazione del GPIO 32 come uscita digitale per il controllo del LED
led = Pin(32, Pin.OUT)

# Impostazione dello stato iniziale del LED a spento (livello logico basso)
led.off()


# Definizione della funzione di callback.
# La funzione viene invocata dal client MQTT quando viene elaborato
# un messaggio ricevuto su uno dei topic ai quali è sottoscritto.
#
# Parametri:
# topic: topic sul quale è stato ricevuto il messaggio (bytes)
# msg: contenuto, o payload, del messaggio ricevuto (bytes)

def subCallback(topic, msg):

    # Visualizzazione del topic e del payload ricevuti
    print(topic, msg)

    # Verifica che il messaggio sia stato ricevuto sul topic
    # dedicato al controllo remoto del LED
    if topic == MQTT_LED:

        # Confronto del payload ricevuto con la sequenza di byte b'1'.
        # Il confronto deve avvenire tra dati dello stesso tipo (bytes).
        if msg == b'1':
            led.on()      # Imposta il GPIO 32 a livello logico alto

        elif msg == b'0':
            led.off()     # Imposta il GPIO 32 a livello logico basso

        # Eventuali messaggi diversi da b'1' e b'0' vengono ignorati


# Connessione alla rete WiFi

# Il parametro end="" evita il ritorno a capo dopo la stampa
print("Connecting to WiFi", end="")

# Creazione dell'interfaccia WiFi in modalità Station (STA).
# In questa modalità l'ESP32 si comporta come un dispositivo client
# che si collega a un Access Point wireless.
sta_if = network.WLAN(network.STA_IF)

# Attivazione dell'interfaccia di rete WiFi
sta_if.active(True)

# Avvio della connessione alla rete WiFi virtuale di Wokwi.
# Il primo parametro rappresenta l'SSID della rete,
# il secondo parametro rappresenta la password (in questo caso vuota).
sta_if.connect('iPhone di Giuseppe', '123456789')

# Attesa del completamento della connessione.
# Il metodo isconnected() restituisce True quando l'interfaccia
# è connessa alla rete WiFi e dispone di un indirizzo IP.
while not sta_if.isconnected():
    print(".", end="")
    time.sleep(0.1)       # Attesa di 100 ms prima del successivo controllo

print(" Connected!")


# Connessione al broker MQTT

print("Connecting to MQTT server... ", end="")

# Creazione di un'istanza della classe MQTTClient.
# Il costruttore riceve come parametri l'identificativo del client
# e l'indirizzo del broker MQTT.
# In assenza di ulteriori parametri viene utilizzata la porta 1883,
# senza autenticazione e senza cifratura TLS.
client = MQTTClient(MQTT_CLIENT_ID, MQTT_BROKER)

# Registrazione della funzione di callback.
# Si passa il riferimento alla funzione subCallback senza parentesi,
# poiché la funzione non deve essere eseguita in questo momento,
# ma richiamata successivamente dal client MQTT.
client.set_callback(subCallback)

# Apertura della connessione TCP con il broker e invio
# del pacchetto MQTT CONNECT.
# Il client attende la risposta CONNACK del broker.
client.connect()

# Sottoscrizione al topic MQTT_LED mediante un pacchetto SUBSCRIBE.
# Da questo momento il broker inoltrerà al client i messaggi
# pubblicati sul topic specificato.
# Non essendo specificato il parametro qos, viene utilizzato QoS 0.
client.subscribe(MQTT_LED)

print("Connected!")


# Variabile utilizzata per memorizzare l'ultimo messaggio pubblicato.
# Viene inizializzata con una stringa vuota per garantire
# che la prima misurazione venga sempre pubblicata.
prev_weather = ""
# Ciclo principale del programma

while True:

    # Controllo della presenza di eventuali messaggi MQTT in ingresso.
    # Il metodo check_msg() non rimane in attesa se non ci sono messaggi.
    # Se viene elaborato un pacchetto PUBLISH, il client invoca
    # la funzione subCallback passando il topic e il payload ricevuti.
    # Questa istruzione consente quindi di gestire i comandi remoti
    # senza interrompere il monitoraggio delle condizioni ambientali.
    client.check_msg()

    print("Measuring weather conditions... ", end="")

    # Avvio di una nuova misurazione di temperatura e umidità.
    # Il metodo measure() acquisisce i dati dal sensore DHT22
    # e li memorizza internamente nell'oggetto sensor.
    sensor.measure()

    # Creazione di un dizionario Python contenente i valori acquisiti:
    # - temp: temperatura espressa in gradi Celsius (°C);
    # - humidity: umidità relativa espressa in percentuale (%).
    #
    # Il metodo ujson.dumps() serializza il dizionario,
    # convertendolo in una stringa in formato JSON.
    #
    # Esempio di messaggio:
    # {"temp": 25.5, "humidity": 60.2}
    message = ujson.dumps({
        "temp": sensor.temperature(),
        "humidity": sensor.humidity(),
    })

    # Confronto tra il messaggio corrente e l'ultimo messaggio pubblicato.
    # La pubblicazione viene effettuata soltanto se almeno uno dei
    # valori rilevati è cambiato rispetto alla precedente pubblicazione.
    # Questa strategia riduce il numero di messaggi trasmessi
    # e, di conseguenza, il traffico di rete.
    if message != prev_weather:

        print("Updated!")

        # Visualizzazione del topic e del contenuto del messaggio.
        # Il metodo format() sostituisce i segnaposto {} con i valori
        # delle variabili MQTT_TOPIC e message, rispettivamente.
        print("Reporting to MQTT topic {}: {}".format(MQTT_TOPIC, message))

        # Pubblicazione del messaggio mediante un pacchetto MQTT PUBLISH.
        # Il primo parametro specifica il topic di destinazione,
        # il secondo parametro specifica il payload da trasmettere.
        # Il broker provvederà a inoltrare il messaggio ai client
        # sottoscritti al topic indicato.
        # Per default vengono utilizzati QoS 0 e retain=False.
        client.publish(MQTT_TOPIC, message)

        # Memorizzazione del messaggio appena pubblicato
        # per consentire il confronto all'iterazione successiva.
        prev_weather = message

    else:

        # Se i valori di temperatura e umidità non sono cambiati,
        # non viene effettuata alcuna pubblicazione.
        print("No change")

    # Sospensione dell'esecuzione per un secondo.
    # Durante questo intervallo non vengono elaborati i messaggi MQTT;
    # questi saranno gestiti dalle successive chiamate a check_msg().
    # Su un DHT22 reale è opportuno attendere almeno 2 secondi
    # tra due misurazioni successive.
    time.sleep(1)