// La app: el formulario arma un perfil, la API (../api/evaluar) responde, y el resultado se actualiza solo mientras se mueven los controles.
// No se guarda nada: el perfil solo viaja a la API para calcular la respuesta.
"use strict";

const API = "../api";
const $ = (id) => document.getElementById(id);
const numero = (v, d = 0) => v.toLocaleString("es-CO", { maximumFractionDigits: d, minimumFractionDigits: d });
const app = $("app"), formulario = $("formulario");

// Perfiles de ejemplo (para no empezar de cero). Los dos primeros se probaron contra la API; el tercero es el contraste.
const EJEMPLOS = [
  { nombre: "Enfermería, buen primer semestre", v: { momento: "primer_semestre", carrera: 9500, forma_ingreso: 1, estudios_previos: 1, nota_estudios_previos: 130, nota_admision: 125, edad: 19,
      orden_preferencia: 1, beca: false, deudor: false, matricula_al_dia: true, sem1_inscritas: 6, sem1_aprobadas: 6, sem1_convalidadas: 0, sem1_evaluaciones: 6, sem1_nota: 14, sem1_sin_evaluacion: 0 } },
  { nombre: "Primer semestre con dificultades", v: { momento: "primer_semestre", carrera: 9500, forma_ingreso: 1, estudios_previos: 1, nota_estudios_previos: 130, nota_admision: 125, edad: 19,
      orden_preferencia: 1, beca: false, deudor: true, matricula_al_dia: false, sem1_inscritas: 6, sem1_aprobadas: 1, sem1_convalidadas: 0, sem1_evaluaciones: 8, sem1_nota: 10, sem1_sin_evaluacion: 2 } },
  { nombre: "Gestión nocturna, 35 años", v: { momento: "matricula", carrera: 9991, forma_ingreso: 39, estudios_previos: 1, nota_estudios_previos: 120, nota_admision: 120, edad: 35, orden_preferencia: 1 } },
];
const POR_DEFECTO = { carrera: 9500, forma_ingreso: 1, estudios_previos: 1, nota_estudios_previos: 130, nota_admision: 125, edad: 19, orden_preferencia: 1, beca: false, deudor: false, matricula_al_dia: true,
  sem1_inscritas: 6, sem1_aprobadas: 5, sem1_convalidadas: 0, sem1_evaluaciones: 6, sem1_nota: 13, sem1_sin_evaluacion: 0 };
const NUMEROS = ["carrera", "forma_ingreso", "estudios_previos", "nota_estudios_previos", "nota_admision", "edad", "orden_preferencia", "sem1_inscritas", "sem1_aprobadas",
  "sem1_convalidadas", "sem1_evaluaciones", "sem1_nota", "sem1_sin_evaluacion"];
const BOOLEANOS = ["beca", "deudor", "matricula_al_dia"];
let momento = "matricula", turno = 0, espera = null, PRUEBA = null, dibujado = null;
const BARRAS = 32;

// El medidor: las barras son cuántos estudiantes de la prueba tienen cada puntaje (las coral, los que pasan el corte);
// el punto es este perfil. Se mueve de forma continua con cada control.
function dibujarBarras(mom) {
  const pt = mom === "matricula" ? PRUEBA.a : PRUEBA.b, corte = mom === "matricula" ? PRUEBA.umbral_a : PRUEBA.umbral_b;
  const cuentas = Array(BARRAS).fill(0);
  for (const v of pt) cuentas[Math.min(BARRAS - 1, Math.floor(v * BARRAS))]++;
  const max = Math.max(...cuentas);
  $("m-barras").replaceChildren(...cuentas.map((c, i) => {
    const b = document.createElement("i");
    b.style.height = `${Math.max(4, Math.sqrt(c / max) * 100)}%`;
    if ((i + 0.5) / BARRAS >= corte) b.className = "alta";
    return b;
  }));
}
function medidor(d) {
  $("medidor").hidden = false;
  $("m-puntaje").textContent = numero(d.puntaje, 2);
  $("m-perfil").style.left = `${d.puntaje * 100}%`;
  $("m-corte").style.left = `${d.corte * 100}%`;
  $("m-corte-t").textContent = `corte ${numero(d.corte, 2)}`;
  if (!PRUEBA) { $("m-texto").textContent = ""; return; }
  if (dibujado !== d.momento) { dibujarBarras(d.momento); dibujado = d.momento; }
  const pt = d.momento === "matricula" ? PRUEBA.a : PRUEBA.b, pct = Math.round(100 * pt.filter((v) => v < d.puntaje).length / pt.length);
  $("m-texto").textContent = `Más alto que el ${pct} % de los ${numero(pt.length)} estudiantes de la prueba. No es un porcentaje de riesgo: solo dice en qué lugar de la fila queda.`;
}

function poner(valores) {
  for (const k of [...NUMEROS, ...BOOLEANOS]) {
    if (!(k in valores)) continue;
    const el = formulario.elements[k];
    if (BOOLEANOS.includes(k)) el.checked = !!valores[k]; else el.value = valores[k];
  }
  ajustarLimites(); mostrarValores();
}
function leerPerfil() {
  const p = { momento };
  for (const k of NUMEROS.slice(0, 7)) p[k] = Number(formulario.elements[k].value);
  if (momento === "primer_semestre") {
    for (const k of BOOLEANOS) p[k] = formulario.elements[k].checked;
    for (const k of NUMEROS.slice(7)) p[k] = Number(formulario.elements[k].value);
  }
  return p;
}
function mostrarValores() {
  formulario.querySelectorAll("output").forEach((o) => { const c = formulario.elements[o.getAttribute("for")]; if (c) o.textContent = numero(Number(c.value), c.step && c.step.includes(".") ? 1 : 0); });
}
// Nunca más materias aprobadas que inscritas (la API lo rechaza; así ni se puede escribir).
function ajustarLimites() {
  const ins = formulario.elements.sem1_inscritas, apr = formulario.elements.sem1_aprobadas;
  apr.max = ins.value; if (Number(apr.value) > Number(ins.value)) apr.value = ins.value;
}

function pantalla(estado, titulo, sub) {
  $("semaforo").dataset.estado = estado; $("r-titulo").textContent = titulo; $("r-sub").textContent = sub;
}
async function evaluar() {
  const yo = ++turno;
  let r, datos;
  try {
    r = await fetch(`${API}/evaluar`, { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(leerPerfil()) });
    datos = await r.json();
  } catch (e) {
    if (yo !== turno) return;
    pantalla("error", "Sin conexión", "No se pudo hablar con el servidor. Inténtelo de nuevo en un momento.");
    $("r-valor").hidden = true; $("regla").hidden = true; $("medidor").hidden = true; $("avisos").replaceChildren();
    return;
  }
  if (yo !== turno) return;                                       // llegó tarde: ya hay una consulta más nueva
  if (!r.ok) {
    pantalla("error", "Revise el perfil", typeof datos.detail === "string" ? datos.detail : (datos.detail && datos.detail.mensaje) || "Hay datos que el modelo no puede usar.");
    $("r-valor").hidden = true; $("regla").hidden = true; $("medidor").hidden = true; $("avisos").replaceChildren();
    return;
  }
  pantalla(datos.alerta ? "alerta" : "sin", datos.alerta ? "Alerta" : "Sin alerta",
    datos.alerta ? "El modelo recomienda ofrecer apoyo a este estudiante. No dice que vaya a desertar." : "El modelo no recomienda una alerta para este perfil. Tampoco garantiza que se quede.");
  medidor(datos);
  $("r-valor").hidden = false;
  $("r-acierto").textContent = numero(datos.valor.de_cada_100_alertas_acertadas);
  $("r-detecta").textContent = numero(datos.valor.de_cada_100_desertores_detectados);

  const regla = datos.regla_simple;
  $("regla").hidden = !regla;
  if (regla) {
    const igual = regla.alerta === datos.alerta;
    $("regla-t").innerHTML = "";
    $("regla-t").append(`Una regla simple («${regla.regla.toLowerCase()}») dice: ${regla.alerta ? "alerta" : "sin alerta"}. `);
    const aviso = Object.assign(document.createElement("span"), { className: igual ? "" : "nocoincide", textContent: igual ? "Coincide con el modelo." : "No coincide con el modelo." });
    $("regla-t").append(aviso);
    $("regla-d").textContent = "La regla mira solo una cosa; el modelo, todas las del perfil.";
    $("regla-v").textContent = `Esa regla acierta en ${numero(regla.valor.de_cada_100_alertas_acertadas)} de cada 100 alertas, pero solo avisa a ${numero(regla.valor.de_cada_100_desertores_detectados)} de cada 100 desertores.`;
  }
  $("avisos").replaceChildren(...datos.avisos.map((t, i) => Object.assign(document.createElement("li"), { textContent: t, className: i === datos.avisos.length - 1 ? "aviso-fuerte" : "" })));
}
const pedir = () => { clearTimeout(espera); espera = setTimeout(evaluar, 180); };

// Lo que de verdad mueve a cada modelo (importancia de variables medida al entrenar): sin esto parece que las notas «no hacen nada».
const PISTAS = {
  matricula: "Al matricularse el modelo mira sobre todo la carrera y la edad; las notas pesan poco, y por eso al moverlas casi no cambia el resultado.",
  primer_semestre: "Tras el primer semestre pesa sobre todo cuántas materias aprobó; el resto del perfil cambia poco el resultado.",
};
function cambiarMomento(nuevo) {
  momento = nuevo; app.dataset.momento = nuevo; $("pista").textContent = PISTAS[nuevo];
  const sw = $("interruptor"); sw.dataset.momento = nuevo;
  sw.querySelectorAll("button").forEach((b) => b.setAttribute("aria-checked", String(b.dataset.momento === nuevo)));
  pedir();
}

async function iniciar() {
  let op;
  try { op = await (await fetch(`${API}/opciones`)).json(); }
  catch (e) { pantalla("error", "Sin conexión", "No se pudo cargar el formulario. Recargue la página en un momento."); return; }
  const llenar = (id, lista) => $(id).replaceChildren(...lista.map((o) => Object.assign(document.createElement("option"), { value: o.codigo, textContent: o.nombre })));
  try { PRUEBA = await (await fetch(`${API}/prueba`)).json(); } catch (e) { PRUEBA = null; }     // sin esto el medidor no dibuja las barras, pero la app sigue
  llenar("carrera", op.carreras); llenar("forma_ingreso", op.formas_ingreso); llenar("estudios_previos", op.estudios_previos);

  $("ejemplos").append(...EJEMPLOS.map((e) => Object.assign(document.createElement("button"), {
    type: "button", textContent: e.nombre, onclick: () => { poner({ ...POR_DEFECTO, ...e.v }); cambiarMomento(e.v.momento); },
  })));

  formulario.addEventListener("input", (e) => { if (e.target.id === "sem1_inscritas") ajustarLimites(); mostrarValores(); pedir(); });
  formulario.addEventListener("submit", (e) => e.preventDefault());
  const sw = $("interruptor");
  sw.addEventListener("click", (e) => { const b = e.target.closest("button"); if (b) cambiarMomento(b.dataset.momento); });
  sw.addEventListener("keydown", (e) => {
    if (e.key !== "ArrowLeft" && e.key !== "ArrowRight") return;
    e.preventDefault();
    const nuevo = e.key === "ArrowLeft" ? "matricula" : "primer_semestre";
    cambiarMomento(nuevo); sw.querySelector(`button[data-momento="${nuevo}"]`).focus();
  });

  poner(POR_DEFECTO);
  $("pista").textContent = PISTAS[momento];
  evaluar();
}
document.addEventListener("DOMContentLoaded", iniciar);
