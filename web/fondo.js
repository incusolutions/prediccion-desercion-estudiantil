// El fondo de todas las páginas: un degradado claro que fluye, dibujado con un shader de WebGL, más un grano fino encima.
// Se pinta a media resolución (el degradado es suave) y se estira. El reloj del movimiento se guarda al salir de la página y
// la siguiente lo retoma, así el fondo no «salta» al pasar de la página a la app. Sin WebGL, o con «reducir movimiento»,
// queda un solo cuadro quieto.
(function () {
  const LLAVE = "fondo-reloj";
  let reloj = 40;                                                   // el 40 da un punto de partida con luz a la vista
  try { const g = parseFloat(sessionStorage.getItem(LLAVE)); if (isFinite(g)) reloj = g; } catch (e) { /* sin almacenamiento */ }
  const inicio = performance.now();
  const ahora = () => reloj + (performance.now() - inicio) / 1000;
  addEventListener("pagehide", () => { try { sessionStorage.setItem(LLAVE, String(ahora())); } catch (e) { /* nada */ } });

  const VS = "attribute vec2 a; void main(){ gl_Position = vec4(a, 0., 1.); }";
  const FS = `precision highp float;
    uniform vec2 r; uniform float t;
    float h(vec2 p){ return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
    float n(vec2 p){ vec2 i = floor(p), f = fract(p); f = f*f*(3.-2.*f);
      return mix(mix(h(i), h(i+vec2(1,0)), f.x), mix(h(i+vec2(0,1)), h(i+vec2(1,1)), f.x), f.y); }
    float fbm(vec2 p){ float v = 0., a = .5; for(int i = 0; i < 4; i++){ v += a*n(p); p = p*2.03 + 7.1; a *= .5; } return v; }
    void main(){
      vec2 uv = gl_FragCoord.xy / r.y;
      float s = t * .045;
      vec2 p = uv * 1.15;
      vec2 q = vec2(fbm(p + vec2(0., s)), fbm(p + vec2(5.2, 1.3) - vec2(s*.8, 0.)));
      float f = fbm(p + 2.2*q + vec2(s*.3, 0.));
      float cresta = 1. - abs(2.*f - 1.);                           // cintas claras donde el ruido cruza el centro
      cresta = pow(smoothstep(.55, 1., cresta), 2.4);
      float sombra = smoothstep(.35, .7, fbm(p*.8 + q*1.5 - s*.2));
      vec3 base = vec3(.914, .922, .890), hondo = vec3(.862, .878, .847), luz = vec3(.985, .985, .965);
      vec3 col = mix(base, hondo, sombra*.55);
      col = mix(col, luz, cresta*.9);
      gl_FragColor = vec4(col, 1.);
    }`;

  function montar() {
    const lienzo = document.createElement("canvas"), grano = document.createElement("div");
    lienzo.id = "fondo"; grano.className = "grano";
    lienzo.setAttribute("aria-hidden", "true"); grano.setAttribute("aria-hidden", "true");
    document.body.prepend(grano); document.body.prepend(lienzo);
    const gl = lienzo.getContext("webgl", { antialias: false, alpha: false });
    if (!gl) { document.body.style.background = "radial-gradient(120% 90% at 85% 90%, #f6f6f1, #e9ebe3 60%)"; return; }
    const compilar = (tipo, src) => { const s = gl.createShader(tipo); gl.shaderSource(s, src); gl.compileShader(s); return s; };
    const prog = gl.createProgram();
    gl.attachShader(prog, compilar(gl.VERTEX_SHADER, VS)); gl.attachShader(prog, compilar(gl.FRAGMENT_SHADER, FS)); gl.linkProgram(prog);
    if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) { console.error("fondo:", gl.getProgramInfoLog(prog)); return; }
    gl.useProgram(prog);
    gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), gl.STATIC_DRAW);
    const a = gl.getAttribLocation(prog, "a"); gl.enableVertexAttribArray(a); gl.vertexAttribPointer(a, 2, gl.FLOAT, false, 0, 0);
    const uR = gl.getUniformLocation(prog, "r"), uT = gl.getUniformLocation(prog, "t");
    const ESCALA = 0.5;
    const medir = () => { lienzo.width = Math.ceil(innerWidth * ESCALA); lienzo.height = Math.ceil(innerHeight * ESCALA); gl.viewport(0, 0, lienzo.width, lienzo.height); };
    const dibujar = () => { gl.uniform2f(uR, lienzo.width, lienzo.height); gl.uniform1f(uT, ahora()); gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4); };
    addEventListener("resize", () => { medir(); dibujar(); });
    medir(); dibujar();
    if (matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    (function paso() { if (!document.hidden) dibujar(); requestAnimationFrame(paso); })();
  }
  if (document.body) montar(); else document.addEventListener("DOMContentLoaded", montar);
})();
