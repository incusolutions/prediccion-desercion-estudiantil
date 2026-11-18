// La página del proyecto. Las cifras se leen de la API (api/..., relativa a esta página): no hay números del modelo escritos a mano.
"use strict";

const API = "api";
const $ = (id) => document.getElementById(id);
const numero = (v, decimales = 0) => v.toLocaleString("es-CO", { maximumFractionDigits: decimales, minimumFractionDigits: decimales });
const COLUMNAS = 33;                                      // 33 × 22 = 726: un punto por cada estudiante de la prueba

async function leer(ruta) {
  const r = await fetch(`${API}/${ruta}`);
  if (!r.ok) throw new Error(`${ruta}: ${r.status}`);
  return r.json();
}

// Portada: la cuadrícula. Cada punto es un estudiante de la prueba; los que de verdad desertaron se encienden en coral.
function portada(prueba) {
  const raiz = $("cuadricula"), n = prueba.real.length;
  raiz.style.gridTemplateColumns = `repeat(${COLUMNAS}, minmax(0, 1fr))`;
  let orden = 0;
  const marcas = document.createDocumentFragment();
  prueba.real.forEach((real, i) => {
    const p = document.createElement("i");
    p.className = "p" + (real ? " desercion" : "");
    p.style.setProperty("--col", i % COLUMNAS);
    p.style.setProperty("--fila", Math.floor(i / COLUMNAS));
    if (real) p.style.setProperty("--orden", orden++);
    marcas.appendChild(p);
  });
  raiz.replaceChildren(marcas);
  const desertaron = orden;
  $("leyenda").innerHTML =
    `<li class="coral"><i></i><span>Desertaron <b>${numero(desertaron)}</b></span></li>` +
    `<li><i></i><span>Se graduaron <b>${numero(n - desertaron)}</b></span></li>` +
    `<li><span>Estudiantes de la prueba: los que el modelo nunca vio.</span></li>`;
}

// «Antes y después»: un interruptor de dos momentos. Cada uno trae sus cifras de la prueba (api/modelo): al cambiar, los 100 puntos
// («de cada 100 alertas») cambian de color en ola y los números se cuentan hasta su nuevo valor.
function antesDespues(m) {
  const A = m.modelos.matricula, B = m.modelos.primer_semestre, interruptor = $("interruptor");
  const pct = (x) => Math.round(x.precision * 100);
  const sinMaterias = (m.reglas_simples_primer_semestre || []).find((r) => /0 materias/.test(r.regla));

  $("ad-texto").textContent = `Al matricularse el modelo ya puede avisar, pero se equivoca más: de cada 100 alertas, ${pct(A)} eran estudiantes que de verdad iban a desertar. ` +
    `Con las notas del primer semestre sube a ${pct(B)}, y las falsas alarmas bajan de ${numero(A.falsas_alarmas)} a ${numero(B.falsas_alarmas)}.`;
  $("ad-nota").textContent = `Medido con ${numero(A.prueba.estudiantes)} estudiantes que el modelo nunca vio (${numero(A.prueba.desertores)} desertaron).` +
    (sinMaterias ? ` ${numero(sinMaterias.detecta)} de ellos no habían aprobado ninguna materia al cerrar el semestre: para esos casos la alerta puede llegar tarde.` : "");

  const cien = $("cien");
  cien.replaceChildren(...Array.from({ length: 100 }, (_, i) => Object.assign(document.createElement("i"), { style: `--i:${i}` })));
  const puntos = [...cien.children];

  const contar = (el, hasta, ms = 700) => {
    const desde = parseFloat(el.dataset.v || "0"); el.dataset.v = hasta;
    if (matchMedia("(prefers-reduced-motion: reduce)").matches) { el.textContent = numero(hasta); return; }
    const t0 = performance.now();
    (function paso(t) { const k = Math.min(1, (t - t0) / ms), e = 1 - Math.pow(1 - k, 3); el.textContent = numero(Math.round(desde + (hasta - desde) * e)); if (k < 1) requestAnimationFrame(paso); })(t0);
  };
  function poner(momento) {
    const x = momento === "matricula" ? A : B;
    interruptor.dataset.momento = momento;
    interruptor.querySelectorAll("button").forEach((b) => b.setAttribute("aria-checked", String(b.dataset.momento === momento)));
    const aciertos = pct(x);
    puntos.forEach((p, i) => p.classList.toggle("si", i < aciertos));
    contar($("ad-acierto"), aciertos); contar($("ad-falsas"), x.falsas_alarmas); contar($("ad-detectados"), x.detecta);
    $("ad-de").textContent = `de ${numero(x.prueba.desertores)}`;
  }
  interruptor.addEventListener("click", (e) => { const b = e.target.closest("button"); if (b) poner(b.dataset.momento); });
  interruptor.addEventListener("keydown", (e) => {
    if (e.key !== "ArrowLeft" && e.key !== "ArrowRight") return;
    e.preventDefault();
    const nuevo = e.key === "ArrowLeft" ? "matricula" : "primer_semestre";
    poner(nuevo); interruptor.querySelector(`button[data-momento="${nuevo}"]`).focus();
  });
  poner("matricula");
}

// El escenario: una sola pantalla fija con varias diapositivas. Un empujón del scroll, una flecha, un deslizamiento o un
// punto cambian de diapositiva: la actual se va y la otra llega en el mismo lugar. (En pantallas pequeñas el CSS las deja una
// debajo de otra, con scroll normal.)
function escenario() {
  const diapositivas = [...document.querySelectorAll(".diapositiva")];
  if (diapositivas.length < 2) return;
  const grande = matchMedia("(min-width: 861px) and (min-height: 600px)");
  let actual = 0, ocupado = false;

  const puntos = document.createElement("nav");
  puntos.className = "puntos"; puntos.setAttribute("aria-label", "Pantallas");
  diapositivas.forEach((d, i) => {
    const b = document.createElement("button");
    b.type = "button"; b.setAttribute("aria-label", `Ir a la pantalla ${i + 1}`);
    b.addEventListener("click", () => ir(i));
    puntos.appendChild(b);
  });
  document.body.appendChild(puntos);

  function mostrar(n) {
    actual = n;
    diapositivas.forEach((d, i) => { d.dataset.estado = i < n ? "antes" : i > n ? "despues" : "activa"; });
    [...puntos.children].forEach((b, i) => b.setAttribute("aria-current", String(i === n)));
  }
  function ir(n) {
    if (!grande.matches || ocupado || n < 0 || n >= diapositivas.length || n === actual) return;
    mostrar(n);
    ocupado = true;
    setTimeout(() => { ocupado = false; }, 1300);              // mientras anima se ignoran los empujones que sobran
  }

  addEventListener("wheel", (e) => {
    if (!grande.matches || e.ctrlKey) return;
    e.preventDefault();
    if (Math.abs(e.deltaY) >= 4) ir(actual + (e.deltaY > 0 ? 1 : -1));
  }, { passive: false });

  addEventListener("keydown", (e) => {
    if (!grande.matches || e.altKey || e.ctrlKey || e.metaKey || /input|select|textarea/i.test(e.target.tagName)) return;
    if (e.key === " " && e.target.tagName === "BUTTON") return;      // con el foco en un botón, la barra espaciadora lo pulsa (no cambia de diapositiva)
    const abajo = ["ArrowDown", "PageDown"].includes(e.key) || (e.key === " " && !e.shiftKey);
    const arriba = ["ArrowUp", "PageUp"].includes(e.key) || (e.key === " " && e.shiftKey);
    if (!abajo && !arriba) return;
    e.preventDefault();
    ir(actual + (abajo ? 1 : -1));
  });

  let toqueY = null;
  addEventListener("touchstart", (e) => { toqueY = e.touches[0].clientY; }, { passive: true });
  addEventListener("touchend", (e) => {
    if (toqueY === null) return;
    const dy = toqueY - e.changedTouches[0].clientY; toqueY = null;
    if (Math.abs(dy) > 50) ir(actual + (dy > 0 ? 1 : -1));
  }, { passive: true });

  const inicial = diapositivas.findIndex((d) => "#" + d.id === location.hash);
  mostrar(grande.matches && inicial > 0 ? inicial : 0);
}

async function iniciar() {
  try {
    portada(await leer("prueba"));
  } catch (e) {
    $("cuadricula").replaceWith(Object.assign(document.createElement("p"), { className: "error-datos", textContent: "No se pudieron cargar los datos de la prueba. Recargue la página en un momento." }));
    $("leyenda").remove();
  }
  try {
    antesDespues(await leer("modelo"));
  } catch (e) {
    $("ad-texto").textContent = "No se pudieron cargar las cifras del modelo. Recargue la página en un momento.";
  }
}

document.addEventListener("DOMContentLoaded", () => { escenario(); iniciar(); });
