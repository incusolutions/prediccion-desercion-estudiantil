# Informe: desercion_b

Creado: 2026-11-18T02:11:04+00:00 · problema: **binaria** · objetivo: `desertor`

## Datos

- Filas: 3630 (firma `4666cbcb3e12583d`) · entrenamiento 2904 · prueba 726 · reparto: aleatorio
- Variables numéricas: Application mode, Application order, Course, Daytime/evening attendance, Previous qualification, Previous qualification (grade), Admission grade, Scholarship holder, Age at enrollment, Debtor, Tuition fees up to date, Curricular units 1st sem (credited), Curricular units 1st sem (enrolled), Curricular units 1st sem (evaluations), Curricular units 1st sem (approved), Curricular units 1st sem (grade), Curricular units 1st sem (without evaluations)
- Variables categóricas: Application mode, Course, Previous qualification
- Excluidas: Gender, Marital status, Nacionality, International
- Filas repetidas quitadas: 0

## Comparación (validación cruzada de 5 pliegues, solo entrenamiento)

| modelo | average_precision | roc_auc | recall | precision | f1 |
|---|---|---|---|---|---|
| línea base | 0.392 | 0.500 | 0.000 | 0.000 | 0.000 |
| logística | 0.926 | 0.930 | 0.799 | 0.889 | 0.841 |
| bosque | 0.923 | 0.927 | 0.785 | 0.903 | 0.840 |
| boosting | 0.922 | 0.924 | 0.794 | 0.879 | 0.834 |

Elegido: **logística** (métrica: average_precision).

## Evaluación final (una sola vez, en la prueba)

- Umbral 0.50: recall 86.6% · precisión 86.9% · falsos negativos 38 · falsas alarmas 37 · costo 151

- Umbral 0.34: recall 90.5% · precisión 80.1% · falsos negativos 27 · falsas alarmas 64 · costo 145

- Sin modelo: costo 852 · ROC-AUC 0.951 · average precision 0.946


## Por grupo: `Gender`

| grupo | casos | positivos_reales | positivos_predichos | recall |
|---|---|---|---|---|
| 0 | 438 | 0.297 | 0.345 | 0.877 |
| 1 | 288 | 0.535 | 0.590 | 0.929 |


## Por grupo: `Marital status`

| grupo | casos | positivos_reales | positivos_predichos | recall |
|---|---|---|---|---|
| 1 | 632 | 0.358 | 0.411 | 0.898 |
| 2 | 63 | 0.667 | 0.698 | 0.952 |
| 4 | 21 | 0.381 | 0.429 | 0.750 |
| 5 | 6 | 0.833 | 0.833 | 1.000 |
| 6 | 4 | 0.750 | 0.750 | 1.000 |


## Por grupo: `Nacionality`

| grupo | casos | positivos_reales | positivos_predichos | recall |
|---|---|---|---|---|
| 1 | 708 | 0.390 | 0.439 | 0.906 |
| 22 | 6 | 0.500 | 0.667 | 1.000 |
| 41 | 3 | 0.333 | 0.333 | 1.000 |
| 6 | 3 | 0.667 | 0.667 | 1.000 |
| 26 | 2 | 0.000 | 1.000 | 0.000 |
| 100 | 1 | 1.000 | 0.000 | 0.000 |
| 11 | 1 | 0.000 | 0.000 | 0.000 |
| 2 | 1 | 0.000 | 0.000 | 0.000 |
| 21 | 1 | 1.000 | 1.000 | 1.000 |


## Por grupo: `International`

| grupo | casos | positivos_reales | positivos_predichos | recall |
|---|---|---|---|---|
| 0 | 708 | 0.390 | 0.439 | 0.906 |
| 1 | 18 | 0.444 | 0.556 | 0.875 |


## Variables que más pesan (para interpretar)

| variable | importancia |
|---|---|
| Curricular units 1st sem (approved) | 0.445 |
| Curricular units 1st sem (enrolled) | 0.054 |
| Tuition fees up to date | 0.041 |
| Course | 0.022 |
| Curricular units 1st sem (credited) | 0.021 |
| Curricular units 1st sem (evaluations) | 0.006 |
| Scholarship holder | 0.005 |
| Debtor | 0.005 |
| Curricular units 1st sem (grade) | 0.005 |
| Age at enrollment | 0.002 |


## Reproducir

Python 3.13.5 · scikit-learn 1.9.1 · semilla 42.
Datos de ejemplo simulados o reales según el caso: lee los límites antes de usar el modelo para decidir algo.
