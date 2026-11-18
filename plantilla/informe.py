"""Lo que queda guardado de cada corrida: el modelo, su ficha, un informe legible y una fila en el registro."""
import csv
import hashlib
import json
import platform
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import sklearn


def _nativo(x):
    if isinstance(x, np.integer):
        return int(x)
    if isinstance(x, np.floating):
        return float(x)
    if isinstance(x, np.ndarray):
        return x.tolist()
    return repr(x)                      # objetos como un modelo propio: se guarda su descripción


def firma_de_datos(df):
    """Una firma corta de los datos con los que se entrenó (para saber después si cambiaron)."""
    return hashlib.sha256(pd.util.hash_pandas_object(df, index=False).to_numpy().tobytes()).hexdigest()[:16]


def guardar(pipe, ficha, carpeta):
    carpeta = Path(carpeta)
    carpeta.mkdir(parents=True, exist_ok=True)
    joblib.dump(pipe, carpeta / "modelo.joblib")
    ficha["versiones"] = {"python": platform.python_version(), "scikit-learn": sklearn.__version__,
                          "pandas": pd.__version__, "numpy": np.__version__, "joblib": joblib.__version__}
    ficha["creado"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    ficha["aviso"] = "Carga este archivo solo si lo creaste tú: joblib puede ejecutar código al abrir un modelo ajeno."
    (carpeta / "ficha.json").write_text(json.dumps(ficha, indent=2, ensure_ascii=False, default=_nativo), encoding="utf-8")
    return carpeta


def _tabla(df, indice=True):
    """DataFrame -> tabla de Markdown (sin depender de librerías extra)."""
    d = df.reset_index() if indice else df
    filas = [[f"{v:,.3f}" if isinstance(v, float) else str(v) for v in fila] for fila in d.itertuples(index=False)]
    cabecera = "| " + " | ".join(map(str, d.columns)) + " |\n|" + "---|" * len(d.columns) + "\n"
    return cabecera + "\n".join("| " + " | ".join(f) + " |" for f in filas) + "\n"


def escribir_informe(carpeta, r):
    """informe.md: lo que le contarías a otra persona sobre esta corrida."""
    f = r["ficha"]
    t = [f"# Informe: {f['nombre']}\n", f"Creado: {f['creado']} · problema: **{f['subtipo']}** · objetivo: `{f['objetivo']}`\n"]
    t.append(f"## Datos\n\n- Filas: {f['datos']['filas']} (firma `{f['datos']['firma']}`) · entrenamiento {f['filas']['entrenamiento']} · prueba {f['filas']['prueba']}"
             f" · reparto: {f['reparto']}\n- Variables numéricas: {', '.join(f['columnas']['numericas']) or '—'}\n"
             f"- Variables categóricas: {', '.join(f['columnas']['categoricas']) or '—'}\n- Excluidas: {', '.join(f['excluidas']) or '—'}\n"
             f"- Filas repetidas quitadas: {f['duplicadas_quitadas']}\n")
    if r["avisos"]:
        t.append("## Avisos\n\n" + "\n".join(f"- {a}" for a in r["avisos"]) + "\n")
    t.append(f"## Comparación (validación cruzada de {f['pliegues']} pliegues, solo entrenamiento)\n\n"
             + _tabla(r["tabla"][[c for c in r["tabla"].columns if not c.endswith("_desv")]].rename_axis("modelo")) + f"\nElegido: **{f['modelo']}** (métrica: {f['metrica']}).\n")
    if f["ajuste"]:
        t.append(f"Hiperparámetros ajustados: `{f['ajuste']}`\n")
    ev = f["evaluacion_final"]
    t.append("## Evaluación final (una sola vez, en la prueba)\n")
    if f["subtipo"] == "regresion":
        t.append(f"- MAE {ev['mae']:,.2f} (línea base {ev['mae_linea_base']:,.2f}) · RMSE {ev['rmse']:,.2f} · R² {ev['r2']:.3f}\n")
    elif f["subtipo"] == "multiclase":
        t.append(f"- Exactitud {ev['exactitud']:.1%} · exactitud balanceada {ev['exactitud_balanceada']:.1%} · F1 macro {ev['f1_macro']:.3f}\n")
        t.append(_tabla(pd.DataFrame(ev["por_clase"]).T.rename_axis("clase")))
    else:
        for k in ("umbral_0.5", "umbral_elegido"):
            e = ev[k]
            t.append(f"- Umbral {e['umbral']:.2f}: recall {e['recall']:.1%} · precisión {e['precision']:.1%} · falsos negativos {e['fn']} · falsas alarmas {e['fp']} · costo {e['costo']}\n")
        t.append(f"- Sin modelo: costo {ev['costo_sin_modelo']} · ROC-AUC {ev['roc_auc']:.3f} · average precision {ev['average_precision']:.3f}\n")
    if f.get("intervalo"):
        i = f["intervalo"]
        t.append(f"\nIntervalo del 95 % ({i['metrica']}): {i['valor']:.3f} (de {i['bajo']:.3f} a {i['alto']:.3f})\n")
    for col, tabla in (r.get("auditoria") or {}).items():
        t.append(f"\n## Por grupo: `{col}`\n\n" + _tabla(tabla, indice=False))
    if r.get("importancia") is not None:
        t.append("\n## Variables que más pesan (para interpretar)\n\n" + _tabla(r["importancia"].head(10).rename("importancia").to_frame().rename_axis("variable")))
    t.append(f"\n## Reproducir\n\nPython {f['versiones']['python']} · scikit-learn {f['versiones']['scikit-learn']} · semilla {f['semilla']}.\n"
             "Datos de ejemplo simulados o reales según el caso: lee los límites antes de usar el modelo para decidir algo.\n")
    (Path(carpeta) / "informe.md").write_text("\n".join(t), encoding="utf-8")


def registrar(archivo, fila):
    """Una línea por corrida en registro.csv: así comparas entrenamientos distintos con el tiempo."""
    archivo = Path(archivo)
    nuevo = not archivo.exists()
    with archivo.open("a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(fila))
        if nuevo:
            w.writeheader()
        w.writerow(fila)
