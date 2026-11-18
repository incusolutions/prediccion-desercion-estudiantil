"""Reglas simples contra el modelo B, sobre los mismos estudiantes de la prueba (mismo reparto que la plantilla).
Uso: python experimentos/reglas_simples.py   (con el Python que tenga pandas y scikit-learn; necesita modelos/desercion_b/ entrenado)
"""
from pathlib import Path

import sys
RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ.parent / "jobsia" / "jupiter" / "plantilla_ml"))
import joblib
import numpy as np
from plantilla.configuracion import cargar_config, completar
from plantilla import datos

c = completar(cargar_config(str(RAIZ / "configs" / "desercion_b.py")))
df = datos.cargar(c)
crudas = datos.entradas_crudas(df, c)
Xe, Xp, ye, yp, _ = datos.separar(df, c, crudas, "binaria")
print("entrenamiento", len(Xe), "prueba", len(Xp), "desertores en prueba", int(yp.sum()))


def fila(nombre, alerta, y):
    alerta = np.asarray(alerta).astype(bool)
    y = np.asarray(y).astype(bool)
    tp = int((alerta & y).sum()); fn = int((~alerta & y).sum()); fp = int((alerta & ~y).sum())
    print(f"{nombre:48s} detecta {tp:3d} ({tp/y.sum():5.1%}) | se escapan {fn:3d} | falsas alarmas {fp:3d} | precisión {tp/max(tp+fp,1):5.1%} | costo {3*fn+fp}")


A = "Curricular units 1st sem (approved)"
E = "Curricular units 1st sem (enrolled)"
fila("R1: aprobó 0 materias en el 1.er semestre", Xp[A] == 0, yp)
fila("R2: aprobó menos de la mitad de las matriculadas", Xp[A] < Xp[E] / 2, yp)
# R3: el mejor corte en 'aprobadas', elegido SOLO con el entrenamiento
mejor = min(range(0, 15), key=lambda k: sum([3 * int(((Xe[A] > k) & (ye == 1)).sum()) + int(((Xe[A] <= k) & (ye == 0)).sum())]))
fila(f"R3: aprobó {mejor} o menos (corte elegido en entrenamiento)", Xp[A] <= mejor, yp)

m = joblib.load(str(RAIZ / "modelos" / "desercion_b" / "modelo.joblib"))
print("tipo del archivo del modelo:", type(m).__name__)
pipe = m["modelo"] if isinstance(m, dict) else m
p = pipe.predict_proba(Xp)[:, 1]
fila("Modelo B (umbral 0,34)", p >= 0.34, yp)

# Cuántos desertores tienen 0 aprobadas (los que probablemente se fueron durante el semestre)
cero = Xp[A] == 0
print(f"\nEn la prueba: {int(cero.sum())} estudiantes con 0 aprobadas; {int((cero & (yp == 1)).sum())} desertaron")
print(f"Desertores con >=1 aprobada: {int(((~cero) & (yp == 1)).sum())} de {int(yp.sum())}")
fila("Modelo B solo entre los que aprobaron >=1", (p >= 0.34)[~cero.values], yp[~cero.values])
fila("R1 solo entre los que aprobaron >=1 (vacía por definición)", np.zeros((~cero).sum()), yp[~cero.values])
