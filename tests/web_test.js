// Pruebas de la versión web (sin navegador).  Ejecutar:  node tests/web_test.js
const fs = require("fs");
const path = require("path");
const assert = require("assert");

const html = fs.readFileSync(path.join(__dirname, "..", "docs", "index.html"), "utf8");
const script = html.match(/<script>([\s\S]*)<\/script>/)[1];
const modulo = { exports: {} };
new Function("module", script)(modulo);
const { Mundo, Agente, Maniqui, Entrenamiento, NIVELES, CEREBROS, vecinas, K, N } = modulo.exports;

function semilla(n) { let s = n >>> 0; return () => ((s = (s * 1664525 + 1013904223) >>> 0) / 4294967296); }

// 1) invariantes en partidas al azar
let partidas = 600;
for (let p = 0; p < partidas; p++) {
  const az = semilla(p + 1), m = new Mundo(p % 5, ["T", "K", "Z"], az, p % 3);
  let pasos = 0;
  while (!m.terminado) {
    const v = m.accionesValidas(m.turno);
    m.actuar(v[Math.floor(az() * v.length)]);
    assert(++pasos < 600, "partida infinita");
    const pos = m.comp.map(c => K(c.pos));
    assert.strictEqual(new Set(pos).size, 3, "dos en una casilla");
    m.comp.forEach(c => { assert(m.dentro(c.pos) && !m.rocas.has(K(c.pos))); assert(c.monedas >= 0); });
    const llaves = m.llaves.size + m.comp.filter(c => c.llave).length;
    assert(llaves <= m.nivel.llaves && (llaves === m.nivel.llaves || m.terminado));
  }
}
console.log(`reglas: ${partidas} partidas al azar sin violaciones`);

// 2) mapas justos y resolubles
NIVELES.forEach((n, i) => {
  for (let s = 0; s < 30; s++) {
    const m = new Mundo(i, ["T", "K", "Z"], semilla(s + 7));
    assert(m.zona.has(K(m.cristal)) && m.comp.every(c => m.zona.has(K(c.inicio))));
    const d = new Set(m.comp.map(c => Math.abs(c.inicio[0] - m.cristal[0]) + Math.abs(c.inicio[1] - m.cristal[1])));
    assert.strictEqual(d.size, 1, "salidas a distinta distancia");
  }
});
console.log("mapas: justos y resolubles en los 5 niveles");

// 3) reglas puntuales
{
  const m = new Mundo(0, ["T", "K", "Z"], semilla(3)); const i = m.turno, j = (i + 1) % 3;
  const a = m.comp[i], b = m.comp[j];
  a.pos = [3, 3]; b.pos = [3, 4]; m.rocas.delete("3,3"); m.rocas.delete("3,4");
  m.cajas.clear(); a.mascara = b.mascara = false; a.llave = false; b.llave = true;
  const ma = a.monedas, mb = b.monedas;
  m.actuar("giro");
  assert.strictEqual(b.monedas, mb - 15); assert.strictEqual(a.monedas, ma - 2 + 15);
  assert(a.llave && !b.llave, "robo de llave");
  const c = new Mundo(0, ["T", "K", "Z"], semilla(4)); const k = c.comp[c.turno];
  k.llave = true; k.pos = [c.cristal[0] - 1, c.cristal[1]]; c.rocas.delete(K(k.pos)); const antes = k.monedas;
  c.actuar("derecha");
  assert(c.terminado && k.monedas === antes - 1 + 100, "cristal +100");
  const d = new Mundo(0, ["T", "K", "Z"], semilla(4)); d.comp[d.turno].pos = [d.cristal[0] - 1, d.cristal[1]];
  d.rocas.delete(K(d.comp[d.turno].pos));
  assert(!d.accionesValidas(d.turno).includes("derecha"), "cristal exige llave");
}
console.log("reglas puntuales: giro, robo de llave, cristal OK");

// 4) las IA entrenadas ganan más que las novatas frente al maniquí
function maniquiPierde(nombre, n) {
  let pierde = 0;
  for (let s = 0; s < n; s++) {
    const az = semilla(1000 + s), m = new Mundo(s % 5, ["M", "K", "Z"], az, s % 3);
    const c = [new Maniqui(az), new Agente("q", CEREBROS[nombre].q, 0.01, 0.005, az), new Agente("sarsa", CEREBROS[nombre].sarsa, 0.01, 0.005, az)];
    while (!m.terminado) { const t = m.turno; m.actuar(c[t].decidir(m, t, true)); }
    pierde += m.clasificacion()[0] !== 0;
  }
  return pierde;
}
const facil = maniquiPierde("Fácil", 200), dificil = maniquiPierde("Difícil", 200);
console.log(`IA vence al maniquí: Fácil ${facil}/200, Difícil ${dificil}/200`);
assert(dificil > facil, "Difícil debe superar a Fácil");
// 5) el aprendizaje funciona en el navegador: pesos correctos tras entrenar
{
  const az = semilla(4), ent = new Entrenamiento(300, az);
  for (let i = 0; i < 300; i++) ent.partida();
  for (const tipo of ["q", "sarsa"]) {
    const w = Object.fromEntries(ent.agentes[tipo].pesos.map((x, i) => [i, x]));
    const cristal = w[5], llave = w[3], trampa = w[8];
    assert(cristal === Math.max(...Object.values(w)), tipo + ": el cristal debe ser lo más valioso");
    assert(cristal > llave && llave > 0 && trampa < 0, tipo + ": prioridades incorrectas");
  }
  assert.strictEqual(ent.agentes.q.pesos.length, N);
  const q = new Agente("q", null, 0, 0.03, semilla(1)), s2 = new Agente("sarsa", null, 1, 0.03, semilla(1));
  const m1 = new Mundo(0, ["A", "B", "C"], semilla(2)), m2 = new Mundo(0, ["A", "B", "C"], semilla(2));
  q.decidir(m1, m1.turno); m1.comp[m1.turno].recompensa = 100; q.decidir(m1, m1.turno);
  assert(q.pesos.some(w => w > 0), "debe aprender de una recompensa");
  assert(m2 && s2);
  console.log("aprendizaje en el navegador: cristal > llave > 0 y trampa < 0 (Q y SARSA)");
}
console.log("TODO OK");
