import pandas as pd
import polars as pl

path_pedidos = r"C:\Users\mgreco\OneDrive - chacomer.com.py\Ppto Compras\Datos\Comagro\Pedidos por Fecha SKU.xlsm"

# Leer solo columnas G a T, saltando las primeras 14 filas
cols = [
    "Contrato", "Fecha Creacion Doc. Compra", "Fecha Creación CM", "Fecha Creación OC",
    "Fecha Llegada OC", "Entrega final", "Grupo de artículos", "Jerarquía 1",
    "Jerarquía 2", "Jerarquía 3", "Item Estratégico", "Material", "Cantidad CM", "Cantidad OC"
]
df = pd.read_excel(
    path_pedidos,
    skiprows=14,
    usecols="G:T",
    sheet_name='Table'
)

print(df.head())
print(df.info())

df = pl.from_pandas(df).filter(pl.col('Fecha Cracion Doc. Compra') != "#")
print(df.head())