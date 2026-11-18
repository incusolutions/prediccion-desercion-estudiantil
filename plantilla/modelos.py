"""Modelos: el catálogo de candidatos, el preprocesamiento (siempre dentro del Pipeline) y el ajuste de hiperparámetros."""
import numpy as np
from sklearn.base import clone
from sklearn.calibration import CalibratedClassifierCV
from sklearn.compose import ColumnTransformer, TransformedTargetRegressor
from sklearn.dummy import DummyClassifier, DummyRegressor
from sklearn.ensemble import (ExtraTreesClassifier, ExtraTreesRegressor, HistGradientBoostingClassifier,
                              HistGradientBoostingRegressor, RandomForestClassifier, RandomForestRegressor)
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.model_selection import RandomizedSearchCV
from sklearn.neighbors import KNeighborsClassifier, KNeighborsRegressor
from sklearn.pipeline import Pipeline, make_pipeline
from sklearn.preprocessing import FunctionTransformer, OneHotEncoder, StandardScaler
from sklearn.tree import DecisionTreeClassifier, DecisionTreeRegressor

from plantilla.datos import opciones_preparar, preparar

POR_DEFECTO = {"clasificacion": ["logística", "bosque", "boosting"], "regresion": ["ridge", "bosque", "boosting"]}


def catalogo(c):
    """Todos los modelos disponibles (la línea base siempre va primero). Elige con 'modelos': ['bosque', 'extra', ...]."""
    s, n = c["semilla"], (50 if c["rapido"] else 150)
    if c["tipo"] == "clasificacion":
        peso = "balanced" if c["balancear"] else None
        return {"línea base": DummyClassifier(strategy="prior"),
                "logística": LogisticRegression(max_iter=1000, class_weight=peso),
                "árbol": DecisionTreeClassifier(max_depth=5, class_weight=peso, random_state=s),
                "bosque": RandomForestClassifier(n_estimators=n, min_samples_leaf=5, class_weight=peso, random_state=s),
                "extra": ExtraTreesClassifier(n_estimators=n, min_samples_leaf=5, class_weight=peso, random_state=s),
                "boosting": HistGradientBoostingClassifier(random_state=s, class_weight=peso),
                "vecinos": KNeighborsClassifier()}
    return {"línea base": DummyRegressor(strategy="mean"),
            "ridge": Ridge(),
            "árbol": DecisionTreeRegressor(max_depth=5, random_state=s),
            "bosque": RandomForestRegressor(n_estimators=n, min_samples_leaf=3, random_state=s),
            "extra": ExtraTreesRegressor(n_estimators=n, min_samples_leaf=3, random_state=s),
            "boosting": HistGradientBoostingRegressor(random_state=s),
            "vecinos": KNeighborsRegressor()}


def candidatos(c):
    if c["candidatos"]:
        return c["candidatos"]
    todos = catalogo(c)
    elegidos = c["modelos"] or POR_DEFECTO[c["tipo"]]
    desconocidos = [m for m in elegidos if m not in todos]
    if desconocidos:
        raise ValueError(f"Modelos desconocidos: {desconocidos}. Disponibles: {[m for m in todos if m != 'línea base']}")
    return {"línea base": todos["línea base"], **{m: todos[m] for m in elegidos}}


def preprocesamiento(num, cat, c):
    """Numéricas: imputar (+ indicador de faltante) y escalar. Categóricas: imputar y one-hot (agrupando las raras)."""
    partes = []
    if num:
        pasos = [SimpleImputer(strategy="median" if c["imputacion"] == "mediana" else "mean", add_indicator=c["indicador_faltantes"])]
        partes.append(("num", make_pipeline(*pasos, *([StandardScaler()] if c["escalar"] else [])), num))
    if cat:
        codificador = OneHotEncoder(handle_unknown="infrequent_if_exist" if c["min_frecuencia"] else "ignore",
                                    min_frequency=c["min_frecuencia"], sparse_output=False)
        partes.append(("cat", make_pipeline(SimpleImputer(strategy="most_frequent"), codificador), cat))
    return ColumnTransformer(partes)


def envolver(pipe, c):
    """Con 'objetivo_log', el modelo aprende el logaritmo del objetivo y devuelve la predicción en la escala original."""
    if c["tipo"] == "regresion" and c["objetivo_log"]:
        return TransformedTargetRegressor(regressor=pipe, func=np.log1p, inverse_func=np.expm1)
    return pipe


def armar_pipelines(c, num, cat):
    prep = preprocesamiento(num, cat, c)
    primero = FunctionTransformer(preparar, kw_args=opciones_preparar(c))
    return {nombre: envolver(Pipeline([("preparar", clone(primero)), ("prep", clone(prep)), ("modelo", modelo)]), c)
            for nombre, modelo in candidatos(c).items()}


# ------------------------------------------------------------------------------------------------ ajuste
REJILLAS = {
    "RandomForest": {"n_estimators": [100, 200, 300], "min_samples_leaf": [1, 3, 5, 10, 20], "max_features": ["sqrt", 0.3, 0.5, 1.0]},
    "ExtraTrees": {"n_estimators": [100, 200, 300], "min_samples_leaf": [1, 3, 5, 10, 20], "max_features": ["sqrt", 0.3, 0.5, 1.0]},
    "HistGradientBoosting": {"learning_rate": [0.03, 0.05, 0.1, 0.2], "max_leaf_nodes": [7, 15, 31, 63],
                             "min_samples_leaf": [10, 20, 50], "l2_regularization": [0.0, 0.1, 1.0, 10.0]},
    "LogisticRegression": {"C": [0.01, 0.1, 1, 10, 100]},
    "Ridge": {"alpha": [0.01, 0.1, 1, 10, 100]},
    "DecisionTree": {"max_depth": [3, 5, 8, 12, None], "min_samples_leaf": [1, 5, 10, 20]},
    "KNeighbors": {"n_neighbors": [3, 5, 11, 21, 41]},
}


def rejilla(pipe, c):
    modelo = (pipe.regressor if hasattr(pipe, "regressor") else pipe).named_steps["modelo"]
    prefijo = "regressor__modelo__" if hasattr(pipe, "regressor") else "modelo__"
    for nombre, opciones in REJILLAS.items():
        if type(modelo).__name__.startswith(nombre):
            return {prefijo + k: v for k, v in opciones.items()}
    return None


def ajustar(pipe, X, y, c, cv, grupos, puntaje):
    """Búsqueda aleatoria de hiperparámetros con validación cruzada SOLO sobre el entrenamiento.
    Devuelve (modelo ajustado y reentrenado, mejores parámetros) o (pipe, None) si ese modelo no tiene rejilla."""
    opciones = rejilla(pipe, c)
    if not opciones:
        return pipe, None
    tamano = int(np.prod([len(v) for v in opciones.values()]))
    intentos = min(int(c["ajustar"].get("intentos", 12)), tamano)
    busqueda = RandomizedSearchCV(clone(pipe), opciones, n_iter=intentos, cv=cv, scoring=puntaje,
                                  random_state=c["semilla"], refit=True)
    busqueda.fit(X, y, groups=grupos)
    return busqueda.best_estimator_, {k.split("modelo__")[-1]: v for k, v in busqueda.best_params_.items()}


def calibrar(pipe, c):
    """Opcional (solo clasificación binaria): que la probabilidad 0,8 signifique de verdad ~80 % de casos."""
    if c["tipo"] == "clasificacion" and c["calibrar"]:
        return CalibratedClassifierCV(clone(pipe), method=c["calibrar"], cv=3)
    return pipe
