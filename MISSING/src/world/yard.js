// Draußen vor der Garage: der Hof des Mannes. Hierhin kriecht man unter dem Tor durch.
//
//   - hinter einem: die Garage (Tor ein Stück aufgebogen, drinnen brennt die Birne)
//   - links: sein Haus. Ein Fenster brennt, manchmal steht er darin.
//   - auf der Einfahrt: sein altes Auto (damit hat er dich hergebracht)
//   - vorne, am Ende der Kieseinfahrt: die Straße mit einer Laterne = die Flucht
//
// Blickrichtung beim Rauskriechen ist -z (zur Straße). x < 0 ist links.
import * as THREE from 'three';
import { rng, tex } from './textures.js';

const NIGHT = 0x0c1016;
// Die Einfahrt ist lang (fast 90 m): wer einfach losrennt, den hört er und holt ihn ein.
export const ROAD_Z = -91.3;          // ab hier ist man auf der Straße = entkommen
const GARAGE = { minX: -3.2, maxX: 3.2, minZ: -3.55, maxZ: 3.8, h: 3.0 };
const HOUSE = { minX: -17, maxX: -7, minZ: -22, maxZ: -10, h: 4.6 };
const CAR = { minX: -0.6, maxX: 1.2, minZ: -15.3, maxZ: -10.7 };
const BOUNDS = { minX: -23, maxX: 21, minZ: -100, maxZ: 8 };

export function buildYard(look) {
  const scene = new THREE.Scene();
  scene.background = new THREE.Color(NIGHT);
  scene.fog = new THREE.FogExp2(NIGHT, 0.055);
  scene.add(new THREE.HemisphereLight(0x3a4a70, 0x0b0a08, 6.5));
  const moon = new THREE.DirectionalLight(0x8090c0, 0.45);
  moon.position.set(-40, 80, -60);
  scene.add(moon);

  const rand = rng(1972);
  const M = (o) => look.applyTo(new THREE.MeshLambertMaterial(o));
  const B = (o) => look.applyTo(new THREE.MeshBasicMaterial(o));
  const seg = (s) => Math.max(1, Math.ceil(s / 3));
  const box = (w, h, d, mat, x, y, z, parent = scene) => {
    const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d, seg(w), seg(h), seg(d)), mat);
    m.position.set(x, y, z);
    parent.add(m);
    return m;
  };
  // flache Fläche in 5-m-Stücken (sonst kippt sie beim Wackel-Effekt)
  const flat = (w, l, mat, x, z, y = 0) => {
    const geo = new THREE.PlaneGeometry(w, l, Math.max(1, Math.round(w / 5)), Math.max(1, Math.round(l / 5)));
    const m = new THREE.Mesh(geo, mat);
    m.rotation.x = -Math.PI / 2;
    m.position.set(x, y, z);
    scene.add(m);
    return m;
  };

  const colliders = [];      // Spieler und Mann laufen nicht hindurch
  const blockers = [];       // dahinter sieht er dich nicht
  const solid = (b) => { colliders.push(b); blockers.push(b); };

  // --- Boden ---
  const over = { polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2 };
  flat(90, 125, M({ map: tex.grass(45, 62) }), 0, -47.5);
  const gravel = M({ map: tex.gravel(2, 36), ...over });
  flat(4.4, 87.5, gravel, 0, -47.25, 0.002);                       // Kieseinfahrt
  flat(4.8, 2, M({ map: tex.gravel(2, 1), ...over }), -4.6, -16.5, 0.002);   // Weg zur Haustür
  flat(90, 8, M({ map: tex.asphalt(22, 2), ...over }), 0, -95, 0.003);       // Straße
  flat(90, 0.1, M({ color: 0xa88a2a, polygonOffset: true, polygonOffsetFactor: -4, polygonOffsetUnits: -4 }), 0, -95.1, 0.005);
  flat(90, 0.1, M({ color: 0xa88a2a, polygonOffset: true, polygonOffsetFactor: -4, polygonOffsetUnits: -4 }), 0, -94.85, 0.005);

  // --- Garage von außen ---
  const blocks = M({ map: tex.blocks(7.4 / 1.6, GARAGE.h / 0.8) });
  const gw = GARAGE.maxX - GARAGE.minX, gd = GARAGE.maxZ - GARAGE.minZ;
  const gx = (GARAGE.minX + GARAGE.maxX) / 2, gz = (GARAGE.minZ + GARAGE.maxZ) / 2;
  box(0.25, GARAGE.h, gd, blocks, GARAGE.minX + 0.125, GARAGE.h / 2, gz);
  box(0.25, GARAGE.h, gd, blocks, GARAGE.maxX - 0.125, GARAGE.h / 2, gz);
  box(gw, GARAGE.h, 0.25, blocks, gx, GARAGE.h / 2, GARAGE.maxZ - 0.125);
  box(gw + 0.3, 0.15, gd + 0.3, M({ color: 0x23211f }), gx, GARAGE.h + 0.07, gz);   // Flachdach
  // vorne: Mauer um das Tor, das Tor ist ein Stück hochgebogen
  const doorH = 2.45, doorW = 5.4, gap = 0.85;
  box(0.3, GARAGE.h, 0.25, blocks, -2.95, GARAGE.h / 2, GARAGE.minZ + 0.125);
  box(0.3, GARAGE.h, 0.25, blocks, 2.95, GARAGE.h / 2, GARAGE.minZ + 0.125);
  box(gw, GARAGE.h - doorH, 0.25, blocks, 0, doorH + (GARAGE.h - doorH) / 2, GARAGE.minZ + 0.125);
  const door = box(doorW, doorH - gap, 0.06, M({ map: tex.garageDoor(1, (doorH - gap) / 0.5) }), 0, gap + (doorH - gap) / 2, GARAGE.minZ + 0.2);
  door.rotation.x = -0.06;     // unten etwas verbogen
  // durch den Spalt sieht man das warme Licht der Glühbirne
  const inside = new THREE.Mesh(new THREE.PlaneGeometry(doorW, gap), B({ color: 0x3b2a14 }));
  inside.position.set(0, gap / 2, GARAGE.minZ + 0.6);
  inside.rotation.y = Math.PI;
  scene.add(inside);
  const glow = new THREE.PointLight(0xffb060, 4, 6, 1.6);
  glow.position.set(0, 0.35, GARAGE.minZ - 0.4);
  scene.add(glow);
  solid({ ...GARAGE });

  // --- das Haus ---
  const hw = HOUSE.maxX - HOUSE.minX, hd = HOUSE.maxZ - HOUSE.minZ;
  const hx = (HOUSE.minX + HOUSE.maxX) / 2, hz = (HOUSE.minZ + HOUSE.maxZ) / 2;
  box(hw, HOUSE.h, hd, M({ map: tex.siding(hd / 2, HOUSE.h / 1.2) }), hx, HOUSE.h / 2, hz);
  box(hw + 0.4, 0.3, hd + 0.4, M({ color: 0x2b2a26 }), hx, 0.15, hz);                 // Sockel
  // Satteldach (First läuft entlang z)
  const roofGeo = new THREE.CylinderGeometry(1, 1, hd + 0.8, 3, 4);
  roofGeo.rotateX(Math.PI / 2);
  const roof = new THREE.Mesh(roofGeo, M({ map: tex.shingles(4, 6) }));
  roof.scale.set((hw / 2 + 0.5) / 0.866, 2.2 / 1.5, 1);   // 2,2 m hoch
  roof.position.set(hx, HOUSE.h + 0.733, hz);
  roof.rotation.z = Math.PI;      // Spitze nach oben
  scene.add(roof);
  box(0.5, 1.6, 0.5, M({ map: tex.blocks(1, 2) }), hx - 2, HOUSE.h + 1.6, hz + 3);   // Kamin
  solid({ ...HOUSE });

  // Fenster auf der Seite zur Einfahrt (+x) und vorne zur Straße (-z)
  const winLit = B({ map: tex.houseWindow(true) });
  const winFig = B({ map: tex.houseWindow(true, true) });
  const winDark = M({ map: tex.houseWindow(false), color: 0x9098a8 });
  const winGeo = new THREE.PlaneGeometry(1.0, 1.25);
  const addWin = (mat, x, z, rotY) => {
    const w = new THREE.Mesh(winGeo, mat);
    w.position.set(x, 1.75, z);
    w.rotation.y = rotY;
    scene.add(w);
    return w;
  };
  const watchWin = addWin(winFig, HOUSE.maxX + 0.02, -12.2, Math.PI / 2);   // hier steht er manchmal
  addWin(winDark, HOUSE.maxX + 0.02, -20.2, Math.PI / 2);
  addWin(winLit, -10.2, HOUSE.minZ - 0.02, Math.PI);
  addWin(winDark, -14.5, HOUSE.minZ - 0.02, Math.PI);
  for (const [x, z] of [[HOUSE.maxX + 1.2, -12.2], [-10.2, HOUSE.minZ - 1.2]]) {
    const l = new THREE.PointLight(0xffb860, 5, 7, 1.6);
    l.position.set(x, 1.6, z);
    scene.add(l);
  }

  // Haustür auf der +x-Seite, mit kleinem Vordach und Lampe
  const DOOR = { x: HOUSE.maxX, z: -16.5 };
  const doorway = new THREE.Mesh(new THREE.PlaneGeometry(0.95, 2.05), B({ color: 0x2b1c0c }));
  doorway.position.set(DOOR.x + 0.015, 1.03, DOOR.z);
  doorway.rotation.y = Math.PI / 2;
  scene.add(doorway);
  const hinge = new THREE.Group();
  hinge.position.set(DOOR.x + 0.04, 0, DOOR.z + 0.475);
  scene.add(hinge);
  box(0.05, 2.05, 0.95, M({ color: 0x3a2418 }), 0.02, 1.03, -0.475, hinge);
  box(0.06, 0.06, 0.06, M({ color: 0x8a7a50 }), 0.06, 1.0, -0.85, hinge);          // Klinke
  box(1.4, 0.1, 1.8, M({ color: 0x2b2a26 }), DOOR.x + 0.7, 2.45, DOOR.z);           // Vordach
  box(1.4, 0.18, 1.8, M({ color: 0x3a3933 }), DOOR.x + 0.7, 0.09, DOOR.z);          // Stufe
  colliders.push({ minX: DOOR.x, maxX: DOOR.x + 1.4, minZ: DOOR.z - 0.9, maxZ: DOOR.z + 0.9, step: true });
  // Hintertür auf der -x-Seite (von innen zu öffnen)
  const BACK = { x: HOUSE.minX, z: -16.5 };
  const backway = new THREE.Mesh(new THREE.PlaneGeometry(0.95, 2.05), B({ color: 0x1a1208 }));
  backway.position.set(BACK.x - 0.015, 1.03, BACK.z);
  backway.rotation.y = -Math.PI / 2;
  scene.add(backway);
  const backHinge = new THREE.Group();
  backHinge.position.set(BACK.x - 0.04, 0, BACK.z - 0.475);
  scene.add(backHinge);
  box(0.05, 2.05, 0.95, M({ color: 0x3a2418 }), -0.02, 1.03, 0.475, backHinge);
  box(0.06, 0.06, 0.06, M({ color: 0x8a7a50 }), -0.06, 1.0, 0.85, backHinge);
  box(1.0, 0.16, 1.2, M({ color: 0x3a3933 }), BACK.x - 0.5, 0.08, BACK.z);
  const bulbOff = M({ color: 0x3a3830 });
  const bulbOn = B({ color: 0xfff0c0, fog: false });
  const porchBulb = box(0.14, 0.14, 0.14, bulbOff, DOOR.x + 0.12, 2.2, DOOR.z - 0.75);
  const porch = new THREE.PointLight(0xffd890, 0, 12, 1.4);
  porch.position.set(DOOR.x + 0.6, 2.2, DOOR.z - 0.4);
  scene.add(porch);

  // --- sein Auto (dunkelrot, alt) ---
  const paint = M({ color: 0x3a1614 });
  const glass = M({ color: 0x0e1216 });
  const car = new THREE.Group();
  const cx = (CAR.minX + CAR.maxX) / 2, cz = (CAR.minZ + CAR.maxZ) / 2;
  car.position.set(cx, 0, cz);
  scene.add(car);
  box(1.8, 0.62, 4.6, paint, 0, 0.62, 0, car);
  box(1.6, 0.5, 2.3, glass, 0, 1.17, 0.25, car);
  box(1.62, 0.06, 2.1, paint, 0, 1.44, 0.25, car);
  box(1.82, 0.12, 0.1, M({ color: 0x777a7c }), 0, 0.42, -2.33, car);     // Stoßstangen
  box(1.82, 0.12, 0.1, M({ color: 0x777a7c }), 0, 0.42, 2.33, car);
  const wheelGeo = new THREE.CylinderGeometry(0.34, 0.34, 0.24, 8);
  wheelGeo.rotateZ(Math.PI / 2);
  const rubber = M({ color: 0x151515 });
  for (const [x, z] of [[-0.85, -1.45], [0.85, -1.45], [-0.85, 1.45], [0.85, 1.45]]) {
    const w = new THREE.Mesh(wheelGeo, rubber);
    w.position.set(x, 0.34, z);
    car.add(w);
  }
  solid({ ...CAR });

  // --- Straßenlaterne und Briefkasten am Ende der Einfahrt ---
  const metal = M({ map: tex.metal(), color: 0x6a6a6a });
  box(0.16, 7, 0.16, metal, 4.4, 3.5, -90.6);
  box(0.12, 0.12, 2.0, metal, 4.4, 6.95, -91.6);
  box(0.42, 0.2, 0.9, B({ color: 0xffc070, fog: false }), 4.4, 6.8, -92.5);
  const lamp = new THREE.SpotLight(0xffa850, 170, 24, 0.95, 0.7, 1.5);
  lamp.position.set(4.4, 6.7, -92.5);
  lamp.target.position.set(3.4, 0, -92.5);
  scene.add(lamp, lamp.target);
  colliders.push({ x: 4.4, z: -90.6, r: 0.15 });
  box(0.08, 1.1, 0.08, M({ color: 0x3a2a1c }), -3.0, 0.55, -89.8);
  box(0.28, 0.3, 0.5, M({ color: 0x4a4e4c }), -3.0, 1.2, -89.8);

  // --- Bäume: Wald ringsum, ein paar im Hof. Büsche zum Verstecken. ---
  const trunkGeo = new THREE.CylinderGeometry(0.08, 0.14, 1, 5);
  trunkGeo.translate(0, 0.5, 0);
  const coneGeo = new THREE.ConeGeometry(1, 1, 6);
  coneGeo.translate(0, 0.5, 0);
  const trees = [];
  const free = (x, z) => !(x > -19 && x < -5 && z > -24 && z < -8)
    && !(x > -4 && x < 4 && z > -6 && z < 6) && !(z < -90 && z > -100) && !(Math.abs(x) < 3.5 && z < -2);
  for (let i = 0; i < 2200 && trees.length < 420; i++) {
    const x = -44 + rand() * 88, z = -112 + rand() * 128;
    const edge = x < -24 || x > 22 || z > 9 || z < -101;
    if (!edge || !free(x, z)) continue;
    trees.push([x, z]);
  }
  const yardTrees = [[8.5, -6.5], [11, -21], [-9.5, -31], [12, -40], [-14, -42], [9, -46.5], [-19, -5], [16, -12],
    [-10, -53], [13, -58], [-15, -63], [8.5, -67], [-9, -72], [15, -76], [-13, -82], [10, -85], [-18, -88]];
  for (const t of yardTrees) trees.push(t);
  const o = new THREE.Object3D();
  const trunks = new THREE.InstancedMesh(trunkGeo, M({ map: tex.bark() }), trees.length);
  const needles = M({ map: tex.needles() });
  const lower = new THREE.InstancedMesh(coneGeo, needles, trees.length);
  const upper = new THREE.InstancedMesh(coneGeo, needles, trees.length);
  trees.forEach(([x, z], i) => {
    const h = 1.8 + rand() * 1.6, r = 1.2 + rand() * 1.1, ch = 4 + rand() * 3.5;
    o.position.set(x, 0, z);
    o.rotation.set(0, rand() * 6, 0);
    o.scale.set(1, h, 1);
    o.updateMatrix();
    trunks.setMatrixAt(i, o.matrix);
    o.position.y = h * 0.7;
    o.scale.set(r, ch, r);
    o.updateMatrix();
    lower.setMatrixAt(i, o.matrix);
    o.position.y = h * 0.7 + ch * 0.45;
    o.scale.set(r * 0.62, ch * 0.75, r * 0.62);
    o.updateMatrix();
    upper.setMatrixAt(i, o.matrix);
    colliders.push({ x, z, r: 0.3 });
    blockers.push({ x, z, r: 0.35 });
  });
  scene.add(trunks, lower, upper);

  // dichte Büsche: man kann sich dahinter ducken
  const bushes = [[5.6, -23.5], [-4.8, -30.5], [5.4, -36.5], [-5.2, -43], [7.6, -14.5], [-4.4, -8.5], [-12, -27], [10.5, -30],
    [5.2, -51], [-5.0, -57.5], [5.6, -64], [-5.4, -70.5], [5.0, -77], [-5.2, -83], [11, -71], [-11, -76]];
  const bushGeo = new THREE.IcosahedronGeometry(1, 0);
  const bushMat = M({ map: tex.needles(), color: 0x9aa088 });
  for (const [x, z] of bushes) {
    for (let k = 0; k < 3; k++) {
      const b = new THREE.Mesh(bushGeo, bushMat);
      b.position.set(x + (rand() - 0.5) * 0.9, 0.55 + rand() * 0.3, z + (rand() - 0.5) * 0.9);
      b.rotation.set(rand() * 3, rand() * 3, rand() * 3);
      const s = 0.75 + rand() * 0.35;
      b.scale.set(s * 1.2, s * 1.05, s);
      scene.add(b);
    }
    colliders.push({ x, z, r: 0.95 });
    blockers.push({ x, z, r: 1.15 });
  }

  // --- Himmel ---
  const sky = new THREE.Group();
  const starPos = [];
  for (let i = 0; i < 220; i++) {
    const a = rand() * Math.PI * 2, e = 0.15 + rand() * 1.3;
    starPos.push(Math.cos(a) * Math.cos(e) * 150, Math.sin(e) * 150, Math.sin(a) * Math.cos(e) * 150);
  }
  const starGeo = new THREE.BufferGeometry();
  starGeo.setAttribute('position', new THREE.Float32BufferAttribute(starPos, 3));
  sky.add(new THREE.Points(starGeo, new THREE.PointsMaterial({ color: 0x8a90a8, size: 1, sizeAttenuation: false, fog: false })));
  const moonDisc = new THREE.Mesh(new THREE.CircleGeometry(5, 10), new THREE.MeshBasicMaterial({ color: 0xb8b9a8, fog: false }));
  moonDisc.position.set(-60, 70, -110);
  moonDisc.lookAt(0, 0, 0);
  sky.add(moonDisc);
  scene.add(sky);

  // --- das Auto am Ende (kommt die Straße entlang) ---
  const passing = new THREE.Group();
  passing.visible = false;
  scene.add(passing);
  box(4.4, 0.62, 1.8, M({ color: 0x1c1e22 }), 0, 0.62, 0, passing);
  box(2.2, 0.5, 1.6, glass, -0.2, 1.17, 0, passing);
  const headMat = B({ color: 0xfff6d8, fog: false });
  box(0.05, 0.2, 0.3, headMat, 2.22, 0.66, -0.6, passing);
  box(0.05, 0.2, 0.3, headMat, 2.22, 0.66, 0.6, passing);
  const beams = new THREE.SpotLight(0xfff2d0, 0, 45, 0.5, 0.5, 1.2);
  beams.position.set(2.3, 0.8, 0);
  beams.target.position.set(14, 0, 0);
  passing.add(beams, beams.target);

  // Linie a->b frei? (Häuser, Auto, Garage, Bäume, Büsche)
  function segBox(ax, az, bx, bz, b) {
    let t0 = 0, t1 = 1;
    const dx = bx - ax, dz = bz - az;
    for (const [p, q] of [[-dx, ax - b.minX], [dx, b.maxX - ax], [-dz, az - b.minZ], [dz, b.maxZ - az]]) {
      if (p === 0) { if (q < 0) return false; continue; }
      const r = q / p;
      if (p < 0) { if (r > t1) return false; if (r > t0) t0 = r; } else { if (r < t0) return false; if (r < t1) t1 = r; }
    }
    return true;
  }
  function segCircle(ax, az, bx, bz, c) {
    const dx = bx - ax, dz = bz - az;
    const l2 = dx * dx + dz * dz || 1e-9;
    const t = Math.min(1, Math.max(0, ((c.x - ax) * dx + (c.z - az) * dz) / l2));
    const px = ax + dx * t - c.x, pz = az + dz * t - c.z;
    return px * px + pz * pz < c.r * c.r;
  }

  return {
    carDoor: { x: CAR.minX - 0.55, z: -12.0 },   // Fahrertür (links)
    scene,
    spawn: { x: 0, z: GARAGE.minZ - 0.75, yaw: 0 },
    roadZ: ROAD_Z,
    door: { x: DOOR.x + 0.6, z: DOOR.z },          // wo er herauskommt
    backDoor: { x: BACK.x - 0.8, z: BACK.z },      // davor stehen (Hintertür)
    garageFront: { x: 0, z: GARAGE.minZ - 1.4 },   // wo er nach dir schaut
    passing,

    surfaceAt(x, z) {
      if (z < -90.9 && z > -99) return 'asphalt';
      if (Math.abs(x) < 2.2 && z < GARAGE.minZ && z > -91) return 'gravel';
      if (x < -2.2 && x > -7 && Math.abs(z - DOOR.z) < 1) return 'gravel';
      return 'grass';
    },

    collide(p, r) {
      for (const c of colliders) {
        if (c.step) continue;
        if (c.r !== undefined) {
          const dx = p.x - c.x, dz = p.z - c.z, rr = c.r + r;
          if (dx > rr || dx < -rr || dz > rr || dz < -rr) continue;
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
          if (d2 >= r * r) continue;
          if (d2 > 1e-8) {
            const d = Math.sqrt(d2);
            p.x = cx + (dx / d) * r;
            p.z = cz + (dz / d) * r;
          } else {
            const l = p.x - c.minX, rt = c.maxX - p.x, b = p.z - c.minZ, f = c.maxZ - p.z;
            const m = Math.min(l, rt, b, f);
            if (m === l) p.x = c.minX - r;
            else if (m === rt) p.x = c.maxX + r;
            else if (m === b) p.z = c.minZ - r;
            else p.z = c.maxZ + r;
          }
        }
      }
      p.x = Math.min(Math.max(p.x, BOUNDS.minX), BOUNDS.maxX);
      p.z = Math.min(Math.max(p.z, BOUNDS.minZ), BOUNDS.maxZ);
    },

    clearLine(ax, az, bx, bz) {
      for (const b of blockers) {
        if (b.r !== undefined ? segCircle(ax, az, bx, bz, b) : segBox(ax, az, bx, bz, b)) return false;
      }
      return true;
    },

    // steht er im Fenster?
    setWindowFigure(on) {
      watchWin.material = on ? winFig : winLit;
    },
    get windowFigure() {
      return watchWin.material === winFig;
    },
    setPorch(on) {
      porch.intensity = on ? 14 : 0;
      porchBulb.material = on ? bulbOn : bulbOff;
    },
    // 0 = zu, 1 = offen (geht nach außen auf)
    setHouseDoor(open) {
      hinge.rotation.y = -open * 1.6;
    },
    setBackDoor(open) {
      backHinge.rotation.y = -open * 1.6;
    },
    setBeams(i) {
      beams.intensity = i;
    },

    update(dt, camera) {
      sky.position.copy(camera.position);
    },
  };
}
