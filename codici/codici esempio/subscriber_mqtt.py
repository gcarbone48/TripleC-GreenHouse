# Importa la libreria Paho MQTT, che permette a un programma Python
# di comunicare con un broker utilizzando il protocollo MQTT.
import paho.mqtt.client as mqtt

# Importa la libreria time, utilizzata per gestire le pause temporali.
import time

# Importa la libreria json, utilizzata per convertire i messaggi
# ricevuti in formato JSON in strutture dati Python.
import json

#subscriber mqtt, è il computer che hosta la gui

# ============================================================
# CONFIGURAZIONE MQTT
# ============================================================

# Indirizzo del broker MQTT pubblico a cui collegarsi.
BROKER = "broker.hivemq.com"

# Topic sul quale il programma pubblica i comandi per
# accendere o spegnere il LED collegato all'ESP32.
TOPIC_LED = "unisa_iot/p01/wk-setLed"

# Topic sul quale l'ESP32 pubblica i dati relativi
# alla temperatura e all'umidità misurate dal DHT22.
TOPIC_DATA = "unisa_iot/p01/wk-weather"


# ============================================================
# CALLBACK DI CONNESSIONE AL BROKER MQTT
# ============================================================

# Questa funzione viene chiamata automaticamente dalla libreria
# Paho MQTT quando il broker risponde alla richiesta di connessione.
def on_connect(client, userdata, flags, rc):

    # Visualizza il codice restituito dal broker.
    # Il valore 0 indica che la connessione è stata accettata.
    print("Connesso al broker con codice:", rc)

    # Effettua la sottoscrizione al topic dei dati meteorologici.
    # In questo modo il programma potrà ricevere i messaggi
    # pubblicati dall'ESP32 su questo topic.
    client.subscribe(TOPIC_DATA)


# ============================================================
# CALLBACK DI RICEZIONE DEI MESSAGGI MQTT
# ============================================================

# Questa funzione viene eseguita automaticamente ogni volta
# che arriva un messaggio su uno dei topic sottoscritti.
def on_message(client, userdata, msg):

    # Visualizza il topic sul quale è stato ricevuto il messaggio.
    print("\nMessaggio ricevuto su:", msg.topic)

    # Il payload MQTT viene ricevuto come sequenza di byte.
    # Il metodo decode() lo converte in una stringa Python.
    payload = msg.payload.decode()

    try:
        # Converte la stringa JSON ricevuta in un dizionario Python.
        data = json.loads(payload)

        # Estrae dal dizionario il valore della temperatura.
        # Se la chiave "temp" non esiste, restituisce None.
        temp = data.get("temp")

        # Estrae dal dizionario il valore dell'umidità.
        hum = data.get("humidity")

        # Visualizza i valori ricevuti dall'ESP32.
        print(f"Temperatura: {temp}°C   Umidità: {hum}%")

        # ====================================================
        # CONTROLLO DELLA TEMPERATURA
        # ====================================================

        # Verifica che la temperatura sia disponibile
        # e che sia maggiore o uguale alla soglia di 50 °C.
        if temp is not None and temp >= 50:

            print("Temperatura alta! Accendo il LED.")

            # Pubblica il messaggio "1" sul topic di controllo.
            # Il broker inoltra il messaggio all'ESP32, che,
            # essendo sottoscritto a TOPIC_LED, lo riceve
            # e accende il LED.
            client.publish(TOPIC_LED, "1")

        else:

            print("Temperatura normale. Spengo il LED.")

            # Pubblica il messaggio "0" sul topic di controllo.
            # Quando l'ESP32 riceve questo messaggio,
            # spegne il LED.
            client.publish(TOPIC_LED, "0")

    except Exception as e:

        # Gestisce eventuali errori che si verificano
        # durante la decodifica o l'elaborazione del messaggio.
        print("Errore nel parsing JSON:", e)

        # Visualizza il contenuto originale del messaggio
        # per facilitare l'individuazione dell'errore.
        print("Payload ricevuto:", payload)


# ============================================================
# CREAZIONE E CONFIGURAZIONE DEL CLIENT MQTT
# ============================================================

# Crea un client MQTT identificato dal nome "PC_Controller".
# Questo identificativo permette al broker di distinguere
# il client Python dagli altri client MQTT, come l'ESP32.
client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION1, "PC_Controller")

# Associa la funzione on_connect all'evento di connessione.
# Paho MQTT la richiamerà quando riceverà la risposta del broker.
client.on_connect = on_connect

# Associa la funzione on_message all'evento di ricezione.
# Paho MQTT la richiamerà quando arriverà un messaggio
# su uno dei topic sottoscritti.
client.on_message = on_message


# ============================================================
# CONNESSIONE AL BROKER
# ============================================================

# Avvia la connessione al broker MQTT.
#
# BROKER = indirizzo del broker
# 1883   = porta standard MQTT senza TLS
# 60     = intervallo di keep-alive, espresso in secondi
client.connect(BROKER, 1883, 60)

# Avvia il ciclo di gestione della comunicazione MQTT
# in un thread separato.
#
# Questo ciclo gestisce:
# - l'invio e la ricezione dei messaggi MQTT;
# - l'esecuzione delle funzioni di callback;
# - i messaggi di keep-alive;
# - i tentativi di riconnessione previsti dalla libreria.
client.loop_start()

print("In attesa dei messaggi dall'ESP32...\n")


# ============================================================
# MANTENIMENTO DEL PROGRAMMA IN ESECUZIONE
# ============================================================

try:
    # Mantiene attivo il programma principale.
    # La comunicazione MQTT viene gestita in parallelo
    # dal thread avviato tramite loop_start().
    while True:
        time.sleep(1)

except KeyboardInterrupt:

    # Intercetta la combinazione CTRL+C,
    # consentendo di terminare il programma.
    pass


# ============================================================
# CHIUSURA DELLA CONNESSIONE MQTT
# ============================================================

# Arresta il ciclo di gestione della comunicazione MQTT.
client.loop_stop()

# Chiude la connessione con il broker MQTT.
client.disconnect()