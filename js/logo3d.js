// Guaiamundo — logo 3D: a garra fecha como pinça a cada 3 s (three.js r186)
import * as THREE from 'three';

const VB_W = 86.96, VB_H = 100, U = 50;          // viewBox do símbolo; 50 unidades SVG = 1 unidade 3D
const toX = x => (x - VB_W / 2) / U, toY = y => -(y - VB_H / 2) / U;
const PIVOT = new THREE.Vector2(toX(61), toY(58)); // articulação da garra

function shapeFromPath(d, ox = 0, oy = 0) {
  const shape = new THREE.Shape();
  const tok = d.match(/[MCZmcz]|-?\d*\.?\d+(?:e-?\d+)?/g);
  let i = 0, cmd = '';
  const n = () => parseFloat(tok[i++]);
  while (i < tok.length) {
    if (/[MCZ]/i.test(tok[i])) cmd = tok[i++].toUpperCase();
    if (cmd === 'M') { shape.moveTo(toX(n()) - ox, toY(n()) - oy); cmd = 'L'; }
    else if (cmd === 'C') { const a = [n(), n(), n(), n(), n(), n()]; shape.bezierCurveTo(toX(a[0]) - ox, toY(a[1]) - oy, toX(a[2]) - ox, toY(a[3]) - oy, toX(a[4]) - ox, toY(a[5]) - oy); }
    else if (cmd === 'L') { shape.lineTo(toX(n()) - ox, toY(n()) - oy); }
    else if (cmd === 'Z') { /* fechado pela ExtrudeGeometry */ }
    else i++;
  }
  return shape;
}

const DEPTH = 0.26;
function extrude(shape) {
  const g = new THREE.ExtrudeGeometry(shape, { depth: DEPTH, curveSegments: 3, bevelEnabled: true, bevelThickness: 0.07, bevelSize: 0.03, bevelSegments: 4 });
  g.translate(0, 0, -DEPTH / 2);
  g.computeVertexNormals();
  return g;
}

const e2q = (x, y, z) => new THREE.Quaternion().setFromEuler(new THREE.Euler(x, y, z, 'XYZ'));
function qTrack(name, keys) {
  const t = [], v = [];
  for (const [time, x, y, z] of keys) { const q = e2q(x, y, z); t.push(time); v.push(q.x, q.y, q.z, q.w); }
  return new THREE.QuaternionKeyframeTrack(name, t, v);
}

// Um ciclo de 3 s: repouso, antecipação, fecha (estalo), segura, reabre com balanço
function pinchClip() {
  const claw = qTrack('claw.quaternion', [
    [0, 0, 0, 0], [1.96, 0, 0, 0],
    [2.16, 0, 0.10, 0.16],                 // abre mais um pouco (antecipação)
    [2.30, 0, -0.30, -0.70],               // fecha girando para fora do plano
    [2.36, 0, -0.34, -0.76],               // passa um pouco do ponto (impacto)
    [2.56, 0, -0.28, -0.68],               // segura fechada
    [2.74, 0, 0.06, 0.09],                 // reabre e passa do ponto
    [2.88, 0, -0.02, -0.03], [3, 0, 0, 0],
  ]);
  const body = qTrack('pinch.quaternion', [
    [0, 0, 0, 0], [1.96, 0, 0, 0],
    [2.16, -0.06, 0.30, 0.03],             // recua e vira
    [2.30, 0.14, -0.22, -0.02],            // avança no fechamento
    [2.40, 0.08, -0.16, 0],
    [2.60, 0.02, -0.08, 0],
    [2.82, -0.02, 0.04, 0], [3, 0, 0, 0],
  ]);
  const scale = new THREE.VectorKeyframeTrack('pinch.scale',
    [0, 2.28, 2.34, 2.44, 2.60, 3],
    [1, 1, 1, 1, 1, 1, 1.08, 0.94, 1.08, 0.98, 1.02, 0.98, 1, 1, 1, 1, 1, 1]);
  return new THREE.AnimationClip('pinca', 3, [claw, body, scale]);
}

export default function mountLogo3D(wrap, opts = {}) {
  const svg = wrap.querySelector('svg');
  const canvas = wrap.querySelector('canvas');
  const paths = svg.querySelectorAll('path');
  const bodyD = paths[0].getAttribute('d'), clawD = paths[1].getAttribute('d');

  const renderer = new THREE.WebGLRenderer({ canvas, alpha: true, antialias: true, powerPreference: 'low-power' });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, opts.maxDpr || 2.5));

  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(26, 1, 0.1, 50);
  camera.position.set(0, 0, opts.dist || 6.6);

  const mat = new THREE.MeshStandardMaterial({ roughness: 0.32, metalness: 0.12 });
  const sway = new THREE.Group(), pinch = new THREE.Group(); pinch.name = 'pinch';
  sway.add(pinch); scene.add(sway);

  const body = new THREE.Mesh(extrude(shapeFromPath(bodyD)), mat);
  const clawPivot = new THREE.Group(); clawPivot.name = 'claw';
  clawPivot.position.set(PIVOT.x, PIVOT.y, 0);
  clawPivot.add(new THREE.Mesh(extrude(shapeFromPath(clawD, PIVOT.x, PIVOT.y)), mat));
  pinch.add(body, clawPivot);

  // luz: chave de cima à direita, recorte esverdeado por trás, preenchimento suave
  scene.add(new THREE.HemisphereLight(0xffffff, 0x0b2b27, 1.35));
  const key = new THREE.DirectionalLight(0xffffff, 2.6); key.position.set(2.5, 3, 4); scene.add(key);
  const rim = new THREE.DirectionalLight(0x9dffe0, 2.2); rim.position.set(-3, 1.5, -3); scene.add(rim);
  const fill = new THREE.DirectionalLight(0xffffff, 0.7); fill.position.set(-2, -2, 3); scene.add(fill);

  const mixer = new THREE.AnimationMixer(pinch);
  const action = mixer.clipAction(pinchClip());
  action.play();

  let last = '';
  function syncColor() {
    const c = opts.color || getComputedStyle(svg).color;
    if (c === last) return; last = c;
    mat.color.set(c);
    mat.emissive.set(c).multiplyScalar(0.22);
  }
  function resize() {
    const w = canvas.clientWidth, h = canvas.clientHeight;
    if (!w || !h) return;
    renderer.setSize(w, h, false); camera.aspect = w / h; camera.updateProjectionMatrix();
  }
  new ResizeObserver(resize).observe(canvas); resize(); syncColor();
  const colorTimer = opts.color ? 0 : setInterval(syncColor, 400);

  const timer = new THREE.Timer(); timer.connect(document);
  function frame(time) {
    const t = time / 1000;
    sway.rotation.y = Math.sin(t * 0.8) * 0.32;   // gira devagar para mostrar a espessura
    sway.rotation.x = Math.sin(t * 0.55) * 0.08;
    renderer.render(scene, camera);
  }
  function animate() {
    timer.update();
    mixer.update(timer.getDelta());
    frame(timer.getElapsed() * 1000);
  }
  // modo de inspeção: posiciona o ciclo num instante fixo
  const api = {
    at(seconds, swayTime = 0) { action.time = seconds % 3; mixer.update(0); frame(swayTime * 1000); },
    stop() { renderer.setAnimationLoop(null); },
  };
  if (opts.paused) { api.at(0); }
  else { renderer.setAnimationLoop(animate); }
  renderer.render(scene, camera);
  wrap.classList.add('is-3d');
  return api;
}
