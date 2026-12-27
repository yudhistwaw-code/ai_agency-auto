// Karakter 3D Three.js — low-poly rapi dengan RoundedBox + Capsule.
// Dipakai BERSAMA oleh: (1) preview dashboard, (2) renderer headless GitHub Actions.
// Gerakan murni fungsi dari waktu t (detik) -> bisa dirender per frame deterministic.
import { RoundedBoxGeometry } from "three/addons/geometries/RoundedBoxGeometry.js";

export const CHAR_COLORS = [
  { bg: 0x1e3a8a, shirt: 0x38bdf8, pants: 0x334155, skin: 0xffc98a, hair: 0x3a2412, expr: "wow", prop: "router" },
  { bg: 0x0f766e, shirt: 0xfacc15, pants: 0x7c2d12, skin: 0xffc98a, hair: 0x1f2937, expr: "happy", prop: "laptop" },
  { bg: 0xbe185d, shirt: 0x4ade80, pants: 0x1e3a8a, skin: 0xe8b07d, hair: 0x111827, expr: "happy", prop: "phone" },
  { bg: 0x6d28d9, shirt: 0xfb7185, pants: 0x111827, skin: 0xffc98a, hair: 0x7c2d12, expr: "dance", prop: "stars" },
];
export const KINDS = ["wave", "walk", "point", "dance"];

function mat(THREE, color, opts = {}) {
  return new THREE.MeshStandardMaterial({ color, roughness: opts.rough ?? 0.55, metalness: 0.02, ...opts.extra });
}
function rbox(THREE, w, h, d, radius, color, x, y, z, parent, opts) {
  const m = new THREE.Mesh(new RoundedBoxGeometry(w, h, d, 4, radius), mat(THREE, color, opts));
  m.position.set(x, y, z);
  m.castShadow = true; m.receiveShadow = true;
  if (parent) parent.add(m);
  return m;
}
function capsule(THREE, r, len, color, x, y, z, parent) {
  const m = new THREE.Mesh(new THREE.CapsuleGeometry(r, len, 6, 14), mat(THREE, color));
  m.position.set(x, y, z);
  m.castShadow = true; m.receiveShadow = true;
  if (parent) parent.add(m);
  return m;
}
function ball(THREE, r, color, x, y, z, parent, sx = 1, sy = 1, sz = 1) {
  const m = new THREE.Mesh(new THREE.SphereGeometry(r, 24, 18), mat(THREE, color, { rough: 0.4 }));
  m.position.set(x, y, z); m.scale.set(sx, sy, sz);
  m.castShadow = true;
  if (parent) parent.add(m);
  return m;
}

export function makeCharacter(THREE, palette) {
  const root = new THREE.Group();
  const skin = palette.skin, shirt = palette.shirt, pants = palette.pants, hair = palette.hair ?? 0x3a2412;

  // --- kepala (rounded box) + rambut + telinga + wajah lengkap ---
  const head = new THREE.Group(); head.position.y = 1.62; root.add(head);
  rbox(THREE, 0.62, 0.62, 0.56, 0.14, skin, 0, 0, 0, head);
  // rambut: tumpukan rounded box di atas + poni
  rbox(THREE, 0.66, 0.22, 0.6, 0.09, hair, 0, 0.3, -0.02, head);
  rbox(THREE, 0.66, 0.16, 0.14, 0.06, hair, 0, 0.24, 0.26, head);
  // telinga
  ball(THREE, 0.09, skin, -0.33, 0, 0, head);
  ball(THREE, 0.09, skin, 0.33, 0, 0, head);
  // mata: putih + pupil (bisa diubah per ekspresi)
  const eyeW = ball(THREE, 0.085, 0xffffff, -0.14, 0.06, 0.27, head, 1, 1.15, 0.55);
  const eyeW2 = ball(THREE, 0.085, 0xffffff, 0.14, 0.06, 0.27, head, 1, 1.15, 0.55);
  const pupL = ball(THREE, 0.042, 0x1f2937, -0.14, 0.06, 0.32, head);
  const pupR = ball(THREE, 0.042, 0x1f2937, 0.14, 0.06, 0.32, head);
  ball(THREE, 0.014, 0xffffff, -0.125, 0.08, 0.36, head); // kilau mata
  ball(THREE, 0.014, 0xffffff, 0.155, 0.08, 0.36, head);
  // alis
  const browL = rbox(THREE, 0.17, 0.045, 0.04, 0.02, hair, -0.14, 0.19, 0.29, head);
  const browR = rbox(THREE, 0.17, 0.045, 0.04, 0.02, hair, 0.14, 0.19, 0.29, head);
  // hidung kecil + pipi merona
  ball(THREE, 0.045, 0xe8a87c, 0, -0.03, 0.3, head, 0.8, 1, 0.7);
  ball(THREE, 0.07, 0xff9d9d, -0.21, -0.08, 0.25, head, 1, 0.7, 0.4);
  ball(THREE, 0.07, 0xff9d9d, 0.21, -0.08, 0.25, head, 1, 0.7, 0.4);
  // mulut (skala/posisi diubah sesuai ekspresi di animateCharacter)
  const mouth = ball(THREE, 0.075, 0x7f1d1d, 0, -0.17, 0.28, head, 1.5, 0.8, 0.5);
  // leher
  capsule(THREE, 0.11, 0.1, skin, 0, 1.28, 0, root);

  // --- badan: rounded box + kerah + sabuk ---
  const torso = rbox(THREE, 0.68, 0.8, 0.4, 0.12, shirt, 0, 1.02, 0, root);
  rbox(THREE, 0.3, 0.1, 0.06, 0.03, 0xffffff, 0, 1.38, 0.2, root); // kerah
  rbox(THREE, 0.7, 0.12, 0.42, 0.05, 0x1f2937, 0, 0.66, 0, root); // sabuk/pinggang

  // --- lengan bersendi: bahu -> lengan atas (kapsul) -> siku -> lengan bawah -> tangan bola + ibu jari ---
  function arm(side) {
    const sh = new THREE.Group(); sh.position.set(0.43 * side, 1.34, 0); root.add(sh);
    capsule(THREE, 0.1, 0.3, shirt, 0, -0.24, 0, sh); // lengan atas = lengan baju
    const el = new THREE.Group(); el.position.set(0, -0.5, 0); sh.add(el);
    capsule(THREE, 0.085, 0.28, skin, 0, -0.2, 0, el); // lengan bawah kulit
    const hand = ball(THREE, 0.11, skin, 0, -0.46, 0, el);
    ball(THREE, 0.05, skin, 0.09 * side, -0.44, 0.03, el); // ibu jari
    return { sh, el, hand };
  }
  const armL = arm(-1), armR = arm(1);

  // --- kaki bersendi: pinggul -> paha kapsul -> lutut -> betis kapsul -> sepatu rounded ---
  function leg(side) {
    const hip = new THREE.Group(); hip.position.set(0.18 * side, 0.62, 0); root.add(hip);
    capsule(THREE, 0.115, 0.24, pants, 0, -0.2, 0, hip);
    const knee = new THREE.Group(); knee.position.set(0, -0.42, 0); hip.add(knee);
    capsule(THREE, 0.095, 0.22, pants, 0, -0.18, 0, knee);
    rbox(THREE, 0.2, 0.12, 0.36, 0.05, 0xe11d48, 0, -0.4, 0.07, knee); // sepatu
    rbox(THREE, 0.2, 0.05, 0.36, 0.02, 0xffffff, 0, -0.33, 0.07, knee); // sol putih
    return { hip, knee };
  }
  const legL = leg(-1), legR = leg(1);

  // --- prop yang bisa ditempel per adegan ---
  const propAnchor = new THREE.Group(); root.add(propAnchor);
  if (palette.prop === "phone") {
    rbox(THREE, 0.34, 0.62, 0.07, 0.04, 0x111827, 0, 0, 0, propAnchor);
    rbox(THREE, 0.27, 0.5, 0.02, 0.02, 0x7dd3fc, 0, 0, 0.045, propAnchor, { rough: 0.25 });
  } else if (palette.prop === "laptop") {
    rbox(THREE, 0.85, 0.08, 0.6, 0.03, 0x475569, 0, 0, 0, propAnchor);
    const scr = rbox(THREE, 0.85, 0.58, 0.05, 0.02, 0x334155, 0, 0.3, -0.3, propAnchor);
    scr.rotation.x = -0.35;
    rbox(THREE, 0.74, 0.46, 0.02, 0.01, 0x93c5fd, 0, 0.31, -0.27, propAnchor, { rough: 0.25 }).rotation.x = -0.35;
  } else if (palette.prop === "router") {
    rbox(THREE, 0.8, 0.2, 0.5, 0.06, 0x1f2937, 0, 0, 0, propAnchor);
    for (let a = -1; a <= 1; a++) {
      const ant = rbox(THREE, 0.05, 0.55, 0.05, 0.02, 0x111827, a * 0.25, 0.35, 0, propAnchor);
      ant.rotation.z = a * 0.35;
    }
    for (let dx of [-0.24, -0.08, 0.08, 0.24]) ball(THREE, 0.035, 0x22d3ee, dx, -0.02, 0.26, propAnchor);
    const sig = new THREE.Mesh(new THREE.TorusGeometry(0.3, 0.035, 8, 40, Math.PI), mat(THREE, 0x22d3ee, { rough: 0.3 }));
    sig.position.set(0, 0.5, 0); sig.rotation.z = 0; propAnchor.add(sig);
  }

  return { root, head, torso, armL, armR, legL, legR, propAnchor, mouth, eyeW, eyeW2, pupL, pupR, browL, browR };
}

// Animasi murni dari waktu t (detik) — deterministic, cocok untuk render per frame.
export function animateCharacter(ch, t, kind) {
  const S = (f) => Math.sin(t * f), C = (f) => Math.cos(t * f);
  ch.root.position.y = 0;
  ch.root.rotation.set(0, 0, 0);
  ch.head.rotation.set(0, 0, 0);
  ch.armL.sh.rotation.set(0, 0, 0.12); ch.armR.sh.rotation.set(0, 0, -0.12);
  ch.armL.el.rotation.set(-0.25, 0, 0); ch.armR.el.rotation.set(-0.25, 0, 0);
  ch.legL.hip.rotation.set(0, 0, 0.03); ch.legR.hip.rotation.set(0, 0, -0.03);
  ch.legL.knee.rotation.set(0.05, 0, 0); ch.legR.knee.rotation.set(0.05, 0, 0);
  ch.propAnchor.position.set(0, -10, 0); // sembunyikan prop kecuali dipakai
  // ekspresi dasar per adegan (mulut + mata + alis)
  const setFace = (mouthSx, mouthSy, eyeSy, browY) => {
    ch.mouth.scale.set(mouthSx, mouthSy, 0.5);
    ch.eyeW.scale.set(1, eyeSy, 0.55); ch.eyeW2.scale.set(1, eyeSy, 0.55);
    ch.browL.position.y = browY; ch.browR.position.y = browY;
  };
  if (kind === "wave") {
    setFace(1.0, 1.4, 1.25, 0.24); // terkejut: mulut O, mata melebar
    ch.armR.sh.rotation.z = -2.5; ch.armR.sh.rotation.x = -0.2;
    ch.armR.el.rotation.z = S(10) * 0.55;
    ch.head.rotation.z = 0.16; ch.head.rotation.x = -0.06;
    ch.root.position.y = Math.abs(S(5)) * 0.05;
    ch.armL.sh.rotation.x = -1.15; ch.armL.el.rotation.x = -0.5;
    ch.propAnchor.position.set(-0.55, 0.95, 0.45);
  } else if (kind === "walk") {
    setFace(1.6, 0.85, 1.1, 0.19); // senyum jalan santai
    const p = t * 7;
    ch.legL.hip.rotation.x = S(p) * 0.75; ch.legR.hip.rotation.x = S(p + Math.PI) * 0.75;
    ch.legL.knee.rotation.x = Math.max(0, -S(p)) * 0.9; ch.legR.knee.rotation.x = Math.max(0, S(p)) * 0.9;
    ch.armL.sh.rotation.x = S(p + Math.PI) * 0.7;
    ch.armR.sh.rotation.x = -0.9; ch.armR.el.rotation.x = -0.55;
    ch.root.position.y = Math.abs(S(p)) * 0.07;
    ch.propAnchor.position.set(0.45, 0.85, 0.5);
  } else if (kind === "point") {
    setFace(1.7, 0.9, 1.15, 0.2); // senyum menunjuk HP
    ch.armL.sh.rotation.x = -1.35; ch.armL.el.rotation.x = -0.35;
    ch.armR.sh.rotation.x = -1.5; ch.armR.el.rotation.x = -0.15;
    ch.armR.sh.rotation.z = -0.25; ch.armR.el.rotation.z = 0.15;
    ch.head.rotation.x = 0.12; ch.head.rotation.y = -0.25;
    ch.root.position.y = S(4) * 0.02;
    ch.propAnchor.position.set(-0.42, 1.15, 0.5);
  } else { // dance
    setFace(1.9, 1.0, 0.85, 0.19); // senyum lebar joget
    const p = t * 8;
    ch.root.position.y = Math.abs(S(p)) * 0.16;
    ch.root.rotation.z = S(p * 0.5) * 0.08; ch.root.rotation.y = S(p * 0.25) * 0.35;
    ch.armL.sh.rotation.z = 2.45 + S(p) * 0.35; ch.armR.sh.rotation.z = -2.45 + C(p) * 0.35;
    ch.armL.el.rotation.z = C(p) * 0.4; ch.armR.el.rotation.z = S(p) * 0.4;
    ch.legL.hip.rotation.z = 0.18 + S(p) * 0.14; ch.legR.hip.rotation.z = -0.18 - S(p) * 0.14;
    ch.legL.knee.rotation.x = 0.25 + Math.abs(S(p)) * 0.3;
    ch.legR.knee.rotation.x = 0.25 + Math.abs(C(p)) * 0.3;
    ch.head.rotation.z = S(p * 0.5) * 0.16;
  }
}
