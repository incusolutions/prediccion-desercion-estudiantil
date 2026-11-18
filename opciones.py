"""Nombres en español de los códigos del CSV (UCI 697), para el formulario y la API.

Fuente: Apéndice A (tablas A3, A4 y A5) de Realinho, Machado, Baptista y Martins (2022),
«Predicting Student Dropout and Academic Success», Data 7(11):146. https://doi.org/10.3390/data7110146

OJO: el artículo numera 1, 2, 3… pero el CSV trae los códigos originales de la universidad.
Se emparejaron por ORDEN (el menor código con la primera fila de la tabla). Eso es una inferencia, no un diccionario oficial:
- CARRERA y FORMA_DE_INGRESO: respaldadas por el propio archivo (las dos carreras nocturnas, 8014 y 9991, son las únicas con
  asistencia diurna 0; el código 39 «mayores de 23» tiene edad mínima 24; los códigos 15 y 57 son 90 % y 100 % internacionales).
- ESTUDIOS_PREVIOS: mismo emparejamiento por orden, SIN prueba propia. Menos seguro.
Las traducciones al español son mías. Es una universidad de Portugal: las categorías son las suyas.
"""

CARRERA = {
    33: "Tecnologías de producción de biocombustibles",
    171: "Diseño de animación y multimedia",
    8014: "Servicio social (nocturno)",
    9003: "Agronomía",
    9070: "Diseño de comunicación",
    9085: "Enfermería veterinaria",
    9119: "Ingeniería informática",
    9130: "Equinicultura",
    9147: "Gestión",
    9238: "Servicio social",
    9254: "Turismo",
    9500: "Enfermería",
    9556: "Higiene oral",
    9670: "Gestión de publicidad y mercadeo",
    9773: "Periodismo y comunicación",
    9853: "Educación básica",
    9991: "Gestión (nocturno)",
}

FORMA_DE_INGRESO = {
    1: "1.ª fase, contingente general",
    2: "Ordenanza n.º 612/93",
    5: "1.ª fase, contingente especial (Azores)",
    7: "Titulares de otros cursos superiores",
    10: "Ordenanza n.º 854-B/99",
    15: "Estudiante internacional (pregrado)",
    16: "1.ª fase, contingente especial (Madeira)",
    17: "2.ª fase, contingente general",
    18: "3.ª fase, contingente general",
    26: "Ordenanza n.º 533-A/99, art. b2 (plan diferente)",
    27: "Ordenanza n.º 533-A/99, art. b3 (otra institución)",
    39: "Mayores de 23 años",
    42: "Transferencia",
    43: "Cambio de carrera",
    44: "Diploma de especialización tecnológica",
    51: "Cambio de institución o carrera",
    53: "Diploma de ciclo corto",
    57: "Cambio de institución o carrera (internacional)",
}

ESTUDIOS_PREVIOS = {
    1: "Secundaria completa",
    2: "Educación superior: pregrado (licenciatura)",
    3: "Educación superior: grado",
    4: "Educación superior: maestría",
    5: "Educación superior: doctorado",
    6: "Frecuencia de educación superior",
    9: "12.º año sin completar",
    10: "11.º año sin completar",
    12: "Otro: 11.º año",
    14: "10.º año",
    15: "10.º año sin completar",
    19: "Educación básica, 3.er ciclo, o equivalente",
    38: "Educación básica, 2.º ciclo, o equivalente",
    39: "Curso de especialización tecnológica",
    40: "Educación superior: grado (1.er ciclo)",
    42: "Curso técnico superior profesional",
    43: "Educación superior: maestría (2.º ciclo)",
}
