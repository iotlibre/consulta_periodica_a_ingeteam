import requests
import json
from datetime import datetime
from datetime import date
import configparser
import paho.mqtt.publish as publish
import logging
from logging.handlers import RotatingFileHandler
import sched, threading
import time


# Para obtener mas detalle: level=logging.DEBUG
# Para comprobar el funcionamiento: level=logging.INFO
logging.basicConfig(
        level=logging.DEBUG,
        handlers=[RotatingFileHandler('./logs/log_autoconsumido.log', maxBytes=10000000, backupCount=4)],
        format='%(asctime)s %(levelname)s %(message)s',
        datefmt='%m/%d/%Y %I:%M:%S %p')

def save_rr(data):
    logging.debug("save_rr()")
    logging.debug(str(data))
    with open("registers/reading_register.json", "w") as f:
        json.dump(data, f, indent=4)   # indent=4 es opcional, para que quede bonito


'''
topic: prefijo + cliente
value: {'cups': 'ES00XXXXXXXXXXXXXXXX0F', 'consumptionKWh': 0.034, 'year': 2022, 'month': 5, 'day': 13, 'hour': 13, 'minute': 0, 'acumulatedKWh': 33345354.367}
'''
def mqtt_tx(s_value):
    logging.debug("mqtt_tx()")
    # logging.debug(client + "  " + s_register + "  " + s_value)
    # Parseo de las variables
    mqtt_topic_prefix = parser.get('mqtt_broker','mqtt_topic_prefix')
    mqtt_ip = parser.get('mqtt_broker','mqtt_ip')
    mqtt_login = parser.get('mqtt_broker','mqtt_login')
    mqtt_password = parser.get('mqtt_broker','mqtt_password')

    mqtt_auth = { 'username': mqtt_login, 'password': mqtt_password }
    logging.debug(mqtt_topic_prefix + "-" + s_value  + "-" + mqtt_ip + "-" +  str(mqtt_auth))

    response = publish.single(mqtt_topic_prefix, s_value, hostname=mqtt_ip, auth=mqtt_auth)

'''
{'PLANT_ID': 'd535995a-f2c1-4f99-8585-ffbc56249abb', 'date': '20250902T143000', 'consumptionKWh': 0.038, 'acumulatedKWh': 29.449}
"dtdt":2025-09-02 21:15:00,"Pac":1195.3,"EInjection":585.296
 En reading_register.json
    "acumulatedKWh": Es el acumulado al inicio del dia DateBase
    "DateTime": la ultima lectura tx
    "DateBase" : Referencia acumulatedKWh para todo el dia
'''
def procesar_lectura(e_base):
    logging.info("** procesar_lectura()")
    logging.debug("***e_base***")
    logging.debug(str(e_base))
    rr_tx["PLANT_ID"] =rr["PLANT_ID"][-6:]

    for i, sample in enumerate(e_base):
        logging.debug(" sample in enumerate(e_base)")
        rr_tx["DateTime"] = sample["DateTime"]
        # No volver a enviar el mismo valor
        rr["DateTime"] = sample["DateTime"]

        logging.debug("rr[acumulatedKWh]:")
        logging.debug(rr["acumulatedKWh"] )

        rr_tx["acumulatedKWh"] = rr["acumulatedKWh"] + sample["EInjection"]
        rr_tx["generationW"] = sample["Pac"]
        logging.info("rr_tx: ")
        logging.info(str(rr_tx))
        mqtt_tx(str(rr_tx))


    base = datetime.strptime(rr["DateBase"],"%Y-%m-%d").date()
    hoy = date.today()

    if(hoy > base):
        rr["DateBase"] = hoy.isoformat()
        rr["acumulatedKWh"] = rr_tx["acumulatedKWh"]
        logging.info("rr: cambio dia")
        logging.info(rr)

    save_rr(rr)

# {'PLANT_ID' = 'd535995a-f2c1-4f99-8585-ffbc56249abb','date': '20250902T143000','consumptionKWh': 0.038, 'acumulatedKWh': 29.449}
# "dtdt":2025-09-15 07:30:00,"Pac":780.49335,"EInjection":0.194
def seleccionar_rango(e_data_sorted_):
    logging.debug("** seleccionar_rango()")
    '''
    for i, sample in enumerate(e_data_sorted_):
        logging.info(sample)
    '''
    e_data_filtrado = []
    # hora_limite = datetime.fromisoformat("2025-09-17T06:30:00")
    hora_limite = datetime.fromisoformat(rr ["DateTime"])
    e_data_filtrado = [sample for sample in e_data_sorted_ if sample['dtdt'] > hora_limite]

    return e_data_filtrado


'''
response:
[{'SN': '2411-51601656P', 'BoardId': '1MM242211A69', 'DateTime': '2025-09-15T09:30:00',
 'Vac1': 232.24, 'Vac2': 232.13333, 'Vac3': 231.6, 'Iac1': 31.4, 'Iac2': 30.225334,
 'Iac3': 30.224, 'Freq': 50.003334, 'Pac': 24108.514, 'Qac': -0.32666668,
 'CosPhi': 1, 'alarms': '0000000000000000', 'warnings': '0000',
 'Vdc': [661.2133, 644.3601, 659.24005, 657.5934, 572.6867, 574.98663, 802.52655, 544.39996, 674.56665],
 'Idc': [5.4813333, 2.3713336, 5.526, 1.9173334, 5.392, 2.8713336, 2.9813335, 6.469334, 6.1060004],
 'Pdc': [3630.2332, 1517.9332, 3649.2334, 1217.9199, 3094.8064, 1655.4601, 2398.18, 3524.1733, 4124.1533],
 'EInjection': 15.84},

...
...

'''
def consultar_consumos_dia():
    logging.debug("** consultar_consumos_dia()")
    e_data_sorted = []
    try:
        # DATE = "20250917"
        DATE = datetime.today().strftime('%Y%m%d')
        PLANT_ID = parser.get('inverter','plant_id')
        API_KEY = parser.get('inverter','api_key')

        headers = {
            "X-API-KEY": API_KEY,
            "Accept": "application/json",
            "Accept-Encoding": "gzip"
        }

        url = f"https://www.ingeconsunmonitor.com/api/ingecon/samplesv2/plant/{PLANT_ID}/date/{DATE}"
        logging.info(url)

        response = requests.get(url, headers=headers)
        # Comprobar respuesta
        if response.status_code == 200:
            e_data = response.json()
            logging.info(f" {len(e_data)} muestras recibidas para el {DATE}")

            logging.debug(str(e_data))

            for i, sample in enumerate(e_data):
                logging.debug(sample["DateTime"])
                fecha_d = datetime.fromisoformat(sample["DateTime"])
                sample["dtdt"] = fecha_d
                logging.debug(str(fecha_d))
                logging.debug(str(sample))

            e_data_sorted = sorted(e_data, key=lambda x: x['dtdt'])
            logging.debug("****e_data_sorted***")
            logging.debug(str(e_data_sorted))

        else:
            logging.error(f"Error {response.status_code}: {response.text}")

    except requests.RequestException as e:
        logging.error(f"Error en la petición HTTP: {str(e)}")
    except json.JSONDecodeError as e:
        logging.error(f"Error al decodificar JSON: {str(e)}")
    except Exception as e:
        logging.error(f"Error inesperado: {str(e)}")

    return e_data_sorted

def abrir_reading_register():
    logging.info("abrir_reading_register()")
    with open("registers/reading_register.json", "r", encoding="utf-8") as f:
        data = json.load(f)
    return data

#** LOGICA DE PROCESO ***
parser = configparser.ConfigParser()

# mqtt y credenciales DB
parser.read('config_ingeteam.ini')
rr = {}
rr_tx = {}
rr = abrir_reading_register()
logging.debug(rr)
e_data_sorted_ = []
e_data_base_ = []
# print(type(rr)) # <class 'dict'>

def loop_server_reading():
    while True:
        try:
            e_data_sorted_ = consultar_consumos_dia()
            e_data_base_ = seleccionar_rango(e_data_sorted_)
            procesar_lectura(e_data_base_)
        except Exception as e:
            logging.error(f"Error en loop principal: {str(e)}")
        time.sleep(900)  # 15 minutos

loop_server_reading()

