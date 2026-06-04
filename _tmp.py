# -*- coding: utf-8 -*-
import polars as pl
from pathlib import Path
latest_path = Path(r"C:\Users\mgreco\OneDrive - chacomer.com.py\Proyección de Pagos\Control de Pagos\CONTROL DE PAGOS 2023-4 al 15-09-2025 15hs.xlsx")
df_latest = pl.read_excel(str(latest_path), sheet_name="DATOS")
print(df_latest.columns)
