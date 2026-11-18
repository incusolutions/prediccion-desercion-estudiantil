"""Calcula las cifras que muestra la API en /api/modelo y las guarda en modelos/resumen.json:
el resumen de cada modelo (A y B), las reglas simples y la auditoría por grupos, todo sobre los MISMOS estudiantes de la prueba.

Uso (con los modelos ya entrenados):  python experimentos/resumen_para_la_api.py
Necesita la plantilla en ../jobsia/jupiter/plantilla_ml (el reparto entre entrenamiento y prueba se hace con su misma función).
"""
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ.parent / "jobsia" / "jupiter" / "plantilla_ml"))
sys.path.insert(0, str(RAIZ))
import joblib  # noqa: E402
import numpy as np  # noqa: E402
from plantilla import datos  # noqa: E402
from plantilla.configuracion import cargar_config, completar  # noqa: E402

import carga  # noqa: E402

MODELOS = {"a": "desercion_a_sin_beca", "b": "desercion_b"}
MIN_GRUPO = 50                                         # grupos con menos estudiantes en la prueba no se muestran: no dicen nada
ESTADO_CIVIL = {1: "Soltero/a", 2: "Casado/a", 3: "Viudo/a", 4: "Divorciado/a", 5: "Unión de hecho", 6: "Separado/a legalmente"}
APROBADAS = "Curricular units 1st sem (approved)"
INSCRITAS = "Curricular units 1st sem (enrolled)"


def conteo(alerta, y):
    alerta, y = np.asarray(alerta).astype(bool), np.asarray(y).astype(bool)
    tp, fn, fp = int((alerta & y).sum()), int((~alerta & y).sum()), int((alerta & ~y).sum())
    return {"detecta": tp, "se_escapan": fn, "falsas_alarmas": fp, "recall": round(tp / y.sum(), 3),
            "precision": round(tp / max(tp + fp, 1), 3), "costo": 3 * fn + fp}


resumen = {"generado": datetime.now(timezone.utc).isoformat(timespec="seconds"), "modelos": {}, "reglas_b": [], "auditoria": {}}
puntajes = {}

for clave, nombre in MODELOS.items():
    c = completar(cargar_config(str(RAIZ / "configs" / f"{nombre}.py")))
    df = datos.cargar(c)
    Xe, Xp, ye, yp, _ = datos.separar(df, c, datos.entradas_crudas(df, c), "binaria")
    ficha = json.loads((RAIZ / "modelos" / nombre / "ficha.json").read_text(encoding="utf-8"))
    pipe = joblib.load(RAIZ / "modelos" / nombre / "modelo.joblib")
    umbral = ficha["umbral"]
    puntaje = pipe.predict_proba(Xp)[:, 1]
    alerta = puntaje >= umbral
    # Los dos modelos se prueban con los mismos estudiantes: la cuadrícula de la página los pinta una vez y cambia el puntaje.
    if "indice_prueba" in globals():
        assert list(Xp.index) == indice_prueba, "los dos modelos deben tener la misma prueba"
    else:
        indice_prueba = list(Xp.index)
        reales = [int(v) for v in yp]
    puntajes[clave] = [round(float(v), 6) for v in puntaje]       # con 3 decimales un estudiante en el borde del umbral cambiaba de lado
    mia = conteo(alerta, yp)

    # El resultado guardado en la ficha al entrenar debe coincidir con lo que da el modelo guardado hoy.
    f = ficha["evaluacion_final"]["umbral_elegido"]
    assert (mia["detecta"], mia["se_escapan"], mia["falsas_alarmas"]) == (f["tp"], f["fn"], f["fp"]), f"{nombre}: no coincide con la ficha"

    cmp_ = ficha["comparacion"]
    resumen["modelos"][clave] = {
        "carpeta": nombre, "algoritmo": ficha["modelo"], "umbral": umbral, "creado": ficha["creado"], "versiones": ficha["versiones"],
        "prueba": {"estudiantes": int(len(yp)), "desertores": int(yp.sum())}, **mia,
        "costo_sin_modelo": ficha["evaluacion_final"]["costo_sin_modelo"],
        "average_precision_validacion": cmp_[ficha["modelo"]]["average_precision"],
        "average_precision_linea_base": cmp_["línea base"]["average_precision"],
    }

    # Auditoría: el mismo modelo mirado por grupos (variables que NO entran al modelo)
    audit = {}
    for col in carga.PARA_AUDITAR:
        g = df.loc[Xp.index, col]
        filas = []
        for valor in sorted(g.unique()):
            m = (g == valor).values
            if m.sum() < MIN_GRUPO:
                continue
            etiqueta = ESTADO_CIVIL.get(valor, str(valor)) if col == "Marital status" else f"grupo {valor}"
            filas.append({"grupo": etiqueta, "estudiantes": int(m.sum()), "desertores_reales": round(float(yp[m].mean()), 3),
                          "marcados": round(float(alerta[m].mean()), 3), "recall": round(float(alerta[m & (yp.values == 1)].sum() / (m & (yp.values == 1)).sum()), 3)})
        if filas:
            audit[col] = filas
    resumen["auditoria"][clave] = audit

    if clave == "b":
        a, e = Xp[APROBADAS], Xp[INSCRITAS]
        mejor = min(range(0, 15), key=lambda k: 3 * int(((Xe[APROBADAS] > k) & (ye == 1)).sum()) + int(((Xe[APROBADAS] <= k) & (ye == 0)).sum()))
        for nom, regla in [("Aprobó 0 materias en el primer semestre", a == 0),
                           ("Aprobó menos de la mitad de las materias inscritas", a < e / 2),
                           (f"Aprobó {mejor} materias o menos (corte elegido con el entrenamiento)", a <= mejor)]:
            resumen["reglas_b"].append({"regla": nom, **conteo(regla.values, yp)})

# Cobertura de los datos: cuántos estudiantes hay por categoría y qué edades aparecen en cada forma de ingreso. La API la usa para avisar
# cuando un perfil es raro o no existe en los datos (el modelo no aprendió nada fiable de esos casos). Son conteos, no datos de nadie.
todos = carga._leer()
resumen["cobertura"] = {
    "estudiantes": int(len(todos)),
    "carrera": {int(k): int(v) for k, v in todos["Course"].value_counts().items()},
    "forma_ingreso": {int(k): int(v) for k, v in todos["Application mode"].value_counts().items()},
    "estudios_previos": {int(k): int(v) for k, v in todos["Previous qualification"].value_counts().items()},
    "edad_por_forma_ingreso": {int(k): [int(g["Age at enrollment"].min()), int(g["Age at enrollment"].max())] for k, g in todos.groupby("Application mode")},
}

(RAIZ / "modelos" / "resumen.json").write_text(json.dumps(resumen, ensure_ascii=False, indent=1), encoding="utf-8")
# Un estudiante por posición: lo que pasó de verdad (1 = desertó) y el puntaje de cada modelo. Sin nombres ni datos personales.
prueba = {"umbral_a": resumen["modelos"]["a"]["umbral"], "umbral_b": resumen["modelos"]["b"]["umbral"],
          "real": reales, "a": puntajes["a"], "b": puntajes["b"]}
(RAIZ / "modelos" / "puntajes_prueba.json").write_text(json.dumps(prueba, separators=(",", ":")), encoding="utf-8")
for k, m in resumen["modelos"].items():
    print(k, m["carpeta"], f"umbral {m['umbral']}", f"detecta {m['detecta']}", f"escapan {m['se_escapan']}", f"falsas {m['falsas_alarmas']}", f"costo {m['costo']}")
for r in resumen["reglas_b"]:
    print("regla:", r["regla"], "| costo", r["costo"])
for k, a in resumen["auditoria"].items():
    for col, filas in a.items():
        print(k, col, [(f["grupo"], f["estudiantes"], f["recall"]) for f in filas])
