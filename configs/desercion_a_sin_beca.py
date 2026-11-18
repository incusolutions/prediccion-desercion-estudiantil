"""Experimento: el modelo A sin la beca. ¿Cuánto depende de una variable que quizá se registró después de la matrícula?"""
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
import carga

CONFIG = {
    "nombre": "desercion_a_sin_beca",
    "cargar": carga.cargar_a,
    "objetivo": "desertor",
    "tipo": "clasificacion",
    "excluir": carga.PARA_AUDITAR + ["Scholarship holder"],      # lo único que cambia respecto a desercion_a.py
    "auditar": carga.PARA_AUDITAR,
    "categoricas": ["Application mode", "Course", "Previous qualification"],
    "prueba": 0.2,
    "semilla": 42,
    "costos": {"fn": 3, "fp": 1},
    "importancia": True,
    "salida": str(RAIZ / "modelos" / "desercion_a_sin_beca"),
}
