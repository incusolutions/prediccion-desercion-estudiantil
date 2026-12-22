# Predicción de deserción estudiantil

**¿Qué estudiantes van a abandonar la carrera?** Este proyecto da una **alerta temprana** para que una universidad
ofrezca apoyo a tiempo: una tutoría, una beca, una conversación. No dice «este estudiante va a desertar»; dice «este
estudiante merece que alguien lo busque».

Hay dos modelos, según el momento en que se usa:

- **A, al matricularse**: solo lo que se sabe ese día (carrera, forma de ingreso, nota de admisión, edad…).
- **B, al terminar el primer semestre**: lo anterior, más los pagos y cómo le fue en el semestre.

En línea: **[ia.emiliodev.com/desercion](https://ia.emiliodev.com/desercion/)** (página del proyecto y app para probar
un perfil).

## Resultado: ¿le gana a lo que haría cualquiera?

En 726 estudiantes de prueba que los modelos nunca vieron (284 desertaron). El **costo** cuenta cada desertor que se
escapa como 3 y cada falsa alarma como 1: dejar ir a un estudiante que se podía ayudar es peor que llamar a uno que no lo
necesitaba. Ese 3 a 1 es un supuesto del proyecto; una universidad real pondría el suyo.

| Cómo se decide a quién alertar | Detecta | Se escapan | Falsas alarmas | Costo |
|---|---:|---:|---:|---:|
| Sin alertas | 0 | 284 | 0 | 852 |
| Regla: aprobó 0 materias en el primer semestre | 122 | 162 | 20 | 506 |
| Regla: aprobó menos de la mitad de las materias inscritas | 161 | 123 | 2 | 371 |
| Regla: aprobó 5 materias o menos | 250 | 34 | 147 | 249 |
| **Modelo A** (al matricularse) | 252 | 32 | 264 | 360 |
| **Modelo B** (primer semestre) | **257** | **27** | **64** | **145** |

- **El modelo B le gana a la mejor regla**: detecta un poco más y da **83 falsas alarmas menos**. De cada 100 alertas,
  80 son desertores reales.
- **El modelo A avisa un semestre antes**, pero se equivoca mucho más: de cada 100 alertas, 49 aciertan. Sirve para
  ofrecer apoyo general desde el primer día, no para una intervención cara.

## Decisiones

- **Las variables sensibles no entran al modelo.** Género, estado civil, nacionalidad y si es estudiante internacional
  se guardan aparte, solo para **auditar** si el modelo se equivoca parejo entre grupos.
- **No se muestra un porcentaje de riesgo.** Las probabilidades de los modelos no están calibradas: un «70 %» no
  significaría que 7 de cada 10 desertan. Por eso la app da alerta sí o no, y cuántas de cada 100 alertas aciertan.
- **El modelo A se entrenó sin la beca.** El archivo no dice cuándo se registró ese dato; con la beca medía un poco mejor
  (0,714 contra 0,678 de *average precision*), pero podría ser información que no se tiene el día de la matrícula.
- **Los pagos solo van en el modelo B**, por la misma razón. «Matrícula al día = no» es la señal más fuerte del archivo
  (el 94 % de esos estudiantes desertó), y puede ser en parte una consecuencia de haberse ido, no una causa.
- **Se quitaron los estudiantes que seguían matriculados**: no se sabe aún si desertarán. Quedan 3.630 estudiantes,
  39,1 % desertores.

## Auditoría

En la prueba, el modelo B detecta al 88 % de los desertores del grupo de género 0 y al 93 % del grupo 1; al 90 % de los
solteros y al 95 % de los casados. Las diferencias de cuántos marca en cada grupo siguen a las diferencias reales de
deserción (30 % contra 54 % entre los grupos de género). Nacionalidad e internacional no se pueden auditar: en la prueba
casi todos son del mismo grupo.

## Límites

- **Datos de una sola institución** (Instituto Politécnico de Portalegre, Portugal). En otra universidad, otro país u
  otro sistema de admisión, los modelos habría que reentrenarlos y volver a medirlos.
- **Un reparto al azar**: el archivo no trae fechas, así que no se pudo probar con estudiantes de años posteriores, que
  es como se usaría de verdad.
- **Categorías raras**: una carrera tiene 9 estudiantes y varias formas de ingreso tienen menos de 30. Para esos perfiles
  la app avisa que el modelo casi no tiene ejemplos.
- **El modelo A casi no usa las notas**: pesan más la carrera, la edad y la forma de ingreso. Lo que dice de un perfil es
  sobre todo lo que les pasó a estudiantes parecidos en esos tres datos.
- Es una alerta para ofrecer ayuda, **no para decidir** admisiones, becas ni sanciones.

## API

FastAPI con los dos modelos cargados una vez:

| Ruta | Qué hace |
|---|---|
| `POST /api/evaluar` | Un perfil → alerta sí o no, puntaje, corte, lo que diría la regla simple y avisos si el perfil es raro o no existe en los datos |
| `GET /api/opciones` | Las listas del formulario, con los códigos del archivo traducidos al español |
| `GET /api/modelo` | Las cifras de esta página: resultados, reglas simples y auditoría |
| `GET /api/prueba` | Los 726 estudiantes de la prueba: qué pasó y qué puntaje dio cada modelo |
| `GET /api/salud` | Si el servicio está vivo |

## Página web

- `/` — **la página del proyecto** en 6 diapositivas: la alerta temprana, antes y después, uno por uno (con un deslizador
  para mover el corte y ver cuántos se detectan y cuántas falsas alarmas da), contra una regla, lo que no sabe y
  pruébela.
- `/app/` — **la app**: se llena un perfil y el resultado cambia en vivo, con un medidor que lo ubica entre los 726
  estudiantes de prueba y la regla simple al lado. Cada dato tiene un «?» que explica qué significa.

HTML, CSS y JavaScript sin frameworks; la tipografía es Google Sans Flex. Todas las cifras se leen de la API.

## Cómo correrlo

Requiere Python 3.13.

```bash
python -m venv .venv
.venv/bin/pip install -r requirements-api.txt
.venv/bin/uvicorn api.main:app --reload          # http://127.0.0.1:8000 · documentación en /api/docs
```

Los modelos que usa la API están en `modelos/`. Se entrenaron con una plantilla de entrenamiento propia (scikit-learn)
que vive en otro proyecto; los archivos `configs/` dicen qué datos, variables y costos usó cada modelo, y `carga.py`
cómo se limpiaron los datos.

Con Docker:

```bash
docker build -t desercion .
docker run -p 8000:8000 desercion
```

## Estructura

```
carga.py           lectura y limpieza de los datos; qué variables entran a cada modelo
configs/           configuración de cada modelo (A, A sin beca, B)
opciones.py        los códigos del archivo traducidos al español
plantilla/         las piezas de la plantilla que necesita la API para usar los modelos
experimentos/      reglas simples y el resumen de cifras que muestra la API
api/               la API con FastAPI
web/               la página del proyecto; web/app/ la app
modelos/           los modelos entrenados y las cifras de la prueba
```

## Datos y créditos

Realinho, V., Vieira Martins, M., Machado, J. y Baptista, L. (2021).
[Predict Students' Dropout and Academic Success](https://archive.ics.uci.edu/dataset/697/predict+students+dropout+and+academic+success).
UCI Machine Learning Repository. [doi:10.24432/C5MC89](https://doi.org/10.24432/C5MC89). Licencia
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Los datos no se incluyen en este repositorio: se bajan de la
página de UCI y van en `datos/uci697/data.csv`.
