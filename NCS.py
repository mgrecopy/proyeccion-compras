import requests
from bs4 import BeautifulSoup
import pandas as pd
import polars as pl
from tqdm import tqdm

# Crear una sesión persistente
session = requests.Session()

# Paso 1: Hacer GET para obtener el HTML
url_base = "https://polcom.mercosur.int/public/ncm/vigente"
response = session.get(url_base)
response.raise_for_status()

# Paso 2: Extraer el token del <meta name="csrf-token" ...>
soup = BeautifulSoup(response.text, "html.parser")
csrf_token = soup.find("meta", attrs={"name": "csrf-token"})["content"]

# Paso 3: Crear headers y cookies
headers = {
    "x-csrf-token": csrf_token,
    "x-requested-with": "XMLHttpRequest"
}

# Paso 4: Descargar datos en bloques
all_data = []
total = 15144
block_size = 100

for start in tqdm(range(0, total, block_size)):
    payload = {
        "draw": "1",
        "columns[0][data]": "ncm",
        "columns[0][name]": "",
        "columns[0][searchable]": "true",
        "columns[0][orderable]": "true",
        "columns[0][search][value]": "",
        "columns[0][search][regex]": "false",
        "start": str(start),
        "length": str(block_size),
        "search[value]": "",
        "search[regex]": "false"
    }

    post_url = "https://polcom.mercosur.int/public/ncm/vigente/lista"
    res = session.post(post_url, data=payload, headers=headers)
    res.raise_for_status()
    data_json = res.json()
    data_block = data_json.get("data", [])
    all_data.extend(data_block)

# Convertimos a DataFrame con pandas para asegurar consistencia
df_pd = pd.json_normalize(all_data)

# Luego lo pasamos a polars
df = pl.from_pandas(df_pd)
df.write_excel("ncm_vigente.xlsx")
print("✅ Archivo guardado correctamente como 'ncm_vigente.xlsx'")

