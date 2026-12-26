// Eine geschlossene Garage. Hier wacht man nach dem Sack auf.
// Eigene kleine Welt (eigene Szene) mit derselben Schnittstelle wie die Straße.
// Drin: Autoreifen und ein Metallschrank, in dem man sich verstecken kann.
import * as THREE from 'three';
import { tex } from './textures.js';

const W = 6;      // Breite (x)
const D = 7;      // Tiefe (z), das Tor ist vorne bei z = -D/2
const H = 2.8;    // Höhe
const FRONT = -D / 2;

// Schrank an der linken Wand, Türen zeigen in den Raum (+x)
const CAB = { x: -W / 2 + 0.33, z: 0.8, w: 1.1, h: 2.05, d: 0.62 };

// rote Brechstange (liegt in der Garage, und dieselbe Form hält man später in der Hand)
export function makeCrowbar(M) {
  const g = new THREE.Group();
  const mat = M({ color: 0x7a1c16 });
  const shaft = new THREE.Mesh(new THREE.BoxGeometry(0.03, 0.85, 0.03), mat);
  g.add(shaft);
  const hook = new THREE.Mesh(new THREE.BoxGeometry(0.03, 0.14, 0.03), mat);
  hook.position.set(0.05, 0.44, 0);
  hook.rotation.z = -1.0;
  g.add(hook);
  const claw = new THREE.Mesh(new THREE.BoxGeometry(0.03, 0.09, 0.03), mat);
  claw.position.set(-0.02, -0.45, 0);
  claw.rotation.z = 0.5;
  g.add(claw);
  return g;
}

export function buildGarage(look) {
  const scene = new THREE.Scene();
  scene.background = new THREE.Color(0x000000);
  scene.fog = new THREE.FogExp2(0x030303, 0.09);
  scene.add(new THREE.HemisphereLight(0x2a2c34, 0x0b0a08, 1.2));

  const M = (o) => look.applyTo(new THREE.MeshLambertMaterial(o));
  const B = (o) => look.applyTo(new THREE.MeshBasicMaterial(o));
  const seg = (s) => Math.max(1, Math.ceil(s / 1.5));
  const box = (w, h, d, mat, x, y, z, parent = scene) => {
    const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d, seg(w), seg(h), seg(d)), mat);
    m.position.set(x, y, z);
    parent.add(m);
    return m;
  };
  const colliders = [];

  // Boden und Decke
  const floor = new THREE.Mesh(new THREE.PlaneGeometry(W, D, 4, 5), M({ map: tex.concrete(3, 3.5), color: 0x8a8a86 }));
  floor.rotation.x = -Math.PI / 2;
  scene.add(floor);
  const ceil = new THREE.Mesh(new THREE.PlaneGeometry(W, D, 4, 5), M({ map: tex.concrete(3, 3.5), color: 0x5a5a58 }));
  ceil.rotation.x = Math.PI / 2;
  ceil.position.y = H;
  scene.add(ceil);

  // Wände: links, rechts, hinten
  const wall = M({ map: tex.blocks(D / 1.6, H / 0.8) });
  const back = M({ map: tex.blocks(W / 1.6, H / 0.8) });
  box(0.2, H, D, wall, -W / 2 - 0.1, H / 2, 0);
  box(0.2, H, D, wall, W / 2 + 0.1, H / 2, 0);
  box(W + 0.4, H, 0.2, back, 0, H / 2, D / 2 + 0.1);

  // vorne: Rolltor mit schmalen Mauerstücken daneben und darüber
  const doorW = W - 0.6, doorH = H - 0.35;
  box(0.3, H, 0.2, wall, -W / 2 + 0.15, H / 2, FRONT - 0.1);
  box(0.3, H, 0.2, wall, W / 2 - 0.15, H / 2, FRONT - 0.1);
  box(W, H - doorH, 0.2, wall, 0, doorH + (H - doorH) / 2, FRONT - 0.1);
  const door = new THREE.Group();
  door.position.set(0, doorH, FRONT - 0.05);    // hängt oben an der Rolle
  scene.add(door);
  box(doorW, doorH, 0.06, M({ map: tex.garageDoor(1, doorH / 0.5) }), 0, -doorH / 2, 0, door);
  box(0.4, 0.05, 0.06, M({ color: 0x3a3c3a }), 0, -doorH + 0.35, 0.06, door);   // Griff
  // schmaler Streifen Mondlicht unter dem Tor
  const gap = box(doorW - 0.1, 0.02, 0.02, B({ color: 0x47546e, fog: false }), 0, 0.012, FRONT - 0.02);

  // draußen: Einfahrt, nur zu sehen, wenn das Tor offen ist
  const drive = new THREE.Mesh(new THREE.PlaneGeometry(10, 16, 4, 6), M({ map: tex.asphalt(2.5, 4) }));
  drive.rotation.x = -Math.PI / 2;
  drive.position.set(0, 0, FRONT - 8);
  scene.add(drive);
  const moon = new THREE.SpotLight(0x6f82ad, 0, 22, 0.75, 0.6, 1.4);
  moon.position.set(0, 4.5, FRONT - 9);
  moon.target.position.set(0, 0, FRONT + 2.5);
  scene.add(moon, moon.target);

  // eine nackte Glühbirne an einem Kabel
  const bulbY = H - 0.5;
  box(0.012, 0.5, 0.012, M({ color: 0x111111 }), 0, H - 0.25, 0.6);
  const bulb = new THREE.Mesh(new THREE.SphereGeometry(0.05, 6, 4), B({ color: 0xffe2b0 }));
  bulb.position.set(0, bulbY - 0.05, 0.6);
  scene.add(bulb);
  const light = new THREE.PointLight(0xffc888, 9, 10, 1.6);
  light.position.set(0, bulbY - 0.12, 0.6);
  scene.add(light);

  // --- Autoreifen ---
  const rubber = M({ color: 0x1b1b1c });
  const rim = M({ color: 0x55575a });
  const tireGeo = new THREE.TorusGeometry(0.29, 0.12, 5, 10);
  const rimGeo = new THREE.CylinderGeometry(0.19, 0.19, 0.14, 8);
  const tire = (x, y, z, flat, rotY = 0, withRim = false) => {
    const t = new THREE.Group();
    t.add(new THREE.Mesh(tireGeo, rubber));
    if (withRim) {
      const r = new THREE.Mesh(rimGeo, rim);
      r.rotation.x = Math.PI / 2;
      t.add(r);
    }
    if (flat) t.rotation.x = Math.PI / 2;
    t.rotation.y = rotY;
    t.position.set(x, y, z);
    scene.add(t);
    return t;
  };
  const stack = (x, z, n) => {
    for (let i = 0; i < n; i++) {
      const s = tire(x + (Math.random() - 0.5) * 0.06, 0.12 + i * 0.24, z + (Math.random() - 0.5) * 0.06, true);
      s.rotation.z = Math.random() * 6;
    }
    colliders.push({ x, z, r: 0.45 });
  };
  stack(2.4, 2.8, 4);          // hinten rechts
  stack(1.75, 2.95, 3);
  stack(2.45, -2.5, 5);        // vorne rechts
  stack(-2.4, 2.85, 2);        // hinten links
  // ein Reifen lehnt an der rechten Wand, einer liegt herum
  const lean = tire(2.78, 0.41, 0.4, false, Math.PI / 2, true);
  lean.rotation.z = 0.12;
  colliders.push({ x: 2.7, z: 0.4, r: 0.3 });
  tire(1.1, 0.12, -0.9, true, 0, true);

  // --- Metallschrank mit Lüftungsschlitzen ---
  const steel = M({ map: tex.metal(1, 2), color: 0x6c7a70 });
  const dark = M({ color: 0x141614 });
  const cab = new THREE.Group();
  cab.position.set(CAB.x, 0, CAB.z);
  scene.add(cab);
  const t = 0.03;
  box(CAB.d, CAB.h, t, steel, 0, CAB.h / 2 + 0.05, -CAB.w / 2, cab);             // Seiten
  box(CAB.d, CAB.h, t, steel, 0, CAB.h / 2 + 0.05, CAB.w / 2, cab);
  box(t, CAB.h, CAB.w, steel, -CAB.d / 2, CAB.h / 2 + 0.05, 0, cab);             // Rückwand
  box(CAB.d, t, CAB.w, steel, 0, CAB.h + 0.05, 0, cab);                          // Deckel
  box(CAB.d, 0.05, CAB.w, steel, 0, 0.025, 0, cab);                              // Sockel
  // zwei Türen vorne, mit dunklen Schlitzen oben und unten.
  // Ist man im Schrank, werden sie ausgeblendet und man schaut durch die Lamellen von innen.
  const cabDoors = new THREE.Group();
  cab.add(cabDoors);
  for (const side of [-1, 1]) {
    const dz = side * CAB.w / 4;
    box(t, CAB.h - 0.04, CAB.w / 2 - 0.02, steel, CAB.d / 2, CAB.h / 2 + 0.05, dz, cabDoors);
    for (let i = 0; i < 6; i++) {
      box(0.005, 0.025, CAB.w / 2 - 0.16, dark, CAB.d / 2 + 0.017, 1.55 + i * 0.07, dz, cabDoors);
      box(0.005, 0.025, CAB.w / 2 - 0.16, dark, CAB.d / 2 + 0.017, 0.25 + i * 0.07, dz, cabDoors);
    }
    box(0.03, 0.14, 0.02, dark, CAB.d / 2 + 0.03, 1.05, side * 0.06, cabDoors);   // Griffe
  }
  colliders.push({ minX: CAB.x - CAB.d / 2, maxX: CAB.x + CAB.d / 2, minZ: CAB.z - CAB.w / 2, maxZ: CAB.z + CAB.w / 2 });
  // Von innen: echte Lamellen in der Tür (bleiben fest an der Tür, wenn man sich umschaut).
  // Schmale Spalten dazwischen - durch die sieht man hinaus.
  const inSlats = new THREE.Group();
  inSlats.visible = false;
  cab.add(inSlats);
  const slatMat = look.applyTo(new THREE.MeshBasicMaterial({ color: 0x0b0c0b }));
  const slatEdge = look.applyTo(new THREE.MeshBasicMaterial({ color: 0x23251f }));
  const sx = CAB.d / 2 - 0.005;
  const slatGeo = new THREE.BoxGeometry(0.012, 0.024, CAB.w, 1, 1, 4);
  const lipGeo = new THREE.BoxGeometry(0.003, 0.003, CAB.w, 1, 1, 4);
  for (let y = 0.08; y < CAB.h + 0.04; y += 0.042) {
    const sl = new THREE.Mesh(slatGeo, slatMat);
    sl.position.set(sx, y, 0);
    sl.rotation.z = -0.4;              // schräg gestellt, wie echte Lüftungslamellen
    inSlats.add(sl);
    const lip = new THREE.Mesh(lipGeo, slatEdge);   // Licht fängt sich an der Kante
    lip.position.set(sx - 0.008, y + 0.012, 0);
    inSlats.add(lip);
  }
  // Mittelsteg zwischen den beiden Türen und Rahmen
  box(0.03, CAB.h, 0.02, slatMat, sx - 0.005, CAB.h / 2 + 0.05, 0, inSlats);
  box(0.03, CAB.h, 0.05, slatMat, sx - 0.005, CAB.h / 2 + 0.05, -CAB.w / 2 + 0.03, inSlats);
  box(0.03, CAB.h, 0.05, slatMat, sx - 0.005, CAB.h / 2 + 0.05, CAB.w / 2 - 0.03, inSlats);

  // --- Brechstange: liegt hinten links auf dem Boden, neben den Reifen ---
  const CROW = { x: -1.45, z: 2.75 };
  const crowbar = makeCrowbar(M);
  crowbar.position.set(CROW.x, 0.025, CROW.z);
  crowbar.rotation.set(Math.PI / 2, 0, 0.7);
  scene.add(crowbar);

  // --- Werkbank mit blutigen Messern (linke Wand, vorne) ---
  const BENCH = { x: -W / 2 + 0.32, z: -1.95, d: 0.6, l: 1.9, h: 0.9 };
  const wood = M({ color: 0x3b2c1e });
  box(BENCH.d, 0.06, BENCH.l, wood, BENCH.x, BENCH.h, BENCH.z);
  for (const [dx, dz] of [[-1, -1], [1, -1], [-1, 1], [1, 1]]) {
    box(0.06, BENCH.h, 0.06, wood, BENCH.x + dx * (BENCH.d / 2 - 0.05), BENCH.h / 2, BENCH.z + dz * (BENCH.l / 2 - 0.05));
  }
  box(BENCH.d - 0.1, 0.04, BENCH.l - 0.1, wood, BENCH.x, 0.25, BENCH.z);       // unteres Brett
  colliders.push({ minX: BENCH.x - BENCH.d / 2, maxX: BENCH.x + BENCH.d / 2, minZ: BENCH.z - BENCH.l / 2, maxZ: BENCH.z + BENCH.l / 2 });

  const steelBlade = M({ color: 0xa4a6a8 });
  const bloodMat = M({ color: 0x5a0606 });
  const handle = M({ color: 0x151210 });
  const knife = (x, z, rotY, len, wide) => {
    const k = new THREE.Group();
    k.position.set(x, BENCH.h + 0.035, z);
    k.rotation.y = rotY;
    const bw = wide ? 0.09 : 0.03;
    const blade = new THREE.Mesh(new THREE.BoxGeometry(len, 0.006, bw), steelBlade);
    blade.position.x = len / 2;
    k.add(blade);
    const red = new THREE.Mesh(new THREE.BoxGeometry(len * 0.6, 0.008, bw * 0.9), bloodMat);   // Blut auf der Klinge
    red.position.x = len * 0.62;
    k.add(red);
    const hd = new THREE.Mesh(new THREE.BoxGeometry(0.11, 0.02, 0.03), handle);
    hd.position.x = -0.055;
    k.add(hd);
    scene.add(k);
  };
  knife(BENCH.x + 0.05, BENCH.z - 0.55, 0.4, 0.22, false);
  knife(BENCH.x - 0.08, BENCH.z - 0.2, -0.9, 0.18, false);
  knife(BENCH.x + 0.1, BENCH.z + 0.25, 1.8, 0.2, true);       // Hackmesser
  knife(BENCH.x - 0.05, BENCH.z + 0.6, 2.9, 0.26, false);

  // Blut: auf der Werkbank, Tropfen vorne dran, Pfütze darunter, Hand an der Wand,
  // eine Schleifspur über den Boden zum Abfluss
  const decal = (kind, seed, w, h, x, y, z, rx, ry, rz = 0) => {
    const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), M({
      map: tex.blood(kind, seed), transparent: true, alphaTest: 0.4,
      polygonOffset: true, polygonOffsetFactor: -3, polygonOffsetUnits: -3,
    }));
    m.position.set(x, y, z);
    m.rotation.set(rx, ry, rz);
    scene.add(m);
    return m;
  };
  decal('pool', 31, 0.6, 0.9, BENCH.x, BENCH.h + 0.032, BENCH.z, -Math.PI / 2, 0, 0.3);
  decal('drips', 32, 0.9, 0.5, BENCH.x + BENCH.d / 2 + 0.005, BENCH.h - 0.26, BENCH.z - 0.1, 0, Math.PI / 2);
  decal('pool', 33, 1.2, 1.1, BENCH.x + 0.45, 0.004, BENCH.z - 0.1, -Math.PI / 2, 0, 1.1);
  decal('hand', 34, 0.32, 0.36, -W / 2 + 0.005, 1.45, BENCH.z + 0.35, 0, Math.PI / 2, 0.15);
  decal('smear', 35, 0.9, 0.6, -W / 2 + 0.005, 1.15, BENCH.z - 0.45, 0, Math.PI / 2, -0.2);
  decal('trail', 36, 0.5, 1.7, -1.6, 0.003, BENCH.z + 0.25, -Math.PI / 2, 0, -1.05);
  decal('trail', 37, 0.45, 1.5, -0.45, 0.003, -0.95, -Math.PI / 2, 0, -1.25);
  const drain = new THREE.Mesh(new THREE.CircleGeometry(0.16, 8), M({ color: 0x141414, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2 }));
  drain.rotation.x = -Math.PI / 2;
  drain.position.set(0.25, 0.002, -0.7);
  scene.add(drain);
  decal('pool', 38, 0.7, 0.7, 0.25, 0.0035, -0.7, -Math.PI / 2, 0, 0);

  let doorOpen = 0;

  return {
    scene,
    spawn: { x: 0.3, z: 2.2, yaw: 0 },     // hinten in der Garage, Blick zum Tor
    front: FRONT,
    // Schrank: wo man drin steht, wohin man schaut, und wo man davor steht
    cabinet: {
      inside: { x: CAB.x + 0.05, z: CAB.z },
      lookYaw: -Math.PI / 2,                    // Blick in den Raum (+x)
      outside: { x: CAB.x + CAB.d / 2 + 0.55, z: CAB.z },
    },
    crowbar: CROW,
    knives: { x: BENCH.x + BENCH.d / 2 + 0.5, z: BENCH.z },   // davor stehen
    // Glühbirne: 1 = an, 0 = aus
    setBulb(k) {
      light.intensity = 9 * k;
      bulb.material.color.setHex(k > 0.3 ? 0xffe2b0 : 0x2a2620);
    },
    setCrowbar(visible) {
      crowbar.visible = visible;
    },
    surfaceAt() {
      return 'asphalt';
    },
    collide(p, r) {
      for (const c of colliders) {
        if (c.r !== undefined) {
          const dx = p.x - c.x, dz = p.z - c.z, rr = c.r + r;
          const d2 = dx * dx + dz * dz;
          if (d2 < rr * rr && d2 > 1e-8) {
            const d = Math.sqrt(d2);
            p.x = c.x + (dx / d) * rr;
            p.z = c.z + (dz / d) * rr;
          }
        } else {
          const cx = Math.min(Math.max(p.x, c.minX), c.maxX);
          const cz = Math.min(Math.max(p.z, c.minZ), c.maxZ);
          const dx = p.x - cx, dz = p.z - cz;
          const d2 = dx * dx + dz * dz;
          if (d2 < r * r && d2 > 1e-8) {
            const d = Math.sqrt(d2);
            p.x = cx + (dx / d) * r;
            p.z = cz + (dz / d) * r;
          } else if (d2 <= 1e-8) {
            p.x = c.maxX + r;    // steckt drin -> nach vorne raus
          }
        }
      }
      p.x = Math.min(Math.max(p.x, -W / 2 + r), W / 2 - r);
      p.z = Math.min(Math.max(p.z, FRONT + r), D / 2 - r);
    },
    // Spieler im Schrank: Türen ausblenden, damit man hinaussehen kann
    setHidden(h) {
      cabDoors.visible = !h;
      inSlats.visible = h && !this.noSlats;
    },
    noSlats: false,     // nur für Bilder: ohne Lamellen
    // 0 = zu, 1 = ganz offen (das Tor rollt nach oben)
    setDoor(open) {
      doorOpen = Math.min(Math.max(open, 0), 1);
      door.scale.y = Math.max(0.03, 1 - doorOpen);
      gap.visible = doorOpen < 0.02;
      moon.intensity = 35 * Math.min(1, doorOpen * 2.2);
    },
    get doorOpen() {
      return doorOpen;
    },
    update() {},
  };
}
