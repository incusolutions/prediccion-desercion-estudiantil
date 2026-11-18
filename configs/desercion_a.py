"""Modelo A: ¿desertará este estudiante? Con lo que se sabe AL MATRICULARSE (alerta lo más temprana posible)."""
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))          # para que Python encuentre carga.py, que está en la raíz del repo
import carga

CONFIG = {
    "nombre": "desercion_a",
    "cargar": carga.cargar_a,                      # la función que lee y limpia (ver carga.py)
    "objetivo": "desertor",                        # 1 = desertó, 0 = se graduó
    "tipo": "clasificacion",
    "excluir": carga.PARA_AUDITAR,                 # género, estado civil, nacionalidad e internacional: NO entran al modelo...
    "auditar": carga.PARA_AUDITAR,                 # ...pero sí se usan después para ver si el error es parejo entre grupos
    # Códigos que representan categorías (no cantidades): «curso 12» no es «más» que «curso 3».
    "categoricas": ["Application mode", "Course", "Previous qualification"],
    "prueba": 0.2,                                 # 20 % para la prueba final; el archivo no trae fecha, así que el reparto es aleatorio
    "semilla": 42,
    # Decisión: dejar pasar a un desertor (no ofrecerle ayuda) cuesta más que ofrecer apoyo a quien no lo necesitaba.
    # La razón 3 a 1 es un SUPUESTO mío, no un dato: se discute y se prueba con otras razones.
    "costos": {"fn": 3, "fp": 1},
    "importancia": True,
    "salida": str(RAIZ / "modelos" / "desercion_a"),
}
