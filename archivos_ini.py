import re
import pandas as pd
import polars as pl

sociedad = 2000

if sociedad == 1000:
    paths_ppto = [rf"C:\Users\mgreco\OneDrive - chacomer.com.py\Ppto Compras\Datos\Ventas y Ppto por Den 2.xlsm",
             rf"C:\Users\mgreco\OneDrive - chacomer.com.py\Ppto Compras\Datos\Ventas y Ppto por SKU 2.xlsm"]

    paths_status = [rf"C:\Users\mgreco\OneDrive - chacomer.com.py\Ppto Compras\Datos\Stock y Pedidos Den.xlsm",
                    rf"C:\Users\mgreco\OneDrive - chacomer.com.py\Ppto Compras\Datos\Stock y Pedidos SKU 1.xlsm"]

    path_meses = rf"C:\Users\mgreco\OneDrive - chacomer.com.py\Ppto Compras\Datos\Lead Time GA Jer1-2-3.xlsx"

    paths_fob = [rf"C:\Users\mgreco\OneDrive - chacomer.com.py\Ppto Compras\Datos\Ultimo FOB Denominador 2.xlsm",
                 rf"C:\Users\mgreco\OneDrive - chacomer.com.py\Ppto Compras\Datos\Ultimo FOB Material 2.xlsm",
                 rf"C:\Users\mgreco\OneDrive - chacomer.com.py\Ppto Compras\Datos\Ultimo FOB MOTOS.xlsx"]

elif sociedad == 2000:
    paths_ppto = [rf"C:\Users\mgreco\OneDrive - chacomer.com.py\Ppto Compras\Datos\Comagro\Ventas y Ppto por Den.xlsm",
                  rf"C:\Users\mgreco\OneDrive - chacomer.com.py\Ppto Compras\Datos\Comagro\Ventas y Ppto por SKU.xlsm"]

    paths_status = [rf"C:\Users\mgreco\OneDrive - chacomer.com.py\Ppto Compras\Datos\Comagro\Stock y Pedidos Den.xlsm",
                    rf"C:\Users\mgreco\OneDrive - chacomer.com.py\Ppto Compras\Datos\Comagro\Stock y Pedidos SKU.xlsm"]

    path_meses = rf"C:\Users\mgreco\OneDrive - chacomer.com.py\Ppto Compras\Datos\Comagro\Lead Time GA Jer1-2-3.xlsx"

    paths_fob = [rf"C:\Users\mgreco\OneDrive - chacomer.com.py\Ppto Compras\Datos\Comagro\Ultimo FOB Denominador 2.xlsm",
                 rf"C:\Users\mgreco\OneDrive - chacomer.com.py\Ppto Compras\Datos\Comagro\Ultimo FOB Material 2.xlsm"]

else:
    pass

col_mat = ["Sociedad", "Grupo de artículos", 'Jerarquía 1', 'Jerarquía 2',
       'Jerarquía 3', 'Item Estratégico', 'Material']

dfs_ini = []

for p in paths_ppto:
    df = pd.read_excel(p, sheet_name='Table', skiprows=15, usecols='G:DJ', dtype={'Sociedad': 'str', 'Grupo de artículos': 'str', 'Jerarquia 1': 'str', 'Jerarquía 2': 'str', 'Jerarquía 3': 'str'})

    # Convertir explícitamente las columnas relevantes a tipo 'str'
    df['Jerarquía 2'] = df['Jerarquía 2'].astype(str)
    df = df[df['Jerarquía 2'] != 'USADA']

    if 'Denom.norma' in df.columns:
        df = df.rename(columns={'Item Estratégico Denominador': 'Item Estratégico',
                        'Denom.norma': 'Material'})
    dfs_ini.append(df)

df = pd.concat(dfs_ini)

df = pl.from_pandas(df)

# Identificar todas las fechas únicas en base a las columnas
fechas_unicas = sorted(set(re.sub(r"\.\d$", "", col) for col in df.columns if re.match(r"\d{2}\.\d{4}(\.\d)?$", col)))

# Crear una lista de DataFrames para cada fecha y concatenarlos
dfs = []
for fecha in fechas_unicas:
    temp_df = df.select(col_mat).with_columns([
        pl.lit(fecha).alias("Fecha"),
        (df[fecha] if fecha in df.columns else pl.lit(None)).alias("Ventas"),
        (df[f"{fecha}.1"] if f"{fecha}.1" in df.columns else pl.lit(None)).alias("Presupuesto"),
        (df[f"{fecha}.2"] if f"{fecha}.2" in df.columns else pl.lit(None)).alias("Cant_Vend"),
        (df[f"{fecha}.3"] if f"{fecha}.3" in df.columns else pl.lit(None)).alias("Cant_Pres"),
        (pl.col("Sociedad").cast(str) + "_" +
         pl.col("Grupo de artículos").cast(str) + "_" +
         pl.col("Jerarquía 1").cast(str) + "_" +
         pl.col("Jerarquía 2").cast(str) + "_" +
         pl.col("Jerarquía 3").cast(str) + "_" +
         pl.col("Material").cast(str)).alias("ID")
    ])
    dfs.append(temp_df)

df_ppto = pl.concat(dfs)
df_grouped = df_ppto.group_by("ID").agg([
    pl.col("Ventas").sum().alias("Ventas_Total"),
    pl.col("Presupuesto").sum().alias("Presupuesto_Total")
])

for c in col_mat:
    df_ppto = df_ppto.filter(pl.col(c) != 'Resultado total')

df_ppto.write_parquet(f'Ppto {sociedad}.parquet')

dfs_ini = []
for p in paths_status:
    df = pd.read_excel(p, sheet_name='Table', skiprows=14, usecols='G:R', dtype={'Sociedad': 'str', 'Grupo de artículos': 'str', 'Jerarquia 1': 'str', 'Jerarquía 2 ': 'str', 'Jerarquía 3': 'str'})
    df.columns = df.columns.str.strip()  # Elimina espacios en blanco al inicio y final de cada nombre de columna
    # print(df.columns)
    df = df[df['Jerarquía 2'] != 'USADA']

    df = df.rename(columns={
        'Grupo artículos': 'Grupo de artículos',
        'Jerarquia 1': 'Jerarquía 1'})

    if 'Denom.norma' in df.columns:
        df = df.rename(columns={
                        'Item Est. Denominador': 'Item Estratégico',
                        'Denom.norma': 'Material'})

    dfs_ini.append(df)

df = pd.concat(dfs_ini)

df = pl.from_pandas(df)

for c in col_mat:
    df = df.filter(pl.col(c) != 'Resultado total')
    if c not in col_mat:
        col_sin_nombre = c
        df = df.rename({col_sin_nombre: 'Mat Desc.'})

df_status = df

df_meses = pd.read_excel(path_meses, sheet_name='Table', skiprows=14, usecols='G:N', dtype={'Sociedad': 'str', 'Grupo de artículos': 'str', 'Jerarquia 1': 'str', 'Jerarquía 2 ': 'str', 'Jerarquía 3': 'str'})
df_meses = pl.from_pandas(df_meses)
for c in df_meses.columns:
    if c in ['Sociedad', 'Grupo de artículos', 'Jerarquía 1', 'Jerarquía 2']:
        df_meses = df_meses.filter(pl.col(c) != 'Resultado total')

    df_meses = df_meses.rename({c: c.replace("\n", " ").strip()})

df_meses = df_meses.select(['Sociedad', 'Grupo de artículos', 'Jerarquía 1', 'Jerarquía 2', 'Meta Mes', 'Meta Meses a Embarcar', 'Meta Meses en Tránsito'])

df_meses = df_meses.with_columns((pl.col("Sociedad") + "_" + pl.col("Grupo de artículos") + "_" +
 pl.col("Jerarquía 1") + "_" + pl.col("Jerarquía 2")).alias("IDJ2")
).select(['IDJ2', 'Meta Mes', 'Meta Meses a Embarcar', 'Meta Meses en Tránsito'])

df_status = df_status.with_columns((pl.col("Sociedad") + "_" + pl.col("Grupo de artículos") + "_" +
 pl.col("Jerarquía 1") + "_" + pl.col("Jerarquía 2")).alias("IDJ2")
).join(df_meses, on='IDJ2', how='outer').rename({'Meta Meses a Embarcar': 'Meta a Emb',
                                   'Meta Meses en Tránsito': 'Meta Emb',
                                   'Unnamed: 12': 'Mat Desc.',
                                   'Jerarquía 1': 'Jerarquia 1'})

# print(df_status['Meta Mes'].unique())

# status = pd.read_parquet(f'Status {sociedad}.parquet')
# print(status.columns)

# print(df_status.head(1)) # "Cantidad Stock", "A Embarcar", "Embarques", "Meta Mes", "Meta a Emb", "Meta Emb"
# print(df_status.columns)

dfs_ini = []

df = pd.read_excel(paths_fob[0], sheet_name='Table', skiprows=14, usecols='G:P', dtype={'Sociedad': 'str', 'Grupo de artículos': 'str', 'Jerarquia 1': 'str', 'Jerarquía 2 ': 'str', 'Jerarquía 3': 'str'})
df.columns = df.columns.str.strip()  # Elimina espacios en blanco al inicio y final de cada nombre de columna
df = df[df['Jerarquía 2'] != 'USADA']

df = df.rename(columns={
    'Grupo artículos': 'Grupo de artículos'})

if 'Denom.norma' in df.columns:
    df = df.rename(columns={
        'Item Est. Denominador': 'Item Estratégico',
        'Denom.norma': 'Material'})

columnas_fob = ['Sociedad', 'Grupo de artículos', 'Jerarquia 1', 'Jerarquía 2', 'Jerarquía 3', 'Material', 'Ultimo FOB']

df = pl.from_pandas(df)
print(df.head(1)) # LE FALTA SOCIEDAD
df = df.drop([col for col in df.columns if "Unnamed" in col])
print(df.columns)
df = df.with_columns(pl.coalesce(pl.col('UCOC - USD'), pl.col('UCCM - USD')).alias('Ultimo FOB')).drop(['UCOC - USD', 'UCCM - USD']).select(columnas_fob)

dfs_ini.append(df)

df_mat = pd.read_excel(paths_fob[1], sheet_name='Table', skiprows=14, usecols='G:J', dtype={'Sociedad': 'str', 'Grupo de artículos': 'str', 'Jerarquia 1': 'str', 'Jerarquía 2 ': 'str', 'Jerarquía 3': 'str'})
df_mat = pl.from_pandas(df_mat)
df_mat = df_mat.drop([col for col in df_mat.columns if "Unnamed" in col])

print(df_mat.columns)
print(df_status.columns)
df_mat = df_mat.join(df_status.select(["Sociedad", "Grupo de artículos", 'Jerarquia 1', 'Jerarquía 2',
       'Jerarquía 3', 'Item Estratégico', 'Material']), on='Material', how='outer')
df_mat = df_mat.select("Sociedad", "Grupo de artículos", 'Jerarquia 1', 'Jerarquía 2',
       'Jerarquía 3', 'Item Estratégico', 'Material','UCCM - USD','UCOC - USD').drop('Item Estratégico').with_columns(pl.coalesce(pl.col('UCOC - USD'), pl.col('UCCM - USD')).alias('Ultimo FOB')).drop(['UCOC - USD','UCCM - USD'])

print(df_mat.head(1))
df = df.select(columnas_fob)
dfs_ini.append(df_mat)

if sociedad == 1000:
    df = pd.read_excel(paths_fob[2], sheet_name='FOB Total Motos', dtype={'Den. Estandar': 'str'})
    df.columns = df.columns.str.strip()  # Elimina espacios en blanco al inicio y final de cada nombre de columna
    df = df[df['Jerarquía 2'] != 'USADA']

    df = pl.from_pandas(df).rename({'G.A': 'Grupo de artículos',
                                    'Den. Estandar': 'Material',
                                    'FOB': 'Ultimo FOB'}).with_columns(pl.lit('1000').alias('Sociedad')).select(['Sociedad', 'Grupo de artículos', 'Jerarquía 1', 'Jerarquía 2', 'Jerarquía 3', 'Material'])

for dxs in dfs_ini:
    print(dxs.columns)

df_fobs = pl.concat(dfs_ini)
df_fobs = df_fobs.with_columns([(pl.col("Sociedad").cast(str) + "_" +
                                 pl.col("Grupo de artículos").cast(str) + "_" +
                                 pl.col("Jerarquia 1").cast(str) + "_" +
                                 pl.col("Jerarquía 2").cast(str) + "_" +
                                 pl.col("Jerarquía 3").cast(str) + "_" +
                                 pl.col("Material").cast(str)).alias("ID")
                                ])

print(df_fobs['Grupo de artículos'].unique().to_list())

print(df_fobs.head(1))

df_prov = pl.read_excel(rf"C:\Users\mgreco\OneDrive - chacomer.com.py\Ppto Compras\Datos\Proveedores.xlsx", sheet_name='Proveedor Denominador')

print(df_prov)