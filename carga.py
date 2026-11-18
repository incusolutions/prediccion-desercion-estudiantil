"""Carga y limpieza de los datos de deserción estudiantil (UCI 697, CC BY 4.0).

La plantilla llama a estas funciones sin parámetros: cada una devuelve una tabla lista,
con la columna `desertor` (1 = desertó, 0 = se graduó) y solo las variables permitidas.
"""
from pathlib import Path

import pandas as pd

ARCHIVO = Path(__file__).parent / "datos" / "uci697" / "data.csv"

# Lo que se sabe el día de la matrícula (sin variables sensibles).
AL_MATRICULARSE = [
    "Application mode",
    "Application order",
    "Course",
    "Daytime/evening attendance",
    "Previous qualification",
    "Previous qualification (grade)",
    "Admission grade",
    "Scholarship holder",
    "Age at enrollment",
]

# Pagos: el archivo no dice cuándo se midieron; por eso solo van en el modelo B.
PAGOS = ["Debtor", "Tuition fees up to date"]

# Primer semestre completo.
PRIMER_SEMESTRE = [
    "Curricular units 1st sem (credited)",
    "Curricular units 1st sem (enrolled)",
    "Curricular units 1st sem (evaluations)",
    "Curricular units 1st sem (approved)",
    "Curricular units 1st sem (grade)",
    "Curricular units 1st sem (without evaluations)",
]

# Variables que NO entran al modelo; se guardan aparte para auditar si el error es parejo entre grupos.
PARA_AUDITAR = ["Gender", "Marital status", "Nacionality", "International"]


def _leer():
    # sep=";" porque el archivo separa con punto y coma.
    # utf-8-sig quita el carácter invisible (BOM) que hay antes de "Marital status".
    d = pd.read_csv(ARCHIVO, sep=";", encoding="utf-8-sig")
    # Una columna trae una tabulación escondida al final del nombre: se quita en todas.
    d.columns = d.columns.str.strip()
    # Enrolled = sigue matriculado: aún no sabemos su final, así que no sirve para entrenar.
    d = d[d["Target"] != "Enrolled"].copy()
    d["desertor"] = (d["Target"] == "Dropout").astype(int)
    return d


def cargar_a():
    """Modelo A: solo lo que se sabe al matricularse."""
    d = _leer()
    return d[AL_MATRICULARSE + PARA_AUDITAR + ["desertor"]].reset_index(drop=True)


def cargar_b():
    """Modelo B: lo de A, los pagos y el primer semestre."""
    d = _leer()
    return d[AL_MATRICULARSE + PAGOS + PRIMER_SEMESTRE + PARA_AUDITAR + ["desertor"]].reset_index(drop=True)
