from math import floor, ceil
import polars as pl
import pandas as pd
import numpy as np
import time
from datetime import datetime
from sqlalchemy import create_engine, false

test = False

sociedad_list = [1000]

start_time = time.time()
# Aumento_x_Jer = False
today = datetime.today()
mes_today = today.month
año_today = today.year

if test:
    mes_today = 11
    año_today = 2025


# mes_inicial = mes_today  # Mes inicial (e.g., enero = 1)
anio_base = 2025
mes_inicial = (año_today - anio_base) * 12 + mes_today
mes_final_calculo = mes_inicial - 1
mes_inicio_calculo = mes_final_calculo - 11
version = "F0" + str(mes_today) + "-" + str(año_today) if mes_today < 10 else "F" + str(mes_today) + "-" + str(año_today)
print(f"Versión de presupuesto: {version}")
version_año = año_today
meses_dict = {
    
    3: '1/3/2025',
    4: '1/4/2025',
    5: '1/5/2025',
    6: '1/6/2025',
    7: '1/7/2025',
    8: '1/8/2025',
    9: '1/9/2025',
    10: '1/10/2025',
    11: '1/11/2025',
    12: '1/12/2025',
    13: '1/1/2026',
    14: '1/2/2026',
    15: '1/3/2026',
    16: '1/4/2026',
    17: '1/5/2026',
    18: '1/6/2026',
    19: '1/7/2026',
    20: '1/8/2026',
    21: '1/9/2026',
    22: '1/10/2026',
    23: '1/11/2026',
    24: '1/12/2026',
    25: '1/1/2027',
    26: '1/2/2027',
    27: '1/3/2027',
    28: '1/4/2027',
    29: '1/5/2027',
    30: '1/6/2027',
    31: '1/7/2027',
    32: '1/8/2027',
    33: '1/9/2027',
    34: '1/10/2027',
    35: '1/11/2027',
    36: '1/12/2027',
    37: '1/1/2028',
    38: '1/2/2028',
    39: '1/3/2028',
    40: '1/4/2028',
    41: '1/5/2028',
    42: '1/6/2028',
    43: '1/7/2028',
    44: '1/8/2028',
    45: '1/9/2028',
    46: '1/10/2028',
    47: '1/11/2028',
    48: '1/12/2028'
}
df_meses = pl.DataFrame([(k, v) for k, v in meses_dict.items()], schema=["Mes", "Fecha"], orient='row')
crec_original = False
mes_menos = False # Resta un mes a la meta de stock >= 5
aumento_motos = False
ejec_ventas = True # Ajusta el ppto en función a la tendencia de venta
porc_aumento = 1.10
error_sort = False # HACER QUE ESTE SIEMPRE SEA FALSO
suavizado = False
parche_dfx43 = False # HACER QUE ESTE SIEMPRE SEA FALSO
base_pagos = True # GUARDAR LA BASE DE PAGOS
excel = False # GUARDAR EN EXCEL LA COMPRA POR SKU
venta_ultimos_12 = False
eliminar_ppto_prox_año = False
output_año_completo = False # Si es False, solo guarda desde el mes en curso en adelante

disminucion_meta_meses = True
items_a_disminuir = ['A']
meses_a_disminuir = 1

plazos_fletes = pl.read_excel(r"C:\Users\mgreco\OneDrive - chacomer.com.py\Ppto Compras\Datos\CONDICION DE PAGOS PROVEEDORES FLETES.xlsx", sheet_name='Plazos').select(['Forwarder', 'Plazo'])

# plazos_fletes2 = pl.read_excel(r"C:\Users\mgreco\OneDrive - chacomer.com.py\Archivos de Francisco Aguilera - PPTO-FLETE.xslx", sheet_name='ACREEDORES')

engine_shipping = create_engine(f"mysql+pymysql://chacomer_user:chacomer2025!@192.168.12.80:3306/shipping_insights")

print("Comenzando el proceso.")

query = """
        WITH max_dates AS (
            SELECT
                SUBSTRING_INDEX(SUBSTRING_INDEX(sq.port_of_loading, ' ', 1), ',', 1) AS puerto,
                MAX(DATE(sq.fecha_scraped)) AS max_fecha
            FROM shipping_quotes sq
            GROUP BY SUBSTRING_INDEX(SUBSTRING_INDEX(sq.port_of_loading, ' ', 1), ',', 1)
        )
        SELECT
            puerto,
            max_fecha,
            tipo_contenedor,
            precio_minimo,
            precio_maximo,
            precio_promedio
        FROM (
            SELECT
                SUBSTRING_INDEX(SUBSTRING_INDEX(s.port_of_loading, ' ', 1), ',', 1) AS puerto,
                max_dates.max_fecha,
                '20' AS tipo_contenedor,
                MIN(s.`20gp_price`) AS precio_minimo,
                MAX(s.`20gp_price`) AS precio_maximo,
                AVG(s.`20gp_price`) AS precio_promedio
            FROM shipping_quotes s
            JOIN max_dates
              ON SUBSTRING_INDEX(SUBSTRING_INDEX(s.port_of_loading, ' ', 1), ',', 1) = max_dates.puerto
             AND DATE(s.fecha_scraped) = max_dates.max_fecha
            WHERE s.`20gp_price` > 0 AND s.`20gp_price` < 13000
            GROUP BY puerto, tipo_contenedor, max_dates.max_fecha

            UNION ALL

            SELECT
                SUBSTRING_INDEX(SUBSTRING_INDEX(s.port_of_loading, ' ', 1), ',', 1) AS puerto,
                max_dates.max_fecha,
                '40HQ' AS tipo_contenedor,
                MIN(s.`40hq_price`) AS precio_minimo,
                MAX(s.`40hq_price`) AS precio_maximo,
                AVG(s.`40hq_price`) AS precio_promedio
            FROM shipping_quotes s
            JOIN max_dates
              ON SUBSTRING_INDEX(SUBSTRING_INDEX(s.port_of_loading, ' ', 1), ',', 1) = max_dates.puerto
             AND DATE(s.fecha_scraped) = max_dates.max_fecha
            WHERE s.`40hq_price` > 0 AND s.`40hq_price` < 13000
            GROUP BY puerto, tipo_contenedor, max_dates.max_fecha
        ) AS combinado
        """

# Ejecutar la consulta y traer los resultados a un DataFrame
shpp_cost = pd.read_sql(query, engine_shipping)
shpp_cost = pl.from_pandas(shpp_cost).rename({'tipo_contenedor': 'Tipo Contenedor'})
print(shpp_cost.head())

for boo in [False]: # , False
    Aumento_x_Jer = boo
    for soc in sociedad_list: # , 2000
        sociedad = soc

        if test:
            nameS = f'Status {sociedad}-{mes_today}-{año_today} TEST.parquet'
            nameP = f'Ppto {sociedad}-{mes_today}-{año_today} TEST.parquet'
        else:
            nameS = f'Status {sociedad}-{mes_today}-{año_today}.parquet'
            nameP = f'Ppto {sociedad}-{mes_today}-{año_today}.parquet'

        if soc == 1000:
            contenedores_path = r"C:\Users\mgreco\OneDrive - chacomer.com.py\Ppto Compras\Contenedores por Fecha Embarque.xlsm"
        elif soc == 2000:
            contenedores_path = r"C:\Users\mgreco\OneDrive - chacomer.com.py\Ppto Compras\Contenedores por Fecha Embarque Comagro.xlsm"
        elif soc == 6000:
            contenedores_path = r"C:\Users\mgreco\OneDrive - chacomer.com.py\Ppto Compras\Datos\Atlantic\Contenedores por Fecha Embarque Atlantic.xlsm"
        elif soc == 7000:
            contenedores_path = r"C:\Users\mgreco\OneDrive - chacomer.com.py\Ppto Compras\Datos\ALAS\Contenedores por Fecha Embarque ALAS.xlsm"
        else:
            pass

        pd.set_option('display.max_columns', 30)

        columnas_eliminar = ['Cant. OC', 'Cant. Cont. s/ Valor', 'Cant. Cont. s/ Cant.', 'Valor FOB x Cont.']

        conte_mat = pd.read_excel(contenedores_path, sheet_name='Contenedores Mat', usecols='A:P', skiprows=2).drop(
            columns=columnas_eliminar)

        if sociedad in [1000, 2000]:
            conte_den = pd.read_excel(contenedores_path, sheet_name='Contenedores Den', usecols='A:P', skiprows=2).drop(
                columns=columnas_eliminar).rename(columns={'Denominador Estandar': 'Material'})
            conte_den = pl.from_pandas(conte_den)

        conte_mat = pl.from_pandas(conte_mat)

        if sociedad in [1000, 2000]:
            contenedores = pl.concat([conte_mat, conte_den])  # Solo para SAE y Comagro
        else:
            contenedores = conte_mat
        

        columnas_eliminar = ['Sociedad', 'Grupo de artículos', 'Jerarquía 1', 'Jerarquía 2', 'Jerarquía 3', 'Material']

        contenedores = (contenedores
                        .with_columns(pl.lit(sociedad).alias('Sociedad'))
                        .with_columns(
            (pl.col('Sociedad').cast(pl.Utf8) + pl.col('Grupo de artículos').cast(pl.Utf8)
             + pl.col('Jerarquía 1').cast(pl.Utf8) + pl.col('Jerarquía 2').cast(pl.Utf8)
             + pl.col('Jerarquía 3').cast(pl.Utf8) + pl.col('Material').cast(pl.Utf8)).alias('ID'))
                        .sort('Valor FOB OC', descending=True).group_by('ID').first())
              
        # print(contenedores.columns)
        contenedores = (contenedores
                        .with_columns(
            (pl.col('Sociedad').cast(pl.Utf8) + pl.col('Grupo de artículos').cast(pl.Utf8)
             + pl.col('Jerarquía 1').cast(pl.Utf8) + pl.col('Jerarquía 2').cast(pl.Utf8)
             + pl.col('Jerarquía 3').cast(pl.Utf8)).alias('IDJ3'))
                        .select(['IDJ3', 'ID', 'Tipo de Embarque', 'Tipo Contenedor', 'Puerto de Embarque', 'Forwarder',
                                 'Cant. x Contenedor']).sort(
            ['IDJ3', 'ID', 'Puerto de Embarque', 'Forwarder', 'Cant. x Contenedor'],
            descending=[False, False, False, False, True])
                        )



        # print(contenedores['Cant. x Contenedor'].head())

        contenedores = contenedores.with_columns(
            [pl.col("Puerto de Embarque").replace("XINGANG", "TIANJIN").alias("Puerto de Embarque"),
             pl.col("Tipo Contenedor").replace({"40NOR": "40HQ", "40 HC": "40HQ", "40": "40HQ"}).alias(
                 "Tipo Contenedor")]).rename({'Puerto de Embarque': 'puerto'})

        contenedores = contenedores.join(shpp_cost, on=['puerto', 'Tipo Contenedor'], how='left')

        sociedad_dict = {1000: 'SAE', 2000: 'Comagro', 6000: 'Atlantic', 7000: 'Alas'}

        sociedad_name = sociedad_dict.get(sociedad, "SAE")
        tipo_ppto = "Esc. Original" if Aumento_x_Jer else "Esc. Base"
        tipo_ppto = tipo_ppto + " -1M" if mes_menos else tipo_ppto # Menos 1 mes
        tipo_ppto = tipo_ppto + " con aumento MSKEN" if aumento_motos else tipo_ppto
        tipo_ppto = tipo_ppto.replace('Original','Ppto. Corr.').replace('Base','Ppto. Corr.') if ejec_ventas else tipo_ppto
        tipo_ppto = tipo_ppto + " Original" if error_sort else tipo_ppto
        tipo_ppto = "Esc. Venta Últ. 12M" if venta_ultimos_12 else tipo_ppto
        tipo_ppto = tipo_ppto + f" sin año {mes_today + 1}" if eliminar_ppto_prox_año else tipo_ppto

        if disminucion_meta_meses:
            tipo_ppto = tipo_ppto + f" -{meses_a_disminuir}M Meta Mes IE={items_a_disminuir[0]}" if items_a_disminuir else tipo_ppto

        columnas = ['ID', 'Cantidad Stock', 'A Embarcar', 'Embarques', 'Meta Mes',
                    'Meta a Emb', 'Meta Emb', 'LT', 'Grupo artículos', 'Jerarquia 1',
                    'Jerarquía 2', 'Jerarquía 3', 'Item Estratégico', 'Material',
                    'Mat Desc.', 'Metarial o Denominador', 'Stock Valorado']

        print(f'Preprocesando datos para la Sociedad {soc}, {tipo_ppto}...')
        # Cargar datos (asegúrate de que los archivos existan y tengan las columnas correctas)

        path_s = nameS
        print(f"Leyendo archivo: {path_s}")
        status = pl.read_parquet(path_s)
        # quitar ID = 1000ELELECTCOCCIMICR0000EMDN20S5MLW
        status = status.filter(pl.col('ID') != '1000ELELECTCOCCIMICR0000EMDN20S5MLW')

        if disminucion_meta_meses:
            # Disminuir la meta de los meses especificados para los items estratégicos indicados en status
            for sku in items_a_disminuir:
                status = status.with_columns(
                    pl.when((pl.col('Item Estratégico') == sku) & (pl.col('Meta Mes') > 1))
                    .then(pl.col('Meta Mes') - 1)  # Disminuir la meta en un 10%
                    .otherwise(pl.col('Meta Mes'))
                    .alias('Meta Mes')
                )

        skus = ['H12010981', 'H5860261']
        print(status.filter(pl.col('ID').str.contains('|'.join(skus))).select(['ID', 'Proveedor', 'Origen', 'Meta Mes', 'Meta a Emb', 'Meta Emb']))

        path_p = nameP
        print(f"Leyendo archivo: {path_p}")
        ppto = pl.read_parquet(path_p).drop_nulls(subset=["Mes"])

        # Replace Cant_Vend = 0 with nulls
        ppto = ppto.with_columns(pl.when(pl.col("Cant_Vend") == 0).then(None).otherwise(pl.col("Cant_Vend")).alias("Cant_Vend"))
        # quitar duplicados
        ppto = ppto.filter(pl.col('ID') != '1000ELELECTCOCCIMICR0000EMDN20S5MLW')

        df_pptof = ppto.filter(pl.col("Material").is_in(['59012110'])).select(['Material','Mes','Ppto','Cant_Vend'])
        print(df_pptof)

        # elif sociedad == 2000:
        #     status = pl.read_parquet("Status Comagro.parquet")
        #     ppto = pl.read_parquet("Ppto Comagro.parquet").drop_nulls(subset=["Mes"])
        # else:
        #     status = pl.read_parquet("Status.parquet")
        #     ppto = pl.read_parquet("Ppto SAE New.parquet").drop_nulls(subset=["Mes"])

        GTR = 'MSMSKENMOTOCTRABAJO0A59012110'
        s_id = None  # str(GTR) #'ELELECTREFRIHELAFRSEADFX43' # 'MSMSKENMOTOCTRABAJO0A59012110' # 'BIBICACMTB29PRO99000A41017400' #'ELELECTREFRIHELAFRSEADFX43' #'ELELECTCOCCICAMPPURIBEJSEP365TBKS' # 'ELELECTREFRIHELAFRSEADFX43' #'RMRMAC0CASCOSHIRECONA995353CRUXLI00M' # None #'ELELECTCOCCAMPEXTRBEJWL607EXI' #None #'MSMSKENMOTOCTRABAJO0A59012110' # 'ELELECTELEPQASPI0000AERG36' #'ELELECTREFRIHELAFRSEADFX43'
        names = False

        print('Archivos leídos.')
        print(status['Meta Mes'].unique())
        sin_sol_bin = False
        ppto = ppto.with_columns(pl.col("Mes").cast(pl.Int32))
        print(status.columns)

        status = status.drop('Meta Emb').rename({'Meta Transito': 'Meta Emb'}) # Finalmente se usa la meta del Proveedor, no de la jerarquia

        if eliminar_ppto_prox_año:
            ppto = ppto.filter(pl.col('Mes') <= 24)  # Eliminar meses de 2027 y 2028


        if sociedad not in [6000]:


            status = status.with_columns([pl.when( (pl.col('Proveedor').str.starts_with('1')) | (pl.col('Proveedor').is_null()) ).then(0.5).otherwise(pl.col('Meta Emb')).alias('Meta Emb'),
                                        pl.when( (pl.col('Proveedor').str.starts_with('1')) | (pl.col('Proveedor').is_null()) ).then(0.5)
                                        .when(pl.col('Grupo de artículos') == 'PQ').then(pl.col('Meta a Emb')/2).otherwise(pl.col('Meta a Emb')).alias('Meta a Emb'), ######### CUANDO PQ SE CORRIJA, SACAR LA DIVISIÓN
                                        pl.when( (pl.col('Proveedor').str.starts_with('1')) | (pl.col('Proveedor').is_null()) ).then(1).when( pl.col('Item Estratégico') == "U").then(0)
                                        .otherwise(pl.col('Meta Mes')).alias('Meta Mes')])
            

        # print(status['Meta Mes'].unique())

        if mes_menos:
            status = status.with_columns(pl.when( (pl.col('Meta Mes') >= 4) & (pl.col('Meta Mes') < 5) ).then(pl.col('Meta Mes') - 0.5)
                                         .when(pl.col('Meta Mes') >= 5).then(pl.col('Meta Mes') - 1)
                                         .otherwise(pl.col('Meta Mes')).alias('Meta Mes')
                                         )

        if parche_dfx43:
            status = status.with_columns([pl.when(pl.col('Proveedor') == '202537').then(1).otherwise(pl.col('Meta Emb')).alias('Meta Emb')])

        mes_año_actual_inicio = (año_today - anio_base) * 12 + 1  # Ene del año actual (ej: 13 para 2026)
        mes_año_actual_fin = mes_año_actual_inicio + 11             # Dic del año actual (ej: 24 para 2026)

        if ejec_ventas:
            ejec_ppto = (
                ppto
                .filter(
                    (pl.col('Cant_Vend').is_not_null()) &
                    (pl.col('Mes') >= mes_inicio_calculo) &
                    (pl.col('Mes') <= mes_final_calculo) &
                    (pl.col('Ppto').is_not_null())
                )
                .group_by('ID')
                .agg([
                    pl.col('Cant_Vend').sum().alias('Total_Cant_Vend'),
                    pl.col('Ppto').sum().alias('Total_Ppto')
                ])
                .with_columns(
                    (
                        (pl.col('Total_Cant_Vend') / pl.col('Total_Ppto'))
                        .replace(float('inf'), 1.0)
                        .replace(float('-inf'), 1.0)
                        .fill_null(1.0)
                        .fill_nan(1.0)
                        .alias('Ejecucion')
                    )
                )
            ).select(['ID', 'Ejecucion'])

            print('Conectando ajuste de presupuesto según ejecución.')
            ejec_ppto = (ejec_ppto.with_columns((pl.col('Ejecucion') - 1).alias('Aumento Final'))
                         .with_columns(pl.when(pl.col('Aumento Final') > 0.5).then(0.5).otherwise(pl.col('Aumento Final'))
                         .alias('Aumento Final'))
                         )

            ppto = ppto.join(ejec_ppto, on='ID', how='left').with_columns(pl.when(pl.col('ID').str.contains('ELHAU')).then(pl.col('Ppto'))

                                                                          .otherwise(
                                                                              pl.when((pl.col('Mes') >= mes_año_actual_inicio) & (pl.col('Mes') <= mes_año_actual_fin)).then(pl.col('Ppto') * (1 + pl.col('Aumento Final')))
                                                                              .otherwise(pl.col('Ppto'))).alias('Ppto')).unique()   ###### ESTA PARTE ES NUEVA"!!!!!!!
            # print(ppto.filter((pl.col('ID').str.contains('59012249')) & (pl.col('Mes').is_in(range(1, 10)))))

        if aumento_motos:
            ppto = ppto.with_columns(pl.when( (pl.col('Grupo de artículos') == 'MS') & (pl.col('Jerarquía 1') == 'MSKEN') )
                                     .then(pl.col('Ppto') * porc_aumento)
                                     .otherwise(pl.col('Ppto').alias('Ppto'))
                                     )

        if s_id is not None:
            ppto_aux = ppto.with_columns(pl.col('ID') == s_id)
            # status = status[status['ID'] == s_id]
            aux_str = s_id
        else:
            aux_str = 'Total'

        for col in ["Cantidad Stock", "A Embarcar", "Embarques", "Meta Mes", "Meta a Emb", "Meta Emb"]:
            status = (status.with_columns(
                pl.col(col).cast(pl.Float64).fill_null(0)  # Convierte la columna a float y llena nulos con 0
                # .ceil()  # Aplica el redondeo hacia arriba      ####################### COMENTAR DE NUEVO!
                # .cast(pl.Int64)  # Luego, convierte a entero
            ))

        # print(status.columns)
        # detectar si hay duplicados en status
        dup_status = status.unique().filter(pl.col('ID').is_duplicated()).sort('ID')

        print(dup_status.head(20))
        print(dup_status['ID'].unique())


        print(f'Duplicados en Status: {dup_status.height}')
        dup_status.write_excel(f'Duplicados.xlsx')

        status = status.unique()

        status_dict = status.select(
            ["ID", "Cantidad Stock", "A Embarcar", "Embarques", "Meta Mes", "Meta a Emb", "Meta Emb"]
        ).unique().to_pandas().set_index('ID').to_dict(orient='index')


        origen_dict = status.select(['ID','Proveedor', 'Nombre Proveedor', 'Origen']).to_pandas().set_index('ID').to_dict(
            orient='index')

        ppto = ppto.with_columns(pl.col('Mes').cast(pl.Int32))

        # Crear nuevas columnas ID2 e ID1
        ppto = ppto.with_columns([
            pl.col('ID').str.slice(0, 16).alias('ID2'),
            pl.col('ID').str.slice(0, 11).alias('ID1'),
        ])

        ppto = ppto.with_columns(pl.coalesce(pl.col('Cant_Vend'), pl.col('Ppto')).alias('Ppto'))

        # df_pptof = ppto.filter(pl.col("Material").is_in(['59012110'])).select(['Material','Mes','Ppto','Cant_Vend'])
        # print(df_pptof)

        # print(ppto.filter((pl.col('ID').str.contains('59012110')) & (pl.col('Mes').is_in(range(1, 7)))).select(['Mes','Cant_Vend','Ppto']))

        # Asegurarse de que 'Ppto' es un tipo de dato float
        ppto = ppto.with_columns(pl.col('Ppto').cast(pl.Float64))

        # df_pptof = ppto.filter(pl.col("Material").is_in(['59012110'])).select(['Material','Mes','Ppto','Cant_Vend'])
        # print(df_pptof)

        # print(ppto.filter(pl.col('ID').str.contains('2000RARESOLWST0000000000100478')).sort(['ID','Mes']).select(['ID','Mes','Ppto']))

        # Filtrar por ID, si es necesario
        if s_id is not None:
            ppto = ppto.filter(pl.col('ID') == s_id)

        ############# ESCENARIO VENTA ÚLTIMOS 12 MESES ##############

        if venta_ultimos_12:
            print('Aplicando escenario Venta Últimos 12 Meses...')

            # Rangos de meses por año (basados en anio_base)
            mes_inicio_año_actual = (año_today - anio_base) * 12 + 1   # 13 para 2026
            mes_fin_año_actual    = mes_inicio_año_actual + 11           # 24 para 2026
            mes_inicio_año_sig    = mes_inicio_año_actual + 12           # 25 para 2027
            mes_fin_año_sig       = mes_fin_año_actual + 12              # 36 para 2027

            # Leer el parquet de enero del año actual para obtener las ventas ejecutadas del año anterior (meses 1-12)
            name_enero = f'Ppto {sociedad}-1-{año_today}.parquet'
            print(f'Leyendo ventas ejecutadas del año anterior desde: {name_enero}')
            ppto_enero = (
                pl.read_parquet(name_enero)
                .drop_nulls(subset=['Mes'])
                .with_columns(pl.col('Mes').cast(pl.Int32))
                .with_columns(
                    pl.when(pl.col('Cant_Vend') == 0).then(None).otherwise(pl.col('Cant_Vend')).alias('Cant_Vend')
                )
            )

            # Ventas ejecutadas del año anterior: meses 1-12
            ventas_año_anterior = ppto_enero.filter(
                (pl.col('Mes') >= 1) & (pl.col('Mes') <= mes_inicio_año_actual - 1)
            ).select(['ID', 'Mes', 'Cant_Vend'])

            # Para items IE = "N" con meses sin venta: promedio de meses CON venta
            item_estrategico_df = status.select(['ID', 'Item Estratégico']).unique()
            ventas_con_ie = ventas_año_anterior.join(item_estrategico_df, on='ID', how='left')

            promedio_ne = (ventas_con_ie
                .filter(pl.col('Item Estratégico') == 'N')
                .group_by('ID')
                .agg([
                    pl.col('Cant_Vend').mean().alias('Promedio_Venta'),
                    pl.col('Cant_Vend').is_null().sum().alias('Meses_Sin_Venta')
                ])
                .filter(pl.col('Meses_Sin_Venta') > 0)
                .select(['ID', 'Promedio_Venta'])
            )

            # Mapear ventas año anterior (mes 1-12) → año actual (mes 13-24), con promedio para IE="N"
            ventas_mapeadas = (
                ventas_año_anterior
                .with_columns((pl.col('Mes') + (mes_inicio_año_actual - 1)).alias('Mes'))  # mes 1→13, ..., 12→24
                .join(promedio_ne, on='ID', how='left')
                .with_columns(
                    pl.when(pl.col('Promedio_Venta').is_not_null())
                    .then(pl.col('Promedio_Venta'))
                    .otherwise(pl.col('Cant_Vend'))
                    .alias('Ppto_v12')
                )
                .select(['ID', 'Mes', 'Ppto_v12'])
            )

            # Guardar ppto actual (sin modificar) como fuente para el desfase de 2027 y 2028
            ppto_actual = ppto.with_columns(pl.col('Mes').cast(pl.Int32))

            # 2026 (mes 13-24): ventas reales del año anterior; fallback al Ppto actual si el ID no está
            ppto_2026_nuevo = (
                ppto_actual.filter(
                    (pl.col('Mes') >= mes_inicio_año_actual) & (pl.col('Mes') <= mes_fin_año_actual)
                ).select(['ID', 'Mes', 'Ppto'])
                .join(ventas_mapeadas, on=['ID', 'Mes'], how='left')
                .with_columns(
                    pl.when(pl.col('Ppto_v12').is_not_null())
                    .then(pl.col('Ppto_v12'))
                    .otherwise(pl.col('Ppto'))
                    .alias('Ppto')
                )
                .select(['ID', 'Mes', 'Ppto'])
            )

            # 2027 (mes 25-36): tomar Ppto 2026 del archivo actual y desplazar +12
            ppto_2027_nuevo = (
                ppto_actual.filter(
                    (pl.col('Mes') >= mes_inicio_año_actual) & (pl.col('Mes') <= mes_fin_año_actual)
                )
                .with_columns((pl.col('Mes') + 12).alias('Mes'))
                .select(['ID', 'Mes', 'Ppto'])
            )

            # 2028 (mes 37-48): tomar Ppto 2027 del archivo actual y desplazar +12
            ppto_2028_nuevo = (
                ppto_actual.filter(
                    (pl.col('Mes') >= mes_inicio_año_sig) & (pl.col('Mes') <= mes_fin_año_sig)
                )
                .with_columns((pl.col('Mes') + 12).alias('Mes'))
                .select(['ID', 'Mes', 'Ppto'])
            )

            # Meses del año anterior (1-12): mantener sin cambios
            ppto_hasta_hoy = ppto_actual.filter(
                pl.col('Mes') <= mes_inicio_año_actual - 1
            ).select(['ID', 'Mes', 'Ppto'])

            # Reconstruir ppto completo con el desfase aplicado
            ppto = pl.concat([
                ppto_hasta_hoy,
                ppto_2026_nuevo,
                ppto_2027_nuevo,
                ppto_2028_nuevo,
            ], how='vertical')

            print('Escenario Venta Últimos 12 Meses aplicado.')

        ############# AUMENTO POR JERARQUÍA ##############

        if Aumento_x_Jer:
            print('Calculando aumentos.')
            if sociedad == 2000:
                path = fr'C:\Users\mgreco\OneDrive - chacomer.com.py\Ppto Compras\Datos\Comagro\Crec Porcentual Para calculo de Aumento 2026 COMAGRO.xlsm'
            else:
                if crec_original:
                    path = fr'\\NTB-0526\Users\mgreco\Downloads\Crec Porcentual Para calculo de Aumento 2026.xlsm'
                else:
                    path = fr'C:\Users\mgreco\OneDrive - chacomer.com.py\Ppto Compras\Datos\Chacomer SAE\Crec Porcentual Para calculo de Aumento 2026.xlsm' #fr'\\NTB-0526\Users\mgreco\Downloads\Crec Porcentual Para calculo de Aumento 2026.xlsm'

            # Es posible hacer esto, pero dado que ya es un DataFrame en pandas, convertimos a Polars al final
            df_aumento = pd.read_excel(path, sheet_name='Table', skiprows=14, usecols='G:P')
            df_aumento = pl.from_pandas(df_aumento).with_columns(pl.lit(sociedad).alias('Sociedad'))

            # Crear las columnas 'ID2' e 'ID1' en Polars
            df_aumento = df_aumento.with_columns([
                (pl.col('Sociedad').cast(pl.Utf8) + pl.col('Grupo de artículos').cast(pl.Utf8) + pl.col(
                    'Jerarquía 1').cast(pl.Utf8) + pl.col('Jerarquía 2').cast(pl.Utf8)).alias('ID2'),
                (pl.col('Sociedad').cast(pl.Utf8) + pl.col('Grupo de artículos').cast(pl.Utf8) + pl.col(
                    'Jerarquía 1').cast(pl.Utf8)).alias('ID1'),
            ])
            # print(df_aumento)

            # Realizar los join en Polars
            ppto = ppto.join(df_aumento[['ID2', 'Meta  Final']].rename({'Meta  Final': 'Meta J2'}), on='ID2',
                             how='left')
            ppto = ppto.join(df_aumento.filter(pl.col('Jerarquía 2') == 'Resultado')[['ID1', 'Meta  Final']].rename({'Meta  Final': 'Meta J1'}), on='ID1',
                             how='left')
            ppto = ppto.join(df_aumento.filter(pl.col('Jerarquía 1') == 'Resultado')[['Grupo de artículos', 'Meta  Final']].rename({'Meta  Final': 'Meta GA'}),
                             on='Grupo de artículos', how='left')

            # Calcular 'Aumento Final'
            ppto = ppto.with_columns([
                (pl.coalesce(pl.col('Meta J2'), pl.col('Meta J1'), pl.col('Meta GA'))).alias('Aumento Final')
            ])

            ppto = ppto[['ID', 'Mes', 'Ppto', 'Aumento Final']].unique()

            print('Aumentos anexados.')
        else:
            ppto = ppto[['ID', 'Mes', 'Ppto']].unique()

        print('Revisando duplicados en ppto...')
        df_pptof = ppto.filter(pl.col("ID").str.contains('59012110')).select(['Mes','Ppto']).sort('Mes').head(12)
        df_pptof = ppto.filter(pl.col("ID").str.contains('59012110')).select(['Mes','Ppto']).sort('Mes').tail(12)

        print(df_pptof)


        if sociedad in [1000, 2000, 6000, 7000]:

            # Asegurarnos de que 'Mes' sea Int64
            ppto = ppto.with_columns(pl.col('Mes').cast(pl.Int64))

            # Verificar si ya existen datos para 2027 (meses 25-36) en el ppto
            # Cuando venta_ultimos_12=True el desfase ya fue construido arriba — saltar generación
            tiene_2027 = venta_ultimos_12 or (ppto.filter((pl.col('Mes') >= 25) & (pl.col('Mes') <= 36) & pl.col('Ppto').is_not_null() & (pl.col('Ppto') > 0)).height > 0)

            if tiene_2027:
                print('Ppto 2027 ya existe en los datos — se omite la generación automática.')
            else:
                print('Creando Ppto 2027...')

            if not tiene_2027:
                # Filtrar los datos base (meses hasta 24)
                base_data = ppto.filter(pl.col('Mes') <= 24)
                base_data = base_data.with_columns([(pl.col('Mes') + 12).alias('Mes Base'),
                                                    (pl.col('Ppto').alias('Ppto Base'))]).filter(pl.col('Mes Base') >= 25)

                # Crear meses nuevos (25 a 36) como Int64
                meses_nuevos = pl.DataFrame({'Mes': range(25, 37)}).with_columns(pl.col('Mes').cast(pl.Int64))

                # Cruzar IDs únicos con meses nuevos
                ids_unicos = ppto.select('ID').unique()
                proyeccion_base = ids_unicos.join(meses_nuevos, how='cross')

                # Calcular el nuevo presupuesto con manejo de nulos
                if Aumento_x_Jer:
                    # Unir con los datos base para obtener el 'Ppto' del mes anterior (Mes - 12)
                    proyeccion = proyeccion_base.join(
                        base_data.select(['ID', 'Mes Base', 'Ppto Base', 'Aumento Final']),
                        left_on=['ID', pl.col('Mes').cast(pl.Int64)],
                        right_on=['ID', 'Mes Base'],
                        how='left'
                    )
                    proyeccion = proyeccion.with_columns(
                        (pl.col('Ppto Base') * (1 + pl.col('Aumento Final'))).cast(pl.Float64).alias('Ppto')
                    ).select(['ID', 'Mes', 'Ppto'])
                else:
                    proyeccion = proyeccion_base.join(
                        base_data.select(['ID', 'Mes Base', 'Ppto Base']),
                        left_on=['ID', pl.col('Mes').cast(pl.Int64)],
                        right_on=['ID', 'Mes Base'],
                        how='left'
                    )

                    print(proyeccion.filter(pl.col('ID').str.contains('TA5187665')).sort(['ID','Mes']).select(['ID','Mes','Ppto Base']))

                    proyeccion = proyeccion.with_columns(
                        (pl.col('Ppto Base') * 1.1).cast(pl.Float64).alias('Ppto')
                    ).select(['ID', 'Mes', 'Ppto'])

                    print(proyeccion.filter(pl.col('ID').str.contains('TA5187665')).sort(['ID','Mes']).select(['ID','Mes','Ppto']))

                # Concatenar con el DataFrame original
                # Si venta_ultimos_12=True, descartar primero los meses 25-36 existentes antes de agregar la proyección recalculada
                ppto_base = ppto.filter(pl.col('Mes') <= 24) if venta_ultimos_12 else ppto.select(['ID', 'Mes', 'Ppto'])
                ppto_final = pl.concat([ppto_base.select(['ID', 'Mes', 'Ppto']), proyeccion], how='vertical')

                print('Revisando duplicados en ppto...')
                df_pptof = ppto.filter(pl.col("ID").str.contains('54BF835V00P5')).select(['Mes','Ppto']).sort('Mes').tail(12)
                print(df_pptof)

                # Resultado final
                ppto = ppto_final

                print('Ppto 2027 creado!')



        # print(ppto.filter(pl.col('ID').str.contains('TA5187665')).sort(['ID','Mes']).select(['ID','Mes','Ppto']))

        print(ppto.filter((pl.col('ID').str.contains('LABEL4600/41')) & (pl.col('Mes') > 0)).sort(['Mes']))

        if not venta_ultimos_12:
            print('Creando Ppto 2028...')

            # Asegurarnos de que 'Mes' sea Int64
            ppto = ppto.with_columns(pl.col('Mes').cast(pl.Int64))

            print('Revisando duplicados en ppto...')
            df_pptof = ppto.filter(pl.col("ID").str.contains('LABEL4600/41')).select(['Mes','Ppto']).sort('Mes').tail(12)
            print(df_pptof)

            # Filtrar los datos base (meses hasta 36) 24
            base_data = ppto.filter(pl.col('Mes') <= 36)
            base_data = base_data.with_columns([(pl.col('Mes') + 12).alias('Mes Base'),
                                                (pl.col('Ppto').alias('Ppto Base'))]).filter(pl.col('Mes Base') >= 37)

            # Crear meses nuevos (37 a 48) como Int64 para 2028 range(37, 49)
            meses_nuevos = pl.DataFrame({'Mes': range(37, 49)}).with_columns(pl.col('Mes').cast(pl.Int64))

            # Cruzar IDs únicos con meses nuevos
            ids_unicos = ppto.select('ID').unique()
            proyeccion_base = ids_unicos.join(meses_nuevos, how='cross')

            # Unir con los datos base para obtener el 'Ppto' del mes anterior (Mes - 12)
            proyeccion = proyeccion_base.join(
                base_data.select(['ID', 'Mes Base', 'Ppto Base']),
                left_on=['ID', pl.col('Mes').cast(pl.Int64)],
                right_on=['ID', 'Mes Base'],
                how='left'
            )

            # Calcular el nuevo presupuesto con manejo de nulos
            proyeccion = proyeccion.with_columns(
                (pl.col('Ppto Base') * 1.1).cast(pl.Float64).alias('Ppto')
            ).select(['ID', 'Mes', 'Ppto'])

            # Concatenar con el DataFrame original
            ppto_final = pl.concat([ppto.select(['ID', 'Mes', 'Ppto']), proyeccion], how='vertical')

            # Resultado final
            ppto = ppto_final

            # print(ppto.filter((pl.col('ID').str.contains('59012110')) & (pl.col('Mes') > 0)).sort(['Mes']))

            print('Ppto 2028 creado!')
        else:
            print('Ppto 2028 ya incluido en el escenario Venta Últimos 12 Meses.')


        # print(ppto.filter(pl.col('ID').str.contains('TA5187665')).sort(['ID','Mes']).select(['ID','Mes','Ppto']).tail(5))



        print(ppto.filter(pl.col('ID').str.contains('LABEL4600/41')).sort(['ID','Mes']).select(['ID','Mes','Ppto']))



        
        # Lista de IDs

        ids = ppto.select("ID").unique().to_series().to_list()

        # Special ids
        if s_id is not None:
            ids = [s_id]

        # Pivot de ppto para tener, para cada ID, una fila con columnas de Mes 1 a XX
        ppto = ppto.unique()

        print('Revisando duplicados en ppto...')
        df_pptof = ppto.filter(pl.col("ID").str.contains('54BF835V00P5')).select(['Mes','Ppto']).sort('Mes').tail(12)
        print(df_pptof)

        duplicados = (
            ppto
            .group_by(["ID", "Mes"])
            .agg(pl.count().alias("recuento"))
            .filter(pl.col("recuento") > 1)
        )

        duplicados_ids = duplicados.select(["ID", "Mes"])

        filas_duplicadas = ppto.join(duplicados_ids, on=["ID", "Mes"], how="inner").sort(['ID','Mes'])

        # Imprimir solo IDs
        print('IDs con filas duplicadas en ppto:')
        IDs_duplicados = filas_duplicadas.select('ID').unique().to_series().to_list()
        # print(IDs_duplicados)

        # Para duplicados: por cada (ID, Mes), conservar la fila con mayor Ppto (no nulo)
        # Esto maneja: una con Ppto y otra sin; o ambas con Ppto (toma el mayor)
        ppto_IDs_dup = (
            ppto.filter(pl.col("ID").is_in(IDs_duplicados))
            .sort(["ID", "Mes", "Ppto"], descending=[False, False, True], nulls_last=True)
            .group_by(["ID", "Mes"], maintain_order=True)
            .first()
        )

        ppto = ppto.filter(~pl.col("ID").is_in(IDs_duplicados)).extend(ppto_IDs_dup)

        print('Después de eliminar duplicados, revisando duplicados en ppto...')

        df_pptof = ppto.filter(pl.col("ID").is_in(['1000ELELHAUAIRE0SPLISMRTHASPLIT-12TW'])).select(['ID','Mes','Ppto']).sort(['ID','Mes']).tail(20)
        print(df_pptof)

        print(ppto.filter(pl.col('ID').str.contains('TA5187665')).sort(['ID','Mes']).select(['ID','Mes','Ppto']).tail(5))

        df_ppto = ppto.unique().pivot(index="ID", on="Mes", values="Ppto").fill_null(0)





        print(ppto.filter(pl.col('ID').str.contains('LABEL4600/41')).sort(['ID','Mes']).select(['ID','Mes','Ppto']).tail(5))  #### HASTA AQUÍ TODO OK




        meses = range(mes_inicial, 49)  # Horizonte de 6 meses, ajustable

        # df_pptof = df_ppto.filter(pl.col("ID").str.contains(['59012110'])).select(['ID','Mes','Ppto','Cant_Vend'])
        # print(df_pptof)

        print('Promedios de Ppto generados...')

        # Fecha actual: marzo 2025 = mes 3
        MES_ACTUAL = mes_inicial

        print('Definiendo función de llegadas...')

        def calcular_llegadas(cantidad, meta_meses, mes_inicio):
            if meta_meses <= 1:
                return [(mes_inicio, cantidad)]
        
            divisor = ceil(meta_meses - 1)
            base = floor(cantidad / divisor)
            residuo = cantidad % divisor
            llegadas = []
        
            # Generar llegadas para cada mes desde mes_inicio hasta mes_inicio + meta_meses - 1
            for m in range(round(mes_inicio), round(mes_inicio) + int(meta_meses)):
                if m < round(mes_inicio) + meta_meses - 1:  # Meses antes del último
                    if m == round(mes_inicio) + meta_meses - 2:  # Penúltimo mes
                        aux_llegadas = base + residuo  # Sumar residuo en el penúltimo mes
                    else:
                        aux_llegadas = base  # Base para los meses anteriores
                else:  # Último mes
                    aux_llegadas = 0  # No agregar más en el último mes si ya se distribuyó el residuo
        
                llegadas.append((m, aux_llegadas))
        
            return llegadas

        print('Función definida.')

        # Calcular lead time total
        status = status.with_columns(
            (pl.col("Meta a Emb") + pl.col("Meta Emb")).alias("lead_time")
        )

        print('Calculando llegadas iniciales...')
        # Calcular llegadas para pedidos
        df_llegadas_pedidos = (
            status
            .with_columns(
                pl.struct(["A Embarcar", "Meta Emb", "Meta a Emb"]).alias("llegadas_struct")
            )
            .with_columns(
                pl.col("llegadas_struct").map_elements(
                    lambda x: calcular_llegadas(x["A Embarcar"], x["Meta Emb"] + 1, MES_ACTUAL + x["Meta a Emb"] - 1),
                    return_dtype=pl.List(pl.Struct([pl.Field("Mes", pl.Int64), pl.Field("Llegadas", pl.Int64)]))
                ).alias("llegadas")
            )
            .explode("llegadas")
            .unnest("llegadas")
            # .rename({"Llegadas": "Llegadas_Pedidos"})
            .select(["ID", "Mes", "Llegadas"])
        )

        # Calcular llegadas para tránsito
        df_llegadas_transito = (
            status
            .with_columns(
                pl.struct(["Embarques", "Meta Emb"]).alias("llegadas_struct")
            )
            .with_columns(
                pl.col("llegadas_struct").map_elements(
                    lambda x: calcular_llegadas(x["Embarques"], x["Meta Emb"] + 1, MES_ACTUAL),
                    return_dtype=pl.List(pl.Struct([pl.Field("Mes", pl.Int64), pl.Field("Llegadas", pl.Int64)]))
                ).alias("llegadas")
            )
            .explode("llegadas")
            .unnest("llegadas")
            # .rename({"Llegadas": "Llegadas_Transito"})
            .select(["ID", "Mes", "Llegadas"])
        )

        # Unir llegadas de pedidos y tránsito
        df_llegadas = (
            pl.concat([df_llegadas_pedidos, df_llegadas_transito])
            .group_by(["ID", "Mes"], maintain_order=True)
            .agg(
                pl.col("Llegadas").sum().alias("Llegadas")
            )
            .sort(["ID", "Mes"])
        )

        print('Llegadas calculadas.')
        # print(df_llegadas.filter(pl.col('ID') == GTR))

        # Agregar stock inicial solo en el mes actual como Stock_Inicial
        df_stock_inicial = (
            status
            .select([
                "ID",
                pl.lit(MES_ACTUAL, dtype=pl.Int64).alias("Mes"),
                pl.col("Cantidad Stock").cast(pl.Int64).alias("Stock_Inicial")
            ])
        )
        # print('Stock Inicial:')
        # print(df_stock_inicial.filter(pl.col('ID') == GTR))
        # Unir con ppto y preparar el DataFrame base
        df_base = (
            ppto
            .join(df_llegadas, on=["ID", "Mes"], how="left")
            .fill_null(0)
            .join(df_stock_inicial.select(["ID", "Mes", "Stock_Inicial"]), on=["ID", "Mes"], how="left")
            .fill_null(0)  # Si no hay Stock_Inicial (meses > 3), será 0 por ahora
            .sort(["ID", "Mes"])
            .filter(pl.col("Mes") >= MES_ACTUAL)  # Proyectar solo desde el mes ACTUAL en adelante
        )

        df_stock_proyectado = (
            df_base
            .sort(["ID", "Mes"])
            .with_columns([
                # Stock_Inicial inicial solo para MES_ACTUAL
                pl.when(pl.col("Mes") == MES_ACTUAL)
                .then(pl.col("Stock_Inicial"))
                .otherwise(0)
                .alias("Stock_Inicial_base"),
                # Diferencia neta por mes
                (pl.col("Llegadas") - pl.col("Ppto")).alias("neto")
            ])
            .with_columns([
                # Stock_Inicial como suma acumulativa de neto + valor inicial
                pl.when(pl.col("Mes") == MES_ACTUAL)
                .then(pl.col("Stock_Inicial"))
                .otherwise(
                    ((pl.col("Stock_Inicial_base") + pl.col("neto")).cum_sum().over("ID").shift(1).fill_null(0))).alias("Stock_Inicial")
            ])
        )

        desfasaje = df_stock_proyectado.join(status, on="ID", how="left").filter(pl.col('Mes') == pl.col('lead_time') + MES_ACTUAL - 1).select(['ID', 'Stock_Inicial', 'lead_time'])
        desfasaje = desfasaje.with_columns(pl.when(pl.col('Stock_Inicial') < 0).then(pl.col('Stock_Inicial')*(-1)).otherwise(0).alias('Ajuste')).select(['ID', 'Ajuste', 'lead_time'])

        df_stock_proyectado = (df_stock_proyectado.join(desfasaje, on='ID', how='left')
                               .with_columns(pl.when(pl.col('Mes') >= pl.col('lead_time') + MES_ACTUAL - 1)
                               .then(pl.col("Stock_Inicial") + pl.col("Ajuste"))
                               .otherwise(pl.col('Stock_Inicial')).alias('Stock_Inicial'))
                               .with_columns([
                               # Stock_Final_sin_Pedidos
                               (pl.col("Stock_Inicial") + pl.col("Llegadas") - pl.col("Ppto")).alias("Stock_Final_sin_Pedidos")
                               ])
                               .select(["ID", "Mes", "Stock_Inicial", "Llegadas", "Ppto", "Stock_Final_sin_Pedidos"])
                               )

        # print(df_stock_proyectado.filter((pl.col('ID').str.contains('41012879')) & (pl.col('Mes').is_in(range(8, 16)))))
        # print(df_stock_proyectado.filter(pl.col('ID').str.contains('59012110')))

        # Lista de columnas a rellenar
        columnas_a_rellenar = ["Cantidad Stock", "A Embarcar", "Embarques", "Meta a Emb", "Meta Emb", "Meta Mes"]

        # Rellenar tanto null como NaN con 0 en esas columnas
        status = status.with_columns([
            pl.col(col).fill_null(0).fill_nan(0) for col in columnas_a_rellenar
        ])

        # Hacer join con status
        df_final = (
            df_stock_proyectado
            .join(status, on="ID", how="left")
        )

        ########################### AJUSTE DE MESES PARA SUAVIZADO ##################################

        if suavizado:
            df_final = df_final.with_columns(
                pl.when((pl.col('Mes') == pl.col('lead_time') + MES_ACTUAL - 1) & (pl.col('Meta Mes') > 0.5))
                .then(pl.col('Meta Mes') - pl.lit(0.5))
                .when((pl.col('Mes') == (pl.col('lead_time') + MES_ACTUAL)) & (pl.col('Meta Mes') > 0.5))
                .then(pl.col('Meta Mes') - pl.lit(0.5))
                .when((pl.col('Mes') == pl.col('lead_time') + MES_ACTUAL - 1 + 2) & (pl.col('Meta Mes') > 0.5))
                .then(pl.col('Meta Mes') - pl.lit(0))
                .when((pl.col('Mes') == (pl.col('lead_time') + MES_ACTUAL + 2)) & (pl.col('Meta Mes') > 0.5))
                .then(pl.col('Meta Mes') - pl.lit(0))
                .otherwise(pl.col('Meta Mes')).alias('Meta Mes Ajustada'))

            # print(df_final.filter((pl.col('ID') == GTR) & (pl.col('Mes').is_in(range(1, 13)))).select(
            #     ['Mes', 'Meta Mes Ajustada']))
        else:
            df_final = df_final.with_columns(pl.col('Meta Mes').alias('Meta Mes Ajustada'))

        ########################### FIN DE AJUSTE DE MESES PARA SUAVIZADO ##################################

        print(df_final.filter(pl.col('ID').str.contains('LABEL4600/41')).sort(['ID','Mes']).select(['ID','Mes','Ppto']))

        temp_list = []

        # Round de Meta Mes para obtener lista de meses únicos
        status = status.with_columns(pl.col('Meta Mes').round(1).alias('Meta Mes Round'))
        meses = status['Meta Mes Round'].unique().to_list()
        print('Meses para Prom Ppto XM:')
        print(meses)

        df_final = df_final.with_columns(pl.col('Meta Mes Ajustada').round(1).alias('Meta Mes Round'))
        
        # meses = status['Meta Mes'].unique().to_list()
        # print(meses)

        # print(status.filter(pl.col('Material') == 'LABEL4600/41').select(['Material','Proveedor','Stock Valorado','Meta Mes', 'Meta a Emb', 'Meta Emb']))

        # Calcular Prom Ppto XM con ventana dinámica basada en Meta Mes
        for m in meses:
            print(m)
            temp_df = df_final.filter((pl.col("Meta Mes Round") == m))
            if m > 0:
                # Filtrar y ordenar por Mes en orden normal
                if m < 1:
                    m = 1
                
                # Ordenamos de manera descendente para que "rolling" mire hacia adelante
                temp_df = (
                    temp_df
                    .sort(["ID", "Mes"], descending=False if error_sort else True)  # DEBE SER TRUE
                    .with_columns([
                        pl.col("Ppto")
                        .rolling_mean(window_size=round(m), min_samples=1)
                        .over("ID")
                        .alias("Prom Ppto XM")
                    ])
                    .sort(["ID", "Mes"])  # Volvemos al orden natural
                )

                # print(temp_df.filter(pl.col('ID').str.contains('LABEL4600/41')).sort(['ID','Mes']).select(['ID','Mes','Ppto','Prom Ppto XM']))
            else:
                # temp_df = df_final.filter((pl.col("Meta Mes Round") == m))
                temp_df = (
                    temp_df
                    .with_columns([
                        pl.col("Ppto")
                        .alias("Prom Ppto XM")
                    ])
                    .sort(["ID", "Mes"])  # Asegurar orden
                )
            temp_list.append(temp_df)

        df_final = pl.concat(temp_list).with_columns(pl.col('Prom Ppto XM').shift(-1).over('ID').alias('Prom Ppto XM'))

        print('Después de Prom Ppto XM:')
        print(df_final.filter(pl.col('ID').str.contains('LABEL4600/41')).sort(['ID','Mes']).select(['ID','Mes','Ppto']))

        df_final = (df_final.with_columns([
            (pl.col('Prom Ppto XM') * pl.col('Meta Mes Ajustada')).alias('Meta Stock Cantidades'),
            (pl.when(pl.col('Mes') < MES_ACTUAL + pl.col('Meta a Emb'))
                .then(pl.lit("S")).otherwise(pl.lit("N")).alias('Embarques Reales'))
            ])
            .with_columns(pl.when(pl.col('Mes') < MES_ACTUAL + pl.col('lead_time') - 1)
            .then(0).when(
            pl.col('Meta Stock Cantidades') < pl.col('Stock_Final_sin_Pedidos')).then(0).otherwise(
            pl.col('Meta Stock Cantidades') - pl.col('Stock_Final_sin_Pedidos')).alias('Necesidad'))
            .with_columns((pl.col('Necesidad').shift(1).over('ID')).alias('Necesidad_S'))
            .with_columns(
            pl.when(pl.col('Mes') < MES_ACTUAL + pl.col('lead_time') - 1)
            .then(0).when(pl.col('Necesidad') < pl.col('Necesidad_S')).then(0).otherwise(
                pl.col('Necesidad') - pl.col('Necesidad_S')).alias('Llegadas Pedidos'))
                    .with_columns(
            pl.when(pl.col('Llegadas Pedidos') < 0).then(0).otherwise(pl.col('Llegadas Pedidos')).alias(
                'Llegadas Pedidos'))
                    .with_columns(pl.when((pl.col('Mes') == MES_ACTUAL + 1) & (pl.col('lead_time') == 0)).then(
            pl.col('Necesidad').shift(1).over('ID') + pl.col('Llegadas Pedidos'))
                                  .otherwise(pl.col('Llegadas Pedidos')).alias('Llegadas Pedidos'))
                    .with_columns((pl.col('Llegadas Pedidos') + pl.col('Llegadas')).alias('Llegadas Totales'))
                    .with_columns((pl.col('Llegadas Pedidos') + pl.col('Llegadas')).alias('Llegadas Totales'))
                    .with_columns(
            (pl.col('Stock_Final_sin_Pedidos') + pl.col('Llegadas Pedidos').cum_sum().over("ID").fill_null(0)).alias(
                'Stock Final con Pedidos'))
                    )

        temp_list = []

        for l in df_final['lead_time'].unique().to_list():
            temp_df = df_final.filter(pl.col('lead_time') == l)
            if l > 0:
                n_shift = (round(l) - 1)
                aux_l = round(l)

            else:
                n_shift = 0
                aux_l = 0

            temp_df = (temp_df.with_columns((pl.col('Llegadas Pedidos').shift(-n_shift).over('ID')).alias('Pedidos')))
            temp_df = temp_df.filter(pl.col("lead_time") == l).sort(['Mes'], descending=True)
            temp_df = (
                temp_df
                .with_columns(pl.col('Prom Ppto XM').shift(-l + 1).over('ID').alias('Prom Ppto LT'))
                .with_columns((pl.col('Pedidos') / pl.col('Prom Ppto LT')).alias('Meses Pedidos'))
                .with_columns([
                    pl.col("Meses Pedidos")
                    .rolling_sum(window_size=round(aux_l))  # Ventana dinámica por Meta Mes
                    .over("ID")
                    .alias("Meses Pedidos Acum LT")
                ])
                .with_columns([
                    pl.col("Pedidos")
                    .rolling_sum(window_size=round(aux_l))  # Ventana dinámica por Meta Mes
                    .over("ID")
                    .alias("Pedidos Acum LT")
                ])
                .sort(["ID", "Mes"])  # Asegurar orden
            )
            temp_list.append(temp_df)

        print(df_final['Meta Mes'].unique())

        print('Después de calcular Pedidos:')
        print(df_final.filter(pl.col('ID').str.contains('LABEL4600/41')).sort(['ID','Mes']).select(['ID','Mes','Ppto']))

        df_final = (pl.concat(temp_list).rename({'Stock_Inicial': 'Stock Inicial s/ Ped',
                                                 'Stock_Final_sin_Pedidos': 'Stock s/ Ped +',
                                                 'Stock Final con Pedidos': 'Stock c/ Ped',
                                                 'Llegadas Totales': 'Lleg. Tot.'})
                    .with_columns([(pl.col('Ultimo FOB') * pl.col('Pedidos')).alias('Valor de Compra USD'),
                                   (pl.col('Ultimo FOB') * pl.col('Lleg. Tot.')).alias('Valor de Llegadas USD')])
                    .with_columns(pl.when(pl.col('Mes') == MES_ACTUAL).then(pl.col('Stock Inicial s/ Ped'))
                                  .otherwise(pl.col('Stock c/ Ped').shift(1).over('ID')).alias('Stock Inicial c/ Ped'))
                    .join(df_meses, on='Mes', how='left'))
        
        print('Antes de concatenar fecha estimada de embarque.')
        print(df_final.filter(pl.col('ID').str.contains('LABEL4600/41')).sort(['ID','Mes']).select(['ID','Mes','Ppto']))


        df_final = df_final.with_columns(
            (pl.col("Fecha").str.to_date() + pl.duration(days=pl.col("Meta a Emb").cast(pl.Int32) * 30))
            .alias("Fecha Estimada de Embarque")
        )
        
        # print(df_final.columns)

        temp_list = []
        for l in df_final['Meta Emb'].unique().to_list():
            if l > 0:
                n_shift = (l - 1)
                aux_l = l

            else:
                n_shift = 0
                aux_l = 0

            temp_df = df_final.filter(pl.col("Meta Emb") == l).sort(['Mes'], descending=False)
            temp_df = (temp_df.with_columns((pl.col('Lleg. Tot.').shift(-n_shift).over('ID')).alias('Cantidad Embarques')))
            temp_list.append(temp_df)

        df_final = pl.concat(temp_list).with_columns([(pl.col('Ultimo FOB') * pl.col('Cantidad Embarques')).alias('Valor de Embarques USD')])

        print('Después de concatenar fecha estimada de embarque.')
        # print(df_final.filter(pl.col('ID').str.contains('LABEL4600/41')).sort(['ID','Mes']).select(['ID','Mes','Ppto']))

        # print(df_final.columns)
        print('Guardando archivos...')

        # path_parquet = fr'\\NTB-0526\Users\mgreco\OneDrive - chacomer.com.py\Ppto Compras\Ppto Compras Polars sin Suavizado'
        if test:
            path_parquet = fr'Outputs\Ppto Compras TEST {aux_str} Sociedad {str(sociedad)} {str(version).replace(".", "")}-{str(tipo_ppto).replace(".", "").replace("/", "")} PRUEBA'
        else:
            path_parquet = fr'Outputs\Ppto Compras TEST {aux_str} Sociedad {str(sociedad)} {str(version).replace('.', '')}-{str(tipo_ppto).replace('.', '').replace('/', '')}'


        df_final = (df_final.with_columns(pl.lit(version).alias('Version'))
                    .with_columns(pl.lit(tipo_ppto).alias('Tipo de Ppto'))
                    .with_columns(pl.lit(today.date()).cast(pl.Date).alias('Fecha Forecast'))
                    .with_columns(pl.lit('USD').alias('Moneda'))
                    .with_columns(pl.lit(sociedad).alias('Sociedad'))
                    .with_columns(pl.col("Fecha").str.to_datetime(format="%d/%m/%Y").cast(pl.Date).alias("Fecha")))


        df_final = (df_final.join(contenedores, on='ID', how='left')
               .with_columns((pl.col('Cantidad Embarques') / pl.col('Cant. x Contenedor')).alias('Cant. Contenedores'))
               .with_columns(
                    pl.when(pl.col('precio_promedio').is_null()).then(
                    # pl.when(pl.col('Zona') == 'Mercosur').then(pl.lit(2000))
                    # .when(pl.col('Zona') == 'Paraguay').then(pl.lit(0))
                    pl.lit(3500))
                    # .otherwise(pl.lit(3500)))
                    .otherwise(pl.col('precio_promedio')).alias('Precio Contenedor'))
               .with_columns((pl.col('Precio Contenedor') * pl.col('Cant. Contenedores')).alias('Costo Total Contenedores'))
               ).join(plazos_fletes, on='Forwarder', how='left')

        # Agregar meses históricos del año actual (ene-mes anterior) con solo Ppto y Ultimo FOB
        if output_año_completo:
            mes_inicio_año = mes_inicial - mes_today + 1  # Enero del año actual
            if mes_inicio_año < MES_ACTUAL:
                status_cols_hist = [c for c in [
                    'ID', 'Grupo artículos', 'Jerarquia 1', 'Jerarquía 2', 'Jerarquía 3',
                    'Material', 'Mat Desc.', 'Metarial o Denominador',
                    'Proveedor', 'Nombre Proveedor', 'Origen', 'Ultimo FOB',
                    'Item Estratégico', 'Stock Valorado', 'Meta Mes', 'Meta a Emb',
                    'Meta Emb', 'lead_time'
                ] if c in status.columns]
                contenedores_cols_hist = [c for c in [
                    'ID', 'IDJ3', 'Tipo de Embarque', 'Tipo Contenedor',
                    'Forwarder', 'Cant. x Contenedor', 'puerto',
                    'precio_promedio', 'precio_minimo', 'precio_maximo'
                ] if c in contenedores.columns]
                df_hist = (
                    ppto.filter(
                        (pl.col('Mes') >= mes_inicio_año) & (pl.col('Mes') < MES_ACTUAL)
                    ).select(['ID', 'Mes', 'Ppto'])
                    .join(status.select(status_cols_hist), on='ID', how='left')
                    .join(contenedores.select(contenedores_cols_hist), on='ID', how='left')
                    .join(plazos_fletes, on='Forwarder', how='left')
                    .join(df_meses, on='Mes', how='left')
                    .with_columns([
                        pl.lit(version).alias('Version'),
                        pl.lit(tipo_ppto).alias('Tipo de Ppto'),
                        pl.lit(today.date()).cast(pl.Date).alias('Fecha Forecast'),
                        pl.lit('USD').alias('Moneda'),
                        pl.lit(sociedad).alias('Sociedad'),
                        pl.col('Fecha').str.to_datetime(format='%d/%m/%Y').cast(pl.Date).alias('Fecha'),
                    ])
                )
                df_final = pl.concat([df_hist, df_final], how='diagonal_relaxed')


        df_final.write_parquet(path_parquet + '10porc' + '.parquet')
        if excel:
            try:
                df_final.write_excel(path_parquet + '.csv')
            except Exception as e:
                print(f'Error al guardar Excel: {e}')

        print('Archivo guardado en Parquet.')
        # df_final.write_excel(path_parquet + '.xlsx')

        if base_pagos:
            # df = df_final.to_pandas()

            # df.replace([np.inf, -np.inf], None, inplace=True)

            # # Asegurar que las columnas numéricas sean de tipo float antes de aplicar fillna(0)
            # numeric_cols = [
            #     'Prom Ppto XM', 'Meta Stock Cantidades', 'Necesidad', 'Necesidad_S',
            #     'Llegadas Pedidos', 'Lleg. Tot.', 'Stock c/ Ped', 'Pedidos',
            #     'Prom Ppto LT', 'Meses Pedidos', 'Meses Pedidos Acum LT',
            #     'Pedidos Acum LT', 'Valor de Compra USD', 'Stock Inicial c/ Ped'
            # ]

            # df[numeric_cols] = df[numeric_cols].astype(float).fillna(0)

            # # Asegurar que las columnas categóricas sean de tipo string antes de aplicar fillna('Desconocido')
            # categorical_cols = ['Nombre Proveedor', 'Origen']
            # df[categorical_cols] = df[categorical_cols].astype(str).fillna('Desconocido')

            # # Reemplazar valores nulos en la columna de fechas con una fecha predeterminada
            # df['Fecha'] = df['Fecha'].fillna(pd.to_datetime('2000-01-01'))

            # df.columns = df.columns.str.replace(' ', '_', regex=True).str.replace('/', '', regex=True)
            # df = df.rename(columns={'Lleg._Tot.': 'Lleg_Tot',
            #                         'Mat_Desc.': 'Mat_Desc',
            #                         'Ppto_Vent._2025_según_precio_promedio_25': 'Precio_Prom_Venta_2025'})

            # engine = create_engine(f"mysql+pymysql://mgreco:Chacomer2025@192.168.10.163:3307/compras")

            # df['Fecha'] = pd.to_datetime(df['Fecha'], dayfirst=True)

            # df = df[df['Fecha'].dt.year.isin([año_today, año_today + 1])]

            # df.to_sql('forecast_compras', con=engine, if_exists='append', index=False)


            # Leer desde parquet (preserva tipos exactos) si existe, sino desde xlsx, sino desde base
            import os
            parquet_path = f'Base Pagos {sociedad_name} 10porc.parquet'
            xlsx_10porc_path = f'Base Pagos {sociedad_name} 10porc.xlsx'
            xlsx_base_path = f'Base Pagos {sociedad_name}.xlsx'

            if os.path.exists(parquet_path):
                base_pagos_path = parquet_path
                print(f'Leyendo base de pagos desde parquet: {base_pagos_path}')
                df_compras = pl.read_parquet(base_pagos_path).with_columns([pl.col('Año de Ppto').cast(pl.Int32).alias('Año de Ppto')])
                # Normalizar Fecha Forecast a Date si viene como Datetime o string
                if df_compras['Fecha Forecast'].dtype != pl.Date:
                    df_compras = df_compras.with_columns(
                        pl.col('Fecha Forecast').cast(pl.Date, strict=False).alias('Fecha Forecast')
                    )
            elif os.path.exists(xlsx_10porc_path):
                base_pagos_path = xlsx_10porc_path
                print(f'Leyendo base de pagos desde xlsx 10porc: {base_pagos_path}')
                df_compras = pl.read_excel(base_pagos_path, schema_overrides={"Fecha Forecast": pl.Utf8}).with_columns([pl.col('Año de Ppto').cast(pl.Int32).alias('Año de Ppto')])
                df_compras = df_compras.with_columns(
                    pl.col("Fecha Forecast").str.strip_chars().str.replace(r"T", " ")
                    .str.to_datetime(format=None, strict=False).dt.date().alias("Fecha Forecast")
                )
            else:
                base_pagos_path = xlsx_base_path
                print(f'Leyendo base de pagos desde base original: {base_pagos_path}')
                df_compras = pl.read_excel(base_pagos_path, schema_overrides={"Fecha Forecast": pl.Utf8}).with_columns([pl.col('Año de Ppto').cast(pl.Int32).alias('Año de Ppto')])
                df_compras = df_compras.with_columns(
                    pl.col("Fecha Forecast").str.strip_chars().str.replace(r"T", " ")
                    .str.to_datetime(format=None, strict=False).dt.date().alias("Fecha Forecast")
                )

            # print('Base de pagos leída.')
            # print(f'Versiones en base: {df_compras.select(["Version","Tipo de Ppto","Año de Ppto"]).unique().sort(["Año de Ppto","Version","Tipo de Ppto"])}')

            # Filtrar solo la combinación exacta a reemplazar (usando fill_null para evitar que nulls eliminen filas válidas)
            df_compras = df_compras.filter(
                ~(
                    pl.col('Version').fill_null('__null__').eq(version) &
                    pl.col('Tipo de Ppto').fill_null('__null__').eq(tipo_ppto) &
                    pl.col('Año de Ppto').fill_null(-1).eq(año_today)
                )
            )

            dfp = df_final

            dfp = dfp.filter(pl.col('Fecha').dt.year().is_in([año_today, año_today + 1]))

            # print(dfp.columns)
            dfp = (dfp.with_columns(pl.lit(version).alias('Version'))
                   .with_columns(pl.lit(tipo_ppto).alias('Tipo de Ppto'))
                   .with_columns(pl.lit(año_today).alias('Año de Ppto'))
                   .with_columns(pl.lit('USD').alias('Moneda'))
                   .with_columns(pl.lit('#').alias('Doc. Compras'))
                   #.with_columns(pl.col("Fecha").str.to_datetime(format="%d/%m/%Y").alias("Fecha"))
                   .with_columns(pl.col("Fecha").dt.year().alias("año"))
                   .with_columns(pl.col("Fecha").dt.month().alias("nro_mes"))
                   .with_columns(pl.col("Proveedor").cast(pl.Float32, strict=False)
                                    .cast(pl.Int64, strict=False)  # Convierte a float, convierte inválidos a null sin error
                                    .cast(pl.String)  # Luego a string
                                    .fill_null("Sin proveedor")  # Reemplaza nulls (de errores o vacíos) por "Sin proveedor"
                                    .alias("Proveedor"))
                    .with_columns(
                        (pl.col("Proveedor") + "-" +
                         pl.col("Grupo de artículos") + "-" +
                         pl.col("Jerarquia 1") + "-" +
                         pl.col("Jerarquía 2") + "-" +
                         pl.col("Jerarquía 3") + "-" +
                         pl.col("nro_mes").cast(pl.String) + "-" +
                         pl.col("año").cast(pl.String)).alias("Contrato")
                    )
                   )

            dfp = dfp.with_columns(
                pl.col("Fecha").cast(pl.Date)  # Convertir a tipo fecha sin horas
            )

            dfp = dfp.rename({'Valor de Compra USD': 'CM Pendiente',
                              # 'Grupo artículos': 'Grupo de artículos',
                              'Jerarquia 1': 'Jerarquía 1',
                              'Fecha': 'Fecha Creacion Doc. Compra'})

            columnas = ['Origen',
                        'Proveedor',
                        'Nombre Proveedor',
                        'Grupo de artículos',
                        'Jerarquía 1',
                        'Jerarquía 2',
                        'Jerarquía 3',
                        'Fecha Creacion Doc. Compra',
                        'Contrato',
                        'Doc. Compras',
                        'Moneda',
                        'Version',
                        'Tipo de Ppto',
                        'Año de Ppto',
                        'Fecha Forecast']

            columnas_nuevas_num = ['Lleg. Tot.', 'Valor de Llegadas USD', 'Cantidad Embarques',
                                   'Valor de Embarques USD', 'Cant. Contenedores',
                                   'Costo Total Contenedores']
            columnas_nuevas_str = ['Tipo de Embarque', 'Tipo Contenedor', 'Embarques Reales','Fecha Estimada de Embarque']

            dfp = dfp.group_by(columnas + columnas_nuevas_str).agg([
                pl.sum('CM Pendiente').alias('CM Pendiente'),
                pl.sum('Lleg. Tot.').alias('Lleg. Tot.'),
                pl.sum('Cantidad Embarques').alias('Cantidad Embarques'),
                pl.sum('Valor de Embarques USD').alias('Valor de Embarques USD'),
                pl.sum('Cant. Contenedores').alias('Cant. Contenedores'),
                pl.sum('Valor de Llegadas USD').alias('Valor de Llegadas USD'),
                pl.sum('Costo Total Contenedores').alias('Costo Total Contenedores')
            ]).with_columns(
                pl.lit(today.date()).cast(pl.Date).alias('Fecha Forecast')
            )
            columnas.append('CM Pendiente')

            if 'Fecha Forecast' not in df_compras.columns:
                df_compras = df_compras.with_columns(pl.lit('2020-10-10').cast(pl.Date).alias('Fecha Forecast')).select(columnas)

            for c in columnas_nuevas_num:
                if c not in df_compras.columns:
                    df_compras = df_compras.with_columns([pl.lit(0.0).alias(c)])

            for x in columnas_nuevas_str:
                if x not in df_compras.columns:
                    df_compras = df_compras.with_columns([pl.lit('').alias(x)])

            if 'Jerarquía 3' not in df_compras.columns:
                df_compras = df_compras.with_columns(pl.lit('').alias('Jerarquía 3'))

            df_compras = df_compras.with_columns(pl.col('Costo Total Contenedores').cast(pl.Float64).alias('Costo Total Contenedores')).select(columnas + columnas_nuevas_num + columnas_nuevas_str)

            dtypes_objetivo = df_compras.schema  # {'col1': Float64, 'col2': Utf8, ...}

            # dfp = dfp.with_columns(
            #     pl.col('Fecha Forecast').str.strptime(pl.Date, "%Y-%m-%d %H:%M:%S%.f", strict=False)
            # )

            # Castea dfp a esos tipos
            dfp = dfp.select([
                pl.col(c).cast(dtypes_objetivo[c]).alias(c)
                for c in dtypes_objetivo
            ])

            df_compras = pl.concat([df_compras.select(columnas + columnas_nuevas_num + columnas_nuevas_str), dfp.select(columnas + columnas_nuevas_num + columnas_nuevas_str)])

            # # AJUSTAR FECHAS EN POLARS ANTES DE CONVERTIR A PANDAS
            # df_compras = df_compras.with_columns([
                
            #     # Normalizar Fecha Forecast (el problema principal)
            #     pl.col('Fecha Forecast')
            #         .cast(pl.Date, strict=False)
            #         .fill_null(pl.date(2000, 1, 1))
            #         .alias('Fecha Forecast')
            # ])


            # print(df_compras['Fecha Forecast'].unique())

            df_compras_pandas = df_compras.to_pandas()
            for c in ['CM Pendiente'] + columnas_nuevas_num:
                df_compras_pandas[c] = pd.to_numeric(df_compras_pandas[c], errors='coerce').fillna(0)

            # print(df_compras_pandas['Fecha Creacion Doc. Compra'].drop_duplicates())
            df_compras_pandas['Fecha Creacion Doc. Compra'] = pd.to_datetime(df_compras_pandas['Fecha Creacion Doc. Compra'], errors='coerce').fillna(pd.to_datetime('2000-01-01')).dt.date
            # print(df_compras_pandas['Fecha Creacion Doc. Compra'].drop_duplicates())
            print(df_compras_pandas['Fecha Forecast'].drop_duplicates())
            df_compras_pandas['Fecha Forecast'] = pd.to_datetime(df_compras_pandas['Fecha Forecast'], errors='coerce').fillna(pd.to_datetime('2000-01-01')).dt.date
            print(df_compras_pandas['Fecha Forecast'].drop_duplicates())
            df_compras_pandas['Fecha Estimada de Embarque'] = pd.to_datetime(df_compras_pandas['Fecha Estimada de Embarque'], errors='coerce').fillna(pd.to_datetime('2000-01-01')).dt.date

            # df_compras_pandas['Proveedor'] = df_compras_pandas['Proveedor'].str.replace('.0','')

            print("Guardando Base de Pagos actualizada...")

            if test:
                # df_compras.write_excel(f'Base Pagos {sociedad_name} TEST 10porc.xlsx')
                df_compras_pandas.to_parquet(f'Base Pagos {sociedad_name} TEST 10porc.parquet', index=False)
                df_compras_pandas.to_excel(f'Base Pagos {sociedad_name} TEST 10porc.xlsx', index=False)
            else:
                # df_compras.write_excel(f'Base Pagos {sociedad_name}.xlsx')
                df_compras_pandas.to_parquet(f'Base Pagos {sociedad_name} 10porc.parquet', index=False)
                # df_compras_pandas.to_excel(f'Base Pagos {sociedad_name} 10porc.xlsx', index=False)


        end_time = time.time()
        elapsedtime = round(end_time - start_time)
        # Calculate minutes and seconds
        minutes = elapsedtime // 60
        seconds = elapsedtime % 60

        print(f'Cálculos finalizados en {minutes} minutos y {seconds} segundos.')
