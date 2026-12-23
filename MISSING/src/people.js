// Die Entführten von den Vermisst-Plakaten (alle erfunden).
// Runde Figuren: Kopf als Kugel mit aufgemaltem Gesicht (gleiches Gesicht wie auf dem Plakat),
// Arme und Beine als Kapseln mit Ellbogen und Knien, Hände, Schuhe, Frisur.
// Gelenke an Hüfte, Knie, Schultern, Ellbogen und Hals, damit sie sitzen, liegen,
// gehen und zusammengesunken sein können.
import * as THREE from 'three';
import { tex, FACES } from './world/textures.js';

const PANTS = ['#2a3040', '#3a3630', '#26282c', '#3c3a44', '#2e3436'];
const SHOES = [0x141210, 0x2a1e16, 0x18181a, 0x3a2a22, 0x121212];

let fabricTex = null;

export function makePerson(look, i, { gag = false, dead = false } = {}) {
  const f = FACES[i % FACES.length];
  if (!fabricTex) fabricTex = tex.fabric();
  const M = (o) => look.applyTo(new THREE.MeshLambertMaterial(o));
  const k = dead ? 0.72 : 1;                      // Tote sind blasser und dunkler
  const col = (hex) => new THREE.Color(hex).multiplyScalar(k);
  const skin = M({ color: col(f.skin) });
  const skinDark = M({ color: col(f.skin).multiplyScalar(0.85) });
  const hair = M({ color: col(f.hair), map: fabricTex, side: THREE.DoubleSide });
  const shirt = M({ color: col(f.shirt), map: fabricTex });
  const shirtLight = M({ color: col(f.shirt).multiplyScalar(1.12), map: fabricTex });
  const pants = M({ color: col(PANTS[i % PANTS.length]), map: fabricTex });
  const belt = M({ color: 0x1a1410 });
  const shoes = M({ color: SHOES[i % SHOES.length] });
  const sole = M({ color: 0x0a0a0a });
  const faceMat = M({ map: tex.headSkin(i, { gag, dead }) });

  const g = new THREE.Group();
  const add = (geo, mat, x, y, z, parent, sx = 1, sy = 1, sz = 1) => {
    const m = new THREE.Mesh(geo, mat);
    m.position.set(x, y, z);
    m.scale.set(sx, sy, sz);
    parent.add(m);
    return m;
  };
  const pivot = (x, y, z, parent) => {
    const p = new THREE.Group();
    p.position.set(x, y, z);
    parent.add(p);
    return p;
  };
  const ball = (r, w = 10, h = 8) => new THREE.SphereGeometry(r, w, h);
  const capsule = (r, len) => new THREE.CapsuleGeometry(r, len, 3, 8);

  // --- Hüfte (alles hängt daran), Rumpf darüber ---
  const hips = pivot(0, 0.82, 0, g);
  add(ball(0.16), pants, 0, -0.01, 0, hips, 1.05, 0.62, 0.68);
  const torso = pivot(0, 0.06, 0, hips);
  // Rumpf: unten schmaler (Taille), oben breiter (Brust, Schultern)
  add(new THREE.CylinderGeometry(0.165, 0.14, 0.44, 12), shirt, 0, 0.22, 0, torso, 1, 1, 0.64);
  add(ball(0.17, 12, 6), shirt, 0, 0.44, 0, torso, 1.12, 0.42, 0.62);          // Schultern
  add(new THREE.CylinderGeometry(0.143, 0.143, 0.035, 12), belt, 0, 0.0, 0, torso, 1, 1, 0.66);
  if (f.collar) {
    for (const s of [-1, 1]) {
      const c = add(new THREE.BoxGeometry(0.07, 0.012, 0.06), shirtLight, s * 0.04, 0.5, 0.07, torso);
      c.rotation.set(-0.5, s * 0.5, s * 0.35);
    }
  }
  // --- Hals und Kopf ---
  const neck = pivot(0, 0.5, 0, torso);
  add(new THREE.CylinderGeometry(0.045, 0.052, 0.1, 8), skinDark, 0, 0.04, 0.005, neck);
  // Kopf: Kugel, vorne (Richtung +z) das Gesicht, die Haare sind schon aufgemalt
  const head = add(ball(0.12, 18, 14), faceMat, 0, 0.17, 0, neck, 0.86, 1.06, 0.96);
  add(new THREE.BoxGeometry(0.026, 0.042, 0.03), skin, 0, 0.152, 0.112, neck).rotation.x = -0.2;   // Nase
  add(ball(0.03, 6, 6), skin, 0, 0.088, 0.075, neck, 1.1, 0.7, 0.9);                               // Kinn
  for (const s of [-1, 1]) add(ball(0.026, 6, 6), skin, s * 0.102, 0.165, -0.005, neck, 0.45, 1, 0.8);  // Ohren
  // Frisur
  const cap = (r, tilt, len = 0.5) => {
    const m = add(new THREE.SphereGeometry(r, 16, 8, 0, Math.PI * 2, 0, Math.PI * len), hair, 0, 0.175, -0.004, neck, 0.88, 1.07, 0.98);
    m.rotation.x = tilt;
    return m;
  };
  if (f.style === 'short') cap(0.126, -0.55);
  if (f.style === 'long') {
    cap(0.128, -0.5);
    // lange Haare hinten bis über die Schultern
    const back = add(new THREE.CylinderGeometry(0.105, 0.135, 0.3, 12, 1, true, Math.PI * 0.3, Math.PI * 1.4), hair, 0, 0.08, -0.01, neck);
    back.rotation.x = 0.08;
  }
  if (f.style === 'afro') {
    add(ball(0.16, 14, 10), hair, 0, 0.235, -0.055, neck, 1, 0.92, 1);
  }
  if (f.style === 'mop') {
    cap(0.133, -0.42, 0.55);
  }
  if (f.style === 'pigtails') {
    cap(0.127, -0.55);
    for (const s of [-1, 1]) {
      add(ball(0.022, 6, 6), M({ color: col('#a04848') }), s * 0.1, 0.2, -0.05, neck);    // Haargummi
      const tail = add(capsule(0.032, 0.12), hair, s * 0.12, 0.12, -0.06, neck);
      tail.rotation.z = s * 0.25;
    }
  }

  // --- Arme (Schulter und Ellbogen) ---
  const arm = (s) => {
    const a = pivot(s * 0.2, 0.44, 0, torso);
    add(ball(0.058, 8, 6), shirt, 0, 0, 0, a);                              // Schulter
    add(capsule(0.048, 0.2), shirt, 0, -0.14, 0, a);                       // Oberarm (Ärmel)
    const elbow = pivot(0, -0.29, 0, a);
    add(capsule(0.038, 0.19), skin, 0, -0.12, 0, elbow);                   // Unterarm
    add(new THREE.CylinderGeometry(0.05, 0.05, 0.05, 8), shirt, 0, 0.02, 0, elbow);  // Ärmelende
    const hand = add(ball(0.042, 8, 6), skin, 0, -0.28, 0.005, elbow, 0.75, 1.25, 0.55);
    hand.rotation.y = s * 0.3;
    a.elbow = elbow;
    return a;
  };
  const armL = arm(-1), armR = arm(1);

  // --- Beine (Hüfte und Knie) ---
  const leg = (s) => {
    const thigh = pivot(s * 0.085, -0.03, 0, hips);
    add(capsule(0.068, 0.27), pants, 0, -0.2, 0, thigh);
    const knee = pivot(0, -0.4, 0, thigh);
    add(capsule(0.056, 0.26), pants, 0, -0.18, 0, knee);
    add(new THREE.BoxGeometry(0.1, 0.07, 0.21), shoes, 0, -0.355, 0.035, knee);
    add(ball(0.05, 8, 6), shoes, 0, -0.355, 0.13, knee, 1, 0.68, 0.8);    // Schuhspitze
    add(new THREE.BoxGeometry(0.104, 0.018, 0.25), sole, 0, -0.39, 0.05, knee);
    return { thigh, knee };
  };
  const legL = leg(-1), legR = leg(1);

  const elbows = (l, r) => { armL.elbow.rotation.x = l; armR.elbow.rotation.x = r; };

  const person = {
    group: g, hips, torso, neck, head, armL, armR, legL, legR, faceMat,
    // stehen / gehen: swing -1..1, amp 1 = gehen, 1.6 = rennen
    walk(swing, amp = 1) {
      hips.position.y = 0.82;
      hips.rotation.set(0, swing * 0.06 * amp, 0);
      torso.rotation.set(amp > 1.2 ? 0.18 : 0.04, -swing * 0.1 * amp, 0);
      legL.thigh.rotation.set(swing * 0.45 * amp, 0, 0);
      legR.thigh.rotation.set(-swing * 0.45 * amp, 0, 0);
      legL.knee.rotation.x = Math.max(0, -swing) * 0.6 * amp + 0.05;
      legR.knee.rotation.x = Math.max(0, swing) * 0.6 * amp + 0.05;
      armL.rotation.set(-swing * 0.4 * amp, 0, -0.07);
      armR.rotation.set(swing * 0.4 * amp, 0, 0.07);
      elbows(-0.15 - Math.max(0, swing) * 0.3 * amp, -0.15 - Math.max(0, -swing) * 0.3 * amp);
      neck.rotation.set(0, 0, 0);
    },
    // auf einem Stuhl sitzen, Hände hinter der Lehne
    sit() {
      hips.position.y = 0.5;
      hips.rotation.set(0, 0, 0);
      torso.rotation.set(-0.05, 0, 0);
      legL.thigh.rotation.set(-Math.PI / 2, 0, 0);
      legR.thigh.rotation.set(-Math.PI / 2, 0, 0);
      legL.knee.rotation.x = legR.knee.rotation.x = Math.PI / 2;
      armL.rotation.set(0.5, 0, 0.18);
      armR.rotation.set(0.5, 0, -0.18);
      elbows(0.35, 0.35);
    },
    // an der Wand zusammengesunken, Kopf hängt
    slump() {
      hips.position.y = 0.09;
      hips.rotation.set(0, 0, 0);
      torso.rotation.set(-0.25, 0, 0.12);
      legL.thigh.rotation.set(-1.45, 0, -0.2);
      legR.thigh.rotation.set(-1.25, 0, 0.25);
      legL.knee.rotation.x = 0.2;
      legR.knee.rotation.x = 0.9;
      armL.rotation.set(0.1, 0, -0.25);
      armR.rotation.set(-0.35, 0, 0.2);
      elbows(-0.2, -0.6);
      neck.rotation.set(1.0, 0, 0.35);
    },
    // auf dem Boden liegend (Gesicht nach unten)
    lie() {
      hips.position.y = 0.12;
      hips.rotation.set(Math.PI / 2, 0, 0);
      torso.rotation.set(0, 0, 0);
      legL.thigh.rotation.set(0, 0, -0.12);
      legR.thigh.rotation.set(0.2, 0, 0.1);
      legL.knee.rotation.x = 0.15;
      legR.knee.rotation.x = 0.5;
      armL.rotation.set(-2.6, 0, -0.3);
      armR.rotation.set(0.1, 0, 0.35);
      elbows(-0.3, -0.9);
      neck.rotation.set(0, 0.9, 0);
    },
    face(x, z) {
      g.rotation.y = Math.atan2(x - g.position.x, z - g.position.z);
    },
  };
  person.walk(0);
  return person;
}
