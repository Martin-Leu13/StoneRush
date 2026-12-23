// Dinge an der Straße: Laternen, Leitplanke, Bushaltestelle, Telefonzelle, Brücke, Schild.
import * as THREE from 'three';
import { tex } from './textures.js';

const ROAD_HALF = 7;             // wie in world.js: Asphalt geht bis x = 7

let mats;

function materials(ctx) {
  const { M, B } = ctx;
  return {
    metal: M({ map: tex.metal() }),
    panel: M({ map: tex.metal(4, 3), color: 0x9a9890 }),
    darkMetal: M({ map: tex.metal(), color: 0x6a6a6a }),
    concrete: M({ map: tex.concrete() }),
    lampOn: B({ color: 0xffc070, fog: false }),
    lampOff: M({ color: 0x2a2a26 }),
    glass: M({ color: 0x8fa4b0, transparent: true, opacity: 0.28, depthWrite: false }),
    boothRed: M({ color: 0x6e1c18 }),
    booth: B({ color: 0xd8e2e8 }),
    sign: M({ color: 0x0d4f2e }),
  };
}

function block(ctx, w, h, d, mat, x, y, z, collide = false) {
  // lange Kästen in Stücke teilen, damit sie beim Wackeln nicht kippen
  const seg = (s) => Math.max(1, Math.ceil(s / 4));
  const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d, seg(w), seg(h), seg(d)), mat);
  m.position.set(x, y, z);
  ctx.scene.add(m);
  if (collide) ctx.box(x, z, w, d);
  return m;
}

export function addProps(ctx) {
  mats = materials(ctx);
  addLamps(ctx);
  addGuardrail(ctx, 1);     // rechts
  addGuardrail(ctx, -1);    // links (mit Lücke an der Bushaltestelle)
  addBusStop(ctx, -10.8, 8);
  addPhoneBooth(ctx, -11.2, 14.5);
  addOverpass(ctx, -120);
  addExitSign(ctx, 11.6, -58);
}

// Straßenlaternen links. Viele sind kaputt.
function addLamps(ctx) {
  const x = -8.7;
  const pattern = [1, 0, 1, 1, 0, 1, 0, 0, 1, 1, 0, 1];
  const poleGeo = new THREE.CylinderGeometry(0.08, 0.12, 7.6, 6);
  pattern.forEach((on, i) => {
    const z = -250 + i * 45;
    const pole = new THREE.Mesh(poleGeo, mats.metal);
    pole.position.set(x, 3.8, z);
    ctx.scene.add(pole);
    block(ctx, 2.6, 0.12, 0.12, mats.metal, x + 1.25, 7.5, z);
    const head = block(ctx, 0.9, 0.2, 0.42, on ? mats.lampOn : mats.lampOff, x + 2.5, 7.38, z);
    ctx.circle(x, z, 0.15);

    if (on) {
      const light = new THREE.SpotLight(0xffa850, 170, 24, 0.95, 0.7, 1.5);
      light.position.set(x + 2.5, 7.25, z);
      light.target.position.set(x + 2.9, 0, z);
      ctx.scene.add(light, light.target);
      ctx.litSpots.push({ x: x + 2.9, z });   // Lichtkegel auf dem Boden
      // zum Flackern (wenn die Silhouette in der Nähe ist)
      ctx.lamps.push({ light, head, x: x + 2.9, z, base: light.intensity, on: mats.lampOn, off: mats.lampOff });
    }
  });
}

// Leitplanken rechts und links, direkt am Rand der Straße (zwischen Asphalt und Kies), mit Lücken. Wie eine echte: gewelltes W-Profil aus verzinktem Stahl
// auf Stahlpfosten mit Abstandshaltern, Schrauben, Rost und Dreck.
// Die Enden sind in den Boden gebogen, eine Stelle ist verbeult (da ist mal jemand reingefahren).
const RAIL_Y = 0.45;            // Unterkante der Planke (Oberkante ca. 0,76 m)
const POST_GAP = 1.905;         // echter Pfostenabstand

// Querschnitt der Planke: zwei Wellen zur Straße (-x), dazwischen eine Rinne
function railShape() {
  const prof = [
    [0, -0.012], [0.02, -0.05], [0.05, -0.079], [0.08, -0.083], [0.11, -0.062], [0.135, -0.032],
    [0.155, -0.024], [0.175, -0.032], [0.2, -0.062], [0.23, -0.083], [0.26, -0.079], [0.29, -0.05], [0.31, -0.012],
  ];
  const shape = new THREE.Shape();
  shape.moveTo(prof[0][1], prof[0][0]);
  for (const [y, x] of prof.slice(1)) shape.lineTo(x, y);
  for (const [y, x] of prof.slice().reverse()) shape.lineTo(x + 0.011, y);   // 1 cm Blech
  return shape;
}

// Textur läuft an der Planke entlang (u = Höhe, v = Länge)
const railUV = {
  generateTopUV(geo, v, a, b, c) {
    return [new THREE.Vector2(v[a * 3 + 1] * 3, 0), new THREE.Vector2(v[b * 3 + 1] * 3, 0), new THREE.Vector2(v[c * 3 + 1] * 3, 0)];
  },
  generateSideWallUV(geo, v, a, b, c, d) {
    const uv = (i) => new THREE.Vector2(v[i * 3 + 1] * 3.2, v[i * 3 + 2] * 0.25);
    return [uv(a), uv(b), uv(c), uv(d)];
  },
};

function railGeo(len, stepLen) {
  return new THREE.ExtrudeGeometry(railShape(), {
    depth: len, steps: Math.max(1, Math.round(len / stepLen)), bevelEnabled: false, UVGenerator: railUV,
  });
}

// Ende der Planke: wächst nahtlos aus dem Stück heraus (gleicher Querschnitt an der Naht)
// und biegt sich dann weich nach unten in den Boden und etwas von der Straße weg.
const END_LEN = 4;
function bentEnd(dir) {
  const geo = railGeo(END_LEN, 0.4);
  const pos = geo.attributes.position;
  for (let i = 0; i < pos.count; i++) {
    const t = pos.getZ(i) / END_LEN;        // 0 an der Naht, 1 ganz am Ende
    const k = t * t;
    pos.setX(i, pos.getX(i) + k * 0.32);
    pos.setY(i, pos.getY(i) - k * (RAIL_Y + 0.36));
    pos.setZ(i, dir > 0 ? pos.getZ(i) : -pos.getZ(i));
  }
  if (dir < 0) {
    // gespiegelt -> Dreiecke umdrehen, sonst sieht man die Innenseite
    const idx = geo.index;
    if (idx) {
      for (let i = 0; i < idx.count; i += 3) { const a = idx.getX(i + 1); idx.setX(i + 1, idx.getX(i + 2)); idx.setX(i + 2, a); }
    } else {
      for (const name of Object.keys(geo.attributes)) {
        const at = geo.attributes[name], n = at.itemSize;
        for (let i = 0; i < at.count; i += 3) {
          for (let c = 0; c < n; c++) { const a = at.array[(i + 1) * n + c]; at.array[(i + 1) * n + c] = at.array[(i + 2) * n + c]; at.array[(i + 2) * n + c] = a; }
        }
      }
    }
  }
  geo.computeVertexNormals();
  return geo;
}

// side = 1: rechte Straßenseite, -1: linke (alles gespiegelt)
function addGuardrail(ctx, side = 1) {
  const root = new THREE.Group();
  root.scale.x = side;             // links: gespiegelt
  ctx.scene.add(root);
  const x = ROAD_HALF + 0.25;        // Planke steht am Asphaltrand, Pfosten im Kies
  const railMat = ctx.M({ map: tex.guardrail(), color: 0x8c8c8a });
  const postMat = ctx.M({ map: tex.metal(), color: 0x7a7c7e });
  const blockMat = ctx.M({ map: tex.metal(), color: 0x55524c });
  const boltMat = ctx.M({ color: 0x3a3a38 });
  const endGeo = bentEnd(1);       // Ende nach +z
  const endGeoBack = bentEnd(-1);  // Ende nach -z
  const posts = [];
  const dentAt = { section: 5, z: 0 };       // wo die Beule ist (kurz hinter der Haltestelle)

  // Stücke von 40 m mit 12 m Lücken. Links versetzt, und an der Bushaltestelle frei
  // (dort steigt man aus und geht zur Straße).
  const sections = [];
  for (let start = -290 + (side > 0 ? 0 : 26); start < 290; start += 52) {
    const a = start, b = start + 40;
    const G0 = -12, G1 = 30;
    if (side < 0 && b > G0 && a < G1) {
      if (a < G0 && G0 - a >= 8) sections.push([a, G0]);
      if (b > G1 && b - G1 >= 8) sections.push([G1, b]);
      continue;
    }
    sections.push([a, b]);
  }
  for (const [start, stop] of sections) {
    const len = stop - start;
    const zc = start + len / 2;
    const dented = side > 0 && start === -290 + dentAt.section * 52;
    const geo = railGeo(len, dented ? 0.25 : 2);
    if (dented) {
      // Beule: Planke nach hinten gedrückt und etwas verdreht
      dentAt.z = start + 23.5;
      const pos = geo.attributes.position;
      for (let i = 0; i < pos.count; i++) {
        const dz = (start + pos.getZ(i) - dentAt.z) / 0.9;
        const k = Math.exp(-dz * dz);
        pos.setX(i, pos.getX(i) + 0.17 * k + pos.getY(i) * 0.25 * k);
        pos.setY(i, pos.getY(i) - 0.05 * k);
      }
      geo.computeVertexNormals();
    }
    const rail = new THREE.Mesh(geo, railMat);
    rail.position.set(x, RAIL_Y, start);
    root.add(rail);
    ctx.box(side * x, zc, 0.2, len);

    // Enden: in den Boden gebogen, leicht von der Straße weg gedreht
    for (const [z0, dir] of [[start, -1], [start + len, 1]]) {
      const end = new THREE.Mesh(dir > 0 ? endGeo : endGeoBack, railMat);
      end.position.set(x, RAIL_Y, z0);
      root.add(end);
      ctx.box(side * (x + 0.1), z0 + dir * 1.6, 0.3, 3.2);
    }

    for (let z = start + 0.6; z <= start + len - 0.5; z += POST_GAP) {
      const nearDent = dented ? Math.exp(-(((z - dentAt.z) / 1.4) ** 2)) : 0;
      posts.push({ z, tilt: (((posts.length * 7919) % 100) / 100 - 0.5) * 0.06 + nearDent * 0.35, push: nearDent * 0.12 });
    }
  }

  // Pfosten (Stahl), Abstandshalter, Schrauben - alles als Instanzen
  const postGeo = new THREE.BoxGeometry(0.1, 1.0, 0.15);
  postGeo.translate(0, 0.5 - 0.22, 0);              // steckt 22 cm im Boden
  const blockGeo = new THREE.BoxGeometry(0.15, 0.3, 0.1);
  const boltGeo = new THREE.BoxGeometry(0.03, 0.035, 0.035);
  const iPost = new THREE.InstancedMesh(postGeo, postMat, posts.length);
  const iBlock = new THREE.InstancedMesh(blockGeo, blockMat, posts.length);
  const iBolt = new THREE.InstancedMesh(boltGeo, boltMat, posts.length);
  const o = new THREE.Object3D();
  const put = (inst, i, px, py, pz, rz = 0) => {
    o.position.set(px, py, pz);
    o.rotation.set(0, 0, rz);
    o.updateMatrix();
    inst.setMatrixAt(i, o.matrix);
  };
  posts.forEach((p, i) => {
    put(iPost, i, x + 0.31 + p.push, 0, p.z, -p.tilt);
    put(iBlock, i, x + 0.16 + p.push, RAIL_Y + 0.155, p.z, -p.tilt * 0.5);
    put(iBolt, i, x - 0.04 + p.push, RAIL_Y + 0.155, p.z);
  });
  root.add(iPost, iBlock, iBolt);
}

// Wartehäuschen, offen zur Straße hin (+x)
function addBusStop(ctx, x, z) {
  ctx.clearings.push({ minX: x - 3, maxX: x + 3, minZ: z - 4, maxZ: z + 11 });
  block(ctx, 2.2, 0.1, 3.8, mats.concrete, x + 0.2, 0.05, z);
  block(ctx, 0.08, 2.3, 3.2, mats.panel, x - 0.75, 1.25, z, true);            // Rückwand
  block(ctx, 1.4, 2.3, 0.08, mats.panel, x - 0.05, 1.25, z - 1.6, true);      // Seiten
  block(ctx, 1.4, 2.3, 0.08, mats.panel, x - 0.05, 1.25, z + 1.6, true);
  block(ctx, 1.8, 0.1, 3.5, mats.darkMetal, x - 0.1, 2.45, z);                // Dach
  block(ctx, 0.4, 0.08, 2.4, mats.darkMetal, x - 0.45, 0.48, z);              // Bank
  block(ctx, 0.06, 0.45, 0.06, mats.darkMetal, x - 0.45, 0.22, z - 1.0);
  block(ctx, 0.06, 0.45, 0.06, mats.darkMetal, x - 0.45, 0.22, z + 1.0);

  // fünf Vermisst-Plakate innen an der Rückwand, jedes mit einem anderen Gesicht
  const posterGeo = new THREE.PlaneGeometry(0.5, 0.75);
  [-1.24, -0.62, 0, 0.62, 1.24].forEach((dz, i) => {
    const poster = new THREE.Mesh(posterGeo, ctx.M({ map: tex.missingPoster(i) }));
    poster.rotation.y = Math.PI / 2;
    poster.rotation.z = [0.04, -0.03, 0.02, -0.05, 0.03][i];
    poster.position.set(x - 0.70 + i * 0.001, [1.5, 1.42, 1.55, 1.46, 1.38][i], z + dz);
    ctx.scene.add(poster);
  });

  // Haltestellenschild
  const sx = x + 1.3, sz = z + 2.6;
  const pole = new THREE.Mesh(new THREE.CylinderGeometry(0.04, 0.04, 2.6, 5), mats.darkMetal);
  pole.position.set(sx, 1.3, sz);
  ctx.scene.add(pole);
  // das Schild hängt seitlich an der Stange (nicht mittendrin, sonst geht die Stange durch die Schrift)
  const sign = new THREE.Mesh(new THREE.BoxGeometry(0.04, 0.5, 0.5), [
    ctx.M({ map: tex.busSign() }), ctx.M({ map: tex.busSign() }),
    mats.darkMetal, mats.darkMetal, mats.darkMetal, mats.darkMetal,
  ]);
  sign.position.set(sx, 2.3, sz + 0.3);
  block(ctx, 0.03, 0.03, 0.06, mats.darkMetal, sx, 2.5, sz + 0.05);   // Halter
  block(ctx, 0.03, 0.03, 0.06, mats.darkMetal, sx, 2.1, sz + 0.05);
  ctx.scene.add(sign);
  ctx.circle(sx, sz, 0.1);
}

// alte Telefonzelle mit schwachem Licht
function addPhoneBooth(ctx, x, z) {
  const w = 1.0, h = 2.3;
  for (const [dx, dz] of [[-1, -1], [1, -1], [-1, 1], [1, 1]]) {
    block(ctx, 0.08, h, 0.08, mats.boothRed, x + dx * w / 2, h / 2, z + dz * w / 2);
  }
  block(ctx, w + 0.1, 0.25, w + 0.1, mats.boothRed, x, h + 0.1, z);           // Dach
  block(ctx, 0.85, 0.12, 0.02, mats.booth, x, h + 0.1, z + 0.56);             // Leuchtschild
  block(ctx, 0.02, h - 0.2, w - 0.1, mats.glass, x - w / 2, h / 2, z);       // Glas
  block(ctx, w - 0.1, h - 0.2, 0.02, mats.glass, x, h / 2, z - w / 2);
  block(ctx, w - 0.1, h - 0.2, 0.02, mats.glass, x, h / 2, z + w / 2);
  block(ctx, 0.02, h - 0.2, w - 0.1, mats.glass, x + w / 2, h / 2, z);
  block(ctx, 0.12, 0.35, 0.22, mats.darkMetal, x - 0.42, 1.35, z);            // Telefon
  ctx.box(x, z, w + 0.1, w + 0.1);

  const light = new THREE.PointLight(0xc8dcff, 2.2, 5, 1.6);
  light.position.set(x, h - 0.15, z);
  ctx.scene.add(light);
  ctx.booth = { x, z, light };
}

// Betonbrücke quer über die Straße. Sie geht links und rechts endlos weiter
// (bis weit in den Nebel) und steht alle 16 Meter auf Pfeilern.
function addOverpass(ctx, z) {
  const HALF = 220;
  ctx.clearings.push({ minX: -HALF, maxX: HALF, minZ: z - 8, maxZ: z + 8 });
  const conc = ctx.M({ map: tex.concrete((HALF * 2) / 12, 1) });
  block(ctx, HALF * 2, 1.1, 7, conc, 0, 6.55, z);
  block(ctx, HALF * 2, 0.9, 0.25, conc, 0, 7.55, z - 3.4);
  block(ctx, HALF * 2, 0.9, 0.25, conc, 0, 7.55, z + 3.4);
  for (let x = 10.8; x < HALF; x += 16) {
    block(ctx, 1.4, 6, 3, mats.concrete, -x, 3, z, true);
    block(ctx, 1.4, 6, 3, mats.concrete, x, 3, z, true);
  }
}

// grünes Ausfahrtsschild rechts
function addExitSign(ctx, x, z) {
  ctx.clearings.push({ minX: x - 4, maxX: x + 4, minZ: z - 2, maxZ: z + 2 });
  // Pfosten stehen HINTER dem Schild, damit sie nicht durch die Schrift gehen
  const postGeo = new THREE.CylinderGeometry(0.08, 0.08, 5.6, 6);
  for (const dx of [-1.8, 1.8]) {
    const p = new THREE.Mesh(postGeo, mats.darkMetal);
    p.position.set(x + dx, 2.8, z - 0.22);
    ctx.scene.add(p);
    ctx.circle(x + dx, z - 0.22, 0.12);
  }
  const front = ctx.M({ map: tex.exitSign() });
  const sign = new THREE.Mesh(new THREE.BoxGeometry(5, 2.4, 0.1), [
    mats.sign, mats.sign, mats.sign, mats.sign, front, mats.sign,
  ]);
  sign.position.set(x, 4.6, z);
  ctx.scene.add(sign);
}
