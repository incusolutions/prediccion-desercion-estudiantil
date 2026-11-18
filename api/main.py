"""API de alerta temprana de deserción estudiantil (ejemplo educativo con datos de una universidad de Portugal).

    uvicorn api.main:app --reload        # desde la raíz del proyecto
    /api/docs                            documentación interactiva

Rutas:
    POST /api/evaluar   un perfil de estudiante y el momento («matricula» o «primer_semestre») → alerta o no, y qué vale esa alerta
    GET  /api/opciones  listas para el formulario (carreras, formas de ingreso, estudios previos) y rangos permitidos
    GET  /api/modelo    qué tan confiable es: aciertos en la prueba, reglas simples, auditoría por grupos, límites y fuente
    GET  /api/salud     el servidor está vivo y los dos modelos cargaron

No se guarda nada de lo que se envía. Los modelos se leen de modelos/ (o de la carpeta de la variable MODELO_DIR) al iniciar.
"""
import json
import os
import sys
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal

import joblib
import pandas as pd
from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, model_validator

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
import opciones as O  # noqa: E402

MODELOS = {"matricula": ("a", "desercion_a_sin_beca"), "primer_semestre": ("b", "desercion_b")}
NOCTURNAS = {8014, 9991}                       # las dos carreras nocturnas: en el archivo son las únicas con asistencia diurna 0
POCOS_EN_LOS_DATOS = 30                        # menos estudiantes que esto en una categoría: el modelo casi no aprendió de ese caso
SIN_MATERIAS_INSCRITAS = 152                  # estudiantes de los 3.630 del archivo con 0 materias inscritas en el primer semestre
FUENTE = {"nombre": "Predict Students' Dropout and Academic Success (UCI, id 697)", "licencia": "CC BY 4.0",
          "doi": "https://doi.org/10.24432/C5MC89",
          "articulo": "Realinho, Machado, Baptista y Martins (2022). Data 7(11):146. https://doi.org/10.3390/data7110146",
          "origen": "Instituto Politécnico de Portalegre (Portugal), 4.424 estudiantes; aquí se usan los 3.630 que desertaron o se graduaron."}
LIMITES = [
    "Es un ejemplo educativo con datos de una universidad de Portugal, no de Colombia: no sirve para decidir sobre una persona real.",
    "El archivo no trae fechas: la prueba se separó al azar. Con estudiantes de otros años o de otra universidad podría rendir distinto.",
    "No hay un porcentaje de riesgo a propósito: las probabilidades del modelo A no son «reales» (marca a más estudiantes de los que desertan). "
    "Solo se dice si hay alerta y cuánto vale una alerta en la prueba.",
    "El costo de los errores (dejar pasar a un desertor cuesta 3, una falsa alarma 1) es un supuesto, no un dato; el corte de la alerta cambió entre 0,25 y 0,34 al repetir pruebas.",
    "El modelo «al matricularse» no usa la beca. Con ella mejoraba (average_precision 0,714 contra 0,678), pero el artículo no dice si ya estaba registrada al matricularse.",
    "El modelo «primer semestre» usa deudor y matrícula al día: el artículo no dice cuándo se registraron.",
    "Los nombres de carrera, forma de ingreso y estudios previos salen de emparejar los códigos del archivo con las tablas del artículo por orden; el de estudios previos es el menos seguro.",
    "El género, el estado civil, la nacionalidad y si es internacional no entran al modelo; solo se usan para revisar si el error es parejo entre grupos.",
]
estado = {}


@asynccontextmanager
async def ciclo_de_vida(_app):
    base = Path(os.environ.get("MODELO_DIR", RAIZ / "modelos"))
    estado["modelos"] = {}
    for momento, (_clave, carpeta) in MODELOS.items():
        ficha = json.loads((base / carpeta / "ficha.json").read_text(encoding="utf-8"))
        estado["modelos"][momento] = {"pipe": joblib.load(base / carpeta / "modelo.joblib"), "umbral": ficha["umbral"],
                                      "columnas": ficha["entradas_crudas"]}
    estado["resumen"] = json.loads((base / "resumen.json").read_text(encoding="utf-8"))
    estado["prueba"] = json.loads((base / "puntajes_prueba.json").read_text(encoding="utf-8"))
    yield
    estado.clear()


app = FastAPI(title="Alerta temprana de deserción estudiantil", version="1.0.0", lifespan=ciclo_de_vida,
              docs_url="/api/docs", openapi_url="/api/openapi.json", redoc_url=None,
              description="Ejemplo educativo: dice si un perfil de estudiante merece una alerta de apoyo, al matricularse o tras el primer semestre. "
                          "Entrenado con datos de una universidad de Portugal. No guarda lo que se envía.")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["GET", "POST"], allow_headers=["*"])


@app.middleware("http")
async def web_sin_cache(request: Request, call_next):
    """La página y sus archivos se vuelven a pedir siempre (si no cambiaron, el servidor responde 304 sin reenviarlos):
    así un cambio de estilo se ve al recargar, sin tener que vaciar la caché del navegador."""
    respuesta = await call_next(request)
    if "/api/" not in request.url.path:
        respuesta.headers["Cache-Control"] = "no-cache"
    return respuesta


# ---------------------------------------------------------------------------------------------- esquemas
class Perfil(BaseModel):
    momento: Literal["matricula", "primer_semestre"] = Field(description="«matricula»: solo lo que se sabe al matricularse. «primer_semestre»: más los pagos y el primer semestre")
    carrera: int = Field(description="Código de la carrera (GET /api/opciones)")
    forma_ingreso: int = Field(description="Código de la forma de ingreso (GET /api/opciones)")
    estudios_previos: int = Field(description="Código de los estudios previos (GET /api/opciones)")
    orden_preferencia: int = Field(ge=0, le=9, description="Preferencia con que pidió esta carrera (0 a 9)")
    nota_estudios_previos: float = Field(ge=0, le=200, description="Nota de los estudios previos (escala 0 a 200)")
    nota_admision: float = Field(ge=0, le=200, description="Nota de admisión (escala 0 a 200)")
    edad: int = Field(ge=14, le=100, description="Edad al matricularse")
    # Solo para el momento «primer_semestre»
    beca: bool | None = Field(default=None, description="¿Tiene beca?")
    deudor: bool | None = Field(default=None, description="¿Tiene deudas con la universidad?")
    matricula_al_dia: bool | None = Field(default=None, description="¿Tiene la matrícula al día?")
    sem1_convalidadas: int | None = Field(default=None, ge=0, le=60, description="Materias convalidadas en el primer semestre")
    sem1_inscritas: int | None = Field(default=None, ge=0, le=60, description="Materias inscritas en el primer semestre")
    sem1_evaluaciones: int | None = Field(default=None, ge=0, le=100, description="Evaluaciones presentadas en el primer semestre")
    sem1_aprobadas: int | None = Field(default=None, ge=0, le=60, description="Materias aprobadas en el primer semestre")
    sem1_nota: float | None = Field(default=None, ge=0, le=20, description="Nota promedio del primer semestre (escala 0 a 20)")
    sem1_sin_evaluacion: int | None = Field(default=None, ge=0, le=60, description="Materias sin evaluación en el primer semestre")

    @model_validator(mode="after")
    def completo(self):
        if self.momento == "primer_semestre":
            faltan = [n for n in CAMPOS_B if getattr(self, n) is None]
            if faltan:
                raise ValueError("Faltan datos del primer semestre: " + ", ".join(faltan))
            if self.sem1_aprobadas > self.sem1_inscritas:
                raise ValueError("No puede haber más materias aprobadas que inscritas")
        return self


CAMPOS_B = ["beca", "deudor", "matricula_al_dia", "sem1_convalidadas", "sem1_inscritas", "sem1_evaluaciones",
            "sem1_aprobadas", "sem1_nota", "sem1_sin_evaluacion"]
A_COLUMNA = {"forma_ingreso": "Application mode", "orden_preferencia": "Application order", "carrera": "Course",
             "estudios_previos": "Previous qualification", "nota_estudios_previos": "Previous qualification (grade)",
             "nota_admision": "Admission grade", "edad": "Age at enrollment", "beca": "Scholarship holder", "deudor": "Debtor",
             "matricula_al_dia": "Tuition fees up to date", "sem1_convalidadas": "Curricular units 1st sem (credited)",
             "sem1_inscritas": "Curricular units 1st sem (enrolled)", "sem1_evaluaciones": "Curricular units 1st sem (evaluations)",
             "sem1_aprobadas": "Curricular units 1st sem (approved)", "sem1_nota": "Curricular units 1st sem (grade)",
             "sem1_sin_evaluacion": "Curricular units 1st sem (without evaluations)"}


class Valor(BaseModel):
    de_cada_100_alertas_acertadas: int = Field(description="De cada 100 alertas, cuántas eran estudiantes que de verdad desertaron (en la prueba)")
    de_cada_100_desertores_detectados: int = Field(description="De cada 100 estudiantes que desertaron, a cuántos avisó (en la prueba)")


class ReglaSimple(BaseModel):
    regla: str
    alerta: bool
    valor: Valor


class Evaluacion(BaseModel):
    momento: str
    alerta: bool = Field(description="True si el modelo recomienda ofrecer apoyo a este estudiante")
    puntaje: float = Field(description="Puntaje del modelo para este perfil (0 a 1). NO es un porcentaje de riesgo: solo ordena a los estudiantes; hay alerta si es mayor o igual al corte")
    corte: float = Field(description="El corte (umbral) de la alerta de este modelo, elegido por costo")
    valor: Valor = Field(description="Qué tan confiable es una alerta de este modelo (medido en la prueba)")
    regla_simple: ReglaSimple | None = Field(default=None, description="Lo que diría una regla simple (solo en primer_semestre)")
    fuera_de_los_datos: list[str] = Field(default=[], description="Por qué este perfil es raro o no existe en los datos con que aprendió el modelo (vacío si es un perfil común): "
                                                                     "en esos casos el resultado es poco fiable")
    avisos: list[str]


@app.exception_handler(RequestValidationError)
async def datos_invalidos(_request: Request, error: RequestValidationError):
    """Los errores de formato también en español."""
    campos = ", ".join(str(e["loc"][-1]) for e in error.errors() if e["loc"][-1] != "body") or "el perfil"
    mensaje = "; ".join(e["msg"].removeprefix("Value error, ") for e in error.errors() if e["type"] == "value_error")
    return JSONResponse(status_code=422, content={"detail": mensaje or f"Datos inválidos o faltantes en: {campos}"})


def valor(m):
    return Valor(de_cada_100_alertas_acertadas=round(100 * m["precision"]), de_cada_100_desertores_detectados=round(100 * m["recall"]))


def perfil_raro(p: Perfil) -> list[str]:
    """Avisos de un perfil que el modelo casi no vio o que no existe en los datos: ahí no aprendió nada fiable y el resultado es una adivinanza.
    Usa solo conteos de los datos de entrenamiento (modelos/resumen.json), nunca datos de quien escribe."""
    cob = estado["resumen"]["cobertura"]
    plural = lambda n: "un solo estudiante" if n == 1 else f"solo {n} estudiantes"
    avisos = []
    n_ingreso = cob["forma_ingreso"].get(str(p.forma_ingreso), 0)
    rango = cob["edad_por_forma_ingreso"].get(str(p.forma_ingreso))
    if rango and n_ingreso >= POCOS_EN_LOS_DATOS and not (rango[0] <= p.edad <= rango[1]):
        avisos.append(f"En los datos, quienes ingresaron por «{O.FORMA_DE_INGRESO[p.forma_ingreso]}» tenían entre {rango[0]} y {rango[1]} años: con {p.edad} años "
                      f"este perfil no existe en los datos y el resultado es casi una adivinanza.")
    for clave, tabla, codigo, que in [("carrera", O.CARRERA, p.carrera, "la carrera"), ("forma_ingreso", O.FORMA_DE_INGRESO, p.forma_ingreso, "la forma de ingreso"),
                                      ("estudios_previos", O.ESTUDIOS_PREVIOS, p.estudios_previos, "los estudios previos")]:
        n = cob[clave].get(str(codigo), 0)
        if n < POCOS_EN_LOS_DATOS:
            avisos.append(f"En los datos hay {plural(n)} con {que} «{tabla[codigo]}»: el modelo casi no aprendió de este caso.")
    return avisos


NOTA_MINIMA_CON_APROBADAS = 9.8                # la nota más baja, en los datos, de quien aprobó alguna materia


def perfil_incoherente(p: Perfil) -> list[str]:
    """Combinaciones del primer semestre que NUNCA ocurren en los datos (se comprobó contra los 3.630 estudiantes: cero casos).
    Solo se avisa de relaciones que se cumplen siempre; otras que parecen lógicas (como «sin evaluaciones, todas sin evaluar») sí se rompen."""
    a, e, i, s, nota = p.sem1_aprobadas, p.sem1_evaluaciones, p.sem1_inscritas, p.sem1_sin_evaluacion, p.sem1_nota
    coma = lambda x: f"{x:.1f}".replace(".", ",")
    avisos = []
    if a > e:
        presentadas = "ninguna evaluación presentada" if e == 0 else f"solo {e} evaluaciones presentadas"
        avisos.append(f"Hay {a} materias aprobadas pero {presentadas}: en los datos nunca hay más materias aprobadas que evaluaciones.")
    if s > i:
        avisos.append(f"Hay {s} materias sin evaluación pero solo {i} inscritas: no puede haber más materias sin evaluar que inscritas.")
    if i == 0 and e > 0:
        avisos.append("Sin materias inscritas no hay evaluaciones presentadas: en los datos nunca ocurre.")
    if i > 0 and s == i and a > 0:
        avisos.append("Si todas las materias inscritas están sin evaluación no puede haber materias aprobadas: en los datos nunca ocurre.")
    if nota > 0 and a == 0:
        avisos.append(f"Una nota promedio de {coma(nota)} sin ninguna materia aprobada: en los datos, sin aprobadas la nota siempre es 0.")
    if nota == 0 and a > 0:
        avisos.append("Con materias aprobadas la nota promedio nunca es 0 en los datos.")
    if 0 < nota < NOTA_MINIMA_CON_APROBADAS and a > 0:
        avisos.append(f"Con materias aprobadas, la nota promedio más baja que aparece en los datos es {coma(NOTA_MINIMA_CON_APROBADAS)}.")
    return avisos


# ---------------------------------------------------------------------------------------------- rutas
@app.post("/api/evaluar", response_model=Evaluacion, summary="¿Merece este estudiante una alerta de apoyo?")
def evaluar(p: Perfil):
    for campo, tabla, que in [(p.carrera, O.CARRERA, "carrera"), (p.forma_ingreso, O.FORMA_DE_INGRESO, "forma_ingreso"),
                              (p.estudios_previos, O.ESTUDIOS_PREVIOS, "estudios_previos")]:
        if campo not in tabla:
            raise HTTPException(status_code=422, detail=f"Código de {que} desconocido: {campo}. Los válidos están en GET /api/opciones")
    m = estado["modelos"][p.momento]
    datos = {A_COLUMNA[k]: v for k, v in p.model_dump().items() if k in A_COLUMNA and v is not None}
    datos["Daytime/evening attendance"] = 0 if p.carrera in NOCTURNAS else 1
    fila = pd.DataFrame([{c: float(datos[c]) for c in m["columnas"]}])
    puntaje = float(m["pipe"].predict_proba(fila)[0, 1])
    alerta = puntaje >= m["umbral"]

    fuera = perfil_raro(p) + (perfil_incoherente(p) if p.momento == "primer_semestre" else [])
    avisos = []
    if not (95 <= p.nota_admision <= 190) or not (95 <= p.nota_estudios_previos <= 190):
        avisos.append("Una de las notas está fuera del rango de los datos (95 a 190): el modelo no vio casos así.")
    if not (17 <= p.edad <= 70):
        avisos.append("La edad está fuera del rango de los datos (17 a 70 años).")
    regla = None
    r = estado["resumen"]
    if p.momento == "primer_semestre":
        if p.sem1_inscritas == 0:
            avisos.append(f"Sin materias inscritas en el primer semestre (en los datos, {SIN_MATERIAS_INSCRITAS} de 3.630 estudiantes): cualquier lectura es poco fiable.")
        if p.sem1_aprobadas == 0:
            avisos.append("Con 0 materias aprobadas, en la prueba desertaron 122 de 142 estudiantes: para muchos la alerta llega tarde.")
        corte = r["reglas_b"][1]                                  # «aprobó menos de la mitad de las materias inscritas»
        regla = ReglaSimple(regla=corte["regla"], alerta=p.sem1_aprobadas < p.sem1_inscritas / 2, valor=valor(corte))
    avisos.append("Ejemplo educativo con datos de Portugal: no sirve para decidir sobre una persona. No se guarda nada de lo que escribe.")
    return Evaluacion(momento=p.momento, alerta=alerta, puntaje=round(puntaje, 4), corte=m["umbral"], valor=valor(r["modelos"][MODELOS[p.momento][0]]),
                      regla_simple=regla, fuera_de_los_datos=fuera, avisos=avisos)


@app.get("/api/opciones", summary="Listas para el formulario")
def opciones():
    def lista(tabla):
        return [{"codigo": k, "nombre": v} for k, v in sorted(tabla.items(), key=lambda kv: kv[1])]
    return {"carreras": lista(O.CARRERA), "formas_ingreso": lista(O.FORMA_DE_INGRESO), "estudios_previos": lista(O.ESTUDIOS_PREVIOS),
            "rangos": {"orden_preferencia": [0, 9], "nota_estudios_previos": [95, 190], "nota_admision": [95, 190], "edad": [17, 70],
                       "sem1_unidades": [0, 26], "sem1_nota": [0, 18.9]},
            "campos_primer_semestre": CAMPOS_B, "nocturnas": sorted(NOCTURNAS)}


@app.get("/api/modelo", summary="Qué tan confiable es")
def modelo():
    r = estado["resumen"]
    audit = {clave: {col: filas for col, filas in cols.items() if len(filas) >= 2} for clave, cols in r["auditoria"].items()}
    return {"modelos": {"matricula": r["modelos"]["a"], "primer_semestre": r["modelos"]["b"]}, "reglas_simples_primer_semestre": r["reglas_b"],
            "auditoria": {"matricula": audit["a"], "primer_semestre": audit["b"]}, "limites": LIMITES, "fuente": FUENTE, "generado": r["generado"]}


@app.get("/api/prueba", summary="Los estudiantes de la prueba: qué pasó y qué puntaje dio cada modelo")
def prueba():
    """Un estudiante por posición, sin nombres ni datos personales. El puntaje NO es un porcentaje de riesgo: solo ordena a los
    estudiantes; la alerta es puntaje >= umbral."""
    return estado["prueba"]


@app.get("/api/salud", summary="¿Está vivo?")
def salud():
    return {"estado": "ok", "modelos": sorted(estado["modelos"])}


WEB = RAIZ / "web"
if WEB.exists():                                              # la página (cuando exista) en la raíz; va al final para no tapar /api
    app.mount("/", StaticFiles(directory=WEB, html=True), name="web")
