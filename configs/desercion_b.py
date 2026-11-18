"""Modelo B: ¿desertará este estudiante? Con lo de la matrícula, los pagos y el PRIMER semestre (alerta un semestre más tarde)."""
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
import carga

CONFIG = {
    "nombre": "desercion_b",
    "cargar": carga.cargar_b,
    "objetivo": "desertor",
    "tipo": "clasificacion",
    "excluir": carga.PARA_AUDITAR,
    "auditar": carga.PARA_AUDITAR,
    "categoricas": ["Application mode", "Course", "Previous qualification"],
    "prueba": 0.2,
    "semilla": 42,
    "costos": {"fn": 3, "fp": 1},                  # mismo supuesto que el modelo A: así la comparación es justa
    "importancia": True,
    "salida": str(RAIZ / "modelos" / "desercion_b"),
}
