# Imagen de la API + página web de «Alerta temprana de deserción estudiantil».
# Los dos modelos (modelos/desercion_a_sin_beca y modelos/desercion_b) van DENTRO de la imagen: cada etiqueta lleva sus modelos exactos
# y volver atrás es arrancar la etiqueta anterior. Los modelos no están en git: se construye desde donde se entrenaron.

# 1) Base: Linux con Python 3.13, versión liviana
FROM python:3.13-slim

# Salidas de Python sin búfer (los registros salen al instante) y sin archivos .pyc.
# Un solo hilo de cálculo: el servidor tiene 1 CPU y poca memoria.
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    OMP_NUM_THREADS=1 \
    OPENBLAS_NUM_THREADS=1

WORKDIR /app

# 2) Librerías: primero solo la lista, así esta capa se reutiliza mientras no cambie
COPY requirements-api.txt .
RUN pip install --no-cache-dir -r requirements-api.txt

# 3) Código y página (cambian con frecuencia, por eso van después).
# plantilla/ hace falta para ABRIR los modelos: el .joblib guarda una referencia a plantilla.datos.preparar.
COPY api ./api
COPY web ./web
COPY plantilla ./plantilla
COPY opciones.py .

# 4) Los modelos vigentes, por nombre (el .dockerignore deja afuera el modelo con beca, que no se usa, y los datos)
COPY modelos/desercion_a_sin_beca ./modelos/desercion_a_sin_beca
COPY modelos/desercion_b ./modelos/desercion_b
COPY modelos/resumen.json modelos/puntajes_prueba.json ./modelos/

# Usuario sin privilegios: el proceso no corre como root
RUN useradd --system --no-create-home --uid 10001 app
USER app

EXPOSE 8000

# Cada 30 s Docker llama a /api/salud; responde cuando los dos modelos ya cargaron
HEALTHCHECK --interval=30s --timeout=5s --start-period=40s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/salud', timeout=4)" || exit 1

# 0.0.0.0: escucha en todas las interfaces DEL CONTENEDOR (el puerto lo publica docker run -p).
# --root-path /desercion: la API sabe que nginx la publica bajo /desercion/ (para /api/docs).
# Un solo proceso, sin --workers: cada uno cargaría su propia copia de los modelos en memoria.
CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000", "--root-path", "/desercion"]
