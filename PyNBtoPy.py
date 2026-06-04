from nbconvert import PythonExporter
import nbformat

# Ruta al archivo .ipynb
ruta_ipynb = rf"etl_edy.ipynb"

# Leer el notebook
with open(ruta_ipynb, 'r', encoding='utf-8') as f:
    notebook = nbformat.read(f, as_version=4)

# Convertir a código Python
exporter = PythonExporter()
codigo_py, _ = exporter.from_notebook_node(notebook)

# Guardar el resultado en un archivo .py
with open('etl_edy.py', 'w', encoding='utf-8') as f:
    f.write(codigo_py)

print("Conversión completada: etl_edy.py")