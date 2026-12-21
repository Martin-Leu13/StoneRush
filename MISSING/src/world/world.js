// Die Welt: eine Schnellstraße in der Nacht, links und rechts Wald.
// Die Straße läuft entlang der Z-Achse. x = 0 ist die Mitte der Straße.
import * as THREE from 'three';
import { rng, tex } from './textures.js';
import { addProps } from './props.js';

export const ROAD_HALF = 7;      // Asphalt geht von x = -7 bis 7
export const SHOULDER = 9.5;     // danach Schotter bis 9.5, dann Gras
const LENGTH = 600;
const NIGHT = 0x0c1016;    // Nebelfarbe: Bäume heben sich als Schatten davon ab

export function buildWorld(scene, look) {
  const colliders = [];
  const ctx = {
    scene,
    rand: rng(1971),
    // Material mit Wackel-Effekt
    M: (opts) => look.applyTo(new THREE.MeshLambertMaterial(opts)),
    B: (opts) => look.applyTo(new THREE.MeshBasicMaterial(opts)),
    box(x, z, w, d) {
      colliders.push({ minX: x - w / 2, maxX: x + w / 2, minZ: z - d / 2, maxZ: z + d / 2 });
    },
    circle(x, z, r) {
      colliders.push({ x, z, r });
    },
    // Bereiche ohne Bäume (Brücke, Schild, Haltestelle …)
    clearings: [],
    litSpots: [],      // wo eine Laterne den Boden beleuchtet
    lamps: [],         // Laternen, die flackern können
    booth: null,       // Telefonzelle
  };

  scene.background = new THREE.Color(NIGHT);
  scene.fog = new THREE.FogExp2(NIGHT, 0.045);
  scene.add(new THREE.HemisphereLight(0x3a4a70, 0x0b0a08, 9.0));
  const moon = new THREE.DirectionalLight(0x8090c0, 0.4);
  moon.position.set(-40, 80, -60);
  scene.add(moon);

  addProps(ctx);       // zuerst: legt die Lichtungen fest
  addGround(ctx);
  addRoad(ctx);
  addForest(ctx);
  const sky = addSky(ctx);

  const bounds = { minX: -58, maxX: 58, minZ: -285, maxZ: 285 };

  return {
    // man steigt hier aus dem Bus aus (der Bus steht rechts, man schaut zu ihm)
    spawn: { x: -9.2, z: 14.4, yaw: -0.62 },
    bounds,
    litSpots: ctx.litSpots,
    lamps: ctx.lamps,
    booth: ctx.booth,
    extraCollide: null,     // z.B. der Bus, solange er da steht

    surfaceAt(x, z) {
      const a = Math.abs(x);
      if (a < ROAD_HALF) return 'asphalt';
      if (a < SHOULDER) return 'gravel';
      return 'grass';
    },

    // Schiebt den Spieler aus Bäumen, Wänden und Masten heraus.
    collide(p, r) {
      for (const c of colliders) {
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
      if (this.extraCollide) this.extraCollide(p, r);
      p.x = Math.min(Math.max(p.x, bounds.minX), bounds.maxX);
      p.z = Math.min(Math.max(p.z, bounds.minZ), bounds.maxZ);
    },

    update(dt, camera) {
      sky.position.copy(camera.position);
    },
  };
}

// Flache Fläche, in ~5-Meter-Stücke geteilt. Große Flächen würden durch den
// Wackel-Effekt sonst als Ganzes kippen. Alle Flächen haben ihre Kanten an
// denselben Stellen, damit keine Lücken entstehen.
const TILE = 5;
function flat(ctx, w, l, mat, x, z, y) {
  const geo = new THREE.PlaneGeometry(w, l, Math.max(1, Math.round(w / TILE)), Math.max(1, Math.round(l / TILE)));
  const m = new THREE.Mesh(geo, mat);
  m.rotation.x = -Math.PI / 2;
  m.position.set(x, y, z);
  ctx.scene.add(m);
  return m;
}

function addGround(ctx) {
  // Gras links und rechts, ab dem Schotter bis 70 m nach außen (nicht unter der Straße)
  const w = 70 - SHOULDER;
  const grass = ctx.M({ map: tex.grass(w / 2, LENGTH / 2) });
  flat(ctx, w, LENGTH, grass, -(SHOULDER + w / 2), 0, 0);
  flat(ctx, w, LENGTH, grass, SHOULDER + w / 2, 0, 0);
}

function addRoad(ctx) {
  const { M, rand } = ctx;
  flat(ctx, ROAD_HALF * 2, LENGTH, M({ map: tex.asphalt(ROAD_HALF * 2 / 4, LENGTH / 4) }), 0, 0, 0);
  const gravel = M({ map: tex.gravel(1, LENGTH / 2.5) });
  const sw = SHOULDER - ROAD_HALF;
  flat(ctx, sw, LENGTH, gravel, -(ROAD_HALF + sw / 2), 0, 0);
  flat(ctx, sw, LENGTH, gravel, ROAD_HALF + sw / 2, 0, 0);

  const lineOpts = { polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2 };
  const yellow = M({ color: 0xa88a2a, ...lineOpts });
  const white = M({ color: 0xb8b4a2, ...lineOpts });

  // doppelte gelbe Mittellinie
  flat(ctx, 0.1, LENGTH, yellow, -0.13, 0, 0.004);
  flat(ctx, 0.1, LENGTH, yellow, 0.13, 0, 0.004);
  // weiße Randlinien
  flat(ctx, 0.12, LENGTH, white, -(ROAD_HALF - 0.3), 0, 0.004);
  flat(ctx, 0.12, LENGTH, white, ROAD_HALF - 0.3, 0, 0.004);

  // gestrichelte Linien zwischen den Spuren, manche abgefahren
  const dashGeo = new THREE.PlaneGeometry(0.12, 3);
  dashGeo.rotateX(-Math.PI / 2);
  const positions = [];
  for (const x of [-3.5, 3.5]) {
    for (let z = -LENGTH / 2 + 3; z < LENGTH / 2; z += 12) {
      if (rand() > 0.12) positions.push([x, z]);
    }
  }
  const dashes = new THREE.InstancedMesh(dashGeo, white, positions.length);
  const m = new THREE.Matrix4();
  positions.forEach(([x, z], i) => {
    m.makeTranslation(x, 0.004, z);
    dashes.setMatrixAt(i, m);
  });
  ctx.scene.add(dashes);
}

function inClearing(ctx, x, z) {
  return ctx.clearings.some(c => x > c.minX && x < c.maxX && z > c.minZ && z < c.maxZ);
}

function addForest(ctx) {
  const { rand, M } = ctx;
  const trunkGeo = new THREE.CylinderGeometry(0.08, 0.14, 1, 5);
  trunkGeo.translate(0, 0.5, 0);
  const coneGeo = new THREE.ConeGeometry(1, 1, 6);
  coneGeo.translate(0, 0.5, 0);
  const bushGeo = new THREE.IcosahedronGeometry(1, 0);

  const trees = [];
  for (let tries = 0; tries < 4000 && trees.length < 2300; tries++) {
    const side = rand() < 0.5 ? -1 : 1;
    const x = side * (12.5 + rand() * 46);
    const z = -LENGTH / 2 + 5 + rand() * (LENGTH - 10);
    if (inClearing(ctx, x, z)) continue;
    trees.push({ x, z, dead: rand() < 0.06 });
  }

  const trunks = new THREE.InstancedMesh(trunkGeo, M({ map: tex.bark() }), trees.length);
  const needleMat = M({ map: tex.needles() });
  const lower = new THREE.InstancedMesh(coneGeo, needleMat, trees.length);
  const upper = new THREE.InstancedMesh(coneGeo, needleMat, trees.length);

  const o = new THREE.Object3D();
  const col = new THREE.Color();
  trees.forEach((t, i) => {
    const h = t.dead ? 5 + rand() * 4 : 1.8 + rand() * 1.6;
    const r = 1.2 + rand() * 1.1;
    const ch = 4 + rand() * 3.5;
    const rot = rand() * Math.PI * 2;
    const tilt = (rand() - 0.5) * 0.06;

    o.position.set(t.x, 0, t.z);
    o.rotation.set(tilt, rot, tilt);
    o.scale.set(t.dead ? 1.3 : 1, h, t.dead ? 1.3 : 1);
    o.updateMatrix();
    trunks.setMatrixAt(i, o.matrix);

    if (t.dead) {
      o.scale.set(0, 0, 0);
    } else {
      o.position.y = h * 0.7;
      o.scale.set(r, ch, r);
    }
    o.updateMatrix();
    lower.setMatrixAt(i, o.matrix);

    if (!t.dead) {
      o.position.y = h * 0.7 + ch * 0.45;
      o.scale.set(r * 0.62, ch * 0.75, r * 0.62);
    }
    o.updateMatrix();
    upper.setMatrixAt(i, o.matrix);

    col.setRGB(0.75 + rand() * 0.4, 0.75 + rand() * 0.4, 0.7 + rand() * 0.35);
    lower.setColorAt(i, col);
    upper.setColorAt(i, col);

    ctx.circle(t.x, t.z, 0.3);
  });
  ctx.scene.add(trunks, lower, upper);

  // Büsche am Waldrand (man kann durchlaufen)
  const bushes = [];
  for (let tries = 0; tries < 900 && bushes.length < 420; tries++) {
    const side = rand() < 0.5 ? -1 : 1;
    const x = side * (10.3 + rand() * 4);
    const z = -LENGTH / 2 + rand() * LENGTH;
    if (inClearing(ctx, x, z)) continue;
    bushes.push([x, z]);
  }
  const bushMesh = new THREE.InstancedMesh(bushGeo, M({ map: tex.needles(), color: 0x9aa088 }), bushes.length);
  bushes.forEach(([x, z], i) => {
    o.position.set(x, 0.15, z);
    o.rotation.set(rand(), rand() * 6, rand());
    const s = 0.5 + rand() * 0.8;
    o.scale.set(s * (1 + rand() * 0.6), s * (0.5 + rand() * 0.4), s);
    o.updateMatrix();
    bushMesh.setMatrixAt(i, o.matrix);
  });
  ctx.scene.add(bushMesh);
}

function addSky(ctx) {
  const { rand } = ctx;
  const sky = new THREE.Group();

  const starPos = [];
  for (let i = 0; i < 220; i++) {
    const a = rand() * Math.PI * 2;
    const e = 0.15 + rand() * 1.3;
    starPos.push(Math.cos(a) * Math.cos(e) * 150, Math.sin(e) * 150, Math.sin(a) * Math.cos(e) * 150);
  }
  const starGeo = new THREE.BufferGeometry();
  starGeo.setAttribute('position', new THREE.Float32BufferAttribute(starPos, 3));
  sky.add(new THREE.Points(starGeo, new THREE.PointsMaterial({
    color: 0x8a90a8, size: 1, sizeAttenuation: false, fog: false,
  })));

  const moon = new THREE.Mesh(
    new THREE.CircleGeometry(5, 10),
    new THREE.MeshBasicMaterial({ color: 0xb8b9a8, fog: false }),
  );
  moon.position.set(-60, 70, -110);
  moon.lookAt(0, 0, 0);
  sky.add(moon);

  sky.renderOrder = -1;
  ctx.scene.add(sky);
  return sky;
}
