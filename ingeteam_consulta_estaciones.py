import requests

# URL base de la API
BASE_URL = "https://www.ingeconsunmonitor.com/api"

# Tu API Key (sustituye por la tuya real)
API_KEY = "apikeysuministradaporlaplataformaWapikeysuministradaporlaplataformabapikeysuministradaporlaplataformZRpNYzw="

# Endpoint para obtener la lista de plantas
endpoint = f"{BASE_URL}/users/plants"

# Cabeceras HTTP
headers = {
    "X-API-KEY": API_KEY,
    "Accept": "application/json",
    "Accept-Encoding": "gzip"
}

# Realizar la petición GET
response = requests.get(endpoint, headers=headers)

# Comprobar el resultado
if response.status_code == 200:
    plants = response.json()
    print(" Lista de plantas:")
    for plant in plants:
        print(f"- ID: {plant.get('id')}, Nombre: {plant.get('name')}")
        print(plant)
else:
    print(f" Error {response.status_code}: {response.text}")
