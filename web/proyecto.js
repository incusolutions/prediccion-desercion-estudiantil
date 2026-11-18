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
  conectarInterruptor(interruptor, poner);
  poner("matricula");
}

// «Contra una regla»: el costo de no avisar a nadie, de tres reglas simples y del modelo (tras el primer semestre), con cada barra partida
// en lo que cuestan los desertores que se escapan (3 cada uno) y las falsas alarmas (1 cada una). Todo sale de api/modelo.
function reglas(m) {
  const B = m.modelos.primer_semestre, rs = m.reglas_simples_primer_semestre || [], total = B.prueba.desertores, maximo = 3 * total;
  const fila = (nombre, escapan, falsas, detecta, esModelo) => ({ nombre, escapan, falsas, detecta, costo: 3 * escapan + falsas, esModelo });
  const filas = [fila("Sin modelo: no avisar a nadie", total, 0, 0, false),
    ...rs.map((r) => fila(r.regla.replace(/\s*\(.*\)\s*$/, ""), r.se_escapan, r.falsas_alarmas, r.detecta, false)),
    fila("Este modelo", B.se_escapan, B.falsas_alarmas, B.detecta, true)].sort((a, b) => b.costo - a.costo);

  $("costos").replaceChildren(...filas.map((f, n) => {
    const li = document.createElement("li");
    if (f.esModelo) li.className = "modelo";
    li.style.setProperty("--n", n);
    const detalle = f.detecta ? `Avisa a ${numero(f.detecta)} de ${numero(total)} desertores y se escapan ${numero(f.escapan)} · ${numero(f.falsas)} falsas alarmas`
                              : `No avisa a ninguno: se escapan los ${numero(total)}`;
    li.innerHTML = `<div class="cab"><span class="nombre"></span><b class="costo">${numero(f.costo)}</b></div>` +
      `<div class="pista"><i class="seg esc" style="--w:${(3 * f.escapan / maximo * 100).toFixed(2)}%"></i><i class="seg fal" style="--w:${(f.falsas / maximo * 100).toFixed(2)}%"></i></div>` +
      `<p class="det">${detalle}</p>`;
    li.querySelector(".nombre").textContent = f.nombre;
    return li;
  }));

  const mitad = rs.find((r) => /mitad/.test(r.regla)), mejor = rs.reduce((a, b) => (b.costo < a.costo ? b : a), rs[0]);
  $("r-texto").textContent = (mitad && mejor)
    ? `Una regla simple ya hace mucho: «aprobó menos de la mitad de las materias» acierta en ${Math.round(mitad.precision * 100)} de cada 100 alertas, pero deja pasar a ${numero(mitad.se_escapan)} desertores. ` +
      `La mejor regla cuesta ${numero(mejor.costo)}; el modelo, ${numero(B.costo)}.`
    : "";
  $("r-nota").textContent = `Los mismos ${numero(B.prueba.estudiantes)} estudiantes de la prueba para todos. El corte de la última regla se eligió con los datos de entrenamiento. ` +
    `El costo es 3 por cada desertor que se escapa más 1 por cada falsa alarma: un supuesto, no un dato.`;
}

// «Lo que no sabe»: ¿el modelo avisa por igual a todos los grupos? (solo los de 50 o más estudiantes de la prueba), los límites y la fuente.
function limites(m) {
  const au = m.auditoria, f = m.fuente;
  const GRUPOS = [["Gender", "Género (dos grupos: el archivo no dice cuál es cuál)"], ["Marital status", "Estado civil (solo grupos de 50 o más estudiantes)"]];
  const texto = (tag, clase, t) => Object.assign(document.createElement(tag), { className: clase, textContent: t });

  function pintar(momento) {
    const filas = [];
    for (const [col, titulo] of GRUPOS) {
      const grupos = au[momento][col];
      if (!grupos) continue;
      filas.push(texto("p", "aud-t", titulo));
      for (const g of grupos) {
        const div = document.createElement("div"); div.className = "aud-fila";
        div.innerHTML = `<span class="g"><b></b><small></small></span><div class="pista"><i class="seg"></i></div><b class="v"></b>`;
        div.querySelector(".g b").textContent = `${g.grupo} · ${numero(g.estudiantes)} estudiantes`;
        div.querySelector("small").textContent = `se marcó al ${Math.round(g.marcados * 100)} % · desertó el ${Math.round(g.desertores_reales * 100)} %`;
        div.querySelector(".v").textContent = `${Math.round(g.recall * 100)}`;
        div.querySelector(".seg").style.setProperty("--w", `${Math.round(g.recall * 100)}%`);
        div.title = `De cada 100 desertores de este grupo, el modelo avisó a ${Math.round(g.recall * 100)}`;
        filas.push(div);
      }
    }
    $("aud").replaceChildren(...filas);
    const genero = au[momento].Gender || [], dif = genero.length === 2 ? Math.round(Math.abs(genero[0].recall - genero[1].recall) * 100) : null;
    const todos = GRUPOS.flatMap(([c]) => au[momento][c] || []), chico = todos.reduce((a, g) => (g.estudiantes < a.estudiantes ? g : a), todos[0]);
    $("aud-nota").textContent = (dif !== null ? `Entre los dos grupos de género hay ${dif} puntos de diferencia; con una sola prueba no sé si es real o azar. ` : "") +
      (chico && chico.estudiantes < 100 ? `El grupo «${chico.grupo.toLowerCase()}» tiene solo ${numero(chico.estudiantes)} estudiantes: no alcanza para concluir nada.` : "");
  }
  conectarInterruptor($("l-interruptor"), pintar);
  pintar("matricula");

  // Aquí van los 5 límites principales; la lista completa (todos los de la API) está en api/modelo.
  const mas = document.createElement("li"); mas.className = "mas";
  mas.append(`Son ${m.limites.length} límites en total: `, Object.assign(document.createElement("a"), { href: `${API}/modelo`, textContent: "ver la lista completa" }), ".");
  $("lista-limites").replaceChildren(...m.limites.slice(0, 5).map((l, i) => texto("li", i === 0 ? "importante" : "", l)), mas);
  $("l-fuente").innerHTML = "";
  $("l-fuente").append(`Datos: ${f.nombre}, ${f.licencia}. ${f.articulo.replace(/ https?:\/\/\S+$/, "")} `,
    Object.assign(document.createElement("a"), { href: f.doi, textContent: f.doi.replace("https://doi.org/", "doi:"), target: "_blank", rel: "noopener" }));
  $("c-datos").textContent = f.origen;
}

// El interruptor de dos momentos (lo usan «Antes y después» y «Uno por uno»): con el ratón o con las flechas izquierda y derecha.
function conectarInterruptor(el, alCambiar) {
  const elegir = (momento) => {
    el.dataset.momento = momento;
    el.querySelectorAll("button").forEach((b) => b.setAttribute("aria-checked", String(b.dataset.momento === momento)));
    alCambiar(momento);
  };
  el.addEventListener("click", (e) => { const b = e.target.closest("button"); if (b) elegir(b.dataset.momento); });
  el.addEventListener("keydown", (e) => {
    if (e.key !== "ArrowLeft" && e.key !== "ArrowRight") return;
    e.preventDefault();
    const nuevo = e.key === "ArrowLeft" ? "matricula" : "primer_semestre";
    elegir(nuevo); el.querySelector(`button[data-momento="${nuevo}"]`).focus();
  });
}

// «Uno por uno»: los estudiantes de la prueba, ordenados del puntaje más alto al más bajo. El umbral decide a quién se avisa:
// la frontera avanza por la cuadrícula mientras se mueve el deslizador, y se ven los aciertos y los dos tipos de error.
function unoPorUno(P) {
  const N = P.real.length, grid = $("u-grid"), rango = $("u-umbral");
  const elegido = { matricula: P.umbral_a, primer_semestre: P.umbral_b }, puntaje = { matricula: P.a, primer_semestre: P.b };
  const orden = {};
  for (const k in puntaje) orden[k] = [...Array(N).keys()].sort((i, j) => puntaje[k][j] - puntaje[k][i]);
  const desertores = P.real.reduce((s, v) => s + v, 0), sinModelo = 3 * desertores;
  let momento = "matricula";

  grid.style.gridTemplateColumns = `repeat(${COLUMNAS}, minmax(0, 1fr))`;
  grid.replaceChildren(...Array.from({ length: N }, () => Object.assign(document.createElement("i"), { className: "p" })));
  const puntos = [...grid.children];

  $("u-texto").textContent = `Cada punto es uno de los ${numero(N)} estudiantes de la prueba, del puntaje más alto al más bajo. Mueva el umbral: si se avisa a más estudiantes ` +
    `se atrapan más desertores, pero también se molesta a más estudiantes que no se iban.`;
  $("u-nota").textContent = "El puntaje solo ordena a los estudiantes: no es un porcentaje de riesgo. El costo cuenta 3 por cada desertor que se escapa y 1 por cada falsa alarma; " +
    "ese 3 a 1 es un supuesto, no un dato.";

  function pintar() {
    const u = parseFloat(rango.value), pt = puntaje[momento], ord = orden[momento];
    let aciertos = 0, falsas = 0, escapan = 0;
    for (let k = 0; k < N; k++) {
      const i = ord[k], alerta = pt[i] >= u, real = P.real[i] === 1;
      puntos[k].className = "p" + (real ? " d" : "") + (alerta ? " a" : "");
      if (alerta && real) aciertos++; else if (alerta) falsas++; else if (real) escapan++;
    }
    $("u-valor").textContent = numero(u, 2);
    $("u-avisados").textContent = numero(aciertos + falsas);
    $("u-avisados-d").textContent = `con alerta: ${numero(aciertos)} iban a desertar, ${numero(falsas)} no`;
    $("u-escapan").textContent = numero(escapan);
    $("u-costo").textContent = numero(3 * escapan + falsas);
    $("u-costo-d").textContent = `costo (sin modelo: ${numero(sinModelo)})`;
    const igual = Math.abs(u - elegido[momento]) < 0.005;
    $("u-elegido").disabled = igual;
    $("u-elegido").textContent = igual ? "Este es el umbral elegido por costo" : `Volver al umbral elegido por costo (${numero(elegido[momento], 2)})`;
  }
  conectarInterruptor($("u-interruptor"), (m) => { momento = m; rango.value = elegido[m]; pintar(); });
  rango.addEventListener("input", pintar);
  $("u-elegido").addEventListener("click", () => { rango.value = elegido[momento]; pintar(); });
  rango.value = elegido[momento]; pintar();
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
    const prueba = await leer("prueba");
    portada(prueba);
    unoPorUno(prueba);
  } catch (e) {
    $("cuadricula").replaceWith(Object.assign(document.createElement("p"), { className: "error-datos", textContent: "No se pudieron cargar los datos de la prueba. Recargue la página en un momento." }));
    $("leyenda").remove();
    $("u-texto").textContent = "No se pudieron cargar los datos de la prueba. Recargue la página en un momento.";
  }
  try {
    const modelo = await leer("modelo");
    antesDespues(modelo);
    reglas(modelo);
    limites(modelo);
  } catch (e) {
    $("ad-texto").textContent = "No se pudieron cargar las cifras del modelo. Recargue la página en un momento.";
    $("r-texto").textContent = "No se pudieron cargar las cifras del modelo. Recargue la página en un momento.";
  }
}

document.addEventListener("DOMContentLoaded", () => { escenario(); iniciar(); });
