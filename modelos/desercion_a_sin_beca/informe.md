# Informe: desercion_a_sin_beca

Creado: 2026-11-18T04:14:21+00:00 · problema: **binaria** · objetivo: `desertor`

## Datos

- Filas: 3630 (firma `261dc590c443108b`) · entrenamiento 2904 · prueba 726 · reparto: aleatorio
- Variables numéricas: Application mode, Application order, Course, Daytime/evening attendance, Previous qualification, Previous qualification (grade), Admission grade, Age at enrollment
- Variables categóricas: Application mode, Course, Previous qualification
- Excluidas: Gender, Marital status, Nacionality, International, Scholarship holder
- Filas repetidas quitadas: 0

## Avisos

- hay 14 filas repetidas: pueden quedar en el entrenamiento Y en la prueba y inflar los resultados. Si son un error de los datos, usa 'quitar_duplicados': True

## Comparación (validación cruzada de 5 pliegues, solo entrenamiento)

| modelo | average_precision | roc_auc | recall | precision | f1 |
|---|---|---|---|---|---|
| línea base | 0.392 | 0.500 | 0.000 | 0.000 | 0.000 |
| logística | 0.663 | 0.758 | 0.508 | 0.665 | 0.575 |
| bosque | 0.678 | 0.762 | 0.539 | 0.668 | 0.596 |
| boosting | 0.652 | 0.736 | 0.552 | 0.627 | 0.586 |

Elegido: **bosque** (métrica: average_precision).

## Evaluación final (una sola vez, en la prueba)

- Umbral 0.50: recall 54.2% · precisión 67.8% · falsos negativos 130 · falsas alarmas 73 · costo 463

- Umbral 0.25: recall 88.7% · precisión 48.8% · falsos negativos 32 · falsas alarmas 264 · costo 360

- Sin modelo: costo 852 · ROC-AUC 0.761 · average precision 0.693


## Por grupo: `Gender`

| grupo | casos | positivos_reales | positivos_predichos | recall |
|---|---|---|---|---|
| 0 | 438 | 0.297 | 0.635 | 0.854 |
| 1 | 288 | 0.535 | 0.826 | 0.916 |


## Por grupo: `Marital status`

| grupo | casos | positivos_reales | positivos_predichos | recall |
|---|---|---|---|---|
| 1 | 632 | 0.358 | 0.672 | 0.858 |
| 2 | 63 | 0.667 | 0.952 | 1.000 |
| 4 | 21 | 0.381 | 1.000 | 1.000 |
| 5 | 6 | 0.833 | 1.000 | 1.000 |
| 6 | 4 | 0.750 | 1.000 | 1.000 |


## Por grupo: `Nacionality`

| grupo | casos | positivos_reales | positivos_predichos | recall |
|---|---|---|---|---|
| 1 | 708 | 0.390 | 0.713 | 0.895 |
| 22 | 6 | 0.500 | 0.500 | 0.333 |
| 41 | 3 | 0.333 | 0.667 | 0.000 |
| 6 | 3 | 0.667 | 1.000 | 1.000 |
| 26 | 2 | 0.000 | 0.000 | 0.000 |
| 100 | 1 | 1.000 | 1.000 | 1.000 |
| 11 | 1 | 0.000 | 1.000 | 0.000 |
| 2 | 1 | 0.000 | 0.000 | 0.000 |
| 21 | 1 | 1.000 | 1.000 | 1.000 |


## Por grupo: `International`

| grupo | casos | positivos_reales | positivos_predichos | recall |
|---|---|---|---|---|
| 0 | 708 | 0.390 | 0.713 | 0.895 |
| 1 | 18 | 0.444 | 0.611 | 0.625 |


## Variables que más pesan (para interpretar)

| variable | importancia |
|---|---|
| Course | 0.105 |
| Age at enrollment | 0.082 |
| Application mode | 0.039 |
| Previous qualification (grade) | 0.013 |
| Daytime/evening attendance | 0.006 |
| Application order | 0.000 |
| Admission grade | 0.000 |
| Previous qualification | -0.001 |


## Reproducir

Python 3.13.5 · scikit-learn 1.9.1 · semilla 42.
Datos de ejemplo simulados o reales según el caso: lee los límites antes de usar el modelo para decidir algo.
