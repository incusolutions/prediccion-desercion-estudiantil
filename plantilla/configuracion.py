"""El CONFIG: qué opciones existen y cuál es su valor por defecto."""
import importlib.util

# Todo lo que NO está aquí ni en OBLIGATORIAS es un error de escritura y se avisa (mejor que ignorarlo en silencio).
DEFECTOS = {
    # datos
    "leer": {}, "muestra": None, "quitar_duplicados": False, "derivar": None,
    "excluir": [], "numericas": None, "categoricas": None,
    "ordinales": {}, "logaritmo": [], "fechas": [], "positivo": None,
    # reparto y validación
    "reparto": "aleatorio", "grupo": None, "fecha": None, "prueba": 0.25, "semilla": 42, "pliegues": 5,
    # preprocesamiento y modelos
    "imputacion": "mediana", "indicador_faltantes": False, "escalar": True, "min_frecuencia": None,
    "modelos": None, "candidatos": None, "balancear": False, "objetivo_log": False, "calibrar": None,
    "ajustar": None, "metrica": None, "rapido": False, "n_jobs": 1,   # n_jobs: -1 = usar todos los núcleos
    # decisión y resultados
    "costos": {"fn": 4, "fp": 1}, "intervalo": False, "auditar": [], "importancia": False, "estricto": False,
    "salida": None,
}
OBLIGATORIAS = ("cargar", "objetivo", "tipo")


def completar(config):
    """Mezcla el CONFIG con los valores por defecto y comprueba lo imprescindible."""
    for clave in OBLIGATORIAS:
        if clave not in config:
            raise ValueError(f"Falta '{clave}' en el CONFIG")
    desconocidas = [k for k in config if k not in DEFECTOS and k not in OBLIGATORIAS and k != "nombre"]
    if desconocidas:
        raise ValueError(f"Opciones desconocidas en el CONFIG: {desconocidas}. Válidas: {sorted({*DEFECTOS, *OBLIGATORIAS, 'nombre'})}")
    c = {**DEFECTOS, **config}
    if c["tipo"] not in ("clasificacion", "regresion"):
        raise ValueError("'tipo' debe ser 'clasificacion' o 'regresion'")
    if c["reparto"] not in ("aleatorio", "grupos", "tiempo"):
        raise ValueError("'reparto' debe ser 'aleatorio', 'grupos' o 'tiempo'")
    if c["reparto"] == "grupos" and not c["grupo"]:
        raise ValueError("Con reparto 'grupos' hace falta 'grupo': una columna o una lista de columnas")
    if c["reparto"] == "tiempo" and not c["fecha"]:
        raise ValueError("Con reparto 'tiempo' hace falta 'fecha': la columna que ordena los datos")
    if c["imputacion"] not in ("mediana", "media"):
        raise ValueError("'imputacion' debe ser 'mediana' o 'media'")
    if c["calibrar"] not in (None, "sigmoid", "isotonic"):
        raise ValueError("'calibrar' debe ser None, 'sigmoid' o 'isotonic'")
    c["nombre"] = config.get("nombre", c["objetivo"])
    if c["rapido"]:
        c["pliegues"] = min(c["pliegues"], 3)
    return c


def cargar_config(ruta):
    """Lee un archivo de configuración (un .py que define CONFIG)."""
    spec = importlib.util.spec_from_file_location("config_usuario", ruta)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return completar(modulo.CONFIG)
