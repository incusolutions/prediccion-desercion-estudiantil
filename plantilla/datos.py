"""Datos: leer, revisar, preparar las variables y repartir entrenamiento y prueba."""
import importlib
import os
import sys

import numpy as np
import pandas as pd
from sklearn.model_selection import GroupKFold, GroupShuffleSplit, KFold, StratifiedKFold, TimeSeriesSplit, train_test_split


# ------------------------------------------------------------------------------------------------ leer
def cargar(c):
    """Lee los datos: una función 'modulo:funcion' o un archivo .csv, .parquet, .xlsx o .json."""
    origen = c["cargar"]
    if callable(origen):
        df = origen()
    else:
        ruta = str(origen).lower()
        if ruta.endswith((".csv", ".txt")):
            df = pd.read_csv(origen, **c["leer"])
        elif ruta.endswith(".parquet"):
            df = pd.read_parquet(origen, **c["leer"])
        elif ruta.endswith((".xlsx", ".xls")):
            df = pd.read_excel(origen, **c["leer"])
        elif ruta.endswith(".json"):
            df = pd.read_json(origen, **c["leer"])
        else:
            sys.path.insert(0, os.getcwd())
            modulo, funcion = str(origen).split(":")
            df = getattr(importlib.import_module(modulo), funcion)()
    if c["muestra"] and len(df) > c["muestra"]:
        df = df.sample(c["muestra"], random_state=c["semilla"]).reset_index(drop=True)
    return df


# ------------------------------------------------------------------------------------------------ revisar
def tarea(y, c):
    """'regresion', 'binaria' o 'multiclase', y comprueba que el objetivo sirva para ese tipo de problema."""
    if y.isna().any():
        raise ValueError(f"El objetivo tiene {int(y.isna().sum())} valores vacíos: decide qué hacer con ellos antes.")
    if c["tipo"] == "regresion":
        if not pd.api.types.is_numeric_dtype(y):
            raise ValueError("Para regresión, el objetivo debe ser numérico.")
        if c["objetivo_log"] and (y < 0).any():
            raise ValueError("'objetivo_log' necesita un objetivo sin valores negativos.")
        return "regresion"
    clases = sorted(y.unique(), key=str)
    if len(clases) < 2:
        raise ValueError("El objetivo tiene una sola clase: no hay nada que clasificar.")
    if len(clases) == 2:
        if c["positivo"] is None and set(clases) != {0, 1}:
            raise ValueError(f"Con dos clases, el objetivo debe valer 0 y 1 (hay {clases}). "
                             "Si no, indica cuál es la clase que buscas con 'positivo'.")
        if c["positivo"] is not None and c["positivo"] not in clases:
            raise ValueError(f"'positivo' ({c['positivo']!r}) no está entre las clases: {clases}")
        return "binaria"
    return "multiclase"


def objetivo_codificado(y, c):
    """Con 'positivo', la clase buscada pasa a valer 1 y las demás 0."""
    return (y == c["positivo"]).astype(int) if c["positivo"] is not None else y


def validar(df, c):
    """Falla pronto y con un mensaje claro si los datos no sirven; devuelve avisos (no errores)."""
    obj = c["objetivo"]
    if obj not in df.columns:
        raise ValueError(f"La columna objetivo '{obj}' no existe. Columnas: {list(df.columns)}")
    nombres = list(c["excluir"]) + [col for col in (c["fecha"],) if col] + list(np.atleast_1d(c["grupo"] or []))
    faltan = [col for col in nombres if col not in df.columns]
    if faltan:
        raise ValueError(f"El CONFIG menciona columnas que no existen: {faltan}")
    tarea(df[obj], c)
    avisos = []
    if df.duplicated().any() and not c["quitar_duplicados"]:
        avisos.append(f"hay {int(df.duplicated().sum())} filas repetidas: pueden quedar en el entrenamiento Y en la prueba "
                      "y inflar los resultados. Si son un error de los datos, usa 'quitar_duplicados': True")
    ordena_por_fecha = [c["fecha"]] if c["fecha"] and c["fecha"] not in c["fechas"] else []        # ordena el reparto: no es una variable
    entradas = df.drop(columns=[col for col in [obj, *c["excluir"], *ordena_por_fecha] if col in df.columns])
    for col in entradas.columns:
        s = entradas[col]
        if s.nunique(dropna=True) <= 1:
            avisos.append(f"'{col}' tiene un solo valor: no aporta nada (ponla en 'excluir')")
        elif s.isna().mean() > 0.5:
            avisos.append(f"'{col}' está vacía en el {s.isna().mean():.0%} de las filas")
        elif not pd.api.types.is_numeric_dtype(s) and len(df) > 50 and s.nunique() > 0.9 * len(df):
            avisos.append(f"'{col}' parece un identificador (casi todos sus valores son distintos): ponla en 'excluir'")
        elif not pd.api.types.is_numeric_dtype(s) and s.nunique() > 50:
            avisos.append(f"'{col}' tiene {s.nunique()} categorías: considera 'min_frecuencia' para agrupar las raras")
    return avisos


def quitar_duplicados(df, c):
    """Si el CONFIG lo pide, elimina las filas idénticas (todas las columnas). Devuelve (datos, cuántas se quitaron)."""
    if not c["quitar_duplicados"]:
        return df, 0
    limpio = df.drop_duplicates().reset_index(drop=True)
    return limpio, len(df) - len(limpio)


# ------------------------------------------------------------------------------------------------ variables
def preparar(X, ordinales=None, logaritmo=None, fechas=None, derivar=None):
    """Primer paso del Pipeline (así también se aplica al predecir): categorías ordenadas, logaritmos, fechas y tu función."""
    X = X.copy()
    for col, orden in (ordinales or {}).items():
        X[col] = X[col].map({valor: i for i, valor in enumerate(orden)}).astype(float)
    for col in logaritmo or []:
        X[col] = np.log1p(X[col].astype(float).clip(lower=0))
    for col in fechas or []:
        f = pd.to_datetime(X[col], errors="coerce")
        X[f"{col}_anio"], X[f"{col}_mes"], X[f"{col}_dia_semana"] = f.dt.year, f.dt.month, f.dt.day_of_week
        X = X.drop(columns=col)
    if derivar:
        modulo, funcion = derivar.split(":")
        sys.path.insert(0, os.getcwd())
        X = getattr(importlib.import_module(modulo), funcion)(X)
    return X


def opciones_preparar(c):
    return {"ordinales": c["ordinales"], "logaritmo": c["logaritmo"], "fechas": c["fechas"], "derivar": c["derivar"]}


def entradas_crudas(df, c):
    """Columnas con las que se alimenta el modelo ANTES de prepararlas (las mismas que pedirá predecir).
    La columna 'fecha' del reparto por tiempo no es una variable, salvo que la pidas en 'fechas'."""
    fuera = {c["objetivo"], *c["excluir"]} | ({c["fecha"]} - set(c["fechas"]) if c["fecha"] else set())
    return [col for col in df.columns if col not in fuera]


def columnas(preparado, c):
    """Cuáles son numéricas y cuáles categóricas (se detectan si no se indican)."""
    for col in preparado.columns:
        if pd.api.types.is_datetime64_any_dtype(preparado[col]):
            raise ValueError(f"'{col}' es una fecha: usa 'fechas' para extraer año, mes y día, o ponla en 'excluir'")
    num = c["numericas"] or [col for col in preparado.columns
                             if pd.api.types.is_numeric_dtype(preparado[col]) and not pd.api.types.is_bool_dtype(preparado[col])]
    cat = c["categoricas"] or [col for col in preparado.columns if col not in num]
    return num, cat


# ------------------------------------------------------------------------------------------------ repartir
def clave_de_grupo(df, c):
    columnas_grupo = list(np.atleast_1d(c["grupo"]))
    return df[columnas_grupo].fillna("sin dato").astype(str).agg("|".join, axis=1)


def separar(df, c, entradas, subtipo):
    """Aparta la prueba AL INICIO. Devuelve X_ent, X_prueba, y_ent, y_prueba y los grupos del entrenamiento (o None)."""
    X, y = df[entradas], objetivo_codificado(df[c["objetivo"]], c)
    if c["reparto"] == "aleatorio":
        estratificar = y if subtipo != "regresion" else None
        return (*train_test_split(X, y, test_size=c["prueba"], stratify=estratificar, random_state=c["semilla"]), None)
    if c["reparto"] == "grupos":
        grupos = clave_de_grupo(df, c)
        ent, prueba = next(GroupShuffleSplit(n_splits=1, test_size=c["prueba"], random_state=c["semilla"]).split(X, y, grupos))
        return X.iloc[ent], X.iloc[prueba], y.iloc[ent], y.iloc[prueba], grupos.iloc[ent].to_numpy()
    orden = np.argsort(pd.to_datetime(df[c["fecha"]], errors="coerce").to_numpy(), kind="stable")   # el pasado entrena, el futuro prueba
    n_prueba = max(1, int(round(len(df) * c["prueba"])))
    ent, prueba = orden[:-n_prueba], orden[-n_prueba:]
    return X.iloc[ent], X.iloc[prueba], y.iloc[ent], y.iloc[prueba], None


def validacion(c, subtipo, grupos=None):
    """La validación cruzada que corresponde al reparto: aleatoria, por grupos o hacia adelante en el tiempo."""
    if c["reparto"] == "grupos":
        return GroupKFold(n_splits=c["pliegues"])
    if c["reparto"] == "tiempo":
        return TimeSeriesSplit(n_splits=c["pliegues"])
    cls = KFold if subtipo == "regresion" else StratifiedKFold
    return cls(c["pliegues"], shuffle=True, random_state=c["semilla"])
