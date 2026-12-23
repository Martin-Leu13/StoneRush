// Die Entführten von den Vermisst-Plakaten (alle erfunden).
// Einfache, kantige Figuren wie auf einer alten Konsole. Gelenke an Hüfte, Knie,
// Schultern und Hals, damit sie sitzen, liegen, gehen und zusammengesunken sein können.
import * as THREE from 'three';
import { tex, FACES } from './world/textures.js';

const PANTS = ['#2a3040', '#3a3630', '#26282c', '#3c3a44', '#2e3436'];

export function makePerson(look, i, { gag = false, dead = false } = {}) {
  const f = FACES[i % FACES.length];
  const M = (o) => look.applyTo(new THREE.MeshLambertMaterial(o));
  const k = dead ? 0.7 : 1;                       // Tote sind blasser und dunkler
  const col = (hex) => new THREE.Color(hex).multiplyScalar(k);
  const skin = M({ color: col(f.skin) });
  const hair = M({ color: col(f.hair) });
  const shirt = M({ color: col(f.shirt) });
  const pants = M({ color: col(PANTS[i % PANTS.length]) });
  const shoes = M({ color: 0x141210 });
  const faceMat = M({ map: tex.personFace(i, { gag, dead }) });

  const g = new THREE.Group();
  const box = (w, h, d, mat, x, y, z, parent) => {
    const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), mat);
    m.position.set(x, y, z);
    parent.add(m);
    return m;
  };
  const pivot = (x, y, z, parent) => {
    const p = new THREE.Group();
    p.position.set(x, y, z);
    parent.add(p);
    return p;
  };

  // Hüfte (alles hängt daran), Rumpf darüber
  const hips = pivot(0, 0.82, 0, g);
  box(0.32, 0.14, 0.18, pants, 0, 0, 0, hips);
  const torso = pivot(0, 0.06, 0, hips);
  box(0.34, 0.5, 0.19, shirt, 0, 0.26, 0, torso);
  // Kopf: vorne das Gesicht, oben und hinten Haare
  const neck = pivot(0, 0.52, 0, torso);
  box(0.08, 0.07, 0.08, skin, 0, 0.03, 0, neck);
  const head = new THREE.Mesh(new THREE.BoxGeometry(0.2, 0.24, 0.21),
    [skin, skin, hair, skin, faceMat, hair]);
  head.position.set(0, 0.18, 0);
  neck.add(head);
  if (f.style === 'long') box(0.22, 0.3, 0.06, hair, 0, 0.1, -0.11, neck);
  if (f.style === 'afro') box(0.29, 0.2, 0.28, hair, 0, 0.27, -0.01, neck);
  if (f.style === 'mop') box(0.23, 0.08, 0.23, hair, 0, 0.29, -0.005, neck);
  if (f.style === 'pigtails') {
    box(0.06, 0.16, 0.06, hair, -0.13, 0.14, -0.06, neck);
    box(0.06, 0.16, 0.06, hair, 0.13, 0.14, -0.06, neck);
  }
  // Arme (Schulter-Gelenk)
  const arm = (s) => {
    const a = pivot(s * 0.215, 0.47, 0, torso);
    box(0.09, 0.32, 0.09, shirt, 0, -0.15, 0, a);
    box(0.075, 0.28, 0.075, skin, 0, -0.44, 0, a);
    return a;
  };
  const armL = arm(-1), armR = arm(1);
  // Beine (Hüfte und Knie)
  const leg = (s) => {
    const thigh = pivot(s * 0.085, -0.03, 0, hips);
    box(0.13, 0.4, 0.14, pants, 0, -0.2, 0, thigh);
    const knee = pivot(0, -0.4, 0, thigh);
    box(0.12, 0.37, 0.13, pants, 0, -0.185, 0, knee);
    box(0.12, 0.06, 0.2, shoes, 0, -0.38, 0.04, knee);
    return { thigh, knee };
  };
  const legL = leg(-1), legR = leg(1);

  const person = {
    group: g, hips, torso, neck, head, armL, armR, legL, legR, faceMat,
    // stehen / gehen: swing -1..1, amp 1 = gehen, 1.6 = rennen
    walk(swing, amp = 1) {
      hips.position.y = 0.82;
      hips.rotation.set(0, 0, 0);
      torso.rotation.set(amp > 1.2 ? 0.18 : 0.04, 0, 0);
      legL.thigh.rotation.x = swing * 0.45 * amp;
      legR.thigh.rotation.x = -swing * 0.45 * amp;
      legL.knee.rotation.x = Math.max(0, -swing) * 0.6 * amp;
      legR.knee.rotation.x = Math.max(0, swing) * 0.6 * amp;
      armL.rotation.set(-swing * 0.4 * amp, 0, -0.06);
      armR.rotation.set(swing * 0.4 * amp, 0, 0.06);
      neck.rotation.set(0, 0, 0);
    },
    // auf einem Stuhl sitzen, Hände hinter der Lehne
    sit() {
      hips.position.y = 0.5;
      hips.rotation.set(0, 0, 0);
      torso.rotation.set(-0.05, 0, 0);
      legL.thigh.rotation.x = legR.thigh.rotation.x = -Math.PI / 2;
      legL.knee.rotation.x = legR.knee.rotation.x = Math.PI / 2;
      armL.rotation.set(0.5, 0, 0.18);
      armR.rotation.set(0.5, 0, -0.18);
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
      neck.rotation.set(0, 0.9, 0);
    },
    face(x, z) {
      g.rotation.y = Math.atan2(x - g.position.x, z - g.position.z);
    },
  };
  person.walk(0);
  return person;
}
