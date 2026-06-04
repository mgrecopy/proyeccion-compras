#!/usr/bin/env python
# coding: utf-8

# # **Importación de librerías**

# ## General

# In[1]:


import os
import sys
import io


# ## Google Sheets

# In[2]:


get_ipython().run_line_magic('pip', 'install gspread oauth2client')
get_ipython().run_line_magic('pip', 'install gspread')
get_ipython().run_line_magic('pip', 'install openpyxl')
get_ipython().run_line_magic('pip', 'install google-api-python-client')

import gspread
import openpyxl
import json
import time
import requests
import pandas as pd

from oauth2client.service_account import ServiceAccountCredentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload
from googleapiclient.http import MediaIoBaseUpload

from google.oauth2 import service_account

from datetime import datetime
from openpyxl.utils import get_column_letter


# ## MySQL

# In[3]:


get_ipython().run_line_magic('pip', 'install mysql-connector-python')

# Conexión a la base de datos
import mysql.connector


# # **0. Configuración inicial**

# ## Valores globales

# In[4]:


# Constantes    - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -

#   Planilla de registro de transformaciones
# ID_PLANILLA_BASE_DEL_PROYECTO           = "1xFXwSTy3m9QyTzCVdROk59AgWQWKgeXeIFcp5nnWVZE" # Versión Anterior
ID_PLANILLA_BASE_DEL_PROYECTO           = "1ol0J8eakCEZxGw2_FUL7XmL-TGfMxGbDDOALtlahXA8" # Versión Nueva

NOMBRE_HOJA_AJUSTES                     = "ajustes"
NOMBRE_HOJA_REGISTRO_EJECUCIONES        = "ejecuciones"

ETAPA_MENSAJE_GENERAL                   = "GENERAL"
ETAPA_MENSAJE_CONFIGURACION             = "CONFIGURACIÓN"
ETAPA_MENSAJE_EXTRACCION                = "EXTRACCIÓN"
ETAPA_MENSAJE_TRANSFORMACION            = "TRANSFORMACIÓN"
ETAPA_MENSAJE_CARGAR                    = "CARGAR"

ETIQUETA_INFO                           = "INFORMACIÓN"
ETIQUETA_ERROR                          = "ERROR"

# Entorno de Ejecucion
NOMBRE_VARIABLE_URL_API_IP_PUBLICA      = "url_api_obtener_ip"

#   Google Sheets
COL_HOJA_EJECUCIONES_ID_EJECUCION                           = "id_ejecucion"
COL_HOJA_EJECUCIONES_FECHA_INICIO_EJECUCION                 = "fecha_inicio_ejecucion"
COL_HOJA_EJECUCIONES_FECHA_FIN_EJECUCION                    = "fecha_fin_ejecucion"
COL_HOJA_EJECUCIONES_CANT_SEGUIMIENTOS_ANTERIOR             = "cant_seguimientos_anterior"
COL_HOJA_EJECUCIONES_CANT_SEGUIMIENTOS_NUEVOS               = "cant_seguimientos_nuevos"
COL_HOJA_EJECUCIONES_ETAPA_CONFIGURACION_INICIAL_EXITOSA    = "etapa_configuracion_inicial_exitosa"
COL_HOJA_EJECUCIONES_ETAPA_EXTRACCION_EXITOSA               = "etapa_extraccion_exitosa"
COL_HOJA_EJECUCIONES_ETAPA_TRANSFORMACION_EXITOSA           = "etapa_transformacion_exitosa"
COL_HOJA_EJECUCIONES_ETAPA_CARGA_EXITOSA                    = "etapa_carga_exitosa"
COL_HOJA_EJECUCIONES_LOG_MENSAJES_EXTRACCION                = "log_mensajes_extraccion"
COL_HOJA_EJECUCIONES_VARIABLES_DE_AJUSTE                    = "variables_de_ajuste"

# RUTA_CREDENCIALES_GOOGLE_CLOUD_LOCAL    = "G:\Mi unidad\Reportes\Bases de Marketing\Credenciales\credenciales_proyecto_google_cloud.json"
RUTA_CREDENCIALES_GOOGLE_CLOUD_LOCAL    = "credenciales_proyecto_google_cloud.json"
RUTA_CREDENCIALES_GOOGLE_CLOUD_COLAB    = "credenciales_proyecto_google_cloud.json"

NOMBRE_ENTORNO_DE_EJECUCION_COLAB      = "Google Colab"
NOMBRE_ENTORNO_DE_EJECUCION_LOCAL      = "Local"

ALCANCES_CREDENCIALES = [
    "https://spreadsheets.google.com/feeds",
    "https://www.googleapis.com/auth/drive"
]

TIEMPO_ESPERA_NORMAL                    = 2     # Segundos a esperar entre peticiones a Google Sheets

#   CRUD
ACCION_CRUD_CREAR                       = "crear"
ACCION_CRUD_LEER                        = "leer"
ACCION_CRUD_ACTUALIZAR                  = "actualizar"
ACCION_CRUD_ACTUALIZAR_O_CREAR          = "actualizar_o_crear"
ACCION_CRUD_ELIMINAR                    = "eliminar"

ACCIONES_CRUD_VALIDAS = [
    ACCION_CRUD_CREAR,
    ACCION_CRUD_LEER,
    ACCION_CRUD_ACTUALIZAR,
    ACCION_CRUD_ACTUALIZAR_O_CREAR
    # ACCION_CRUD_ELIMINAR
]

TIPO_VALOR_TEXTO        = "Texto"
TIPO_VALOR_ENTERO       = "Entero"
TIPO_VALOR_DECIMAL      = "Decimal"
TIPO_VALOR_BOOLEANO     = "Booleano"

A1_ADDRESS_VARIABLES_AJUSTES            = "A2:C"
A1_ADDRESS_VARIABLES_AJUSTES_LECTURA    = "D2:F"

#   MySQL
#       Autos
NOMBRE_VARIABLE_HOST_EDY_AUTOS          = "host_edy_autos"
NOMBRE_VARIABLE_PORT_EDY_AUTOS          = "port_edy_autos"
NOMBRE_VARIABLE_USER_EDY_AUTOS          = "user_edy_autos"
NOMBRE_VARIABLE_PASSWORD_EDY_AUTOS      = "password_edy_autos"
NOMBRE_VARIABLE_DATABASE_EDY_AUTOS      = "db_edy_autos"
#       Motos
NOMBRE_VARIABLE_HOST_EDY_MOTOS          = "host_edy_motos"
NOMBRE_VARIABLE_PORT_EDY_MOTOS          = "port_edy_motos"
NOMBRE_VARIABLE_USER_EDY_MOTOS          = "user_edy_motos"
NOMBRE_VARIABLE_PASSWORD_EDY_MOTOS      = "password_edy_motos"
NOMBRE_VARIABLE_DATABASE_EDY_MOTOS      = "db_edy_motos"

# Variables     - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -

#   Mensajes a imprimir
log_mensajes = []

#   Planilla de registro de transformaciones
credenciales_google_sheets              = None
planilla_base                           = None
cliente_gspread                         = None

hojas_planilla_base                     = {             # Diccionario con las hojas de la planilla base del proyecto
    NOMBRE_HOJA_AJUSTES: None,
    NOMBRE_HOJA_REGISTRO_EJECUCIONES: None
}

#   Variables de ajuste
valores_de_ajuste                       = {}

#   Entorno de ejecución
nombre_entorno_de_ejecucion             = ""
entorno_comprobado                      = False
dependencias_instaladas_correctamente   = False
ip_publica                              = ""

#   Ejecucion actual
fila_registro_ejecucion_actual          = {}

#   Conexión a Drive
servicio_drive                          = None          # Servicio de Google Drive

#   MySQL
#       Autos
conexion_edy_autos          = None
cursor_edy_autos            = None
credenciales_bd_edy_autos   = {
    "host": None,
    "port": None,
    "user": None,
    "password": None,
    "database": None
}

#       Motos
conexion_edy_motos          = None
cursor_edy_motos            = None
credenciales_bd_edy_motos   = {
    "host": None,
    "port": None,
    "user": None,
    "password": None,
    "database": None
}


# ## Funciones auxiliares

# In[5]:


# Funciones de Google Sheets

def obtener_hora_actual_google_sheets():

    '''
    Obtener la hora actual en formato timestamp en Google Sheets.
    '''

    # Fecha base de Google Sheets (30 de diciembre de 1899)
    fecha_base = datetime(1899, 12, 30)

    # Fecha y hora actual
    ahora = datetime.now()

    # Diferencia en días
    delta = ahora - fecha_base

    # Número de días más la fracción del día (segundos en el día actual)
    timestamp = delta.days + (delta.seconds / 86400) + (delta.microseconds / 86400 / 1e6)

    return timestamp


def print_log(
        mensaje:                        str,
        etapa:                          str = None,
        etiquetas:                      list = None,
        sobreescribir_print_anterior:   bool = False
        ):

    '''
    Función que expande el uso del print en la consola.
    Pensado para el registro de mensajes en la planilla de registro de transformaciones.

    Argumentos:
    mensaje (str): Mensaje a imprimir.
    categoria (str, opcional): Categoría del mensaje. Por defecto, se establece como "GENERAL".
    etiquetas (list, opcional): Lista de etiquetas asociadas al mensaje. Por defecto, se establece como una lista con la etiqueta "INFO".
    sobreescribir_print_anterior (bool, opcional): Indicador para sobreescribir el último print. Por defecto, se establece como False.
    '''

    # Variables globales
    global log_mensajes

    # Constantes globales
    global ETAPA_MENSAJE_GENERAL
    global ETIQUETA_INFO

    try:

        # Verificar si se proveyó de una categoría
        if etapa is None:
            etapa = ETAPA_MENSAJE_GENERAL

        # Verificar si se proveyó una lista de etiquetas
        if etiquetas is None:
            etiquetas = [ETIQUETA_INFO]

        # Obtener la fecha y hora actual en Google Sheets
        timestamp_actual            = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        timestamp_actual_gsheets    = obtener_hora_actual_google_sheets()

        # Constriur el mensaje nuevo
        mensaje_log                 = {}
        mensaje_log["fecha_y_hora"] = timestamp_actual_gsheets
        mensaje_log["etapa"]        = etapa
        mensaje_log["etiquetas"]    = etiquetas
        mensaje_log["mensaje"]      = mensaje

        # Añadir el mensaje al log
        log_mensajes.append(mensaje_log)

        # Imprimir el mensaje en la consola
        if not sobreescribir_print_anterior:
            print(f"\t\n{timestamp_actual} - {mensaje_log['etapa']} \t\n{mensaje_log['mensaje']}\t\n")
        else:
            print(f"\t\n{timestamp_actual} - {mensaje_log['etapa']} \t\n{mensaje_log['mensaje']}\t\n", end="\r\r\r\r")

        # Registrar el mensaje en Google Sheets
        # En desarrollo, la función de registro en Google Sheets no está implementada

    except Exception as exception_print_log:
        print(f"Error en la función print_log: {exception_print_log}")


def transformar_rango_a1_a_coordenadas(a1_address: str):

    '''
    Transformar una dirección A1 (como "A1" o "B2") a una estructura de coordenadas (fila, columna).

    Argumentos:
        a1_address (str): Dirección A1 en la que se desea transformar.

    Devuelve:
        coordenadas (dict): Diccionario con los índices de la primera fila, columna, última fila, última columna, cantidad de filas y cantidad de columnas del rango proveído.
    '''

    # Valor a devolver
    coordenadas = {
        "fila_inicio": None,        # Indice de la primera fila del rango proveído
        "columna_inicio": None,     # Indice de la primera columna del rango proveído
        "fila_fin": None,           # Indice de la última fila del rango proveído
        "columna_fin": None,        # Indice de la última columna del rango proveído
        "cant_filas": None,         # Cantidad de filas en el rango proveído
        "cant_columnas": None       # Cantidad de columnas en el rango proveído
    }

    try:

        # Separar las celdas de inicio y fin
        celda_inicio, celda_fin     = a1_address.split(":")

        # Convertir las celdas a coordenadas (fila, columna)
        fila_inicio, columna_inicio = openpyxl.utils.cell.coordinate_to_tuple(celda_inicio)

        # Verificar si existe un indice de fila final
        try:
            fila_fin, columna_fin   = openpyxl.utils.cell.coordinate_to_tuple(celda_fin)
        except Exception as e:
            _, columna_fin          = openpyxl.utils.cell.coordinate_to_tuple(celda_fin + "1")
            fila_fin                = None

        # Calcular la cantidad de filas y columnas
        if fila_fin is None:
            cant_filas  = None
        else:
            cant_filas  = fila_fin - fila_inicio + 1

        cant_columnas   = columna_fin - columna_inicio + 1

        # Asignar los valores
        coordenadas["fila_inicio"]      = fila_inicio
        coordenadas["columna_inicio"]   = columna_inicio
        coordenadas["fila_fin"]         = fila_fin
        coordenadas["columna_fin"]      = columna_fin
        coordenadas["cant_filas"]       = cant_filas
        coordenadas["cant_columnas"]    = cant_columnas

    except Exception as exception_a1_address:

        # Dar aviso del error
        print_log(
            mensaje     = f"Error al intentar obtener las dimensiones del rango A1 ({a1_address}): {exception_a1_address}",
            etapa       = ETAPA_MENSAJE_CONFIGURACION,
            etiquetas   = [ETIQUETA_ERROR]
        )

    finally:

        # Devolver los resultados
        return coordenadas


def transformar_coordenadas_a_rango_a1(
        fila_inicio:    int = None,
        columna_inicio: int = None,
        fila_fin:       int = "",
        columna_fin:    int = None
        ):

    '''
    Transformar coordenadas a una dirección A1 (como "A1" o "B2").
    Los valores de fila_fin y columna_fin se ignoran si no se proporcionan.

    Devuelve:
        rango_a1 (str): Dirección A1 correspondiente a las coordenadas proveídas. Si no hay coordenadas válidas, se devuelve None.
    '''

    # Valor a devolver
    rango_a1 = None

    # Valores globales
    global CATEGORIAS_INFORMACION_A_IMPRIMIR

    try:
        # Condicion para que las coordenadas sean validas
        coordenadas_validas = ((fila_inicio is not None) and (columna_inicio is not None))

        # Verificar validez de las coordenadas
        if coordenadas_validas:

            # Obtener las letras correspodientes a las columna inicial
            columna_inicio_letra = get_column_letter(columna_inicio)

            # Obtener las letras correspodientes a las columna final, si hay
            if columna_fin is not None:
                columna_fin_letra = get_column_letter(columna_fin)
            else:
                columna_fin_letra = ""

            # Construir el rango
            rango_a1 = f"{columna_inicio_letra}{fila_inicio}:{columna_fin_letra}{fila_fin}"

        else:

            # Aviso de la invalidez de las coordenada
            print_log(
                mensaje     = f"Error al intentar convertir las coordenadas ({fila_inicio}, {columna_inicio}, {fila_fin}, {columna_fin}) a un rango a1 (Coordenadas no válidas)",
                etapa       = ETAPA_MENSAJE_CONFIGURACION,
                etiquetas   = [ETIQUETA_ERROR]
            )

    except Exception as exception_a1_addres:

        # Dar aviso del error
        print_log(
            mensaje     = f"Error al intentar convertir las coordenadas a un rango a1: {exception_a1_addres}",
            etapa       = ETAPA_MENSAJE_CONFIGURACION,
            etiquetas   = [ETIQUETA_ERROR]
        )

    finally:

        # Devolver el resultado
        return rango_a1


def crud_registros(
    hoja_repo:              gspread.worksheet,
    rango_a1_registros:     str,
    accion_crud:            str,
    datos_crud:             list = None,            # Es necesario si se desea realizar la acción en base a los valores hallados en cierta matriz de datos
    indices_clave:          list = [0]              # Si no se pasa una lista de indices de las columnas clave, se asume que será la primera de la izquierda
    ):


    '''
    Lo que esta funcion devuelva depende del valor del parámetro "accion_crud" que reciba.

        Caso 1:     ACCION_CRUD_CREAR                   Devuelve "True" si la creación de los registros fue exitosa, "False" si no
        Caso 2:     ACCION_CRUD_LEER                    Devuelve una lista de listas [[], [], []] si encuentra el/los registro correspondiente, "None" si no
        Caso 3:     ACCION_CRUD_ACTUALIZAR              Devuelve "True" si la actualización de todos los registros fue exitosa, "False" si no
        Caso 4:     ACCION_CRUD_ACTUALIZAR_O_CREAR      Devuelve "True" si la actualización/creación de todos los registros fue exitosa, "False" si no
        Caso 5:     ACCION_CRUD_DELETE                  Devuelve "True" si la eliminación de los registros fue exitosa, "False" si no
        Caso 6:     Otro                                Devuelve "None" ya que la acción ingresada no es parte de las acciones CRUD válidas

    Args:
        hoja_repo (gspread.worksheet):                  El objeto del tipo hoja de cálculo correspondiente a la hoja donde el registro será guardado

    '''

    # Variable a devolver (Por defecto "None")
    respuesta = None

    # Variables globales
    global ACCIONES_CRUD_VALIDAS
    global ACCION_CRUD_CREAR
    global ACCION_CRUD_ACTUALIZAR
    global ACCION_CRUD_ACTUALIZAR_O_CREAR
    global ACCION_CRUD_ELIMINAR

    # Constantes globales
    global ETAPA_MENSAJE_CONFIGURACION
    global ETIQUETA_ERROR

    # Variables locales
    filas_registro_nuevo = []                       # Lista quie contendrá las filas (Listas) del nuevo estado del registro
    fila_correspondiente_encontrada = False         # Indicador que marca si una fila con los mismos valores clave fue encontrada

    try:

        # Verificar que los párametros sean válidos según el valor de "accion_crud"A1_ADDRESS_MENSAJES_REGISTRADOS
        if accion_crud == ACCION_CRUD_LEER or accion_crud == ACCION_CRUD_ELIMINAR:
            parametros_validos = (
                True
            )

        else:
            parametros_validos = (
                # Verificar que el nombre de la acción crud proporcionado sea válido (Estar en la lista de acciones crud válidas)
                (ACCIONES_CRUD_VALIDAS.index(accion_crud) >= 0)

                and

                # Verificar que cada elemento de "fila_datos_crud" sea una lista (esta lista será considerada como la fila)
                ((accion_crud in [ACCION_CRUD_CREAR, ACCION_CRUD_ACTUALIZAR, ACCION_CRUD_ACTUALIZAR_O_CREAR]) and ( all( isinstance( fila_datos_crud, list) for fila_datos_crud in datos_crud )))
            )

        # Comprobar la validez de los parámetros
        if not parametros_validos:

            # Dar aviso
            print_log(
                mensaje     = f"Error al intentar realizar la acción {accion_crud} en el rango {rango_a1_registros} de la hoja {hoja_repo.title}: Parámetros inválidos",
                etiquetas   = [ETIQUETA_ERROR],
                etapa       = ETAPA_MENSAJE_CONFIGURACION
            )

            return None

        # Extraer el rango correspondiente a las filas originales que se desean revisar
        filas_registro_original = hoja_repo.get(rango_a1_registros)

        #
        # ACCION CRUD CREAR                                 - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
        #
        if accion_crud == ACCION_CRUD_CREAR:

            # Fijar la respuesta en False
            respuesta = False

            # Insertar los nuevos valores en el rango establecido
            try:

                # Cantidad de filas nuevas
                cant_filas_nuevas = len(datos_crud)

                # Registros originales
                registros_originales = crud_registros(hoja_repo=hoja_repo, rango_a1_registros=rango_a1_registros, accion_crud=ACCION_CRUD_LEER)


                # Cantidad de filas originales
                if len(registros_originales) == 1:

                    for elemento in registros_originales[0]:
                        if elemento != "":
                            cant_filas_originales = len(registros_originales)
                            break

                    else:
                        cant_filas_originales = 0
                else:
                    cant_filas_originales = len(registros_originales)


                # Coordenadas del rango original
                coordenadas_originales = transformar_rango_a1_a_coordenadas(a1_address=rango_a1_registros)


                # Coordenadas del rango a crear
                fila_inicio = coordenadas_originales["fila_inicio"] + cant_filas_originales
                columna_inicio = coordenadas_originales["columna_inicio"]
                fila_fin = fila_inicio + cant_filas_nuevas - 1
                columna_fin = coordenadas_originales["columna_fin"]

                # Obtener el rango de los registros a crear
                rango_a1_registros_nuevos = transformar_coordenadas_a_rango_a1(fila_inicio=fila_inicio, columna_inicio=columna_inicio, fila_fin=fila_fin, columna_fin= columna_fin)

                # Realizar la actualización de los valores
                # print(f"Se va actualizar el rango [{rango_a1_registros_nuevos}] de la hoja ({hoja_repo.title}) con los siguientes datos: {datos_crud}")
                hoja_repo.update(datos_crud, rango_a1_registros_nuevos)

                # Si no ha habido problemas, fijar la respuesta en True para dar aviso de la actualización exitosa del rango
                respuesta = True

            except Exception as exc_crear:

                # Dar aviso del error
                print_log(
                    mensaje     = f"Error al intentar crear los {len(datos_crud)} registros nuevos en la hoja {hoja_repo.title}: {exc_crear}",
                    etiquetas   = [ETIQUETA_ERROR],
                    etapa       = ETAPA_MENSAJE_CONFIGURACION
                )


        #
        # ACCION CRUD LEER                                  - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
        #
        if accion_crud == ACCION_CRUD_LEER:

            # Verificar si se han proveido datos de referencia a ser utilizados como filtros para la acción "leer"
            if datos_crud is not None:

                # Recorrer todas las filas de los registros originales
                for fila_registro_original in filas_registro_original:

                    # Variable que determinara si se incluye esta fila en la respuesta final
                    incluir_fila = True

                    # Por cada indice clave, obtener el valor de la fila en dicho indice, y compararlo con el valor deseado encontrado en la lista de referencia (datos_crud)
                    for indice_clave in indices_clave:

                        try:
                            valor_fila_original = fila_registro_original[indice_clave]      # Valor en la posicion del indice clave actual de la fila original
                            valor_fila_deseado = datos_crud[indice_clave]                   # Valor en la posicion del indice clave actual de la fila de referencia
                        except:

                            # En caso de que la fila original o la de referncia, no tengan un elemento en dicho índice, se dará un error de índice fuera de rango y se procederá a verificar la siguiente fila
                            incluir_fila = False
                            continue

                        # Realizar la comparación entre ambos valores
                        if valor_fila_original != valor_fila_deseado:
                            incluir_fila = False
                            break

                    # En caso de no haber habido ningún valor clave diferente, se incluirá la fila original actual en la lista de registros nuevos
                    if incluir_fila:
                        filas_registro_nuevo.append(fila_registro_original)

                # Fijar la respuesta como la lista de registros nuevos, que fue llenada con cada fila que pasó el filtro
                respuesta = filas_registro_nuevo

            else:

                # En caso de no haber datos de referencia, se devolverá la totalidad de los valores (Filas y Columnas) hallados en el rango solicitado
                respuesta = filas_registro_original

        #
        # ACCION CRUD (ACTUALIZAR) O (ACTUALIZAR O CREAR)   - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
        #
        if accion_crud == ACCION_CRUD_ACTUALIZAR_O_CREAR or accion_crud == ACCION_CRUD_ACTUALIZAR_O_CREAR:

            # Recorrer los registros originales
            for fila_registro_original in filas_registro_original:

                # Inicializar el indicador de fila correspondiente encontrada
                fila_correspondiente_encontrada = False

                # Volver a fijar la lista de los valores clave de la fila de los registros originales en blanco
                lista_valores_clave_registro_original = []      # Lista con los valores clave de los registros originales
                contador_claves = 0

                # Extraer los valores clave de la fila del registro original
                while contador_claves < len(indices_clave):

                    try:
                        lista_valores_clave_registro_original.append(fila_registro_original[indices_clave[contador_claves]])
                    except:
                        lista_valores_clave_registro_original.append("")

                    # Aumentar el contador de claves en 1
                    contador_claves += 1

                # Recorrer cada fila de los nuevos registros que se desean agregar/editar
                for fila_registro_nuevo in datos_crud:

                    # Extraer los valores clave de la fila del nuevo registro
                    lista_valores_clave_registro_nuevo = []     # Lista con los valores clave que, en caso de ser iguales a los valores clave de los registros originales, indicarán cuándo la nueva fila debe utilizarse
                    contador_claves = 0

                    # Extraer los valores clave de la fila del registro original
                    while contador_claves < len(indices_clave):

                        # Extraer el valor clave de cada posicion fijada en indices_clave (Si por error se puso un indice por fuera del rango del nuevo registro, esta parte dará error y se irá al "exception")
                        lista_valores_clave_registro_nuevo.append(fila_registro_nuevo[indices_clave[contador_claves]])

                        # Aumentar el contador de claves en 1
                        contador_claves += 1

                    # Comparar ambas filas y ver si corresponde a la fila del nuevo registro
                    if sorted(lista_valores_clave_registro_original) == sorted(lista_valores_clave_registro_nuevo):

                        # La fila_registro_nuevo es igual a la fila_registro_original
                        fila_correspondiente_encontrada = True

                        # Utilizar la fila de los datos proveidos en lugar de la original, de tal forma que se tengan los datos actualizados

        #
        # ACCION CRUD (ELIMINAR)                            - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
        #
        if accion_crud == ACCION_CRUD_ELIMINAR:
            if datos_crud is None:
                # Obtener las coordenadas del rango a eliminar
                coordenadas_del_rango = transformar_rango_a1_a_coordenadas(rango_a1_registros)

                # En caso de que se de un rango sin un numero de fila en la celda final
                if coordenadas_del_rango["cant_filas"] is None:
                    try:
                        coordenadas_del_rango["cant_filas"] = len(crud_registros(hoja_repo=hoja_repo, accion_crud=ACCION_CRUD_LEER, rango_a1_registros=rango_a1_registros))
                    except:
                        pass

                # Lista 2d de valores vacios a insertar en el rango a eliminar
                valores_vacios = [['' for contador_columna in range(coordenadas_del_rango["cant_columnas"])] for contador_fila in range(coordenadas_del_rango["cant_filas"])]

                hoja_repo.update(valores_vacios, rango_a1_registros)

                # Cambiar el valor a devolver
                respuesta = True
            else:
                pass

    except Exception as e:
        print_log(
            mensaje = f"Error al intentar realizar la acción CRUD ({accion_crud}) en los registros del rango ({rango_a1_registros}) de la hoja ({hoja_repo.title}): {e}",

        )

    finally:
        return respuesta


def obtener_valor_de_ajuste(nombre_ajuste: str, tipo_valor: str = None, utilizar_rango_lectura: bool = False):

    # Valor a devolver
    valor_ajuste = None

    # Valores globales
    global NOMBRE_HOJA_AJUSTES
    global A1_ADDRESS_VARIABLES_AJUSTES
    global A1_ADDRESS_VARIABLES_AJUSTES_LECTURA
    global ACCION_CRUD_LEER
    global NOMBRE_VARIABLE_BORRAR_MENSAJES_ANTERIORES

    global TIPO_VALOR_TEXTO
    global TIPO_VALOR_ENTERO
    global TIPO_VALOR_DECIMAL
    global TIPO_VALOR_BOOLEANO

    global ETAPA_MENSAJE_CONFIGURACION
    global ETIQUETA_ERROR

    global registro_valores_ajuste
    global hojas_planilla_base

    try:
        if (hojas_planilla_base[NOMBRE_HOJA_AJUSTES] is None):
            print_log(
                mensaje     = f"No se ha podido obtener el valor del ajuste ({nombre_ajuste}) porque no se tiene conexión a la hoja ajustes",
                etapa       = ETAPA_MENSAJE_CONFIGURACION,
                etiquetas   = [ETIQUETA_ERROR]
            )
        else:

            time.sleep(0.2)

            if utilizar_rango_lectura:
                valor_ajuste = str(crud_registros(hojas_planilla_base[NOMBRE_HOJA_AJUSTES], A1_ADDRESS_VARIABLES_AJUSTES_LECTURA, ACCION_CRUD_LEER, [nombre_ajuste])[0][1])
            else:
                valor_ajuste = str(crud_registros(hojas_planilla_base[NOMBRE_HOJA_AJUSTES], A1_ADDRESS_VARIABLES_AJUSTES, ACCION_CRUD_LEER, [nombre_ajuste])[0][1])

            # Ajustar el valor según el tipo deseado
            if tipo_valor is not None:
                if      tipo_valor == TIPO_VALOR_TEXTO:
                    valor_ajuste = str(valor_ajuste.replace("'", ""))

                elif    tipo_valor == TIPO_VALOR_ENTERO:
                    valor_ajuste = int(valor_ajuste.replace("'", ""))

                elif    tipo_valor == TIPO_VALOR_DECIMAL:
                    valor_ajuste = float(valor_ajuste.replace("'", "").replace(",", "."))

                elif    tipo_valor == TIPO_VALOR_BOOLEANO:
                    valor_ajuste = bool(valor_ajuste.replace("'", "").upper() == "TRUE")

            # Guardar registro del valor de ajuste
            registro_valores_ajuste[nombre_ajuste] = valor_ajuste

    except Exception as exception_valor_ajuste:
        print_log(
            mensaje     = f"Error al intentar obtener el valor del ajuste ({nombre_ajuste}) del tipo ({tipo_valor}): {exception_valor_ajuste}",
            etapa       = ETAPA_MENSAJE_CONFIGURACION,
            etiquetas   = [ETIQUETA_ERROR]
        )

    finally:
        return valor_ajuste






# ## Funciones

# In[6]:


#   Ejecucion
def obtener_ip_publica():
    '''
    Esta función hace una llamada a una api para verificar la ip publica del ordenador que está ejecutando el programa, y almacena este dato en la variable "ip_publica"

    Devuelve:
    - bool: True si se pudo obtener la IP pública, False si no
    '''

    # Variable a retornar
    ip_conseguida_exitosamente = False

    # Variables globales
    global ip_publica
    global valores_de_ajuste

    # Constantes globales
    global NOMBRE_VARIABLE_URL_API_IP_PUBLICA

    try:

        # Dar aviso del inicio de la funcion

        # Llamar al servicio API establecido
        respuesta_consulta_api = requests.get(valores_de_ajuste[NOMBRE_VARIABLE_URL_API_IP_PUBLICA]).text
        print_log(
            etapa       = ETAPA_MENSAJE_CONFIGURACION,
            mensaje     = f"Intentando obtener la IP pública"
        )

        # Determinar si hubo exito
        ip_conseguida_exitosamente = respuesta_consulta_api is not None

        # Asignar el valor obtenido
        if ip_conseguida_exitosamente:

            ip_publica = str(respuesta_consulta_api)

            # Dar aviso de la direccion ip obtenida
            print_log(f"IP publica obtenida: {ip_publica}")

        else:

            print_log(f"No se pudo obtener la IP publica obtenida")


    except Exception as e:

        # Dar aviso del error
        print_log("Error al intentar obtener la ip pública: ", e)

    finally:

        # Devolver el indicador
        return ip_conseguida_exitosamente


def verificar_entorno_de_ejecucion():

    '''
    Esta función devuelve un "True" si logra importar el paquete "google.colab" lo que, por ende, indica que se está ejecutando en Colab
    Si no logra importar el paquete, devuelve un "False", y asume que se está ejecutando localmente

    Devuelve:
    - bool: True si se logró verificar el entorno con éxito, False si hubo algún error
    '''

    # Variable a retornar
    verificacion_exitosa = False

    # Variables globales
    global entorno_comprobado
    global se_esta_ejecutando_en_colab
    global nombre_entorno_de_ejecucion

    # Constantes globales
    global NOMBRE_ENTORNO_DE_EJECUCION_COLAB
    global NOMBRE_ENTORNO_DE_EJECUCION_LOCAL
    global ETAPA_MENSAJE_CONFIGURACION
    global ETIQUETA_INFO
    global ETIQUETA_ERROR

    try:
        if not entorno_comprobado:

            # Asumir un entorno de ejecución Local por defecto
            nombre_entorno_de_ejecucion = NOMBRE_ENTORNO_DE_EJECUCION_LOCAL

            # Comprobar si el entorno de ejecución es en Google Colab - - - - - - - - -
            try:
                # Se intentará importar el paquete de Google Colab
                import google.colab

                # Si no hay error, se asume que se está ejecutando en Colab
                nombre_entorno_de_ejecucion = NOMBRE_ENTORNO_DE_EJECUCION_COLAB

            except Exception as errorColab:
                # Si hay error, se asume que no se está ejecutando en Colab
                pass


        else:

            # Informar de que ya se ha comprobado el entorno de ejecución
            print_log(
                mensaje = f"Ya se había comprobado que el entorno de ejecución es en: {nombre_entorno_de_ejecucion}",
                etapa = ETAPA_MENSAJE_CONFIGURACION,
                etiquetas = [ETIQUETA_INFO]
                )

        # Cambiar la variable global que indica que se verificó el entorno
        entorno_comprobado = True

        # Cambiar el valor del indicador a devolver por parte de esta función
        verificacion_exitosa = True

    except Exception as e:

        print_log("Error al intentar verificar el entorno de ejecución: ", e)
        # print_log("El programa asumirá un entorno de ejecución local")

    finally:

        # Devolver el indicador
        print_log(f"El nombre del entorno que se ha identificado es: {nombre_entorno_de_ejecucion}")
        return verificacion_exitosa


def instalar_dependencias(forzar_instalacion: bool = False):

    '''
    Esta función instala las dependencias del proyecto considerando el entorno de ejecución actual.

    Argumentos:
    forzar_instalacion (bool): Indica si se desea forzar la instalación de las dependencias, ya que en caso de ya estar instaladas correctamente no se repetirá la instalación.
    Por defecto, se establece como False.

    Devuelve:
    - bool: True si se ha completado con éxito la instalación de las dependencias, False si hubo algún error durante la instalación
    '''

    # Valor a devolver
    instalacion_exitosa = False

    # Constantes globales
    global CATEGORIAS_INFORMACION_A_IMPRIMIR
    global ETAPA_MENSAJE_CONFIGURACION
    global ETIQUETA_INFO

    # Variables globales
    global nombre_entorno_de_ejecucion
    global dependencias_instaladas_correctamente

    try:

        # Comprobar si ya se han instalado las dependencias (o si se desea forzar instalación)
        if forzar_instalacion or (not dependencias_instaladas_correctamente):

            # Dar aviso previa a la instalación de dependencias
            print_log(
                mensaje = "Se procederá a instalar las dependencias",
                etapa = ETAPA_MENSAJE_CONFIGURACION,
                etiquetas = [ETIQUETA_INFO]
            )

            get_ipython().run_line_magic('pip', 'install -q -r "requirements.txt"')

            # Dar aviso posterior a la instalación de dependencias si no hubo errores
            print_log(
                mensaje = "Dependencias instaladas exitosamente",
                etapa = ETAPA_MENSAJE_CONFIGURACION,
                etiquetas = [ETIQUETA_INFO]
            )

            instalacion_exitosa = True

        else:

            print_log(
                mensaje = "Todas las dependencias ya han sido instaladas exitosamente",
                etapa = ETAPA_MENSAJE_CONFIGURACION,
                etiquetas = [ETIQUETA_INFO]
            )

            instalacion_exitosa = True

    except Exception as exception_importar_dependencias:

        print_log(
            mensaje = f"Error al tratar de importar las dependencias: {exception_importar_dependencias}",
            etapa = ETAPA_MENSAJE_CONFIGURACION,
            etiquetas = [ETIQUETA_ERROR]
        )

    finally:
        dependencias_instaladas_correctamente = instalacion_exitosa
        return instalacion_exitosa


def importar_modulos():

    '''
    Esta función importa los módulos.py del proyecto

    Devuelve:
    - bool: True si se ha completado con éxito la importación de los módulos, False si hubo algún error durante la importación
    '''

    # Valor a devolver
    modulos_importados_exitosamente = False

    # Variables globales
    global nombre_entorno_de_ejecucion

    # Constantes
    global NOMBRE_ENTORNO_DE_EJECUCION_COLAB
    global NOMBRE_ENTORNO_DE_EJECUCION_LOCAL

    try:

        # Comprobar entorno de ejecución
        if nombre_entorno_de_ejecucion == NOMBRE_ENTORNO_DE_EJECUCION_COLAB:
            # sys.path.append(os.path.abspath("."))
            pass

        if nombre_entorno_de_ejecucion == NOMBRE_ENTORNO_DE_EJECUCION_LOCAL:
            sys.path.append(os.path.abspath("."))

        print_log(
            mensaje = f"Módulos .py importados exitosamente",
            etapa = ETAPA_MENSAJE_CONFIGURACION,
            etiquetas = [ETIQUETA_INFO]
        )

        modulos_importados_exitosamente = True

    except Exception as exception_importar_modulos:

        print_log(
            mensaje = f"Error al intentar importar los módulos .py: {exception_importar_modulos}",
            etapa = ETAPA_MENSAJE_CONFIGURACION,
            etiquetas = [ETIQUETA_ERROR]
        )

    finally:
        return modulos_importados_exitosamente


#   Google Sheets
def obtener_credenciales_google_sheets():
    '''
    Esta función obtiene las credenciales necesarias para acceder a la planilla de Google Sheets, según el entorno de ejecución actual.

    Devuelve:
    - bool: True si se ha completado con éxito la obtención de las credenciales, False si hubo algún error durante la obtención
    '''

    # Valor a devolver
    credenciales_obtenidas_exitosamente = False

    # Constantes globales
    global ETIQUETA_INFO
    global ETIQUETA_ERROR
    global RUTA_CREDENCIALES_GOOGLE_CLOUD_LOCAL
    global RUTA_CREDENCIALES_GOOGLE_CLOUD_COLAB
    global NOMBRE_ENTORNO_DE_EJECUCION_LOCAL
    global NOMBRE_ENTORNO_DE_EJECUCION_COLAB
    global ALCANCES_CREDENCIALES

    # Variables globales
    global credenciales_google_sheets
    global nombre_entorno_de_ejecucion

    try:

        # Comprobar entorno de ejecución
        verificar_entorno_de_ejecucion()

        # Caso 1: Ejecución local
        if nombre_entorno_de_ejecucion == NOMBRE_ENTORNO_DE_EJECUCION_LOCAL:

            credenciales_google_sheets = service_account.Credentials.from_service_account_file(
                filename    = RUTA_CREDENCIALES_GOOGLE_CLOUD_LOCAL,
                scopes      = ALCANCES_CREDENCIALES
            )

        # Caso 2: Ejecución en google colab
        if nombre_entorno_de_ejecucion == NOMBRE_ENTORNO_DE_EJECUCION_COLAB:
            credenciales_google_sheets = service_account.Credentials.from_service_account_file(
                filename    = RUTA_CREDENCIALES_GOOGLE_CLOUD_COLAB
            )

        # Evaluar el éxito de la obtención de las credenciales
        if credenciales_google_sheets is not None:
            print_log(
                mensaje = "Credenciales de Google Sheets obtenidas exitosamente",
                etapa = ETAPA_MENSAJE_CONFIGURACION,
                etiquetas = [ETIQUETA_INFO]
            )
            credenciales_obtenidas_exitosamente = True

        else:
            print_log(
                mensaje = "Error al obtener las credenciales de Google Sheets",
                etapa = ETAPA_MENSAJE_CONFIGURACION,
                etiquetas = [ETIQUETA_ERROR]
            )

    except Exception as exception_conseguir_credenciales:
        print_log(
            mensaje = f"Error al intentar obtener las credenciales de Google Sheets: {exception_conseguir_credenciales.message}",
            etapa = ETAPA_MENSAJE_CONFIGURACION,
            etiquetas = [ETIQUETA_ERROR]
        )

    finally:
        return credenciales_obtenidas_exitosamente


def conectar_planilla_base(forzar_conexion: bool = False):

    '''
    Esta función se encarga de establecer la conexión inicial a la planilla repositorio de Google Sheets
    Incluye el proceso de utilización del archivo .json con las credenciales para el acceso

    Argumentos:
    - forzar_conexion (bool): Indicador para forzar la conexión independientemente de si ya se ha establecido anteriormente

    Devuelve:
    - bool: True si se ha completado con éxito la conexión a la planilla, False si hubo algún error durante la conexión
    '''

    try:

        # Variable a devolver
        conexion_exitosa = False

        # Variables globales
        global planilla_base
        global credenciales_google_sheets
        global cliente_gspread

        # Constantes globales
        global ID_PLANILLA_BASE_DEL_PROYECTO
        global ETIQUETA_ERROR
        global ETAPA_MENSAJE_CONFIGURACION

        # Comprobar si la conexión ya ha sido establecida
        if (planilla_base is None) or (forzar_conexion):

            # Obtener las credenciales según el entorno de ejecución
            # obtener_credenciales_google_sheets()

            if credenciales_google_sheets is not None:

                # Conectar a Google Sheets
                cliente_gspread = gspread.authorize(credenciales_google_sheets)

                # Abrir la planilla por medio del ID
                planilla_base = cliente_gspread.open_by_key(ID_PLANILLA_BASE_DEL_PROYECTO)

            else:

                # Dar aviso
                print_log(
                    mensaje = "No se puede conectar a la planilla porque no se tienen las credenciales"
                )


        if planilla_base is not None:

            # Cambiar el valor del indicador
            conexion_exitosa = True

            # Dar aviso del éxito
            print_log(
                mensaje     = f"Conexión a la planilla repositorio de Google Sheets establecida exitosamente",
                etapa       = ETAPA_MENSAJE_CONFIGURACION,
                etiquetas   = [ETIQUETA_INFO]
            )

    except Exception as exception_conectar_planilla:

        # Dar aviso del error
        print_log(
            mensaje     = f"Error al intentar conectar a la planilla repositorio de Google Sheets: {exception_conectar_planilla.message}",
            etapa       = ETAPA_MENSAJE_CONFIGURACION,
            etiquetas   = [ETIQUETA_ERROR]
        )

    finally:

        # Devolver el indicador
        return conexion_exitosa


def obtener_hojas_planilla_base(forzar_reconexion: bool = False):

    '''
    Esta función tiene por objetivo obtener conexión a cada una de las hojas de la planilla de repositorio
    Debe ser llamada luego de establecer conexión con la planilla

    Argumentos:
    - forzar_reconexion (bool): Indica si se desea forzar la reconexión a las hojas, en caso de que estén desconectadas

    Devuelve:
    - bool: True si se han completado con éxito la conexión a todas las hojas, False si hubo algún error durante la conexión
    '''

    try:

        # Indicador a devolver
        hojas_obtenidas_exitosamente = False

        # Declarar las variables globales
        global planilla_base
        global hojas_planilla_base
        global TIEMPO_ESPERA_NORMAL

        # Verificar si ya existe la conexión a la planilla
        if planilla_base is not None:

            for hoja_registro_transformaciones in hojas_planilla_base.keys():

                if (hojas_planilla_base[hoja_registro_transformaciones] is None) or forzar_reconexion:

                    # Dar tiempo a la conexión
                    time.sleep(TIEMPO_ESPERA_NORMAL)

                    try:
                        # Tratar de conectar a la hoja
                        hojas_planilla_base[hoja_registro_transformaciones] = planilla_base.worksheet(hoja_registro_transformaciones)

                        # Dar aviso en caso de éxito
                        print_log(
                            mensaje     = f"Conexión a la hoja ({hoja_registro_transformaciones}) exitosa",
                            etapa       = ETAPA_MENSAJE_CONFIGURACION,
                            etiquetas   = [ETIQUETA_INFO]
                        )

                    except Exception as exception_conectar_hoja:

                        # Dar aviso del error
                        print_log(
                            mensaje     = f"Error al intentar conectar a la hoja ({hoja_registro_transformaciones}) de la planilla repositorio: {exception_conectar_hoja}",
                            etapa       = ETAPA_MENSAJE_CONFIGURACION,
                            etiquetas   = [ETIQUETA_ERROR]
                        )

                        # Devolver el indicador
                        return hojas_obtenidas_exitosamente

            # Cambiar el valor del indicador
            hojas_obtenidas_exitosamente = True

        else:

            # Dar aviso de error
            print_log(
                mensaje     = "No se puede obtener conexión a las hojas de la planilla porque aún no se ha establecido la conexión a la planilla repositorio",
                etapa       = ETAPA_MENSAJE_CONFIGURACION,
                etiquetas   = [ETIQUETA_ERROR]
            )

    except Exception as exception_conectar_hojas:

        # Dar aviso del error
        print_log(
            mensaje     = f"Error al intentar obtener conexión a las hojas de la planilla repositorio: {exception_conectar_hojas}",
            etapa       = ETAPA_MENSAJE_CONFIGURACION,
            etiquetas   = [ETIQUETA_ERROR]
        )

    finally:
        return hojas_obtenidas_exitosamente


def crear_servicio_google_drive():
    '''
    Crea un objeto GoogleDriveService para interactuar con Google Drive

    '''

    # Valor a devolver
    servicio_drive_creado_exitosamente = False

    # Variables globales
    global servicio_drive
    global credenciales_google_sheets

    # Constantes globales
    global ETAPA_MENSAJE_CONFIGURACION
    global ETIQUETA_INFO
    global ETIQUETA_ERROR

    try:

        # Iniciar objeto de cuenta de servicio como None
        servicio_drive = None

        # Crear un objeto GoogleDriveService
        servicio_drive = build('drive', 'v3', credentials=credenciales_google_sheets)

        # Cambiar el valor a devolver
        servicio_drive_creado_exitosamente = servicio_drive is not None

    except Exception as exception_crear_servicio:

        # Dar aviso del error
        print_log(
            mensaje     = f"Error al intentar crear un objeto GoogleDriveService: {exception_crear_servicio}",
            etapa       = ETAPA_MENSAJE_CONFIGURACION,
            etiquetas   = [ETIQUETA_ERROR]
        )

    finally:

        # Devolver el indicador de exito
        return servicio_drive_creado_exitosamente


def obtener_valores_de_ajuste():

    # Valor a devolver
    valores_de_ajuste_obtenidos_exitosamente = False

    # Constantes globales
    global NOMBRE_HOJA_AJUSTES
    global ACCION_CRUD_LEER
    global A1_ADDRESS_VARIABLES_AJUSTES

    global TIPO_VALOR_TEXTO
    global TIPO_VALOR_ENTERO
    global TIPO_VALOR_DECIMAL
    global TIPO_VALOR_BOOLEANO

    # Variables globales
    global valores_de_ajuste

    try:

        # Obtener los valores de ajuste de la planilla
        resultados_valores_de_ajuste = crud_registros(
            accion_crud         = ACCION_CRUD_LEER,
            hoja_repo           = hojas_planilla_base[NOMBRE_HOJA_AJUSTES],
            rango_a1_registros  = A1_ADDRESS_VARIABLES_AJUSTES
        )

        # Iterar a traves de los resultados de la lectura
        for fila in resultados_valores_de_ajuste:

            # Filtrar solo las filas donde hay clave-valor
            if len(fila) > 1:

                # Extraer la clave, el valor, y el tipo de dato
                nombre_ajuste   = fila[0]
                valor_ajuste    = fila[1]
                tipo_valor      = None

                # Comprobar si se especifico un tipo de dato. En caso de que no, se utilizara el tipo "texto" por defecto
                if len(fila) > 2:
                    tipo_valor  = fila[2]

                # Transformar según el tipo de dato
                if      tipo_valor == TIPO_VALOR_TEXTO:
                    valor_ajuste = str(valor_ajuste.replace("'", ""))
                elif    tipo_valor == TIPO_VALOR_ENTERO:
                    valor_ajuste = int(valor_ajuste.replace("'", ""))
                elif    tipo_valor == TIPO_VALOR_DECIMAL:
                    valor_ajuste = float(valor_ajuste.replace("'", "").replace(",", "."))
                elif    tipo_valor == TIPO_VALOR_BOOLEANO:
                    valor_ajuste = bool(valor_ajuste.replace("'", "").upper() == "TRUE")
                else:
                    valor_ajuste = str(valor_ajuste.replace("'", ""))

                # Colocar el valor de la variable en el diccionario
                valores_de_ajuste[nombre_ajuste] = valor_ajuste

        # Cambiar el valor del indicador de exito
        valores_de_ajuste_obtenidos_exitosamente = True

    except Exception as exception_obtencion_ajustes:

        # Dar aviso del error
        print_log(
            mensajes    = f"Error al intentar obtener los valores de ajuste de la planilla: {exception_obtencion_ajustes}",
            etapa       = ETAPA_MENSAJE_CONFIGURACION,
            etiquetas   = [ETIQUETA_ERROR]
        )

    finally:
        return valores_de_ajuste_obtenidos_exitosamente


def obtener_credenciales_bd_edy_autos():
    '''
    Función para obtener las credenciales de la base de datos de EDY Autos

    Devuelve:
        - bool: Indicador de exito en la obtencion de las credenciales de Edy Autos
    '''

    # Valor a devolver
    credenciales_bd_edy_autos_obtenidas = False

    # Variables globales
    global credenciales_bd_edy_autos
    global valores_de_ajuste

    # Constantes globales
    global ETAPA_MENSAJE_CONFIGURACION
    global ETIQUETA_INFO
    global ETIQUETA_ERROR

    global NOMBRE_VARIABLE_HOST_EDY_AUTOS
    global NOMBRE_VARIABLE_PORT_EDY_AUTOS
    global NOMBRE_VARIABLE_USER_EDY_AUTOS
    global NOMBRE_VARIABLE_PASSWORD_EDY_AUTOS
    global NOMBRE_VARIABLE_DATABASE_EDY_AUTOS

    try:

        # Obtener valores de las credenciales, una por una

        # Host
        credenciales_bd_edy_autos["host"]       = valores_de_ajuste[NOMBRE_VARIABLE_HOST_EDY_AUTOS]

        # Port
        credenciales_bd_edy_autos["port"]       = valores_de_ajuste[NOMBRE_VARIABLE_PORT_EDY_AUTOS]

        # User
        credenciales_bd_edy_autos["user"]       = valores_de_ajuste[NOMBRE_VARIABLE_USER_EDY_AUTOS]

        # Password
        credenciales_bd_edy_autos["password"]   = valores_de_ajuste[NOMBRE_VARIABLE_PASSWORD_EDY_AUTOS]

        # Database
        credenciales_bd_edy_autos["database"]   = valores_de_ajuste[NOMBRE_VARIABLE_DATABASE_EDY_AUTOS]

        # Cambiar el indicador de éxito de la función
        credenciales_bd_edy_autos_obtenidas = True

    except Exception as exception_conectar_bd_edy_autos:

        # Dar aviso del error
        print_log(
            mensaje     = f"Error al intentar obtener las credenciales a la base de datos de EDY Autos: {exception_conectar_bd_edy_autos}",
            etapa       = ETAPA_MENSAJE_CONFIGURACION,
            etiquetas   = [ETIQUETA_ERROR]
        )

    finally:

        # Devolver indicador de exito de la función
        return credenciales_bd_edy_autos_obtenidas


def obtener_credenciales_bd_edy_motos():
    '''
    Función para obtener las credenciales de la base de datos de EDY Autos

    Devuelve:
        - bool: Indicador de exito en la obtencion de las credenciales de Edy Autos
    '''

    # Valor a devolver
    credenciales_bd_edy_autos_obtenidas = False

    # Variables globales
    global credenciales_bd_edy_motos
    global valores_de_ajuste

    # Constantes globales
    global ETAPA_MENSAJE_CONFIGURACION
    global ETIQUETA_INFO
    global ETIQUETA_ERROR

    global NOMBRE_VARIABLE_HOST_EDY_MOTOS
    global NOMBRE_VARIABLE_PORT_EDY_MOTOS
    global NOMBRE_VARIABLE_USER_EDY_MOTOS
    global NOMBRE_VARIABLE_PASSWORD_EDY_MOTOS
    global NOMBRE_VARIABLE_DATABASE_EDY_MOTOS

    try:

        # Obtener valores de las credenciales, una por una

        # Host
        credenciales_bd_edy_motos["host"]       = valores_de_ajuste[NOMBRE_VARIABLE_HOST_EDY_MOTOS]

        # Port
        credenciales_bd_edy_motos["port"]       = valores_de_ajuste[NOMBRE_VARIABLE_PORT_EDY_MOTOS]

        # User
        credenciales_bd_edy_motos["user"]       = valores_de_ajuste[NOMBRE_VARIABLE_USER_EDY_MOTOS]

        # Password
        credenciales_bd_edy_motos["password"]   = valores_de_ajuste[NOMBRE_VARIABLE_PASSWORD_EDY_MOTOS]

        # Database
        credenciales_bd_edy_motos["database"]   = valores_de_ajuste[NOMBRE_VARIABLE_DATABASE_EDY_MOTOS]

        # Cambiar el indicador de éxito de la función
        credenciales_bd_edy_autos_obtenidas = True

    except Exception as exception_conectar_bd_edy_autos:

        # Dar aviso del error
        print_log(
            mensaje     = f"Error al intentar obtener las credenciales a la base de datos de EDY Autos: {exception_conectar_bd_edy_autos}",
            etapa       = ETAPA_MENSAJE_CONFIGURACION,
            etiquetas   = [ETIQUETA_ERROR]
        )

    finally:

        # Devolver indicador de exito de la función
        return credenciales_bd_edy_autos_obtenidas


def conectar_bd_edy_autos():

    '''
    Esta función conecta a la base de datos de EDY Autos con las credenciales obtenidas en la función obtener_credenciales_bd_edy_autos y devuelve un indicador de éxito de la conexión.

    Devuelve:
        bool: Indicador de éxito de la conexión.
    '''

    # Variables globales
    global conexion_edy_autos
    global cursor_edy_autos
    global credenciales_bd_edy_autos

    try:

        # Valor a devolver
        conexion_exitosa = False

        # Verificar si se tienen todas las credenciales
        se_tienen_todas_las_credenciales = all(campo is not None for campo in credenciales_bd_edy_autos.values())

        if se_tienen_todas_las_credenciales:

            # Realizar la conexion
            conexion_edy_autos   = mysql.connector.connect(
                host      = credenciales_bd_edy_autos["host"],      # Dirección IP del Servidor
                port      = credenciales_bd_edy_autos["port"],      # Puerto
                user      = credenciales_bd_edy_autos["user"],      # Usuario
                password  = credenciales_bd_edy_autos["password"],  # Contraseña
                database  = credenciales_bd_edy_autos["database"]   # Nombre de la base de datos
            )

            # Crear el objeto curso de la BD
            cursor_edy_autos = conexion_edy_autos.cursor()

            # Cambiar el valor de la variable a devolver
            conexion_exitosa = conexion_edy_autos.is_connected()

        else:

            # Dar aviso de error cuando no se tienen todas las credenciales
            print_log(
                mensaje     = "No se tienen todas las credenciales para conectar a la base de datos de EDY Autos",
                etapa       = ETAPA_MENSAJE_CONFIGURACION,
                etiquetas   = [ETIQUETA_ERROR]
            )

    except Exception as exc_conectar_thinkchat:

        print_log(
            mensaje     = f"Error al intentar conectar a ThinkChat: {exc_conectar_thinkchat.message}",
            etapa       = ETAPA_MENSAJE_CONFIGURACION,
            etiquetas   = [ETIQUETA_ERROR]
        )

    finally:
        return conexion_exitosa


def conectar_bd_edy_motos():

    '''
    Esta función conecta a la base de datos de EDY Autos con las credenciales obtenidas en la función obtener_credenciales_bd_edy_autos y devuelve un indicador de éxito de la conexión.

    Devuelve:
        bool: Indicador de éxito de la conexión.
    '''

    # Variables globales
    global conexion_edy_motos
    global cursor_edy_motos
    global credenciales_bd_edy_motos

    try:

        # Valor a devolver
        conexion_exitosa = False

        # Verificar si se tienen todas las credenciales
        se_tienen_todas_las_credenciales = all(campo is not None for campo in credenciales_bd_edy_motos.values())

        if se_tienen_todas_las_credenciales:

            # Realizar la conexion
            conexion_edy_motos   = mysql.connector.connect(
                host      = credenciales_bd_edy_motos["host"],      # Dirección IP del Servidor
                port      = credenciales_bd_edy_motos["port"],      # Puerto
                user      = credenciales_bd_edy_motos["user"],      # Usuario
                password  = credenciales_bd_edy_motos["password"],  # Contraseña
                database  = credenciales_bd_edy_motos["database"]   # Nombre de la base de datos
            )

            # Crear el objeto curso de la BD
            cursor_edy_motos = conexion_edy_motos.cursor()

            # Cambiar el valor de la variable a devolver
            conexion_exitosa = conexion_edy_motos.is_connected()

        else:

            # Dar aviso de error cuando no se tienen todas las credenciales
            print_log(
                mensaje     = "No se tienen todas las credenciales para conectar a la base de datos de EDY Motos",
                etapa       = ETAPA_MENSAJE_CONFIGURACION,
                etiquetas   = [ETIQUETA_ERROR]
            )

    except Exception as exc_conectar_thinkchat:

        print_log(
            mensaje     = f"Error al intentar conectar a Edy Motos: {exc_conectar_thinkchat.message}",
            etapa       = ETAPA_MENSAJE_CONFIGURACION,
            etiquetas   = [ETIQUETA_ERROR]
        )

    finally:
        return conexion_exitosa


# In[7]:


# obtener_ip_publica()


# ## Función principal

# In[8]:


def main_configuracion_inicial():

    # Valor a devolver
    configuracion_inicial_exitosa = False

    # Constantes globales
    global ETAPA_MENSAJE_CONFIGURACION
    global ETAPA_MENSAJE_GENERAL
    global ETIQUETA_INFO
    global ETIQUETA_ERROR
    global COL_HOJA_EJECUCIONES_ETAPA_CONFIGURACION_INICIAL_EXITOSA

    # Variables globales
    global fila_registro_ejecucion_actual
    global log_mensajes

    try:
        # Dar aviso de inicio de la etapa
        print_log(
            mensaje     = "Iniciando función de configuración inicial",
            etapa       = ETAPA_MENSAJE_GENERAL,
            etiquetas   = [ETIQUETA_INFO]
        )

        # Variable que va a guardar el exito de los pasos
        pasos_completados = []

        # Realizar los pasos de configuracion inicial

        # Verificar entorno de ejecución
        log_mensajes = []

        # Verificar entorno de ejecución
        pasos_completados.append(verificar_entorno_de_ejecucion())

        # Instalar dependencias
        pasos_completados.append(instalar_dependencias())

        # Importar módulos
        pasos_completados.append(importar_modulos())

        # Obtener credenciales de Google Sheets
        pasos_completados.append(obtener_credenciales_google_sheets())

        # Conectar a la planilla del registro de transformaciones
        pasos_completados.append(conectar_planilla_base(forzar_conexion=True))

        # Obtener hojas del repositorio
        pasos_completados.append(obtener_hojas_planilla_base(forzar_reconexion=True))

        # Obtener los valores de ajuste
        pasos_completados.append(obtener_valores_de_ajuste())

        # Obtener la IP del entorno de ejecucion
        pasos_completados.append(obtener_ip_publica())

        # Crear objeto de servicio de Drive
        pasos_completados.append(crear_servicio_google_drive())

        # Obtener credenciales de Edy Autos
        pasos_completados.append(obtener_credenciales_bd_edy_autos())

        # Obtener credenciales de Edy Autos
        pasos_completados.append(obtener_credenciales_bd_edy_motos())

        # Conectar a la base de datos de Edy Autos
        pasos_completados.append(conectar_bd_edy_autos())

        # Conectar a la base de datos de Edy Motos
        pasos_completados.append(conectar_bd_edy_motos())

        # Evaluar el éxito de los pasos de configuración inicial
        cantidad_pasos_completados_exitosamente = 0

        for paso_configuracion in pasos_completados:

            paso_fue_exitoso = (paso_configuracion == True)

            if paso_fue_exitoso:
                cantidad_pasos_completados_exitosamente += 1

        # Dar aviso de éxito o fracaso
        if cantidad_pasos_completados_exitosamente == len(pasos_completados):

            configuracion_inicial_exitosa = True

            print_log(
                mensaje     = "La configuración inicial se ha completado exitosamente",
                etapa       = ETAPA_MENSAJE_GENERAL,
                etiquetas   = [ETIQUETA_INFO]
            )

        else:

            print_log(
                mensaje     = f"La cantidad de pasos de la configuración inicial no coincide con la cantidad esperada ({cantidad_pasos_completados_exitosamente}/{len(pasos_completados)}) {pasos_completados}",
                etapa       = ETAPA_MENSAJE_GENERAL,
                etiquetas   = [ETIQUETA_ERROR]
            )

    except Exception as exception_configuracion_inicial:

        print_log(
            mensaje     = f"Error al intentar iniciar la configuración inicial: {exception_configuracion_inicial}",
            etapa       = ETAPA_MENSAJE_GENERAL,
            etiquetas   = [ETIQUETA_ERROR]
        )

    finally:
        # Devolver el indicador
        return configuracion_inicial_exitosa


# In[9]:


# main_configuracion_inicial()


# # **1. Extracción**

# ## Valores globales

# In[10]:


# Constantes

#   Google Drive
PREFIJO_URL_CARPETA_DRIVE                                   = "https://drive.google.com/drive/folders/"

NOMBRE_VARIABLE_ID_NUEVA_EJECUCION                          = "id_nueva_extraccion"
NOMBRE_VARIABLE_INFORMAR_PROGRESO_EXTRACCION                = "informar_progreso_en_extraccion_de_tablas"
NOMBRE_VARIABLE_TABLA_PROSPECTO                             = "nombre_tabla_prospectos"
NOMBRE_VARIABLE_TABLA_HISTORICO                             = "nombre_tabla_seguimientos"
NOMBRE_VARIABLE_BATCH_SIZE                                  = "batch_size"
NOMBRE_VARIABLE_FECHA_CERRADO                               = "fecha_cerrado"
NOMBRE_VARIABLE_EXTRAER_DESDE_FECHA_CERRADO                 = "extraer_desde_fecha_cerrado"
NOMBRE_VARIABLE_COLUMNA_ID_PROSPECTO                        = "nombre_columna_id_prospecto"
NOMBRE_VARIABLE_COLUMNA_ID_SEGUIMIENTO                      = "nombre_columna_id_seguimiento"
NOMBRE_VARIABLE_COLUMNA_FECHA_SEGUIMIENTO_HISTORICO         = "nombre_columna_fecha_seguimiento_historico"
NOMBRE_VARIABLE_COLUMNA_HORA_SEGUIMIENTO_HISTORICO          = "nombre_columna_hora_seguimiento_historico"
NOMBRE_VARIABLE_COLUMNA_FECHA_SEGUIMIENTO_PROSPECTO         = "nombre_columna_fecha_seguimiento_prospecto"
NOMBRE_VARIABLE_COLUMNA_HORA_SEGUIMIENTO_PROSPECTO          = "nombre_columna_hora_seguimiento_historico"

# Variables

#   Google Drive
lista_archivos_historico_originales     = None  # Archivos dentro de la carpeta del registro histórico original la cual contiene los archivos csv
lista_archivos_cobertura_originales     = None  # Archivos dentro de la carpeta del registro de cobertura original la cual contiene los archivos csv

dict_df_historicos_original             = {}    # Diccionario de DataFrames que contienen los datos de la planilla original

#   Google Sheets
fila_registro_ejecucion_actual          = {     # Diccionario que representa la fila del registro de ejecución actual
    COL_HOJA_EJECUCIONES_ID_EJECUCION: None,
    COL_HOJA_EJECUCIONES_FECHA_INICIO_EJECUCION: None,
    COL_HOJA_EJECUCIONES_FECHA_FIN_EJECUCION: None,
    COL_HOJA_EJECUCIONES_VARIABLES_DE_AJUSTE: None,
    COL_HOJA_EJECUCIONES_LOG_MENSAJES_EXTRACCION: None
}

df_registro_extracciones        = None

#   MySQL
progreso_decimal_actual         = 0
progreso_porcentaje_actual      = 0

df_historico            = None
df_prospecto            = None

df_historico_motos      = None
df_prospecto_motos      = None



# ## Funciones auxiliares

# In[11]:


def listar_archivos_carpeta_drive(id_carpeta: str):

    '''
    Obtiene lalista de archivos de una carpeta de Google Drive con el ID de la carpeta.

    Argumentos:
        id_carpeta: str - ID de la carpeta de Google Drive.

    Devuelve:
        lista_archivos: Lista de objetos de la clase DriveFile. Si no hay archivos en la carpeta, devuelve una lista vacía.
    '''

    # Valor a devolver
    lista_archivos = None

    # Variables globales
    global credenciales_google_sheets
    global servicio_drive

    try:

        # Obtener la lista de archivos en la carpeta
        resultados      = servicio_drive.files().list(q=f"'{id_carpeta}' in parents", fields="files(id, name)").execute()

        # Obtener los items (archivos) de la lista
        lista_archivos  = resultados.get('files', [])

    except Exception as exception_obtencion_archivos_carpeta_drive:

        # Dar aviso de error al intentar obtener la carpeta del registro histórico original
        print_log(
            mensaje     = f"Error al intentar obtener la lista de archivos de la carpeta de Drive con id ({id_carpeta}): {exception_obtencion_archivos_carpeta_drive}",
            etapa       = ETAPA_MENSAJE_EXTRACCION,
            etiquetas   = [ETIQUETA_ERROR]
        )

    finally:

        # Devolver la lista de archivos
        return lista_archivos


def transformar_excel_a_df(id_archivo_excel: str, indice_hoja: int = 0):

    '''
    Transforma un archivo Excel a un DataFrame.

    Argumentos:
    id_archivo_excel: str - ID del archivo Excel de Google Drive.
    indice_hoja: int - Índice de la hoja en el archivo Excel a transformar (incia en 0).

    Devuelve:
    df: pandas.DataFrame - DataFrame con los datos del archivo Excel. Si el archivo no contiene datos, devuelve None.
    '''

    # Valor a devolver
    df = None

    # Variables globales
    global credenciales_google_sheets
    global servicio_drive
    global cliente_gspread

    try:

        # Crear el request del contenido del archivo Excel
        request = servicio_drive.files().get_media(fileId=id_archivo_excel)

        # Crea un buffer de bytes en memoria
        fh = io.BytesIO()                       # "fh" es acrónimo de "file handle"

        # Crear objeto para la gestión de la descarga del archivo
        downloader = MediaIoBaseDownload(fh, request)

        # Iniciar indicador de progreso de descarga
        done = False

        # Ejecutar la descarga del archivo Excel en el buffer de bytes
        while done is False:
            status, done = downloader.next_chunk()
            print_log(
                mensaje =f'Descargando archivo con id {id_archivo_excel} ({int(status.progress() * 100)}%)',
                etapa = ETAPA_MENSAJE_EXTRACCION,
                etiquetas = [ETIQUETA_INFO]
            )

        fh.seek(0)
        df = pd.read_excel(fh)  # Leer el archivo Excel en un DataFrame

    except Exception as exception_transformacion_excel_df:

        # Dar aviso de error al intentar la transformación del archivo Excel a un DataFrame
        print_log(
            mensaje     = f"Error al intentar transformar la hoja ({indice_hoja}) del archivo Excel con id ({id_archivo_excel}) a un DataFrame: {exception_transformacion_excel_df}",
            etapa       = ETAPA_MENSAJE_EXTRACCION,
            etiquetas   = [ETIQUETA_ERROR]
        )

    finally:

        # Devolver el DataFrame
        return df


def transformar_csv_a_df(id_archivo_csv: str):
    '''
    Transforma un archivo CSV a un DataFrame.

    Argumentos:
    id_archivo_csv: str - ID del archivo CSV de Google Drive.

    Devuelve:
    df: pandas.DataFrame - DataFrame con los datos del archivo CSV. Si el archivo no contiene datos, devuelve None.
    '''

    # Valor a devolver
    df = None

    # Variables globales
    global credenciales_google_sheets
    global servicio_drive
    global cliente_gspread

    # Constantes globales
    global ETIQUETA_INFO
    global ETIQUETA_ERROR

    try:
        # Crear el request del contenido del archivo CSV
        request = servicio_drive.files().get_media(fileId=id_archivo_csv)

        # Crear un buffer de bytes en memoria
        fh = io.BytesIO()                       # "fh" es acrónimo de "file handle"

        # Crear objeto para la gestión de la descarga del archivo
        downloader = MediaIoBaseDownload(fh, request)

        # Iniciar indicador de progreso de descarga
        done = False

        # Ejecutar la descarga del archivo CSV en el buffer de bytes
        while done is False:
            status, done = downloader.next_chunk()
            print_log(
                mensaje = f'Descargando archivo con id {id_archivo_csv} ({int(status.progress() * 100)}%)',
                etapa = ETAPA_MENSAJE_EXTRACCION,
                etiquetas = [ETIQUETA_INFO]
            )

        fh.seek(0)
        df = pd.read_csv(fh)  # Leer el archivo CSV en un DataFrame

    except Exception as exception_transformacion_csv_df:

        # Dar aviso de error al intentar la transformación del archivo CSV a un DataFrame
        print_log(
            mensaje     = f"Error al intentar transformar el archivo CSV con id ({id_archivo_csv}) a un DataFrame: {exception_transformacion_csv_df}",
            etapa       = ETAPA_MENSAJE_EXTRACCION,
            etiquetas   = [ETIQUETA_ERROR]
        )

    finally:

        # Devolver el DataFrame
        return df


def realizar_consulta_sql_edy(
        script_sql:         str,
        usar_bd_edy_autos:  bool = True,
        fetch_por_partes:   bool = False,
        batch_size:         int = 200
    ):
    '''
    Realiza una consulta SQL a la base de datos de Edy.

    Argumentos:
        script_sql:         str - Script SQL a ejecutar.
        usar_bd_edy_autos:  bool - Indicador para utilizar la BD de Edy Autos (True) o la BD de Edy Motos (False).

    Devuelve:
        resultados_consulta_sql: List[tuple] - Resultados de la consulta SQL. Si no se pudo realizar la consulta, devuelve None.
    '''

    # Variable a devolver
    resultados_consulta_sql = None

    # Valores globales
    global cursor_edy_autos
    global cursor_edy_motos

    try:

        # Verificar si se desea utilizar la BD de Edy Autos
        if usar_bd_edy_autos:

            # Ejecutar la consulta
            cursor_edy_autos.execute(script_sql)

            # Verificar si se desea un fetch completo o por partes
            if fetch_por_partes:
                pass
            else:
                # Extraer los resultados
                resultados_consulta_sql = cursor_edy_autos.fetchall()

        else:
            # Ejecutar la consulta
            cursor_edy_motos.execute(script_sql)

            # Verificar si se desea un fetch completo o por partes
            if fetch_por_partes:
                pass
            else:
                # Extraer los resultados
                resultados_consulta_sql = cursor_edy_motos.fetchall()

    except Exception as exception_consulta_edy:

        # Dar aviso del error
        print(f"Error al intentar realizar la consulta SQL a la base de Edy: {exception_consulta_edy.message}")

        # Cambiar el valor de los resultados a None por defecto
        resultados_consulta_sql = None

    finally:
        return resultados_consulta_sql


def obtener_lista_columnas_tabla_edy(
        nombre_tabla: str,
        usar_bd_edy_autos: bool = True
    ):

    # Valor a devolver
    columnas_tabla = []

    # Constantes globales
    global ETAPA_MENSAJE_EXTRACCION

    try:


        # Verificar si se desea utilizar la BD de Edy Autos
        if usar_bd_edy_autos:

            # Construccion de la consulta
            script_sql = f"SELECT COLUMN_NAME FROM information_schema.COLUMNS WHERE TABLE_NAME = '{nombre_tabla}' AND TABLE_SCHEMA = '{credenciales_bd_edy_autos["database"]}'"

            # Ejecucion de la consulta
            respuesta_sql = realizar_consulta_sql_edy(
                script_sql = script_sql,
                usar_bd_edy_autos = usar_bd_edy_autos
            )

        else:

            # Construccion de la consulta
            script_sql = f"SELECT COLUMN_NAME FROM information_schema.COLUMNS WHERE TABLE_NAME = '{nombre_tabla}' AND TABLE_SCHEMA = '{credenciales_bd_edy_motos["database"]}'"

            # Ejecucion de la consulta
            respuesta_sql = realizar_consulta_sql_edy(
                script_sql = script_sql,
                usar_bd_edy_autos = usar_bd_edy_autos
            )

        # Transformar el resulta a una lista
        for nombre_columna in respuesta_sql:
            columnas_tabla.append(nombre_columna[0])    # Originalmente devuelve una tupla por cada nombre de columna por ello sacamos el elemento en el indice 0 por cada columna

    except Exception as exc_obtener_columnas_tabla:
        print_log(
            mensaje = f"Error al intentar obtener las columnas de la tabla '{nombre_tabla}': {exc_obtener_columnas_tabla.message}",
            etapa = ETAPA_MENSAJE_EXTRACCION,
            etiquetas = [ETIQUETA_ERROR]
        )

    finally:
        return columnas_tabla


def obtener_tabla_completa_edy(
        nombre_tabla:           str,
        usar_bd_edy_autos:      bool = True,
        script_sql_adicional:   str = ""
    ):

    '''
    Obtiene la tabla completa de la base de datos de Edy Autos (o la base de datos de Edy Motos en caso de usar_bd_edy_autos = False), utilizando una consulta SQL.

    Argumentos:
        nombre_tabla: str - Nombre de la tabla a obtener.
        usar_bd_edy_autos: bool - Indica si se debe utilizar la base de datos de Edy Autos (True) o la base de datos de Edy Motos (False).

    Devuelve:
        df: pandas.DataFrame - Tabla completa de la base de datos de Edy Autos (o la base de datos de Edy Motos) utilizando la consulta SQL. Si no se obtienen resultados, devuelve None.
    '''

    # Valor a devolver
    tabla_completa = None

    # Constantesn globales
    global ETAPA_MENSAJE_EXTRACCION
    global ETIQUETA_ERROR
    global ETIQUETA_INFO
    global NOMBRE_VARIABLE_INFORMAR_PROGRESO_EXTRACCION
    global NOMBRE_VARIABLE_BATCH_SIZE

    # Variables globales
    global valores_de_ajuste
    global cursor_edy_autos
    global cursor_edy_motos
    global progreso_decimal_actual
    global progreso_porcentaje_actual

    # Variables locales
    progreso            = 0
    cant_filas_totales  = 0
    batch_size          = valores_de_ajuste[NOMBRE_VARIABLE_BATCH_SIZE]

    try:

        # Verificar si se desea informar del progreso de la consulta
        if valores_de_ajuste[NOMBRE_VARIABLE_INFORMAR_PROGRESO_EXTRACCION]:

            # Informar el inicio de la consulta
            print_log(
                mensaje     = f"Obteniendo la cantidad total de filas de la tabla {nombre_tabla}",
                etapa       = ETAPA_MENSAJE_EXTRACCION,
                etiquetas   = [ETIQUETA_INFO]
            )

            # Construir la consulta para obtener la cantidad de filas
            script_sql_preliminar       = f"SELECT COUNT(*) FROM {nombre_tabla} {script_sql_adicional}"

            # Ejecutar la consulta SQL preliminar para obtener la cantidad de filas
            respuesta_sql_preliminar    = realizar_consulta_sql_edy(
                script_sql              = script_sql_preliminar,
                usar_bd_edy_autos       = usar_bd_edy_autos
            )

            # Guardar la cantidad de filas de la tabla
            cant_filas_totales = respuesta_sql_preliminar[0][0]

            # Crear la lista que almacenará los resultados parciales del fetch por lote
            respuesta_sql = []

            # Determinar cuál cursor utilizar
            if usar_bd_edy_autos:
                cursor = cursor_edy_autos
            else:
                cursor = cursor_edy_motos

            # Construcción de la consulta SQL principal
            script_sql = f"SELECT * FROM {nombre_tabla} {script_sql_adicional}"

            # Ejecutar la consulta principal
            cursor.execute(script_sql)

            # Crear el contador de las filas
            filas_acumuladas = 0

            # Realizar un fetch por partes (lotes)
            while True:

                # Hacer el fetch parcial
                resultados = cursor.fetchmany(batch_size)

                # Verificar si este lote tiene resultados
                if resultados:

                    # Incrementar el contador de filas acumuladas y calcular el progreso actual
                    filas_acumuladas            += len(resultados)
                    progreso_decimal_actual     = filas_acumuladas / cant_filas_totales
                    progreso_porcentaje_actual  = int(progreso_decimal_actual*100)

                    # Agregar los resultados parciales al resultado final
                    respuesta_sql.extend(resultados)

                    # Informar el progreso actual
                    # if progreso_porcentaje_actual%10 == 0:
                    #     print_log(
                    #         mensaje     = f"Progreso de la extracción de la tabla '{nombre_tabla}' \n{filas_acumuladas}/{cant_filas_totales} - {progreso_porcentaje_actual}%",
                    #         etapa       = ETAPA_MENSAJE_EXTRACCION,
                    #         etiquetas   = [ETIQUETA_INFO],
                    #         sobreescribir_print_anterior = True
                    #     )
                    barra_de_progreso = "|" + "|"*progreso_porcentaje_actual + "-"*(100-progreso_porcentaje_actual) + "|"
                    print(f"Progreso de la extracción de la tabla '{nombre_tabla}': {filas_acumuladas}/{cant_filas_totales} - {progreso_porcentaje_actual}% {barra_de_progreso}", end="\r")

                else:

                    # Detener el bucle en caso de que no hayan más resultados
                    break

            # Resetear el print()
            print("")

        else:

            # Construcción de la consulta SQL principal
            script_sql = f"SELECT * FROM {nombre_tabla} {script_sql_adicional}"

            # Llamada la función para ejecutar la consulta en la BD de Edy Autos
            respuesta_sql = realizar_consulta_sql_edy(
                script_sql              = script_sql,
                usar_bd_edy_autos       = usar_bd_edy_autos
            )

        # Conversión del resultado a un objeto DataFrame
        if respuesta_sql is not None:

            # Instanciacion del DF
            tabla_completa = pd.DataFrame(respuesta_sql)

            # Asignacion del nombre de las columnas al DF
            tabla_completa.columns  = obtener_lista_columnas_tabla_edy(
                nombre_tabla        = nombre_tabla,
                usar_bd_edy_autos   = usar_bd_edy_autos
            )

        else:
            print_log(
                mensaje     = f"No se pudo obtener resultados de la tabla '{nombre_tabla}' usando el script '{script_sql}'",
                etapa       = ETAPA_MENSAJE_EXTRACCION,
                etiquetas   = [ETIQUETA_ERROR]
            )

    except Exception as exc_obtener_tabla_completa:

        # Dar aviso del error en la obtencion de la tabla completa
        print_log(
            mensaje     = f"Error en la obtencion de la tabla completa ({nombre_tabla}): {exc_obtener_tabla_completa.message}",
            etapa       = ETAPA_MENSAJE_EXTRACCION,
            etiquetas   = [ETIQUETA_ERROR]
        )

    finally:

        # Devolver dataframe con la tabla completa y las columnas correspondientes
        return tabla_completa



# ## Funciones

# In[12]:


def realizar_configuracion_inicial_etapa_extraccion():
    '''
    Configura ciertas variables para la etapa de extracción.

    Devuelve:
    etapa_extraccion_configurada_correctamente: bool - Indicador que indica si la configuracion de la etapa de extracción fue exitosa.
    '''

    # Valor a devolver
    etapa_extraccion_configurada_correctamente = False

    # Variables globales
    global fila_registro_ejecucion_actual

    # Constantes globales
    global TIPO_VALOR_ENTERO
    global NOMBRE_VARIABLE_ID_NUEVA_EJECUCION
    global COL_HOJA_EJECUCIONES_FECHA_INICIO_EJECUCION
    global COL_HOJA_EJECUCIONES_ID_EJECUCION

    try:

        # Paso #1: Marcar la fecha y hora de inicio en la fila del registro de la extraccion actual
        fila_registro_ejecucion_actual[COL_HOJA_EJECUCIONES_FECHA_INICIO_EJECUCION] = obtener_hora_actual_google_sheets()

        # Paso #2: Obtener el id del nuevo registro de extracción
        fila_registro_ejecucion_actual[COL_HOJA_EJECUCIONES_ID_EJECUCION] = valores_de_ajuste[NOMBRE_VARIABLE_ID_NUEVA_EJECUCION]

        # Cambiar el valor del indicador de exito en la configuracion de la etapa de extracción
        etapa_extraccion_configurada_correctamente = True

    except Exception as exception_configuracion_etapa_extraccion:

        # Dar aviso de error al intentar la configuración de la etapa de extracción
        print_log(
            mensaje     = f"Error al intentar la configuración de la etapa de extracción: {exception_configuracion_etapa_extraccion}",
            etapa       = ETAPA_MENSAJE_EXTRACCION,
            etiquetas   = [ETIQUETA_ERROR]
        )

    finally:

        # Devolver el indicador
        return etapa_extraccion_configurada_correctamente


def obtener_df_historico():
    '''
    Obtiene un DataFrame con todos los datos del registro histórico.

    Devuelve:
    - bool: Indicador de éxito al obtener el DataFrame con los datos del registro histórico. True si se obtuvo el DataFrame correctamente, False en caso contrario.
    '''

    # Valor a devolver
    df_historico_obtenido_correctamente = False

    # Variables globales
    global df_historico
    global valores_de_ajuste

    # Constantes globales
    global NOMBRE_VARIABLE_TABLA_HISTORICO
    global NOMBRE_VARIABLE_EXTRAER_DESDE_FECHA_CERRADO
    global NOMBRE_VARIABLE_FECHA_CERRADO
    global ETAPA_MENSAJE_EXTRACCION
    global ETIQUETA_ERROR

    try:

        # Verificar si se desea agregar un rango de fecha a la consulta por los registros históricos
        extraer_desde_fecha_cerrado = valores_de_ajuste[NOMBRE_VARIABLE_EXTRAER_DESDE_FECHA_CERRADO]

        # Obtener el nombre de la tabla
        nombre_tabla = valores_de_ajuste[NOMBRE_VARIABLE_TABLA_HISTORICO]

        # En caso de que sí, construir el script sql adicional
        if extraer_desde_fecha_cerrado:

            fecha_cerrado = valores_de_ajuste[NOMBRE_VARIABLE_FECHA_CERRADO]
            letra_tabla = nombre_tabla[0]

            nombre_columna_fecha_seguimiento = str(valores_de_ajuste[NOMBRE_VARIABLE_COLUMNA_FECHA_SEGUIMIENTO_HISTORICO])

            if nombre_columna_fecha_seguimiento.find(" ") != -1:
                nombre_columna_fecha_seguimiento = f"`{nombre_columna_fecha_seguimiento}`"

            script_sql_adicional = f"{letra_tabla} WHERE {letra_tabla}.{nombre_columna_fecha_seguimiento} >= '{fecha_cerrado}'"

        else:
            script_sql_adicional = ""

        # Informar el script completo a utilizar la extracción de los registros históricos
        print_log(
            mensaje     = f"Script SQL a utilizar: SELECT * FROM {nombre_tabla} {script_sql_adicional}",
            etapa       = ETAPA_MENSAJE_EXTRACCION,
            etiquetas   = [ETIQUETA_INFO]
        )

        # Obtener el DataFrame con los datos del registro histórico
        df_historico = obtener_tabla_completa_edy(
            nombre_tabla            = nombre_tabla,
            script_sql_adicional    = script_sql_adicional
        )

        # Cambiar el valor del indicador
        df_historico_obtenido_correctamente = True

    except Exception as exception_obtencion_df_historico:

        # Dar aviso de error al intentar obtener el DataFrame con los datos del registro histórico
        print_log(
            mensaje     = f"Error al intentar obtener el DataFrame con los datos del registro histórico: {exception_obtencion_df_historico}",
            etapa       = ETAPA_MENSAJE_EXTRACCION,
            etiquetas   = [ETIQUETA_ERROR]
        )

    finally:

        # Devolver el indicador
        return df_historico_obtenido_correctamente


def obtener_df_prospectos():
    '''
    Obtiene un DataFrame con todos los datos del registro de la tabla cartera de Edy.

    Devuelve:
    - bool: Indicador de éxito al obtener el DataFrame con los datos del registro de la tabla de cartera. True si se obtuvo el DataFrame correctamente, False en caso contrario.
    '''

    # Valor a devolver
    df_prospecto_obtenido_correctamente = False

    # Variables globales
    global df_prospecto
    global valores_de_ajuste

    # Constantes globales
    global NOMBRE_VARIABLE_TABLA_PROSPECTO
    global NOMBRE_VARIABLE_EXTRAER_DESDE_FECHA_CERRADO
    global NOMBRE_VARIABLE_FECHA_CERRADO
    global NOMBRE_VARIABLE_COLUMNA_FECHA_SEGUIMIENTO_PROSPECTO
    global ETAPA_MENSAJE_EXTRACCION
    global ETIQUETA_ERROR

    try:

        # Verificar si se desea agregar un rango de fecha a la consulta por los registros históricos
        # extraer_desde_fecha_cerrado = valores_de_ajuste[NOMBRE_VARIABLE_EXTRAER_DESDE_FECHA_CERRADO]
        extraer_desde_fecha_cerrado = False

        # Obtener el nombre de la tabla
        nombre_tabla = valores_de_ajuste[NOMBRE_VARIABLE_TABLA_PROSPECTO]

        # Inicializar el valor del script sql adicional
        script_sql_adicional = ""

        # En caso de que sí, construir el script sql adicional
        if extraer_desde_fecha_cerrado:

            fecha_cerrado = valores_de_ajuste[NOMBRE_VARIABLE_FECHA_CERRADO]
            letra_tabla = nombre_tabla[0]

            nombre_columna_fecha_seguimiento = str(valores_de_ajuste[NOMBRE_VARIABLE_COLUMNA_FECHA_SEGUIMIENTO_PROSPECTO])

            if nombre_columna_fecha_seguimiento.find(" ") != -1:
                nombre_columna_fecha_seguimiento = f"`{nombre_columna_fecha_seguimiento}`"

            script_sql_adicional += f"{letra_tabla} WHERE {letra_tabla}.{nombre_columna_fecha_seguimiento} >= '{fecha_cerrado}'"


        # Informar el script completo a utilizar la extracción de los registros históricos
        print_log(
            mensaje     = f"Script SQL a utilizar: SELECT * FROM {nombre_tabla} {script_sql_adicional}",
            etapa       = ETAPA_MENSAJE_EXTRACCION,
            etiquetas   = [ETIQUETA_INFO]
        )

        # Obtener el DataFrame con los datos del registro histórico
        df_prospecto = obtener_tabla_completa_edy(
            nombre_tabla            = nombre_tabla,
            script_sql_adicional    = script_sql_adicional
        )

        # Cambiar el valor del indicador
        df_prospecto_obtenido_correctamente = True

    except Exception as exception_obtencion_df_historico:

        # Dar aviso de error al intentar obtener el DataFrame con los datos del registro histórico
        print_log(
            mensaje     = f"Error al intentar obtener el DataFrame con los datos del registro de los prospecto: {exception_obtencion_df_historico}",
            etapa       = ETAPA_MENSAJE_EXTRACCION,
            etiquetas   = [ETIQUETA_ERROR]
        )

    finally:

        # Devolver el indicador
        return df_prospecto_obtenido_correctamente


def obtener_df_historico_motos():
    '''
    Obtiene un DataFrame con todos los datos del registro histórico.

    Devuelve:
    - bool: Indicador de éxito al obtener el DataFrame con los datos del registro histórico. True si se obtuvo el DataFrame correctamente, False en caso contrario.
    '''

    # Valor a devolver
    df_historico_motos_obtenido_correctamente = False

    # Variables globales
    global df_historico_motos
    global valores_de_ajuste

    # Constantes globales
    global NOMBRE_VARIABLE_TABLA_HISTORICO
    global NOMBRE_VARIABLE_EXTRAER_DESDE_FECHA_CERRADO
    global NOMBRE_VARIABLE_FECHA_CERRADO
    global ETAPA_MENSAJE_EXTRACCION
    global ETIQUETA_ERROR

    try:

        # Verificar si se desea agregar un rango de fecha a la consulta por los registros históricos
        extraer_desde_fecha_cerrado = valores_de_ajuste[NOMBRE_VARIABLE_EXTRAER_DESDE_FECHA_CERRADO]

        # Obtener el nombre de la tabla
        nombre_tabla = valores_de_ajuste[NOMBRE_VARIABLE_TABLA_HISTORICO]

        # En caso de que sí, construir el script sql adicional
        if extraer_desde_fecha_cerrado:

            fecha_cerrado = valores_de_ajuste[NOMBRE_VARIABLE_FECHA_CERRADO]
            letra_tabla = nombre_tabla[0]

            nombre_columna_fecha_seguimiento = str(valores_de_ajuste[NOMBRE_VARIABLE_COLUMNA_FECHA_SEGUIMIENTO_HISTORICO])

            if nombre_columna_fecha_seguimiento.find(" ") != -1:
                nombre_columna_fecha_seguimiento = f"`{nombre_columna_fecha_seguimiento}`"

            script_sql_adicional = f"{letra_tabla} WHERE {letra_tabla}.{nombre_columna_fecha_seguimiento} >= '{fecha_cerrado}'"

        else:
            script_sql_adicional = ""

        # Informar el script completo a utilizar la extracción de los registros históricos
        print_log(
            mensaje     = f"Script SQL a utilizar: SELECT * FROM {nombre_tabla} {script_sql_adicional}",
            etapa       = ETAPA_MENSAJE_EXTRACCION,
            etiquetas   = [ETIQUETA_INFO]
        )

        # Obtener el DataFrame con los datos del registro histórico
        df_historico_motos = obtener_tabla_completa_edy(
            nombre_tabla            = nombre_tabla,
            script_sql_adicional    = script_sql_adicional,
            usar_bd_edy_autos       = False
        )

        # Cambiar el valor del indicador
        df_historico_motos_obtenido_correctamente = True

    except Exception as exception_obtencion_df_historico_motos:

        # Dar aviso de error al intentar obtener el DataFrame con los datos del registro histórico
        print_log(
            mensaje     = f"Error al intentar obtener el DataFrame con los datos del registro histórico en motos: {exception_obtencion_df_historico_motos}",
            etapa       = ETAPA_MENSAJE_EXTRACCION,
            etiquetas   = [ETIQUETA_ERROR]
        )

    finally:

        # Devolver el indicador
        return df_historico_motos_obtenido_correctamente


def obtener_df_prospectos_motos():
    '''
    Obtiene un DataFrame con todos los datos del registro de la tabla cartera de Edy.

    Devuelve:
    - bool: Indicador de éxito al obtener el DataFrame con los datos del registro de la tabla de cartera. True si se obtuvo el DataFrame correctamente, False en caso contrario.
    '''

    # Valor a devolver
    df_prospecto_motos_obtenido_correctamente = False

    # Variables globales
    global df_prospecto_motos
    global valores_de_ajuste

    # Constantes globales
    global NOMBRE_VARIABLE_TABLA_PROSPECTO
    global NOMBRE_VARIABLE_EXTRAER_DESDE_FECHA_CERRADO
    global NOMBRE_VARIABLE_FECHA_CERRADO
    global NOMBRE_VARIABLE_COLUMNA_FECHA_SEGUIMIENTO_PROSPECTO
    global ETAPA_MENSAJE_EXTRACCION
    global ETIQUETA_ERROR

    try:

        # Verificar si se desea agregar un rango de fecha a la consulta por los registros históricos
        # extraer_desde_fecha_cerrado = valores_de_ajuste[NOMBRE_VARIABLE_EXTRAER_DESDE_FECHA_CERRADO]
        extraer_desde_fecha_cerrado = False

        # Obtener el nombre de la tabla
        nombre_tabla = valores_de_ajuste[NOMBRE_VARIABLE_TABLA_PROSPECTO]

        # Inicializar el valor del script sql adicional
        script_sql_adicional = ""

        # En caso de que sí, construir el script sql adicional
        if extraer_desde_fecha_cerrado:

            fecha_cerrado = valores_de_ajuste[NOMBRE_VARIABLE_FECHA_CERRADO]
            letra_tabla = nombre_tabla[0]

            nombre_columna_fecha_seguimiento = str(valores_de_ajuste[NOMBRE_VARIABLE_COLUMNA_FECHA_SEGUIMIENTO_PROSPECTO])

            if nombre_columna_fecha_seguimiento.find(" ") != -1:
                nombre_columna_fecha_seguimiento = f"`{nombre_columna_fecha_seguimiento}`"

            script_sql_adicional += f"{letra_tabla} WHERE {letra_tabla}.{nombre_columna_fecha_seguimiento} >= '{fecha_cerrado}'"


        # Informar el script completo a utilizar la extracción de los registros históricos
        print_log(
            mensaje     = f"Script SQL a utilizar: SELECT * FROM {nombre_tabla} {script_sql_adicional}",
            etapa       = ETAPA_MENSAJE_EXTRACCION,
            etiquetas   = [ETIQUETA_INFO]
        )

        # Obtener el DataFrame con los datos del registro histórico
        df_prospecto_motos = obtener_tabla_completa_edy(
            nombre_tabla            = nombre_tabla,
            script_sql_adicional    = script_sql_adicional,
            usar_bd_edy_autos       = False
        )

        # Cambiar el valor del indicador
        df_prospecto_motos_obtenido_correctamente = True

    except Exception as exception_obtencion_df_prospecto_motos:

        # Dar aviso de error al intentar obtener el DataFrame con los datos del registro histórico
        print_log(
            mensaje     = f"Error al intentar obtener el DataFrame con los datos del registro de los prospectos en motos: {exception_obtencion_df_prospecto_motos}",
            etapa       = ETAPA_MENSAJE_EXTRACCION,
            etiquetas   = [ETIQUETA_ERROR]
        )

    finally:

        # Devolver el indicador
        return df_prospecto_motos_obtenido_correctamente



# ## Función principal

# In[13]:


def main_extraccion():

    # Valor a devolver
    etapa_extraccion_exitosa = False

    # Constantes globales
    global ETAPA_MENSAJE_EXTRACCION
    global ETAPA_MENSAJE_GENERAL
    global ETIQUETA_INFO
    global ETIQUETA_ERROR
    global COL_HOJA_EJECUCIONES_ETAPA_EXTRACCION_EXITOSA

    # Variables globales
    global fila_registro_ejecucion_actual

    try:
        # Dar aviso de inicio de la etapa
        print_log(
            mensaje     = "Iniciando función de Extracción",
            etapa       = ETAPA_MENSAJE_GENERAL,
            etiquetas   = [ETIQUETA_INFO]
        )

        # Variable que va a guardar el exito de los pasos
        pasos_completados = []

        # Realizar los pasos de la etapa de extracción

        # Paso #1: Realizar la configuración inicial de la etapa de extraccion
        pasos_completados.append(realizar_configuracion_inicial_etapa_extraccion())

        # Paso #2: Obtener el DataFrame de histórico seguimientos
        pasos_completados.append(obtener_df_historico())

        # Paso #3: Obtener el DataFrame de prospectos
        pasos_completados.append(obtener_df_prospectos())

        # Paso #2: Obtener el DataFrame de histórico seguimientos de motos
        pasos_completados.append(obtener_df_historico_motos())

        # Paso #3: Obtener el DataFrame de prospectos de motos
        pasos_completados.append(obtener_df_prospectos_motos())

        # Evaluar el éxito de los pasos de configuración inicial
        cantidad_pasos_completados_exitosamente = 0

        for paso_configuracion in pasos_completados:

            paso_fue_exitoso = (paso_configuracion == True)

            if paso_fue_exitoso:
                cantidad_pasos_completados_exitosamente += 1

        # Dar aviso de éxito o fracaso
        if cantidad_pasos_completados_exitosamente == len(pasos_completados):
            etapa_extraccion_exitosa = True
            print_log(
                mensaje     = "La etapa de Extracción se ha completado exitosamente",
                etapa       = ETAPA_MENSAJE_GENERAL,
                etiquetas   = [ETIQUETA_INFO]
            )
        else:
            print_log(
                mensaje     = f"La etapa de Extracción no se ha completado exitosamente ({cantidad_pasos_completados_exitosamente}/{len(pasos_completados)})",
                etapa       = ETAPA_MENSAJE_GENERAL,
                etiquetas   = [ETIQUETA_ERROR]
            )


    except Exception as exception_extraccion:
        print_log(
            mensaje     = f"Error en la etapa de Extracción: {exception_extraccion}",
            etapa       = ETAPA_MENSAJE_GENERAL,
            etiquetas   = [ETIQUETA_ERROR]
        )
    finally:

        # Devolver el indicador
        return etapa_extraccion_exitosa




# # **2. Transformación**

# ## Valores globales

# In[14]:


# Variables globales

df_historico_transformado                       = None      # DataFrame con todos los seguimientos históricos
df_prospecto_transformado                       = None      


# Constantes globales

NOMBRE_VARIABLE_COLUMNA_ID_PROSPECTO_CARTERA    = 'nombre_columna_id_prospecto_cartera'
NOMBRE_VARIABLE_COLUMNA_FECHA_AGENDA            = 'nombre_columna_fecha_agenda'
NOMBRE_VARIABLE_COLUMNA_GRADO_DE_INTERES        = 'nombre_columna_grado_de_interes'


# ## Funciones auxiliares

# In[15]:


def obtener_lista_completa_columnas_df(lista_dataframes: list):

    '''
    Obtiene la lista completa de todas las columnas presentes en los DataFrames.

    Parámetros:
    - lista_dataframes: Lista de DataFrames de los que se desean obtener las columnas.

    Devuelve:
    - List[str]: Lista de todas las columnas presentes en los DataFrames.
    '''

    # Valor a devolver
    lista_columnas_completa = []

    # Variables locales
    contador_dataframes = 0

    try:
        # Obtener la lista completa de todas las columnas presentes en los DataFrames
        for df_historico in lista_dataframes:
            try:
                # Aumentar el contador de DataFrames
                contador_dataframes += 1

                # Añadir las columnas al la lista de columnas completas
                for nombre_columna in df_historico.columns:

                    # Si la columna no está en la lista de columnas completas, añadirla
                    if nombre_columna not in lista_columnas_completa:
                        lista_columnas_completa.append(nombre_columna)

            except Exception as exception_columna_df:
                # Dar aviso de error al intentar obtener las columnas de un DataFrame
                print_log(
                    mensaje     = f"Error al obtener las columnas del DataFrame #{contador_dataframes}: {exception_columna_df}",
                    etapa       = ETAPA_MENSAJE_TRANSFORMACION,
                    etiquetas   = [ETIQUETA_ERROR]
                )

    except Exception as exception_obtener_columnas_completa:

        # Dar aviso de error al intentar obtener la lista completa de todas las columnas
        print_log(
            mensaje     = f"Error al obtener la lista completa de todas las columnas: {exception_obtener_columnas_completa}",
            etapa       = ETAPA_MENSAJE_TRANSFORMACION,
            etiquetas   = [ETIQUETA_ERROR]
        )

    finally:

        # Devolver la lista de columnas completas
        return lista_columnas_completa


def combinar_dataframes(lista_dataframes: list, columnas_a_consolidar: list = None):
    '''
    Combina todos los DataFrames en una sola carpeta de registro transformado.

    Parámetros:
    - lista_dataframes: Lista de DataFrames de los que se desean combinar.
    - columnas_a_consolidar: Lista de columnas que se desean consolidar en la nueva carpeta de registro transformado. Si se omite, se consolidarán todas las columnas.

    Devuelve:
    - pd.DataFrame: Dataframe consolidado.
    '''

    # Valor a devolver
    df_consolidado = None

    try:

        # Definir las columnas a consolidar
        if columnas_a_consolidar is None:
            columnas_a_consolidar = obtener_lista_completa_columnas_df(lista_dataframes)

        # Crear un DataFrame vacío con todas las columnas únicas
        df_consolidado = pd.DataFrame(columns = columnas_a_consolidar)

        # Iterar sobre cada DataFrame en la lista
        for df in lista_dataframes:

            # Reindexar el DataFrame para incluir todas las columnas, rellenando las columnas faltantes con NaN
            df_reindexed = df.reindex(columns = columnas_a_consolidar)

            # Añadir el DataFrame reindexado al DataFrame general
            df_consolidado = pd.concat([df_consolidado, df_reindexed], ignore_index=True)


    except Exception as exception_combinacion_df:

        # Dar aviso de error al intentar combinar los DataFrames
        print_log(
            mensaje     = f"Error al combinar los DataFrames: {exception_combinacion_df}",
            etapa       = ETAPA_MENSAJE_TRANSFORMACION,
            etiquetas   = [ETIQUETA_ERROR]
        )

    finally:

        # Devolver el dataframe consolidado
        return df_consolidado


def normalizar_texto(texto):
    '''
    Limpia el texto de caracteres especiales y de líneas en blanco.'
    '''

    # Constantes globales
    global ETIQUETA_ERROR

    try:

        # Iniciar el texto normalizado
        texto_normalizado = texto

        se_debe_normalizar = (
            isinstance(texto, str) or
            # isinstance(texto, pd.Timestamp) or
            (
                not isinstance(texto, int) and
                not isinstance(texto, float)
            )
        )

        if se_debe_normalizar:

            texto_normalizado = str(texto_normalizado)

            # Validar que el texto sea una cadena
            if isinstance(texto, str):
                # Eliminar caracteres especiales
                texto_normalizado = texto.replace('\n', ' ').replace('\r', ' ')

            # Eliminar líneas en blanco
            texto_normalizado = texto_normalizado.strip()

    except Exception as exception_normalizacion_del_texto:

        # Dar aviso de error al intentar normalizar el texto
        print_log(
            mensaje     = f"Error al intentar normalizar el texto: {exception_normalizacion_del_texto}",
            etapa       = ETAPA_MENSAJE_TRANSFORMACION,
            etiquetas   = [ETIQUETA_ERROR]
        )

    finally:

        # Devolver el texto normalizado
        return texto_normalizado



# ## Funciones

# In[16]:


def transformar_df_historico():
    '''
    Realiza todos los pasos de transformación necesarios sobre el dataframe de seguimientos históricos.
    Debe llamarse previo a la obtención del dataframe de cobertura y todos los demás subconjuntos de datos procedentes de los seguimientos históricos.

    Devuelve:
    - bool: Indicador de éxito al realizar la transformación sobre el dataframe de seguimientos históricos. True si se realizó correctamente la transformación, False en caso contrario.
    '''

    # Valor a devoler
    transformacion_df_historico_exitosa = False

    # Variables globales
    global df_historico_transformado
    global df_historico
    global df_historico_motos
    global valores_de_ajuste

    # Variables locales
    lista_exito_transformaciones = []

    try:

        # Dar aviso del inicio de la funcion
        print_log(
            mensaje     = f"Iniciando transformación del dataframe de gestiones historicos",
            etapa       = ETAPA_MENSAJE_TRANSFORMACION,
            etiquetas   = [ETIQUETA_INFO]
        )

        # Incializar el dataframa historico transformado con la combinación del df Autos y el df motos
        df_historico_transformado = combinar_dataframes([df_historico, df_historico_motos])

        # Normalizar el texto
        df_historico_transformado = df_historico_transformado.applymap(normalizar_texto)

        # Cambiar el valor del indicador de exito
        transformacion_df_historico_exitosa = True

    except Exception as exception_transformacion_df_historico:

        # Dar aviso de error al intentar realizar la transformación sobre el dataframe de seguimientos históricos
        print_log(
            mensaje     = f"Error al intentar realizar la transformación sobre el dataframe de seguimientos históricos: {exception_transformacion_df_historico}",
            etapa       = ETAPA_MENSAJE_TRANSFORMACION,
            etiquetas   = [ETIQUETA_ERROR]
        )

    finally:

        # Devolver el indicador
        return transformacion_df_historico_exitosa


def transformar_df_prospecto():
    '''
    Realiza todos los pasos de transformación necesarios sobre el dataframe de registros de los prospectos de la tabla cartera.
    Debe llamarse previo a la obtención del dataframe de cobertura y todos los demás subconjuntos de datos procedentes de los seguimientos históricos.

    Devuelve:
    - bool: Indicador de éxito al realizar la transformación sobre el dataframe de seguimientos históricos. True si se realizó correctamente la transformación, False en caso contrario.
    '''

    # Valor a devoler
    transformacion_df_prospecto_exitosa = False

    # Variables globales
    global df_prospecto
    global df_prospecto_motos
    global df_prospecto_transformado
    global valores_de_ajuste

    # Variables locales
    lista_exito_transformaciones = []

    try:

        # Dar aviso del inicio de la funcion
        print_log(
            mensaje     = f"Iniciando transformación del dataframe de prospectos",
            etapa       = ETAPA_MENSAJE_TRANSFORMACION,
            etiquetas   = [ETIQUETA_INFO]
        )

        # Incializar el dataframa historico transformado con la combinación del df Autos y el df motos
        df_prospecto_transformado = combinar_dataframes([df_prospecto, df_prospecto_motos])

        # Normalizar el texto
        df_prospecto_transformado = df_prospecto_transformado.applymap(normalizar_texto)

        # Cambiar el valor del indicador de exito
        transformacion_df_prospecto_exitosa = True

    except Exception as exception_transformacion_df_prospecto:

        # Dar aviso de error al intentar realizar la transformación sobre el dataframe de seguimientos históricos
        print_log(
            mensaje     = f"Error al intentar realizar la transformación sobre el dataframe de prospectos: {exception_transformacion_df_prospecto}",
            etapa       = ETAPA_MENSAJE_TRANSFORMACION,
            etiquetas   = [ETIQUETA_ERROR]
        )

    finally:

        # Devolver el indicador
        return transformacion_df_prospecto_exitosa



# ## Función principal

# In[17]:


def main_transformacion():

    # Valor a devolver
    etapa_transformacion_exitosa = False

    # Constantes globales
    global ETAPA_MENSAJE_TRANSFORMACION
    global ETAPA_MENSAJE_GENERAL
    global ETIQUETA_INFO
    global ETIQUETA_ERROR
    global COL_HOJA_EJECUCIONES_ETAPA_TRANSFORMACION_EXITOSA

    # Variables globales
    global fila_registro_ejecucion_actual

    try:
        # Dar aviso de inicio de la etapa
        print_log(
            mensaje     = "Iniciando función de Transformación",
            etapa       = ETAPA_MENSAJE_GENERAL,
            etiquetas   = [ETIQUETA_INFO]
        )

        # Variable que va a guardar el exito de los pasos
        pasos_completados = []

        # Transformar el df historico
        pasos_completados.append(transformar_df_historico())

        # Transformar el df prospecto
        pasos_completados.append(transformar_df_prospecto())

        # Evaluar el éxito de los pasos de configuración inicial
        cantidad_pasos_completados_exitosamente = 0

        for paso_configuracion in pasos_completados:

            paso_fue_exitoso = (paso_configuracion == True)

            if paso_fue_exitoso:
                cantidad_pasos_completados_exitosamente += 1

        # Dar aviso de éxito o fracaso
        if cantidad_pasos_completados_exitosamente == len(pasos_completados):
            etapa_transformacion_exitosa = True
            print_log(
                mensaje     = "La etapa de Transformación se ha completado exitosamente",
                etapa       = ETAPA_MENSAJE_GENERAL,
                etiquetas   = [ETIQUETA_INFO]
            )
        else:
            print_log(
                mensaje     = f"La etapa de Transformación no se ha completado exitosamente ({cantidad_pasos_completados_exitosamente}/{len(pasos_completados)})",
                etapa       = ETAPA_MENSAJE_GENERAL,
                etiquetas   = [ETIQUETA_ERROR]
            )


    except Exception as exception_extraccion:
        print_log(
            mensaje     = f"Error en la etapa de Extracción: {exception_extraccion}",
            etapa       = ETAPA_MENSAJE_GENERAL,
            etiquetas   = [ETIQUETA_ERROR]
        )
    finally:

        # Devolver el indicador
        return etapa_transformacion_exitosa


# # **3. Carga**

# ## Valores globales

# In[18]:


# Constantes
NOMBRE_VARIABLE_ID_CARPETA_REGISTROS                                            = "id_carpeta_registros"
NOMBRE_VARIABLE_ID_CARPETA_REGISTROS_SEGMENTADOS_PROSPECTOS                     = "id_carpeta_registros_segmentados_prospectos"
NOMBRE_VARIABLE_ID_CARPETA_REGISTROS_SEGMENTADOS_HISTORICO                      = "id_carpeta_registros_segmentados_historico"
NOMBRE_VARIABLE_ID_CARPETA_REGISTROS_SEGMENTADOS_FORMATO_PLANILLA_PROSPECTOS    = "id_carpeta_registros_segmentados_planilla_prospectos"
NOMBRE_VARIABLE_ID_CARPETA_REGISTROS_SEGMENTADOS_FORMATO_PLANILLA_HISTORICO     = "id_carpeta_registros_segmentados_planilla_historico"

NOMBRE_VARIABLE_NOMBRE_ARCHIVO_CSV_HISTORICO                    = "nombre_archivo_csv_historico"
NOMBRE_VARIABLE_NOMBRE_ARCHIVO_CSV_PROSPECTO                    = "nombre_archivo_csv_prospectos"

NOMBRE_VARIABLE_SOBREESCRIBIR_ARCHIVOS_EXISTENTES               = "sobreescribir_archivos_existentes"
NOMBRE_VARIABLE_TIEMPO_ESPERA_ELIMINACION                       = "tiempo_espera_eliminacion_archivo_segundos"


# ## Funciones auxiliares

# In[19]:


def eliminar_archivo_google_drive(id_archivo: str = None, nombre_archivo: str = None, id_carpeta: str = None, eliminar_todas_las_coincidencias: bool = False):
    '''
    Elimina un archivo de Google Drive.

    Parámetros:
        id_archivo (str): ID del archivo en Google Drive.
        nombre_archivo (str): Nombre del archivo en Google Drive.
        id_carpeta (str): ID de la carpeta en Google Drive.

    Devuelve:
        True si el archivo se eliminó correctamente, False en caso contrario.
    '''

    # Valor a devolver
    archivo_eliminado_correctamente                 = False

    # Variables globales
    global servicio_drive
    global valores_de_ajuste

    # Constantes globales
    global ETAPA_MENSAJE_CARGAR
    global NOMBRE_VARIABLE_TIEMPO_ESPERA_ELIMINACION

    # Variables locales
    modo_eliminar_por_id_archivo                    = False
    modo_eliminar_por_id_carpeta_y_nombre           = False
    intentos_de_eliminacion_maximo                  = 10
    intentos_de_eliminacion                         = 0

    try:

        # Dar aviso del inicio de la función
        print_log(
            mensaje     = f"Iniciando la función de eliminar el archivo '{nombre_archivo} (id: {id_archivo})' de la carpeta con id '{id_carpeta}' (eliminar_todas_las_coincidencias: {eliminar_todas_las_coincidencias})",
            etapa       = ETAPA_MENSAJE_CARGAR,
            etiquetas   = [ETIQUETA_INFO]
        )

        # Determinar el modo de eliminación
        if id_archivo is not None:  
            modo_eliminar_por_id_archivo            = True
        elif nombre_archivo is not None and id_carpeta is not None:
            modo_eliminar_por_id_carpeta_y_nombre   = True
        else:
            raise ValueError("Debe especificar al menos un ID de archivo o un nombre de archivo y una ID de carpeta.")

        # Eliminar el archivo de Google Drive según el modo de eliminación
        if modo_eliminar_por_id_archivo:

            # Eliminar el archivo por ID
            servicio_drive.files().delete(fileId=id_archivo).execute()

            # Dar aviso de éxito al eliminar el archivo
            print_log(
                mensaje     = f"Se eliminó el archivo con ID: '{id_archivo}'",
                etapa       = ETAPA_MENSAJE_CARGAR,
                etiquetas   = [ETIQUETA_ERROR]
            )

        elif modo_eliminar_por_id_carpeta_y_nombre:

            # Variable para determinar si se puede salir del bucle
            eliminacion_completada = False
            cantida_maxima_intentos_alcanzada = False

            while not eliminacion_completada and not cantida_maxima_intentos_alcanzada:

                # Dar aviso del intento de eliminacion
                print_log(
                    mensaje     = f"Intento de eliminación #{intentos_de_eliminacion}",
                    etapa       = ETAPA_MENSAJE_CARGAR,
                    etiquetas   = [ETIQUETA_INFO]
                )

                # Aumentar el contador de intentos de eliminacion
                intentos_de_eliminacion += 1

                # Eliminar el archivo por ID de carpeta y nombre
                # Buscar si ya existe un archivo con el mismo nombre en la carpeta
                query                       = f"'{id_carpeta}' in parents and trashed=false and name='{nombre_archivo}'"
                response                    = servicio_drive.files().list(q=query, spaces='drive').execute()
                lista_archivos_existentes   = response.get('files', [])

                # Verificar si se encontraron archivos
                if len(lista_archivos_existentes) > 0:

                    # En caso de que si, iterar por cada archivo encontrado
                    for archivo_existente in lista_archivos_existentes:

                        # Extraer los datos del archivo existente
                        nombre_archivo_existente    = str(archivo_existente['name'])
                        id_archivo_existente        = archivo_existente['id']

                        # Comparar el nombre del archivo existente con el nombre del archivo que se quiere eliminar
                        if nombre_archivo_existente.lower() == nombre_archivo.lower():

                            # Eliminar el archivo existente por ID
                            servicio_drive.files().delete(fileId=id_archivo_existente).execute()

                            # Dar aviso de éxito al eliminar el archivo
                            print_log(
                                mensaje     = f"Se eliminó el archivo '{nombre_archivo_existente}' en la carpeta con ID: '{id_archivo_existente}'\nEsperando {valores_de_ajuste[NOMBRE_VARIABLE_TIEMPO_ESPERA_ELIMINACION]} segundo(s)",
                                etapa       = ETAPA_MENSAJE_CARGAR,
                                etiquetas   = [ETIQUETA_ERROR]
                            )

                            # Aplicar el tiempo de espera entre eliminaciones
                            time.sleep(valores_de_ajuste[NOMBRE_VARIABLE_TIEMPO_ESPERA_ELIMINACION])

                            # Determinar si se desea continuar buscando otras coincidencias o detener el bucle a la primera coincidencia
                            if not eliminar_todas_las_coincidencias:
                                # salir del bucle
                                break                        

                    # Buscar si sigue existiendo un archivo con el mismo nombre en la carpeta
                    query                       = f"'{id_carpeta}' in parents and trashed=false and name='{nombre_archivo}'"
                    response                    = servicio_drive.files().list(q=query, spaces='drive').execute()
                    lista_archivos_existentes   = response.get('files',[])

                    # Determinar si ya se puede salir del bucle de eliminacion
                    eliminacion_completada = (len(lista_archivos_existentes) == 0) or (eliminar_todas_las_coincidencias == False) or (intentos_de_eliminacion >= intentos_de_eliminacion_maximo)

                    # En caso de que aún queden coincidencias, y se este buscando eliminar a todas, dar aviso de que se repetira el bucle
                    if not eliminacion_completada:
                        print_log(
                            mensaje     = f"Se repetirá el bucle para buscar otros archivos con el mismo nombre '{nombre_archivo}' en la carpeta con ID: '{id_carpeta}'.",
                            etapa       = ETAPA_MENSAJE_CARGAR,
                            etiquetas   = [ETIQUETA_ERROR]
                        )

                # En caso de que no se encuentren más archivos con ese nombre
                else:
                    print_log(
                        mensaje     = f"No se encontró archivo con nombre {nombre_archivo} en la carpeta con ID: {id_carpeta}.",
                        etapa       = ETAPA_MENSAJE_CARGAR,
                        etiquetas   = [ETIQUETA_ERROR]
                    )

                # Verificar si se alcanzo la cantidad maxima de intentos
                cantida_maxima_intentos_alcanzada = intentos_de_eliminacion >= cantida_maxima_intentos_alcanzada

            # Marcar el indicador de archivo eliminado correctamente
            archivo_eliminado_correctamente = True

    except Exception as exception_eliminar_archivo:
        # Dar aviso de error al intentar eliminar el archivo
        print_log(
            mensaje     = f"Error al intentar eliminar el archivo de Google Drive, los parámetros fueron:\t\n\n                      id_archivo: {id_archivo}\t\n                  nombre_archivo: {nombre_archivo}\t\n                      id_carpeta: {id_carpeta}\t\neliminar_todas_las_coincidencias: {eliminar_todas_las_coincidencias}\t\n\n{exception_eliminar_archivo}",
            etapa       = ETAPA_MENSAJE_GENERAL,
            etiquetas   = [ETIQUETA_ERROR]
        )
    finally:
        # Devolver el indicador
        return archivo_eliminado_correctamente

def crear_archivo_csv_google_drive(df_original: pd.DataFrame, nombre_archivo_nuevo: str, id_carpeta: str, sobreescribir_archivo: bool):

    '''
    Crea un archivo en Google Drive.

    Parámetros:
        id_carpeta (str): ID de la carpeta en Google Drive.
        nombre_archivo_nuevo (str): Nombre del archivo en Google Drive.
        df_original (pd.DataFrame): DataFrame con los datos.
        sobreescribir_archivo (bool): Indicador de si se desea sobreescribir el archivo si ya existe.

    '''

    # Valor a devolver
    archivo_creado_correctamente = False

    # Variables globales
    global servicio_drivers

    # Constantes globales
    global ETAPA_MENSAJE_CARGAR

    # Variables locales
    mimetype_csv = 'text/csv'

    try:

        # Dar aviso de la carga del archivo
        print_log(
            mensaje     = f"Iniciando la función de crear el archivo '{nombre_archivo_nuevo}' en la carpeta con id '{id_carpeta}' (sobreescribir_archivos: {sobreescribir_archivo})",
            etapa       = ETAPA_MENSAJE_CARGAR,
            etiquetas   = [ETIQUETA_INFO]
        )

        # Crear un archivo en Google Drive
        metadatos_archivo_nuevo = {
            'name':     nombre_archivo_nuevo,
            'parents':  [id_carpeta]
        }

        # Verificar si se desea sobreescribir el archivo en caso de que exista otro con el mismo nombre
        if sobreescribir_archivo:
            eliminar_archivo_google_drive(nombre_archivo=nombre_archivo_nuevo, id_carpeta=id_carpeta, eliminar_todas_las_coincidencias=True)

        # Dar aviso del paso actual de la funcion
        print_log(
            mensaje     = f"Creando el buffer",
            etapa       = ETAPA_MENSAJE_CARGAR,
            etiquetas   = [ETIQUETA_INFO]
        )

        # Crear el buffer con los datos del DataFrame
        csv_buffer = io.BytesIO()

        # Dar aviso del paso actual de la funcion
        print_log(
            mensaje     = f"Exportando el Dataframe a un CSV",
            etapa       = ETAPA_MENSAJE_CARGAR,
            etiquetas   = [ETIQUETA_INFO]
        )

        # Exportar el DataFrame a CSV
        df_original.to_csv(csv_buffer, index=False, encoding='utf-8')

        # Dar aviso del paso actual de la funcion
        print_log(
            mensaje     = f"Moviendo el cursor de lectura al principio del buffer de la memoria",
            etapa       = ETAPA_MENSAJE_CARGAR,
            etiquetas   = [ETIQUETA_INFO]
        )

        # Mover el cursor de lectura/escritura al principio del buffer de memoria
        csv_buffer.seek(0)

        # Dar aviso del paso actual de la funcion
        print_log(
            mensaje     = f"Creando el objeto de MediaIoBaseUpload para subir a google drive",
            etapa       = ETAPA_MENSAJE_CARGAR,
            etiquetas   = [ETIQUETA_INFO]
        )

        # Crear un objeto MediaIoBaseUpload para subir el archivo a Google Drive  (con el buffer y el mimetype)
        media = MediaIoBaseUpload(csv_buffer, mimetype=mimetype_csv)

        # Dar aviso del paso actual de la funcion
        print_log(
            mensaje     = f"Subiendo el archivo a Google Drive",
            etapa       = ETAPA_MENSAJE_CARGAR,
            etiquetas   = [ETIQUETA_INFO]
        )

        # Subir el archivo a Google Drive 
        file = servicio_drive.files().create(body=metadatos_archivo_nuevo, media_body=media, fields='id').execute(num_retries=3)

        # Dar aviso de la subida del archivo
        print_log(
            mensaje     = f"Se subió el archivo '{nombre_archivo_nuevo}' con ID: '{file.get('id')}'",
            etapa       = ETAPA_MENSAJE_CARGAR,
            etiquetas   = [ETIQUETA_ERROR]
        )

        # Marcar el indicador de archivo creado correctamente
        archivo_creado_correctamente = True

    except Exception as exception_crear_archivo:

        # Dar aviso de error al intentar crear el archivo
        print_log(
            mensaje     = f"Error al intentar crear el archivo en Google Drive:\n\n{exception_crear_archivo}",
            etapa       = ETAPA_MENSAJE_GENERAL,
            etiquetas   = [ETIQUETA_ERROR]
        )

    finally:

        # Devolver el indicador
        return archivo_creado_correctamente

def buscar_archivo_en_carpeta_2(folder_id, nombre_archivo):
    query = f"'{folder_id}' in parents and name = '{nombre_archivo}' and trashed = false"
    results = servicio_drive.files().list(q=query, fields="files(id, name)").execute()
    files = results.get('files', [])
    if files:
        return files[0]  # Devuelve el primer archivo encontrado
    return None


# ## Funciones

# In[20]:


def cargar_archivos_csv():
    '''
    Carga los archivos CSV a partir de los dataframes específicados
    '''

    # Valor a devolver
    carga_archivos_csv_exitosa = False

    # Constantes globales
    global NOMBRE_VARIABLE_ID_CARPETA_REGISTROS
    global NOMBRE_VARIABLE_NOMBRE_ARCHIVO_CSV_HISTORICO                   
    global NOMBRE_VARIABLE_NOMBRE_ARCHIVO_CSV_PROSPECTO
    global NOMBRE_VARIABLE_SOBREESCRIBIR_ARCHIVOS_EXISTENTES

    global ETAPA_MENSAJE_GENERAL
    global ETAPA_MENSAJE_CARGAR
    global ETIQUETA_INFO
    global ETIQUETA_ERROR

    # Varaibles globales
    global valores_de_ajuste
    global df_historico_transformado
    global df_prospecto_transformado

    # Variables locales
    lista_exito_cargas = []

    try:
        # Dar aviso de inicio de la funcion
        print_log(
            mensaje     = "Iniciando función de cargar archivos .csv",
            etapa       = ETAPA_MENSAJE_CARGAR,
            etiquetas   = [ETIQUETA_INFO]
        )

        # Especificar lista de dataframes a subir
        lista_dataframes_a_cargar = [
            {
                'dataframe':        df_historico_transformado,
                'nombre_archivo':   valores_de_ajuste[NOMBRE_VARIABLE_NOMBRE_ARCHIVO_CSV_HISTORICO],
                'id_carpeta':       valores_de_ajuste[NOMBRE_VARIABLE_ID_CARPETA_REGISTROS]
            },
            {
                'dataframe':        df_prospecto_transformado,
                'nombre_archivo':   valores_de_ajuste[NOMBRE_VARIABLE_NOMBRE_ARCHIVO_CSV_PROSPECTO],
                'id_carpeta':       valores_de_ajuste[NOMBRE_VARIABLE_ID_CARPETA_REGISTROS]
            }
        ]

        # Iterar a través de la lista de datframes a cargar, y llamar a la función para crear archivo en Drive
        for df in lista_dataframes_a_cargar:
            nombre_archivo = df['nombre_archivo']
            id_carpeta = df['id_carpeta']
            dataframe = df['dataframe']

            try:

                # Dar aviso de la carga del archivo
                print_log(
                    mensaje     = f"Iniciando función de cargar el archivo .csv '{nombre_archivo}' en la carpeta con id '{id_carpeta}'",
                    etapa       = ETAPA_MENSAJE_CARGAR,
                    etiquetas   = [ETIQUETA_INFO]
                )

                # Iniciar el indicador de exito en False
                archivo_creado_correctamente = False

                # Llamar a la función para crear el archivo en Google Drive
                archivo_creado_correctamente = crear_archivo_csv_google_drive(
                    df_original             = dataframe,
                    nombre_archivo_nuevo    = nombre_archivo,
                    id_carpeta              = id_carpeta,
                    sobreescribir_archivo   = valores_de_ajuste[NOMBRE_VARIABLE_SOBREESCRIBIR_ARCHIVOS_EXISTENTES]
                )

            except Exception as exception_carga:

                # Informar del error
                print_log(
                    mensaje = f"Error al crear el archivo '{nombre_archivo}' en Google Drive: {exception_carga}",
                    etapa       = ETAPA_MENSAJE_GENERAL,
                    etiquetas   = [ETIQUETA_ERROR]
                )

            finally:

                # Agregar el indicador de exito a la lista
                lista_exito_cargas.append(archivo_creado_correctamente)

        # Verificar si se tuvo exito en todas las cargas
        carga_archivos_csv_exitosa = all(lista_exito_cargas)

    except Exception as exception_carga_de_archivos_csv:
        # Informar del error
        print_log(
            mensaje = f"Error al cargar los dataframes: {exception_carga_de_archivos_csv}",
            etapa       = ETAPA_MENSAJE_CARGAR,
            etiquetas   = [ETIQUETA_ERROR]
        )

    finally:

        # Devolver el indicador
        return carga_archivos_csv_exitosa


def cargar_registros_version_planilla():
    # import gspread
    # import pandas as pd
    # from google.oauth2.service_account import Credentials

    # Configuración de las credenciales
    # SCOPES = ["https://www.googleapis.com/auth/spreadsheets", "https://www.googleapis.com/auth/drive"]
    # credentials = Credentials.from_service_account_file("ruta_a_tu_archivo_credenciales.json", scopes=SCOPES)

    try:

        # Autenticación con gspread
        gc = gspread.authorize(credenciales_google_sheets)

        # Ruta del archivo CSV
        # csv_file_path = "ruta_a_tu_archivo.csv"
        # data = pd.read_csv(csv_file_path)

        # Indicador de exito de la funcion
        lista_exito_de_cargas   = []
        carga_exitosa           = False

        # ID de la carpeta en Google Drive
        folder_id = "118miu9vehfhVyQ6DS0jAQP91BxzXSamf"

        # Columnas a utilizar del df historico
        columnas_historico = [
            "FECHAINICIO",
            "HORAINICIO",
            "CODIGOSISTEMAPROSPECTO",
            "ACCION",
            "COMENTARIO",
            "GRADO DE INTERES",
            "FECHA DE AGENDA",
            "TAREA",
            "ID_HISTORICOSEGUIMIENTO"
        ]

        # Conversiones
        conversiones = [
            {
                'df':                   df_prospecto_transformado,
                'nombre_planilla':      'prospectos'
            },
            {
                'df':                   df_historico_transformado.loc[:, columnas_historico],
                'nombre_planilla':      'historico'
            }
        ]

        for conversion in conversiones:

            print(f"Iniciando la conversion de la planilla {conversion['nombre_planilla']}")

            # Nombre de la hoja de cálculo
            sheet_name = conversion["nombre_planilla"]

            # Buscar la hoja de cálculo en la carpeta especificada
            archivo_existente = buscar_archivo_en_carpeta_2(folder_id, sheet_name)

            # Determinar cuales datos 
            # Reemplazar valores NaN o infinitos con un valor válido (por ejemplo, una cadena vacía "")
            df_correspondiente = conversion["df"]
            data = df_correspondiente.fillna("").replace([float("inf"), float("-inf")], "").applymap(normalizar_texto)


            if archivo_existente:
                # Abrir la hoja de cálculo existente
                spreadsheet = gc.open_by_key(archivo_existente['id'])
                print(f"La hoja de cálculo '{sheet_name}' ya existe en la carpeta.")
            else:
                # Crear una nueva hoja de cálculo si no existe
                spreadsheet = gc.create(sheet_name)
                print(f"Se creó una nueva hoja de cálculo con el nombre '{sheet_name}'.")

                # Mover la hoja de cálculo a la carpeta especificada
                file_id = spreadsheet.id
                servicio_drive.files().update(
                    fileId=file_id,
                    addParents=folder_id,
                    removeParents="root",
                    fields="id, parents"
                ).execute()

            # Seleccionar la primera hoja
            worksheet = spreadsheet.get_worksheet(0)

            # Sobrescribir los datos por partes
            worksheet.clear()  # Limpia los datos existentes

            contador_partes                 = 0
            cantidad_filas_por_parte        = 10000
            cant_filas_agregadas_anterior   = 0
            indice_fila_inicial             = 0
            indice_fila_final               = 0

            while (cant_filas_agregadas_anterior) < len(data):

                # Inicializar el valor a agregar
                parte_a_agregar = []

                # Determinar si es la primera parte (para agregar los nombres de las columnas) o no
                if contador_partes == 0:
                    parte_a_agregar += [data.columns.values.tolist()]

                indice_fila_inicial = cant_filas_agregadas_anterior

                if len(data) > (cant_filas_agregadas_anterior + cantidad_filas_por_parte):
                    indice_fila_final   = cant_filas_agregadas_anterior + cantidad_filas_por_parte
                else:
                    indice_fila_final   = len(data)

                parte_a_agregar                 += data.copy().iloc[indice_fila_inicial : indice_fila_final, :].values.tolist()
                cant_filas_agregadas_anterior   += len(parte_a_agregar)

                # Verificar si hay suficientes filas
                num_filas_necesarias        = cant_filas_agregadas_anterior  # Incluye la fila de encabezado
                num_filas_actuales          = worksheet.row_count

                if num_filas_necesarias     > num_filas_actuales:
                    filas_adicionales       = num_filas_necesarias - num_filas_actuales
                    worksheet.add_rows(filas_adicionales)

                print(f"Agregando {cant_filas_agregadas_anterior}/{len(data)} filas ({str(int((indice_fila_final/len(data))*100))+"%"}) \t\t ", end="\r")
                # print(f"Agregando {cant_filas_agregadas_anterior}/{len(data)} filas ({str(int((indice_fila_final/len(data))*100))+"%"}) \t\t ")
                # print(f"contador_partes:                {contador_partes}")
                # print(f"cantidad_filas_por_parte:       {cantidad_filas_por_parte}")
                # print(f"len_parte_a_agregar:            {len(parte_a_agregar)}")
                # print(f"cant_filas_agregadas_anterior:  {cant_filas_agregadas_anterior - len(parte_a_agregar)}")
                # print(f"cant_filas_agregadas_ahora:     {cant_filas_agregadas_anterior}")
                # print(f"indice_fila_inicial:            {indice_fila_inicial}")
                # print(f"indice_fila_final:              {indice_fila_final}")
                # print(f"num_filas_necesarias:           {num_filas_necesarias}")
                # print(f"num_filas_actuales:             {num_filas_actuales}")
                # print(f"se_necesita_agregar_filas:      {num_filas_necesarias > num_filas_actuales}")
                # print(f"")

                worksheet.update(values=parte_a_agregar, range_name=f"A{indice_fila_inicial+1}")

                time.sleep(1)

                # Aumentar el contador de partes
                contador_partes += 1

            # Marcar el 
            lista_exito_de_cargas.append(True)

            print("")
            print("Los datos se han cargado correctamente en la hoja de cálculo.")              
            print("")
            print("")

        carga_exitosa = all(lista_exito_de_cargas)

    except Exception as e:
        # Informar del error
        print(f"Error durante la carga de datos: {e}")

    finally:
        # 
        return carga_exitosa



# ## Función principal

# In[21]:


def main_carga():

    # Valor a devolver
    etapa_transformacion_exitosa = False

    # Constantes globales
    global ETAPA_MENSAJE_GENERAL
    global ETIQUETA_INFO
    global ETIQUETA_ERROR
    global COL_HOJA_EJECUCIONES_ETAPA_CARGA_EXITOSA

    # Variables globales
    global fila_registro_ejecucion_actualizacion

    try:
        # Dar aviso de inicio de la etapa
        print_log(
            mensaje     = "Iniciando función de Carga",
            etapa       = ETAPA_MENSAJE_GENERAL,
            etiquetas   = [ETIQUETA_INFO]
        )

        # Variable que va a guardar el exito de los pasos
        pasos_completados = []

        # Realizar los pasos de la etapa de extracción

        # Paso #1: Cargar todos los dataframes
        pasos_completados.append(cargar_archivos_csv())

        # Evaluar el éxito de los pasos de configuración inicial

        cantidad_pasos_completados_exitosamente = 0

        for paso_configuracion in pasos_completados:

            paso_fue_exitoso = (paso_configuracion == True)

            if paso_fue_exitoso:
                cantidad_pasos_completados_exitosamente += 1

        # Dar aviso de éxito o fracaso
        if cantidad_pasos_completados_exitosamente == len(pasos_completados):
            etapa_transformacion_exitosa = True
            print_log(
                mensaje     = "La etapa de Transformación se ha completado exitosamente",
                etapa       = ETAPA_MENSAJE_GENERAL,
                etiquetas   = [ETIQUETA_INFO]
            )
        else:
            print_log(
                mensaje     = f"La etapa de Transformación no se ha completado exitosamente ({cantidad_pasos_completados_exitosamente}/{len(pasos_completados)})",
                etapa       = ETAPA_MENSAJE_GENERAL,
                etiquetas   = [ETIQUETA_ERROR]
            )


    except Exception as exception_extraccion:

        print_log(
            mensaje     = f"Error en la etapa de Extracción: {exception_extraccion}",
            etapa       = ETAPA_MENSAJE_GENERAL,
            etiquetas   = [ETIQUETA_ERROR]
        )

    finally:

        # Devolver el indicador
        return etapa_transformacion_exitosa


# # **4. Configuración final**

# ## Valores globales

# In[22]:


# Constantes
NOMBRE_VARIABLE_A1_FILA_NUEVO_REGISTRO_EJECUCION    = "a1_nueva_fila_registro_ejecucion"


# ## Funciones

# In[23]:


def cerrar_conexiones():
    '''
    Cerrar las conexiones a las bases de datos y archivos abiertos.
    '''

    # Valor a devolver
    conexiones_cerradas_exitosamente = False

    try:

        # Cerrar la conexión a la base de datos EDY_autos
        conexion_edy_autos.close()

        # Cambiar el valor del indicador
        conexiones_cerradas_exitosamente = True

    except Exception as exception_cerrar_conexiones:

        # Informar del error
        print_log(
            mensaje     = f"Error al cerrar las conexiones: {exception_cerrar_conexiones}",
            etapa       = ETAPA_MENSAJE_GENERAL,
            etiquetas   = [ETIQUETA_ERROR]
        )

    finally:

        # Devolver el indicador
        return conexiones_cerradas_exitosamente


def rellenar_fila_registro_ejecucion():
    '''
    Rellenar la fila de registro de ejecución con los valores de las variables globales.
    '''

    # Valor a devolver
    fila_registro_ejecucion_actual_rellenada = False

    # Variables globales
    global fila_registro_ejecucion_actual
    global df_historico
    global df_historico_transformado
    global log_mensajes
    global valores_de_ajuste

    # Constantes globales
    global COL_HOJA_EJECUCIONES_ID_EJECUCION
    global COL_HOJA_EJECUCIONES_FECHA_INICIO_EJECUCION
    global COL_HOJA_EJECUCIONES_FECHA_FIN_EJECUCION
    global COL_HOJA_EJECUCIONES_CANT_SEGUIMIENTOS_ANTERIOR
    global COL_HOJA_EJECUCIONES_CANT_SEGUIMIENTOS_NUEVOS
    global COL_HOJA_EJECUCIONES_ETAPA_CONFIGURACION_INICIAL_EXITOSA
    global COL_HOJA_EJECUCIONES_ETAPA_EXTRACCION_EXITOSA
    global COL_HOJA_EJECUCIONES_ETAPA_TRANSFORMACION_EXITOSA
    global COL_HOJA_EJECUCIONES_ETAPA_CARGA_EXITOSA
    global COL_HOJA_EJECUCIONES_LOG_MENSAJES_EXTRACCION
    global COL_HOJA_EJECUCIONES_VARIABLES_DE_AJUSTE

    try:
        fila_registro_ejecucion_actual[COL_HOJA_EJECUCIONES_FECHA_FIN_EJECUCION]                    = obtener_hora_actual_google_sheets()
        fila_registro_ejecucion_actual[COL_HOJA_EJECUCIONES_LOG_MENSAJES_EXTRACCION]                = str(log_mensajes)
        fila_registro_ejecucion_actual[COL_HOJA_EJECUCIONES_VARIABLES_DE_AJUSTE]                    = str(valores_de_ajuste)


        # Cambiar el valor del indicador
        fila_registro_ejecucion_actual_rellenada = True

    except Exception as exception_relleno_fila_registro_ejecucion:
        # Informar del error
        print_log(
            mensaje     = f"Error al rellenar la fila de registro de ejecución: {exception_relleno_fila_registro_ejecucion}",
            etapa       = ETAPA_MENSAJE_GENERAL,
            etiquetas   = [ETIQUETA_ERROR]
        )

    finally:

        # Devolver el indicador
        return fila_registro_ejecucion_actual_rellenada


def registrar_fila_ejecucion():

    # Fila registrada exitosamente
    fila_registrada_exitosamente = False

    # Variables globales
    global fila_registro_ejecucion_actual
    global hojas_planilla_base
    global valores_de_ajuste

    # Constantes
    global NOMBRE_HOJA_REGISTRO_EJECUCIONES
    global NOMBRE_VARIABLE_A1_FILA_NUEVO_REGISTRO_EJECUCION

    try:
        # Convertir el diccionario con los datos, a una fila de filas
        fila_filas = [list(fila_registro_ejecucion_actual.values())]

        # Registrar
        fila_registrada_exitosamente = crud_registros(
            hoja_repo           = hojas_planilla_base[NOMBRE_HOJA_REGISTRO_EJECUCIONES],
            rango_a1_registros  = valores_de_ajuste[NOMBRE_VARIABLE_A1_FILA_NUEVO_REGISTRO_EJECUCION],
            accion_crud         = ACCION_CRUD_CREAR,   
            datos_crud          = fila_filas
        )

    except Exception as exception_registro_fila_ejecucion:

        # Informar del error
        print_log(
            mensaje     = f"Error al registrar la fila de ejecución: {exception_registro_fila_ejecucion}",
            etapa       = ETAPA_MENSAJE_GENERAL,
            etiquetas   = [ETIQUETA_ERROR]
        )

    finally:

        # Devolver el indicador
        return fila_registrada_exitosamente



# ## Función principal

# In[24]:


def main_configuracion_final():

    # Valor a devolver
    etapa_configuracion_final_exitosa = False

    # Constantes globales
    global ETAPA_MENSAJE_GENERAL
    global ETIQUETA_INFO
    global ETIQUETA_ERROR

    try:
        # Dar aviso de inicio de la etapa
        print_log(
            mensaje     = "Iniciando función de Configuración final",
            etapa       = ETAPA_MENSAJE_GENERAL,
            etiquetas   = [ETIQUETA_INFO]
        )

        # Variable que va a guardar el exito de los pasos
        pasos_completados = []

        # Realizar los pasos de la etapa de Configuración final

        # Paso #1: Cerrar todas las conexiones
        pasos_completados.append(cerrar_conexiones())

        # Paso #2: Rellenar la fila del registro de ejecucion
        pasos_completados.append(rellenar_fila_registro_ejecucion())

        # Paso #3: Registrar fila de ejecucion
        pasos_completados.append(registrar_fila_ejecucion())

        # Evaluar el éxito de los pasos de configuración final
        cantidad_pasos_completados_exitosamente = 0

        for paso_configuracion in pasos_completados:

            paso_fue_exitoso = (paso_configuracion == True)

            if paso_fue_exitoso:
                cantidad_pasos_completados_exitosamente += 1

        # Dar aviso de éxito o fracaso
        if cantidad_pasos_completados_exitosamente == len(pasos_completados):

            etapa_configuracion_final_exitosa = True

            print_log(
                mensaje     = "La etapa de Configuración Final se ha completado exitosamente",
                etapa       = ETAPA_MENSAJE_GENERAL,
                etiquetas   = [ETIQUETA_INFO]
            )

        else:
            print_log(
                mensaje     = f"La etapa de Configuración Final no se ha completado exitosamente ({cantidad_pasos_completados_exitosamente}/{len(pasos_completados)})",
                etapa       = ETAPA_MENSAJE_GENERAL,
                etiquetas   = [ETIQUETA_ERROR]
            )


    except Exception as exception_configuracion_final:
        print_log(
            mensaje     = f"Error en la etapa de Configuración Final: {exception_configuracion_final}",
            etapa       = ETAPA_MENSAJE_GENERAL,
            etiquetas   = [ETIQUETA_ERROR]
        )
    finally:

        # Devolver el indicador
        return etapa_configuracion_final_exitosa


# # **5. Función principal del proyecto**
# 

# In[ ]:


def main_obtener_registros_de_edy():

    # Valor a devolver
    ejecucion_exitosa = False

    # Variables globales
    global ETAPA_MENSAJE_GENERAL
    global ETIQUETA_INFO
    global ETIQUETA_ERROR

    try:

        # Dar aviso de inicio de la etapa
        print_log(
            mensaje     = "Iniciando función de Obtención de Registros",
            etapa       = ETAPA_MENSAJE_GENERAL,
            etiquetas   = [ETIQUETA_INFO]
        )

        # Paso 1:   Configuración Inicial
        configuracion_inicial_exitosa = main_configuracion_inicial()

        # Verificar si la configuracion inicial tuvo exito
        if configuracion_inicial_exitosa:

            # Paso 2:   Extracción de Datos
            extraccion_exitosa = main_extraccion()

            # Verificar si la extraccion tuvo exito
            if extraccion_exitosa:

                # Paso 3:   Transformación de Datos
                transformacion_exitosa = main_transformacion()

                # Verificar si la transformacion tuvo exito
                if transformacion_exitosa:

                    # Paso 4:   Carga de Datos
                    carga_exitosa = main_carga()

                    # Verificar si la carga tuvo exito
                    if carga_exitosa:

                        # Paso 5:   Configuración Final
                        configuracion_final_exitosa = main_configuracion_final()

                        # Verificar si la configuracion final tuvo exito
                        if configuracion_final_exitosa:

                            # Todas las etapas fueron completadas exitosamente
                            ejecucion_exitosa = True
                            print_log(
                                mensaje     = "El proyecto de Obtención de Registros se ha completado exitosamente",
                                etapa       = ETAPA_MENSAJE_GENERAL,
                                etiquetas   = [ETIQUETA_INFO]
                            )

                            # Cambiar el valor del indicador
                            ejecucion_exitosa = True

                            # Paso 6:   Convertir a planillas
                            # conversion_a_planilla_exitosa = cargar_registros_version_planilla()

                            # Verificar si la conversion a planillas
                            # if conversion_a_planilla_exitosa:

    except Exception as exception_main_obtener_registros_de_edy:

        print_log(
            mensaje     = f"Error en la etapa de Obtención de Registros: {exception_main_obtener_registros_de_edy}",
            etapa       = ETAPA_MENSAJE_GENERAL,
            etiquetas   = [ETIQUETA_ERROR]
        )

    finally:

        # Devolver el indicador
        return ejecucion_exitosa


# In[26]:


# Llamar a la función principal
main_obtener_registros_de_edy()

