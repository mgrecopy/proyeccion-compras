from math import floor
import polars as pl
import pandas as pd
import numpy as np
import time
from datetime import datetime
from sqlalchemy import create_engine

start_time = time.time()

# Aumento_x_Jer = False
today = datetime.today()
mes_today = today.month
año_today = today.year
mes_inicial = mes_today  # Mes inicial (e.g., enero = 1)
version = "F0" + str(mes_today) if mes_today < 10 else "F" + str(mes_today)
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
    36: '1/12/2027'
}
df_meses = pl.DataFrame([(k, v) for k, v in meses_dict.items()], schema=["Mes", "Fecha"], orient='row')

for boo in [True, False]:
    Aumento_x_Jer = boo
    for soc in [1000]:  # , 2000]
        sociedad = soc

        suavizado = False
        sociedad_name = "SAE" if sociedad == 1000 else "Comagro"
        tipo_ppto = "Ppto c/ Crec. Linea" if Aumento_x_Jer else "Ppto Crec. 10"

        columnas = ['ID', 'Cantidad Stock', 'A Embarcar', 'Embarques', 'Meta Mes',
                    'Meta a Emb', 'Meta Emb', 'LT', 'Grupo artículos', 'Jerarquia 1',
                    'Jerarquía 2', 'Jerarquía 3', 'Item Estratégico', 'Material',
                    'Mat Desc.', 'Metarial o Denominador', 'Stock Valorado']

        print(f'Preprocesando datos para la Sociedad {soc}, {tipo_ppto}...')
        # Cargar datos (asegúrate de que los archivos existan y tengan las columnas correctas)

        if sociedad == 1000:
            status = pl.read_parquet("Status.parquet")
            ppto = pl.read_parquet("Ppto SAE New.parquet").drop_nulls(subset=["Mes"])
        elif sociedad == 2000:
            status = pl.read_parquet("Status Comagro.parquet")
            ppto = pl.read_parquet("Ppto Comagro.parquet").drop_nulls(subset=["Mes"])
        else:
            status = pl.read_parquet("Status.parquet")
            ppto = pl.read_parquet("Ppto SAE New.parquet").drop_nulls(subset=["Mes"])

        GTR = 'MSMSKENMOTOCTRABAJO0A59012110'
        s_id = None  # str(GTR) #'ELELECTREFRIHELAFRSEADFX43' # 'MSMSKENMOTOCTRABAJO0A59012110' # 'BIBICACMTB29PRO99000A41017400' #'ELELECTREFRIHELAFRSEADFX43' #'ELELECTCOCCICAMPPURIBEJSEP365TBKS' # 'ELELECTREFRIHELAFRSEADFX43' #'RMRMAC0CASCOSHIRECONA995353CRUXLI00M' # None #'ELELECTCOCCICAMPEXTRBEJWL607EXI' #None #'MSMSKENMOTOCTRABAJO0A59012110' # 'ELELECTELEPQASPI0000AERG36' #'ELELECTREFRIHELAFRSEADFX43'
        names = False

        print('Archivos leídos.')
        sin_sol_bin = False
        ppto = ppto.with_columns(pl.col("Mes").cast(pl.Int32))
        status = status.drop('Meta Emb').rename({'Meta Transito': 'Meta Emb'})

        status = status.with_columns([pl.when( (pl.col('Proveedor').str.starts_with('1')) | (pl.col('Proveedor').is_null()) ).then(0.5).otherwise(pl.col('Meta Emb')).alias('Meta Emb'),
                                     pl.when( (pl.col('Proveedor').str.starts_with('1')) | (pl.col('Proveedor').is_null()) ).then(0.5).otherwise(pl.col('Meta a Emb')).alias('Meta a Emb'),
                                     pl.when( (pl.col('Proveedor').str.starts_with('1')) | (pl.col('Proveedor').is_null()) ).then(1).when( pl.col('Item Estratégico') == "U").then(0)
                                      .otherwise(pl.col('Meta Mes')).alias('Meta Mes')]) 

        # ,
                                     # pl.when( pl.col('Item Estratégico') == "U").then(0).otherwise(pl.col('Meta Mes')).alias('Meta Mes')

        if s_id is not None:
            ppto_aux = ppto.with_columns(pl.col('ID') == s_id)
            # status = status[status['ID'] == s_id]
            aux_str = s_id
        else:
            aux_str = 'Total'

        for col in ["Cantidad Stock", "A Embarcar", "Embarques", "Meta Mes", "Meta a Emb", "Meta Emb"]:
            status = (status.with_columns(
                pl.col(col).cast(pl.Float64).fill_null(0)  # Convierte la columna a float y llena nulos con 0
                .ceil()  # Aplica el redondeo hacia arriba
                .cast(pl.Int64)  # Luego, convierte a entero
            ))

        print(status.columns)
        status_dict = status.select(
            ["ID", "Cantidad Stock", "A Embarcar", "Embarques", "Meta Mes", "Meta a Emb", "Meta Emb"]
        ).to_pandas().set_index('ID').to_dict(orient='index')

        origen_dict = status.select(['ID','Proveedor', 'Nombre Proveedor', 'Continente', 'Zona', 'Origen']).to_pandas().set_index('ID').to_dict(
            orient='index')

        ppto = ppto.with_columns(pl.col('Mes').cast(pl.Int32))

        # Crear nuevas columnas ID2 e ID1
        ppto = ppto.with_columns([
            pl.col('ID').str.slice(0, 16).alias('ID2'),
            pl.col('ID').str.slice(0, 11).alias('ID1'),
        ])

        # Asegurarse de que 'Ppto' es un tipo de dato float
        ppto = ppto.with_columns(pl.col('Ppto').cast(pl.Float64))

        # Filtrar por ID, si es necesario
        if s_id is not None:
            ppto = ppto.filter(pl.col('ID') == s_id)

        ############# AUMENTO POR JERARQUÍA ##############

        print(ppto.filter((pl.col('ID').str.contains('59012110')) & (pl.col('Mes') > 0)).sort(['Mes']))


        print('Calculando aumentos.')

        if Aumento_x_Jer:
            if sociedad == 2000:
                path = fr'C:\Users\cozun\OneDrive - chacomer.com.py\Archivos de Mario Greco - Ppto Compras\Datos\Crec Porcentual Para calculo de Aumento 2026 COMAGRO.xlsm'
            else:
                path = fr'C:\Users\cozun\OneDrive - chacomer.com.py\Archivos de Mario Greco - Ppto Compras\Datos\Crec Porcentual Para calculo de Aumento 2026.xlsm'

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
        else:
            ppto = ppto[['ID', 'Mes', 'Ppto']].unique()

        print(ppto.filter((pl.col('ID').str.contains('59012110')) & (pl.col('Mes') > 0)).sort(['Mes']))


        print('Aumentos anexados.')

        print('Creando Ppto 2026...')

        # Asegurarnos de que 'Mes' sea Int64
        ppto = ppto.with_columns(pl.col('Mes').cast(pl.Int64))

        # Filtrar los datos base (meses hasta 24)
        base_data = ppto.filter(pl.col('Mes') <= 12)
        base_data = base_data.with_columns([(pl.col('Mes') + 12).alias('Mes Base'),
                                            (pl.col('Ppto').alias('Ppto Base'))]).filter(pl.col('Mes Base') >= 13)

        # Crear meses nuevos (25 a 36) como Int64
        meses_nuevos = pl.DataFrame({'Mes': range(13, 25)}).with_columns(pl.col('Mes').cast(pl.Int64))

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
            proyeccion = proyeccion.with_columns(
                (pl.col('Ppto Base') * 1.1).cast(pl.Float64).alias('Ppto')
            ).select(['ID', 'Mes', 'Ppto'])

        # Concatenar con el DataFrame original
        ppto_final = pl.concat([ppto.select(['ID', 'Mes', 'Ppto']), proyeccion], how='vertical')

        # Resultado final
        ppto = ppto_final


        print('Ppto 2026 creado!')

        print(ppto.filter((pl.col('ID').str.contains('59012110')) & (pl.col('Mes') > 0)).sort(['Mes']))

        print('Creando Ppto 2027...')

        # Asegurarnos de que 'Mes' sea Int64
        ppto = ppto.with_columns(pl.col('Mes').cast(pl.Int64))

        # Filtrar los datos base (meses hasta 24)
        base_data = ppto.filter(pl.col('Mes') <= 24)
        base_data = base_data.with_columns([(pl.col('Mes') + 12).alias('Mes Base'),
                                            (pl.col('Ppto').alias('Ppto Base'))]).filter(pl.col('Mes Base') >= 25)

        # Crear meses nuevos (25 a 36) como Int64
        meses_nuevos = pl.DataFrame({'Mes': range(25, 37)}).with_columns(pl.col('Mes').cast(pl.Int64))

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

        print(proyeccion.columns)
        print(ppto.columns)

        # Concatenar con el DataFrame original
        ppto_final = pl.concat([ppto.select(['ID', 'Mes', 'Ppto']), proyeccion], how='vertical')

        # Resultado final
        ppto = ppto_final

        # print(ppto.filter((pl.col('ID').str.contains('59012110')) & (pl.col('Mes') > 0)).sort(['Mes']))

        print('Ppto 2027 creado!')

        # Lista de IDs
        ids = ppto.select("ID").unique().to_series().to_list()

        # Special ids
        if s_id is not None:
            ids = [s_id]

        # Pivot de ppto para tener, para cada ID, una fila con columnas de Mes 1 a 24
        ppto = ppto.unique()
        # duplicados = (
        #     ppto
        #     .group_by(['ID', 'Mes'])
        #     .agg(pl.count().alias('cantidad'))
        #     .filter(pl.col('cantidad') > 1)
        # )
        #
        # # Ahora puedes hacer un join para ver los registros originales duplicados:
        # duplicados_completos = ppto.join(duplicados.select(['ID', 'Mes']), on=['ID', 'Mes'], how='inner')
        # print(duplicados_completos['ID'].unique())
        # print(duplicados_completos.sort(['ID','Mes']))
        # duplicados_completos.write_excel(f'Duplicados {str(tipo_ppto).replace('.','').replace('/','')}.xlsx')

        # gtr_df = ppto.filter(pl.col('ID').str.contains('59012110'))
        # gtr_df.write_excel(f'GTR {str(tipo_ppto).replace('.','').replace('/','')}.xlsx')

        df_ppto = ppto.unique().pivot(index="ID", on="Mes", values="Ppto").fill_null(0)

        meses = range(mes_inicial, 37)  # Horizonte de 6 meses, ajustable

        print('Promedios de Ppto generados...')

        # Fecha actual: marzo 2025 = mes 3
        MES_ACTUAL = mes_inicial

        print('Definiendo función de llegadas...')

        # Función para calcular las llegadas distribuidas
        # Función ajustada para calcular las llegadas distribuidas
        def calcular_llegadas(cantidad, meta_meses, mes_inicio):
            if meta_meses <= 1:
                return [(mes_inicio, cantidad)]

            divisor = meta_meses - 1
            base = floor(cantidad / divisor)
            residuo = cantidad % divisor
            llegadas = []

            # Generar llegadas para cada mes desde mes_inicio hasta mes_inicio + meta_meses - 1
            for m in range(mes_inicio, mes_inicio + meta_meses):
                if m < mes_inicio + meta_meses - 1:  # Meses antes del último
                    if m == mes_inicio + meta_meses - 2:  # Penúltimo mes
                        aux_llegadas = base + residuo  # Sumar residuo en el penúltimo mes
                    else:
                        aux_llegadas = base  # Base para los meses anteriores
                else:  # Último mes
                    aux_llegadas = 0  # No agregar más en el último mes si ya se distribuyó el residuo

                llegadas.append((m, aux_llegadas))

            return llegadas


        print('Función definida.')

        # status = pl.from_pandas(status)

        # Calcular lead time total
        status = status.with_columns(
            (pl.col("Meta a Emb") + pl.col("Meta Emb")).alias("lead_time")
        )

        print('Calculando llegadas iniciales...')
        # Calcular llegadas para pedidos
        df_llegadas_pedidos = (
            status
            .with_columns(
                pl.struct(["A Embarcar", "lead_time"]).alias("llegadas_struct")
            )
            .with_columns(
                pl.col("llegadas_struct").map_elements(
                    lambda x: calcular_llegadas(x["A Embarcar"], x["lead_time"], MES_ACTUAL),
                    return_dtype=pl.List(pl.Struct([pl.Field("Mes", pl.Int64), pl.Field("Llegadas", pl.Int64)]))
                ).alias("llegadas")
            )
            .explode("llegadas")
            .unnest("llegadas")
            .rename({"Llegadas": "Llegadas_Pedidos"})
            .select(["ID", "Mes", "Llegadas_Pedidos"])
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
            .rename({"Llegadas": "Llegadas_Transito"})
            .select(["ID", "Mes", "Llegadas_Transito"])
        )

        # Unir llegadas de pedidos y tránsito
        df_llegadas = (
            df_llegadas_pedidos
            .join(df_llegadas_transito, on=["ID", "Mes"], how="outer")
            .fill_null(0)
            .with_columns(
                (pl.col("Llegadas_Pedidos") + pl.col("Llegadas_Transito")).alias("Llegadas")
            )
            .select(["ID", "Mes", "Llegadas"])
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
            .filter(pl.col("Mes") >= MES_ACTUAL)  # Proyectar solo desde el mes 3 en adelante
        )

        # print('Base:')
        # print(df_base.filter(pl.col('ID') == GTR))
        # Calcular Stock_Inicial y Stock_Final de forma recursiva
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
                    ((pl.col("Stock_Inicial_base") + pl.col("neto")).cum_sum().over("ID").shift(1).fill_null(0))).alias(
                    "Stock_Inicial")
            ])
            .with_columns([
                # Stock_Final_sin_Pedidos
                (pl.col("Stock_Inicial") + pl.col("Llegadas") - pl.col("Ppto")).alias("Stock_Final_sin_Pedidos")
            ])
            .select(["ID", "Mes", "Stock_Inicial", "Llegadas", "Ppto", "Stock_Final_sin_Pedidos"])
        )

        # print(df_stock_proyectado.filter(pl.col('ID') == GTR))
        # Mostrar resultado

        # Lista de columnas a rellenar
        columnas_a_rellenar = ["Cantidad Stock", "A Embarcar", "Embarques", "Meta a Emb", "Meta Emb", "Meta Mes"]

        # Rellenar tanto null como NaN con 0 en esas columnas
        status = status.with_columns([
            pl.col(col).fill_null(0).fill_nan(0) for col in columnas_a_rellenar
        ])

        # print(meses)

        # Hacer join con status
        df_final = (
            df_stock_proyectado
            .join(status, on="ID", how="left")
        )

        print(df_final.filter((pl.col('ID').str.contains('59012110')) & (pl.col('Mes') > 0)).sort(['Mes']))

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

            print(df_final.filter((pl.col('ID') == GTR) & (pl.col('Mes').is_in(range(1, 13)))).select(
                ['Mes', 'Meta Mes Ajustada']))
        else:
            df_final = df_final.with_columns(pl.col('Meta Mes').alias('Meta Mes Ajustada'))
        ########################### FIN DE AJUSTE DE MESES PARA SUAVIZADO ##################################

        temp_list = []
        meses = status['Meta Mes'].unique().to_list()

        # Calcular Prom Ppto XM con ventana dinámica basada en Meta Mes
        for m in meses:
            if m > 0:
                temp_df = df_final.filter(pl.col("Meta Mes") == m).sort(['Mes'], descending=True)
                temp_df = (
                    temp_df
                    .with_columns([
                        pl.col("Ppto")
                        .rolling_mean(window_size=round(m), min_periods=1)  # Ventana dinámica por Meta Mes
                        .over("ID")
                        .alias("Prom Ppto XM")
                    ])
                    .sort(["ID", "Mes"])  # Asegurar orden
                )
            else:
                temp_df = df_final.filter(pl.col("Meta Mes") == m)
                temp_df = (
                    temp_df
                    .with_columns([
                        pl.col("Ppto")
                        .alias("Prom Ppto XM")
                    ])
                    .sort(["ID", "Mes"])  # Asegurar orden
                )
            temp_list.append(temp_df)

        df_final = pl.concat(temp_list).with_columns(pl.col('Prom Ppto XM').shift(-1).alias('Prom Ppto XM'))
        df_final = (df_final.with_columns([
            (pl.col('Prom Ppto XM') * pl.col('Meta Mes Ajustada')).alias('Meta Stock Cantidades')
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
                n_shift = (l - 1)
                aux_l = l

            else:
                n_shift = 1
                aux_l = 1

            temp_df = (temp_df.with_columns((pl.col('Llegadas Pedidos').shift(-n_shift).over('ID')).alias('Pedidos')))
            temp_df = temp_df.filter(pl.col("lead_time") == l).sort(['Mes'], descending=False)
            temp_df = (
                temp_df
                .with_columns(pl.col('Prom Ppto XM').shift(-l + 1).over('ID').alias('Prom Ppto LT'))
                .with_columns((pl.col('Pedidos') / pl.col('Prom Ppto LT')).alias('Meses Pedidos'))
                .with_columns([
                    pl.col("Meses Pedidos")
                    .rolling_sum(window_size=round(aux_l), min_periods=1)  # Ventana dinámica por Meta Mes
                    .over("ID")
                    .alias("Meses Pedidos Acum LT")
                ])
                .with_columns([
                    pl.col("Pedidos")
                    .rolling_sum(window_size=round(aux_l), min_periods=1)  # Ventana dinámica por Meta Mes
                    .over("ID")
                    .alias("Pedidos Acum LT")
                ])
                .sort(["ID", "Mes"])  # Asegurar orden
            )
            temp_list.append(temp_df)

        df_final = (pl.concat(temp_list).rename({'Stock_Inicial': 'Stock Inicial s/ Ped',
                                                 'Stock_Final_sin_Pedidos': 'Stock s/ Ped',
                                                 'Stock Final con Pedidos': 'Stock c/ Ped',
                                                 'Llegadas Totales': 'Lleg. Tot.'})
                    .with_columns((pl.col('Ultimo FOB') * pl.col('Pedidos')).alias('Valor de Compra USD'))
                    .with_columns(pl.when(pl.col('Mes') == MES_ACTUAL).then(pl.col('Stock Inicial s/ Ped'))
                                  .otherwise(pl.col('Stock c/ Ped').shift(1).over('ID')).alias('Stock Inicial c/ Ped'))
                    .join(df_meses, on='Mes', how='left'))

        # print(df_final.filter((pl.col('ID') == GTR) & (pl.col('Mes').is_in(range(1,13)))).select(['Mes',"Stock Inicial s/ Ped",
        #                                                                                           "Ppto", "Stock s/ Ped",
        #                                                                                           'Pedidos', "Lleg. Tot.",
        #                                                                                           "Stock c/ Ped"]))

        # df_final = ((df_final.join(fobs, on='ID', how='left')
        #             .with_columns((pl.col('Ultimo FOB') * pl.col('Pedidos')).alias('Valor de Compra USD')))
        #             .join(df_meses, on='Mes', how='left'))
        print(df_final.columns)
        print('Guardando archivos...')
        # path_parquet = fr'\\NTB-0526\Users\mgreco\OneDrive - chacomer.com.py\Ppto Compras\Ppto Compras Polars sin Suavizado'
        path_parquet = fr'C:\Users\cozun\Downloads\Ppto Compras TEST {aux_str} Sociedad {str(sociedad)} {str(version).replace('.', '')}-{str(tipo_ppto).replace('.', '').replace('/', '')}'

        df_final = (df_final.with_columns(pl.lit(version).alias('Version'))
                    .with_columns(pl.lit(tipo_ppto).alias('Tipo de Ppto'))
                    .with_columns(pl.lit(today).alias('Fecha Forecast'))
                    .with_columns(pl.lit('USD').alias('Moneda'))
                    .with_columns(pl.lit(sociedad).alias('Sociedad')))

        df_final.write_parquet(path_parquet + '.parquet')
        # df_final.write_excel(path_parquet + '.xlsx')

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
        # categorical_cols = ['Nombre Proveedor', 'Continente', 'Zona', 'Origen']
        # df[categorical_cols] = df[categorical_cols].astype(str).fillna('Desconocido')

        # # Reemplazar valores nulos en la columna de fechas con una fecha predeterminada
        # df['Fecha'] = df['Fecha'].fillna(pd.to_datetime('2000-01-01'))

        # df.columns = df.columns.str.replace(' ', '_', regex=True).str.replace('/', '', regex=True)
        # df = df.rename(columns={'Lleg._Tot.': 'Lleg_Tot',
        #                         'Mat_Desc.': 'Mat_Desc',
        #                         'Ppto_Vent._2025_según_precio_promedio_25': 'Precio_Prom_Venta_2025'})
        # print(df.columns)

        # engine = create_engine(f"mysql+pymysql://mgreco:Chacomer2025@192.168.10.163:3307/compras")

        # df['Fecha'] = pd.to_datetime(df['Fecha'], dayfirst=True)

        # df = df[df['Fecha'].dt.year.isin([año_today, año_today + 1])]

        # df.to_sql('forecast_compras', con=engine, if_exists='append', index=False)

        # # df_final.write_excel(path_parquet + '.xlsx')

        # print('Archivo guardado en Parquet y SQL.')

        # # tipo = {0: 'Ppto Crec. 10',
        # #         1: 'Ppto c/ Crec. Linea',
        # #         2: 'Ppto Crec. 10 Meta Mes Dism.',
        # #         3: 'Ppto Crec. 10 Meta mes Dism. Extra.'}
        #
        # df_compras = pl.read_excel(f'Base Pagos {sociedad_name}.xlsx').with_columns(pl.col('Año de Ppto').cast(pl.Int32).alias('Año de Ppto'))
        # # ALT 126 ~
        # df_compras = df_compras.filter(~((pl.col('Version') == version) &
        #                                   (pl.col('Tipo de Ppto') == tipo_ppto) &
        #                                   (pl.col('Año de Ppto') == año_today)))
        #
        # dfp = df_final
        # dfp = (dfp.with_columns(pl.lit(version).alias('Version'))
        #        .with_columns(pl.lit(tipo_ppto).alias('Tipo de Ppto'))
        #        .with_columns(pl.lit(año_today).alias('Año de Ppto'))
        #        .with_columns(pl.lit('USD').alias('Moneda'))
        #        .with_columns(pl.lit('#').alias('Doc. Compras'))
        #        .with_columns(pl.col("Fecha").str.to_datetime(format="%d/%m/%Y").alias("Fecha"))
        #        .with_columns(pl.col("Fecha").dt.year().alias("año"))
        #        .with_columns(pl.col("Fecha").dt.month().alias("nro_mes"))
        #         .with_columns(
        #             (pl.col("Proveedor") + "-" +
        #              pl.col("Grupo artículos") + "-" +
        #              pl.col("Jerarquia 1") + "-" +
        #              pl.col("Jerarquía 2") + "-" +
        #              pl.col("nro_mes").cast(pl.String) + "-" +
        #              pl.col("año").cast(pl.String)).alias("Contrato")
        #         )
        #        )
        #
        # dfp = dfp.with_columns(
        #     pl.col("Fecha").cast(pl.Date)  # Convertir a tipo fecha sin horas
        # )
        #
        # dfp = dfp.rename({'Valor de Compra USD': 'CM Pendiente',
        #                   'Grupo artículos': 'Grupo de artículos',
        #                   'Jerarquia 1': 'Jerarquía 1',
        #                   'Fecha': 'Fecha Creacion Doc. Compra'})
        #
        # columnas = ['Origen',
        #             'Proveedor',
        #             'Nombre Proveedor',
        #             'Grupo de artículos',
        #             'Jerarquía 1',
        #             'Jerarquía 2',
        #             'Fecha Creacion Doc. Compra',
        #             'Contrato',
        #             'Doc. Compras',
        #             'Moneda',
        #             'Version',
        #             'Tipo de Ppto',
        #             'Año de Ppto']
        #
        # dfp = dfp.group_by(columnas).agg(pl.sum('CM Pendiente'))
        # columnas.append('CM Pendiente')
        # df_compras = df_compras.select(columnas)
        #
        # print(df_compras.head(1))
        # print(dfp.head(1))
        #
        # df_compras = pl.concat([df_compras, dfp])
        # df_compras.write_excel(f'Base Pagos {sociedad_name}.xlsx')

        end_time = time.time()
        elapsedtime = round(end_time - start_time)
        # Calculate minutes and seconds
        minutes = elapsedtime // 60
        seconds = elapsedtime % 60

        print(f'Cálculos finalizados en {minutes} minutos y {seconds} segundos.')