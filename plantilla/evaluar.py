"""Evaluación: comparar con validación cruzada, elegir el umbral, medir UNA vez en la prueba y vigilar la fuga de datos."""
import time

import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.impute import SimpleImputer
from sklearn.inspection import permutation_importance
from sklearn.metrics import (average_precision_score, balanced_accuracy_score, classification_report, confusion_matrix,
                             f1_score, make_scorer, mean_absolute_error, mean_squared_error, precision_score, r2_score,
                             recall_score, roc_auc_score, accuracy_score)
from sklearn.model_selection import cross_val_score, cross_validate
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OrdinalEncoder
from sklearn.tree import DecisionTreeClassifier, DecisionTreeRegressor

from plantilla.datos import opciones_preparar, preparar

PRINCIPAL = {"binaria": "average_precision", "multiclase": "f1_macro", "regresion": "mae"}
MENOR_ES_MEJOR = {"mae", "rmse"}


def puntajes(subtipo):
    if subtipo == "binaria":
        return {"average_precision": "average_precision", "roc_auc": "roc_auc",
                "recall": make_scorer(recall_score, zero_division=0), "precision": make_scorer(precision_score, zero_division=0),
                "f1": "f1"}
    if subtipo == "multiclase":
        return {"f1_macro": "f1_macro", "exactitud_balanceada": "balanced_accuracy", "exactitud": "accuracy"}
    return {"mae": "neg_mean_absolute_error", "rmse": "neg_root_mean_squared_error", "r2": "r2"}


# ------------------------------------------------------------------------------------------------ comparar
def comparar(pipes, X_ent, y_ent, c, subtipo, cv, grupos=None, avance=None):
    """Cada candidato con validación cruzada SOLO sobre el entrenamiento. La línea base (la primera) nunca se elige.
    `avance`: función para escribir mensajes de progreso (p. ej. print); si es None, no dice nada."""
    avance = avance or (lambda *a, **k: None)
    metricas = puntajes(subtipo)
    principal = c["metrica"] or PRINCIPAL[subtipo]
    if principal not in metricas:
        raise ValueError(f"'metrica' debe ser una de {list(metricas)} para este problema")
    filas = {}
    for k, (nombre, pipe) in enumerate(pipes.items(), 1):
        avance(f"  [{k}/{len(pipes)}] {nombre}: validación cruzada ({c['pliegues']} pliegues)...", end=" ", flush=True)
        inicio = time.time()
        r = cross_validate(pipe, X_ent, y_ent, cv=cv, scoring=metricas, groups=grupos, n_jobs=c["n_jobs"])
        fila = {}
        for m in metricas:
            v = r[f"test_{m}"] * (-1 if m in MENOR_ES_MEJOR else 1)
            fila[m], fila[m + "_desv"] = v.mean(), v.std()
        filas[nombre] = fila
        avance(f"listo en {time.time() - inicio:.0f} s")
    tabla = pd.DataFrame(filas).T
    reales = tabla.drop(index=list(pipes)[0])
    elegido = reales[principal].idxmin() if principal in MENOR_ES_MEJOR else reales[principal].idxmax()
    return tabla, elegido, principal


# ------------------------------------------------------------------------------------------------ umbral por costo
def elegir_umbral(pipe, X_ent, y_ent, c, cv, grupos=None):
    """Solo clasificación binaria. Probabilidades de validación cruzada en el entrenamiento y corte que menos cuesta."""
    probs, reales = [], []
    for ent, val in cv.split(X_ent, y_ent, grupos):
        modelo = clone(pipe).fit(X_ent.iloc[ent], y_ent.iloc[ent])
        probs.append(modelo.predict_proba(X_ent.iloc[val])[:, 1])
        reales.append(np.asarray(y_ent.iloc[val]))
    prob, y = np.concatenate(probs), np.concatenate(reales)
    umbrales = np.round(np.linspace(0.05, 0.95, 91), 2)
    costos = [c["costos"]["fn"] * int(((prob < u) & (y == 1)).sum()) + c["costos"]["fp"] * int(((prob >= u) & (y == 0)).sum())
              for u in umbrales]
    mejor = int(np.argmin(costos))
    return float(umbrales[mejor]), int(costos[mejor])


# ------------------------------------------------------------------------------------------------ evaluación final
def evaluar_final(pipe, X_prueba, y_prueba, y_ent, c, subtipo, umbral=None):
    """UNA sola vez sobre la prueba."""
    y = np.asarray(y_prueba)
    if subtipo == "regresion":
        pred = pipe.predict(X_prueba)
        return {"mae": mean_absolute_error(y, pred), "rmse": float(np.sqrt(mean_squared_error(y, pred))), "r2": r2_score(y, pred),
                "mae_linea_base": mean_absolute_error(y, np.full(len(y), y_ent.mean()))}
    if subtipo == "multiclase":
        pred = pipe.predict(X_prueba)
        informe = classification_report(y, pred, output_dict=True, zero_division=0)
        return {"exactitud": accuracy_score(y, pred), "exactitud_balanceada": balanced_accuracy_score(y, pred),
                "f1_macro": f1_score(y, pred, average="macro", zero_division=0),
                "por_clase": {str(k): {m: round(v, 3) for m, v in d.items() if m != "support"} | {"casos": int(d["support"])}
                              for k, d in informe.items() if k not in ("accuracy", "macro avg", "weighted avg")},
                "clases": [str(k) for k in sorted(set(y), key=str)],
                "matriz": confusion_matrix(y, pred).tolist()}
    prob = pipe.predict_proba(X_prueba)[:, 1]
    costo = lambda fn, fp: c["costos"]["fn"] * int(fn) + c["costos"]["fp"] * int(fp)
    out = {}
    for etiqueta, u in (("umbral_0.5", 0.5), ("umbral_elegido", umbral)):
        pred = (prob >= u).astype(int)
        tn, fp, fn, tp = confusion_matrix(y, pred, labels=[0, 1]).ravel()
        out[etiqueta] = {"umbral": u, "tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp),
                         "recall": recall_score(y, pred, zero_division=0), "precision": precision_score(y, pred, zero_division=0),
                         "costo": costo(fn, fp)}
    out["costo_sin_modelo"] = costo(int(y.sum()), 0)
    out["roc_auc"], out["average_precision"] = roc_auc_score(y, prob), average_precision_score(y, prob)
    return out


def intervalo(pipe, X_prueba, y_prueba, c, subtipo, umbral=None, repeticiones=1000):
    """Intervalo de confianza del 95 % de la métrica principal en la prueba, por remuestreo (bootstrap)."""
    y = np.asarray(y_prueba)
    if subtipo == "regresion":
        pred, f, nombre = pipe.predict(X_prueba), (lambda a, b: mean_absolute_error(a, b)), "mae"
    elif subtipo == "multiclase":
        pred, f, nombre = pipe.predict(X_prueba), (lambda a, b: f1_score(a, b, average="macro", zero_division=0)), "f1_macro"
    else:
        pred = (pipe.predict_proba(X_prueba)[:, 1] >= umbral).astype(int)
        f, nombre = (lambda a, b: f1_score(a, b, zero_division=0)), "f1"
    azar = np.random.default_rng(c["semilla"])
    valores = [f(y[i], pred[i]) for i in (azar.integers(0, len(y), len(y)) for _ in range(repeticiones))]
    return {"metrica": nombre, "valor": float(f(y, pred)), "bajo": float(np.percentile(valores, 2.5)), "alto": float(np.percentile(valores, 97.5))}


# ------------------------------------------------------------------------------------------------ auditoría e importancia
def auditar(df, X_prueba, y_prueba, pipe, c, subtipo, umbral=None):
    """El mismo modelo, mirado por grupos (por ejemplo género o tipo de colegio): ¿se equivoca más con unos que con otros?"""
    y = pd.Series(np.asarray(y_prueba), index=X_prueba.index)
    if subtipo == "binaria":
        pred = pd.Series((pipe.predict_proba(X_prueba)[:, 1] >= umbral).astype(int), index=X_prueba.index)
    else:
        pred = pd.Series(pipe.predict(X_prueba), index=X_prueba.index)
    resultado = {}
    for col in c["auditar"]:
        grupo = df.loc[X_prueba.index, col].fillna("sin dato").astype(str)
        filas = []
        for valor, idx in grupo.groupby(grupo).groups.items():
            yy, pp = y.loc[idx], pred.loc[idx]
            if subtipo == "regresion":
                filas.append({"grupo": valor, "casos": len(idx), "mae": round(mean_absolute_error(yy, pp), 2), "sesgo": round(float((pp - yy).mean()), 2)})
            elif subtipo == "binaria":
                filas.append({"grupo": valor, "casos": len(idx), "positivos_reales": round(float(yy.mean()), 3),
                              "positivos_predichos": round(float(pp.mean()), 3), "recall": round(recall_score(yy, pp, zero_division=0), 3)})
            else:
                filas.append({"grupo": valor, "casos": len(idx), "exactitud": round(accuracy_score(yy, pp), 3)})
        resultado[col] = pd.DataFrame(filas).sort_values("casos", ascending=False).reset_index(drop=True)
    return resultado


def importancia(pipe, X_prueba, y_prueba, c, subtipo):
    """Cuánto empeora el modelo si se desordena cada variable (para INTERPRETAR; no sirve para elegir el modelo)."""
    scoring = {"regresion": "neg_mean_absolute_error", "binaria": "average_precision", "multiclase": "f1_macro"}[subtipo]
    r = permutation_importance(pipe, X_prueba, y_prueba, scoring=scoring, n_repeats=5, random_state=c["semilla"], n_jobs=1)
    return pd.Series(r.importances_mean, index=X_prueba.columns).sort_values(ascending=False)


# ------------------------------------------------------------------------------------------------ fuga de datos
def detectar_fuga(X_ent, y_ent, c, subtipo):
    """Prueba cada variable POR SÍ SOLA con un árbol pequeño: si una sola ya predice casi todo, huele a fuga.
    Solo usa el entrenamiento. No detecta fugas que necesitan varias variables juntas (como una cuota calculada con el objetivo)."""
    preparado = preparar(X_ent, **opciones_preparar(c))
    azar = np.random.default_rng(c["semilla"])
    if len(preparado) > 4000:
        elegidas = azar.choice(len(preparado), 4000, replace=False)
        preparado, y = preparado.iloc[elegidas], y_ent.iloc[elegidas]
    else:
        y = y_ent
    metrica, limite = {"regresion": ("r2", 0.9), "binaria": ("roc_auc", 0.95), "multiclase": ("balanced_accuracy", 0.9)}[subtipo]
    arbol = DecisionTreeRegressor(max_depth=4, min_samples_leaf=5) if subtipo == "regresion" else DecisionTreeClassifier(max_depth=4, min_samples_leaf=5)
    sospechosas = []
    for col in preparado.columns:
        numerica = pd.api.types.is_numeric_dtype(preparado[col]) and not pd.api.types.is_bool_dtype(preparado[col])
        pasos = ([("imp", SimpleImputer(strategy="median"))] if numerica else
                 [("imp", SimpleImputer(strategy="most_frequent")),
                  ("cod", OrdinalEncoder(handle_unknown="use_encoded_value", unknown_value=-1))])
        try:
            puntaje = cross_val_score(Pipeline([*pasos, ("m", clone(arbol))]), preparado[[col]], y, cv=3, scoring=metrica).mean()
        except Exception:                      # una columna rara no debe detener todo el entrenamiento
            continue
        if puntaje > limite:
            sospechosas.append((col, float(puntaje), metrica))
    return sospechosas


def resultado_sospechoso(tabla, elegido, subtipo):
    """Segunda alarma de fuga, la más general: un resultado casi perfecto en la validación cruzada casi nunca es genialidad."""
    limites = {"regresion": ("r2", 0.98), "binaria": ("roc_auc", 0.99), "multiclase": ("exactitud_balanceada", 0.99)}
    metrica, limite = limites[subtipo]
    valor = float(tabla.loc[elegido, metrica])
    if valor > limite:
        return (f"resultado casi perfecto ({metrica} {valor:.3f} en validación cruzada): sospecha de fuga de datos o de filas "
                "repetidas. Revisa qué variables no existirían al predecir y ponlas en 'excluir'")
    return None
