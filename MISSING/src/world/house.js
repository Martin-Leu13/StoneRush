// Das Haus des Mannes, von innen. Eigene kleine Welt (eigene Szene) mit derselben
// Schnittstelle wie Garage und Hof. Die Koordinaten sind dieselben wie im Hof,
// damit Türen und Fenster genau dort sind, wo man sie von außen sieht.
//
//   Erdgeschoss (x -17..-7, z -22..-10): ein Flur quer durchs Haus (Haustür rechts,
//   Hintertür links), oben Wohnzimmer und Abstellraum, unten Küche und Schlafzimmer.
//   Im Abstellraum führt eine Treppe hinunter in den Keller. Der Keller liegt
//   hinter dem Haus (z > -10) - das sieht man von drinnen nicht, macht aber das
//   Laufen einfacher (nichts liegt übereinander).
//
// Im Keller: die fünf Entführten von den Plakaten. Vier sind tot, der fünfte lebt
// und ist an einen Stuhl gefesselt.
import * as THREE from 'three';
import { tex } from './textures.js';
import { makePerson } from '../people.js';

const H = 2.7;               // Deckenhöhe im Erdgeschoss
const LINTEL = 2.45;         // Oberkante der Türöffnungen
export const CELLAR_Y = -2.8; // Kellerboden
const CELLAR_H = 2.6;
const STAIR = { x0: -16.3, x1: -14.9, z0: -10, z1: -4.6 };   // Treppe: oben bei z0, unten bei z1
const CELLAR = { minX: -18.5, maxX: -10.5, minZ: -4.6, maxZ: 3.4 };
const CHAIR = { x: -12.7, z: -1.0 };

export function buildHouse(look) {
  const scene = new THREE.Scene();
  scene.background = new THREE.Color(0x000000);
  scene.fog = new THREE.FogExp2(0x020203, 0.09);
  scene.add(new THREE.HemisphereLight(0x262a34, 0x0a0908, 1.1));

  const M = (o) => look.applyTo(new THREE.MeshLambertMaterial(o));
  const B = (o) => look.applyTo(new THREE.MeshBasicMaterial(o));
  const seg = (s) => Math.max(1, Math.ceil(s / 1.5));
  const box = (w, h, d, mat, x, y, z, parent = scene) => {
    const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d, seg(w), seg(h), seg(d)), mat);
    m.position.set(x, y, z);
    parent.add(m);
    return m;
  };
  const plane = (w, h, mat, x, y, z, rx, ry, parent = scene) => {
    const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h, seg(w), seg(h)), mat);
    m.position.set(x, y, z);
    m.rotation.set(rx, ry, 0);
    parent.add(m);
    return m;
  };

  const colliders = [];     // Spieler und Mann laufen nicht hindurch
  const blockers = [];      // dahinter sieht er dich nicht
  // fester Kasten: sichtbar + Kollision (+ Sichtschutz, wenn hoch)
  const solid = (w, h, d, mat, x, y, z, { see = h < 1.3, parent = scene, y0 = 0 } = {}) => {
    const m = box(w, h, d, mat, x, y, z, parent);
    const b = { minX: x - w / 2, maxX: x + w / 2, minZ: z - d / 2, maxZ: z + d / 2, y0 };
    colliders.push(b);
    if (!see) blockers.push(b);
    return m;
  };

  const wallMat = M({ map: tex.wallpaper(1, 1) });
  const wallTex = (len, h) => {
    const t = tex.wallpaper(len / 1.2, h / 1.2);
    return M({ map: t });
  };
  const cellarWall = (len, h) => M({ map: tex.blocks(len / 1.6, h / 0.8), color: 0x8a8580 });

  // Wand entlang x (bei festem z) bzw. entlang z (bei festem x), mit Türlücken
  function wall(axis, fixed, from, to, gaps = [], { y0 = 0, y1 = H, t = 0.15, mat = null, lintel = LINTEL } = {}) {
    const pieces = [];
    let a = from;
    for (const [g0, g1] of [...gaps].sort((p, q) => p[0] - q[0])) {
      if (g0 > a) pieces.push([a, g0]);
      a = g1;
    }
    if (a < to) pieces.push([a, to]);
    const h = y1 - y0;
    const add = (p0, p1, yy0, yy1, collide) => {
      const len = p1 - p0, mid = (p0 + p1) / 2, hh = yy1 - yy0;
      const material = mat ? mat(len, hh) : wallTex(len, hh);
      if (axis === 'x') box(len, hh, t, material, mid, (yy0 + yy1) / 2, fixed);
      else box(t, hh, len, material, fixed, (yy0 + yy1) / 2, mid);
      if (!collide) return;
      const b = axis === 'x'
        ? { minX: p0, maxX: p1, minZ: fixed - t / 2, maxZ: fixed + t / 2 }
        : { minX: fixed - t / 2, maxX: fixed + t / 2, minZ: p0, maxZ: p1 };
      colliders.push(b);
      blockers.push(b);
    };
    for (const [p0, p1] of pieces) add(p0, p1, y0, y1, true);
    for (const [g0, g1] of gaps) if (y1 > y0 + lintel + 0.05) add(g0, g1, y0 + lintel, y1, false);
    return h;
  }

  // --- Böden und Decken ---
  plane(10, 12, M({ map: tex.floorboards(10 / 1.6, 12 / 1.6) }), -12, 0, -16, -Math.PI / 2, 0);
  plane(10, 12, M({ map: tex.plaster(5, 6) }), -12, H, -16, Math.PI / 2, 0);
  // Teppich im Flur (alt, dunkelrot)
  plane(6.5, 1.3, M({ color: 0x3a1512, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2 }), -11.5, 0.004, -16.5, -Math.PI / 2, 0);

  // --- Außenwände (mit Haustür rechts, Hintertür links, Treppenloch hinten) ---
  wall('z', -7.1, -22, -10, [[-16.975, -16.025]], { t: 0.2 });       // Osten (Haustür)
  wall('z', -16.9, -22, -10, [[-16.975, -16.025]], { t: 0.2 });      // Westen (Hintertür)
  wall('x', -21.9, -17, -7, [], { t: 0.2 });                         // Süden (zur Straße)
  wall('x', -10.1, -17, -7, [[STAIR.x0 + 0.075, STAIR.x1 - 0.075]], { t: 0.2 });   // Norden (Treppe)
  // --- Innenwände ---
  wall('x', -15.4, -16.8, -7.2, [[-10, -9], [-14.5, -13.5]]);        // Flur oben
  wall('x', -17.6, -16.8, -7.2, [[-10, -9], [-14.5, -13.5]]);        // Flur unten
  wall('z', -12, -15.325, -10.2);                                    // Wohnzimmer | Abstellraum
  wall('z', -12, -21.8, -17.675);                                    // Küche | Schlafzimmer
  // Fußleisten (dunkel), damit die Räume nicht so leer wirken
  const skirt = M({ color: 0x1e160f });
  for (const [x, z, w, d] of [[-12, -21.78, 9.6, 0.04], [-12, -10.22, 9.6, 0.04], [-7.22, -16, 0.04, 11.6], [-16.78, -16, 0.04, 11.6]]) {
    box(w, 0.12, d, skirt, x, 0.06, z);
  }

  // Haustür: aufgebrochen, steht offen (geht nach außen auf) - draußen ist es dunkel
  plane(0.95, 2.05, B({ color: 0x0a0d15 }), -6.96, 1.03, -16.5, 0, -Math.PI / 2);
  plane(0.95, 2.05, B({ color: 0x0a0d15 }), -16.99 - 0.06, 1.03, -16.5, 0, Math.PI / 2);
  // Holzsplitter am Türrahmen, wo das Schloss war
  const splinter = M({ color: 0x8a6a44 });
  for (let i = 0; i < 4; i++) {
    const s = box(0.03, 0.12 + i * 0.04, 0.02, splinter, -7.12, 0.95 + i * 0.07, -16.03 + i * 0.01);
    s.rotation.z = 0.4 - i * 0.25;
  }
  // unsichtbare Sperren in den Türlücken: der Spieler geht nur mit E hinaus (der Mann darf durch)
  colliders.push({ minX: -7.25, maxX: -6.95, minZ: -17, maxZ: -16, playerOnly: true });
  colliders.push({ minX: -17.05, maxX: -16.75, minZ: -17, maxZ: -16, playerOnly: true });
  // Hintertür (zu, von innen geht sie auf)
  const backHinge = new THREE.Group();
  backHinge.position.set(-16.83, 0, -16.025);
  scene.add(backHinge);
  box(0.05, 2.05, 0.95, M({ color: 0x3a2418 }), 0, 1.03, -0.475, backHinge);
  box(0.06, 0.06, 0.06, M({ color: 0x8a7a50 }), 0.05, 1.0, -0.85, backHinge);

  // --- Fenster (von innen: Nacht draußen) ---
  const winMat = M({ map: tex.houseWindow(false), color: 0x7a8498 });
  const curtain = M({ color: 0x4a3524 });
  const addWin = (x, z, ry) => {
    plane(1.0, 1.25, winMat, x, 1.55, z, 0, ry);
    // Vorhänge links und rechts
    const nx = Math.sin(ry), nz = Math.cos(ry);   // zeigt in den Raum
    const sx = Math.cos(ry), sz = -Math.sin(ry);  // entlang der Wand
    for (const s of [-1, 1]) {
      box(Math.abs(sx) * 0.28 + Math.abs(nx) * 0.04, 1.55, Math.abs(sz) * 0.28 + Math.abs(nz) * 0.04,
        curtain, x + sx * s * 0.62 + nx * 0.05, 1.45, z + sz * s * 0.62 + nz * 0.05);
    }
  };
  addWin(-7.21, -12.2, -Math.PI / 2);    // Wohnzimmer (Osten)
  addWin(-7.21, -20.2, -Math.PI / 2);    // Küche (Osten)
  addWin(-10.2, -21.79, 0);              // Küche (Süden)
  addWin(-14.5, -21.79, 0);              // Schlafzimmer (Süden)

  // --- Möbel ---
  const wood = M({ map: tex.floorboards(1, 1), color: 0x9a8a78 });
  const darkWood = M({ color: 0x2e2016 });
  const fabric = M({ color: 0x3e3a2c });
  // Wohnzimmer: Fernseher, Sessel davor, Sofa, Stehlampe (die sieht man von außen im Fenster)
  solid(0.55, 0.55, 0.9, darkWood, -11.6, 0.275, -12.6);
  const tv = box(0.5, 0.45, 0.6, M({ color: 0x1a1a18 }), -11.55, 0.78, -12.6);
  // Bildschirm: aus (dunkel), Rauschen oder schwarz
  const tvOff = B({ color: 0x1c2a2a });
  const tvCanvas = document.createElement('canvas');
  tvCanvas.width = 32;
  tvCanvas.height = 24;
  const tvCtx = tvCanvas.getContext('2d');
  const tvTex = new THREE.CanvasTexture(tvCanvas);
  tvTex.magFilter = THREE.NearestFilter;
  tvTex.minFilter = THREE.NearestFilter;
  tvTex.colorSpace = THREE.SRGBColorSpace;
  const tvOn = B({ map: tvTex, fog: false });
  const tvBlack = B({ color: 0x030303 });
  const tvScreen = plane(0.46, 0.34, tvOff, -11.29, 0.8, -12.6, 0, Math.PI / 2, scene);
  const tvLight = new THREE.PointLight(0x9ab0d0, 0, 5, 1.6);
  tvLight.position.set(-10.9, 0.9, -12.6);
  scene.add(tvLight);
  let tvMode = 'off';
  tv.userData.tv = true;
  solid(0.85, 0.5, 0.85, fabric, -10.0, 0.25, -12.6);
  box(0.2, 0.55, 0.85, fabric, -9.65, 0.75, -12.6);                     // Rückenlehne
  solid(2.0, 0.45, 0.75, fabric, -9.6, 0.23, -10.65);
  box(2.0, 0.45, 0.2, fabric, -9.6, 0.68, -10.37);
  box(0.05, 1.5, 0.05, darkWood, -7.7, 0.75, -10.75);
  box(0.36, 0.3, 0.36, M({ color: 0xc8a060, emissive: 0x3a2808 }), -7.7, 1.6, -10.75);
  const livingLamp = new THREE.PointLight(0xffb860, 5, 8, 1.6);
  livingLamp.position.set(-7.9, 1.6, -11.0);
  scene.add(livingLamp);

  // Küche: Arbeitsplatte unterm Fenster, Kühlschrank, Tisch mit Stühlen, Glühbirne
  solid(4.1, 0.9, 0.6, M({ color: 0x5a5448 }), -9.85, 0.45, -21.5, { see: true });
  box(4.1, 0.05, 0.62, M({ color: 0x8a8678 }), -9.85, 0.92, -21.5);
  solid(0.7, 1.8, 0.7, M({ color: 0x9a978c }), -11.55, 0.9, -18.15);
  solid(1.2, 0.75, 0.8, wood, -9.9, 0.375, -19.6, { see: true });
  for (const [x, z] of [[-9.3, -18.95], [-10.5, -20.25]]) {
    solid(0.4, 0.45, 0.4, darkWood, x, 0.225, z);
    box(0.4, 0.5, 0.05, darkWood, x, 0.7, z + (z > -19.6 ? 0.18 : -0.18));
  }
  const kitchenBulb = new THREE.PointLight(0xffc070, 4, 7, 1.6);
  kitchenBulb.position.set(-10, 2.3, -20.3);
  scene.add(kitchenBulb);
  box(0.1, 0.1, 0.1, B({ color: 0xffe0a0, fog: false }), -10, 2.4, -20.3);

  // Schlafzimmer: Bett, Schrank
  solid(1.8, 0.5, 2.2, M({ color: 0x6a665a }), -15.9, 0.25, -19.5, { see: true });
  box(1.8, 0.7, 0.08, darkWood, -15.9, 0.6, -20.6);
  solid(0.9, 2.0, 0.55, darkWood, -12.5, 1.0, -18.0);

  // Abstellraum: Regal, Kisten
  solid(0.45, 2.0, 2.2, darkWood, -12.35, 1.0, -12.9);
  for (const [x, z, s] of [[-13.6, -10.8, 0.6], [-14.2, -10.75, 0.5], [-13.8, -11.0, 0.45]]) {
    solid(s, s, s, M({ color: 0x5e4a30 }), x, s / 2 + (x === -13.8 ? 0.6 : 0), z);
  }

  // Flur: Garderobe, Bild an der Wand
  box(0.6, 0.05, 0.08, darkWood, -7.8, 1.7, -15.5);
  box(0.4, 0.9, 0.12, M({ color: 0x1a1816 }), -7.9, 1.2, -15.52);       // alter Mantel
  box(0.5, 0.4, 0.03, M({ color: 0x3a3426 }), -11.5, 1.6, -17.51);

  // Schlüsselbrett im Flur (seine Autoschlüssel hängen da)
  const KEYS = { x: -8.6, z: -17.05 };
  box(0.34, 0.16, 0.02, darkWood, KEYS.x, 1.45, -17.51);
  const brass = M({ color: 0xb89a4a, emissive: 0x1a1406 });
  for (const dx of [-0.11, 0, 0.11]) box(0.012, 0.012, 0.04, brass, KEYS.x + dx, 1.47, -17.48);
  const keyBunch = new THREE.Group();
  keyBunch.position.set(KEYS.x - 0.11, 1.44, -17.47);
  scene.add(keyBunch);
  box(0.035, 0.035, 0.006, brass, 0, 0, 0, keyBunch);                          // Ring
  box(0.016, 0.07, 0.004, M({ color: 0x9a9a98 }), 0.005, -0.045, 0, keyBunch);
  box(0.016, 0.06, 0.004, brass, -0.012, -0.04, 0.004, keyBunch);
  box(0.04, 0.05, 0.016, M({ color: 0x141414 }), 0.02, -0.05, 0.006, keyBunch);   // Autoschlüssel (schwarz)

  // altes Wandtelefon im Flur
  const PHONE = { x: -12.5, z: -15.9 };
  const phoneMat = M({ color: 0xc8bc9a });
  box(0.17, 0.24, 0.07, phoneMat, PHONE.x, 1.4, -15.51);
  box(0.05, 0.22, 0.05, phoneMat, PHONE.x - 0.12, 1.42, -15.53);                // Hörer
  box(0.08, 0.08, 0.01, M({ color: 0x2a2620 }), PHONE.x, 1.36, -15.55);          // Wählscheibe
  box(0.01, 0.35, 0.01, M({ color: 0x8a8070 }), PHONE.x - 0.12, 1.15, -15.53);   // Kabel
  box(0.25, 0.18, 0.01, M({ color: 0xd8d0b8 }), PHONE.x + 0.28, 1.5, -15.48);    // Zettel mit Nummern

  // Kellertür oben an der Treppe (steht offen, man kann sie zuschlagen und verriegeln)
  const CDOOR = { x: -15.6, z: -10.8 };
  const cellarHinge = new THREE.Group();
  cellarHinge.position.set(-16.17, 0, -10.25);
  scene.add(cellarHinge);
  box(1.14, 2.25, 0.05, M({ color: 0x4a3222 }), 0.57, 1.13, 0, cellarHinge);
  box(0.05, 0.05, 0.07, brass, 1.02, 1.0, -0.03, cellarHinge);                   // Knauf
  box(0.16, 0.04, 0.03, M({ color: 0x5a5a58 }), 0.95, 1.3, -0.04, cellarHinge);  // Riegel
  const cellarDoorBox = { minX: -16.2, maxX: -14.95, minZ: -10.32, maxZ: -10.18, off: true };
  colliders.push(cellarDoorBox);
  blockers.push(cellarDoorBox);

  // --- Treppe in den Keller ---
  const steps = 14, run = (STAIR.z1 - STAIR.z0) / steps;
  const stairMat = M({ map: tex.floorboards(1, 0.3), color: 0x8a7a68 });
  for (let i = 0; i < steps; i++) {
    const top = -(i + 1) * (-CELLAR_Y / steps);
    const h = top - CELLAR_Y;
    box(STAIR.x1 - STAIR.x0, h, run, stairMat, (STAIR.x0 + STAIR.x1) / 2, CELLAR_Y + h / 2, STAIR.z0 + (i + 0.5) * run);
  }
  // Seitenwände (vom Kellerboden bis zur Decke oben)
  wall('z', STAIR.x0, STAIR.z0, STAIR.z1, [], { y0: CELLAR_Y, y1: H, mat: cellarWall });
  wall('z', STAIR.x1, STAIR.z0, STAIR.z1, [], { y0: CELLAR_Y, y1: H, mat: cellarWall });
  // schräge Decke über der Treppe
  const slopeLen = Math.hypot(STAIR.z1 - STAIR.z0, H - (CELLAR_Y + CELLAR_H));
  const slope = plane(STAIR.x1 - STAIR.x0, slopeLen, M({ map: tex.plaster(1, 3) }),
    (STAIR.x0 + STAIR.x1) / 2, (H + CELLAR_Y + CELLAR_H) / 2, (STAIR.z0 + STAIR.z1) / 2, Math.PI / 2, 0);
  slope.rotation.x = Math.PI / 2 + Math.atan2(H - (CELLAR_Y + CELLAR_H), STAIR.z1 - STAIR.z0);
  // Tür-Rahmen oben (dunkles Loch, von oben gesehen)
  box(0.08, 2.3, 0.08, darkWood, STAIR.x0 + 0.08, 1.15, -10.25);
  box(0.08, 2.3, 0.08, darkWood, STAIR.x1 - 0.08, 1.15, -10.25);

  // --- Keller ---
  const cellar = new THREE.Group();
  cellar.position.y = CELLAR_Y;
  scene.add(cellar);
  const cw = CELLAR.maxX - CELLAR.minX, cd = CELLAR.maxZ - CELLAR.minZ;
  const ccx = (CELLAR.minX + CELLAR.maxX) / 2, ccz = (CELLAR.minZ + CELLAR.maxZ) / 2;
  plane(cw, cd, M({ map: tex.concrete(cw / 2, cd / 2), color: 0x7a7670 }), ccx, 0, ccz, -Math.PI / 2, 0, cellar);
  plane(cw, cd, M({ map: tex.concrete(cw / 2, cd / 2), color: 0x3a3836 }), ccx, CELLAR_H, ccz, Math.PI / 2, 0, cellar);
  const cy1 = CELLAR_Y + CELLAR_H;
  wall('z', CELLAR.minX, CELLAR.minZ, CELLAR.maxZ, [], { y0: CELLAR_Y, y1: cy1, mat: cellarWall, t: 0.2 });
  wall('z', CELLAR.maxX, CELLAR.minZ, CELLAR.maxZ, [], { y0: CELLAR_Y, y1: cy1, mat: cellarWall, t: 0.2 });
  wall('x', CELLAR.maxZ, CELLAR.minX, CELLAR.maxX, [], { y0: CELLAR_Y, y1: cy1, mat: cellarWall, t: 0.2 });
  wall('x', CELLAR.minZ, CELLAR.minX, CELLAR.maxX, [[STAIR.x0 + 0.075, STAIR.x1 - 0.075]], { y0: CELLAR_Y, y1: cy1, mat: cellarWall, t: 0.2, lintel: 2.3 });
  // nackte Glühbirne, flackert
  box(0.01, 0.5, 0.01, M({ color: 0x111111 }), -14.4, CELLAR_H - 0.25, -0.4, cellar);
  const cellarBulbMesh = box(0.1, 0.12, 0.1, B({ color: 0xffd0a0, fog: false }), -14.4, CELLAR_H - 0.55, -0.4, cellar);
  const cellarBulb = new THREE.PointLight(0xff9a60, 6, 10, 1.4);
  cellarBulb.position.set(-14.4, CELLAR_Y + CELLAR_H - 0.6, -0.4);
  scene.add(cellarBulb);

  // Blut-Flecken
  const decal = (kind, seed, w, h, x, y, z, rx, ry, rz = 0, parent = cellar) => {
    const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), M({
      map: tex.blood(kind, seed), transparent: true, alphaTest: 0.4,
      polygonOffset: true, polygonOffsetFactor: -3, polygonOffsetUnits: -3,
    }));
    m.position.set(x, y, z);
    m.rotation.set(rx, ry, rz);
    parent.add(m);
    return m;
  };

  // Die Plakate hängen an der Wand - er hat sie gesammelt
  const poster = (i, x, y, z, ry) => {
    plane(0.32, 0.48, M({ map: tex.missingPoster(i) }), x, y, z, 0, ry, cellar);
  };

  // die vier Toten
  const dead = [];
  const victim = (i, pose, x, z, ry) => {
    const p = makePerson(look, i, { dead: true });
    p[pose]();
    p.group.position.set(x, 0, z);
    p.group.rotation.y = ry;
    cellar.add(p.group);
    // Blut auf dem Hemd
    const chest = new THREE.Mesh(new THREE.PlaneGeometry(0.3, 0.34), M({
      map: tex.blood('pool', 80 + i), transparent: true, alphaTest: 0.4,
      polygonOffset: true, polygonOffsetFactor: -3, polygonOffsetUnits: -3,
    }));
    chest.position.set(0, 0.24, 0.11);
    p.torso.add(chest);
    dead.push(p);
    colliders.push({ x, z, r: 0.35 });
    return p;
  };
  const nz = CELLAR.maxZ - 0.1;     // Innenseite der hinteren Wand
  victim(0, 'slump', -16.6, nz - 0.2, Math.PI);
  victim(1, 'slump', -13.9, nz - 0.2, Math.PI + 0.15);
  victim(2, 'lie', -17.7, -1.0, 0.1);
  victim(3, 'lie', -11.3, 0.4, Math.PI - 0.2);
  decal('pool', 71, 1.4, 1.2, -16.6, 0.004, nz - 0.6, -Math.PI / 2, 0, 0.4);
  decal('pool', 72, 1.3, 1.2, -13.9, 0.0045, nz - 0.6, -Math.PI / 2, 0, 1.2);
  decal('pool', 73, 1.5, 1.6, -17.6, 0.004, -0.4, -Math.PI / 2, 0, 2.0);
  decal('pool', 74, 1.5, 1.5, -11.4, 0.0045, 0.0, -Math.PI / 2, 0, 0.7);
  decal('smear', 75, 1.0, 0.7, -16.6, 0.9, nz - 0.005, 0, Math.PI, 0.3);
  decal('drips', 76, 0.9, 0.6, -13.9, 1.2, nz - 0.005, 0, Math.PI);
  decal('hand', 77, 0.3, 0.34, CELLAR.minX + 0.105, 1.2, 0.8, 0, Math.PI / 2, 0.2);
  decal('trail', 78, 0.5, 2.0, -15.2, 0.003, -2.6, -Math.PI / 2, 0, 0.5);
  poster(0, -16.6, 1.75, nz - 0.005, Math.PI);
  poster(1, -13.9, 1.75, nz - 0.005, Math.PI);
  poster(2, CELLAR.minX + 0.105, 1.6, -1.0, Math.PI / 2);
  poster(3, CELLAR.maxX - 0.105, 1.6, 0.4, -Math.PI / 2);
  poster(4, CELLAR.maxX - 0.105, 1.6, -1.0, -Math.PI / 2);

  // der Lebende: auf einem Stuhl, gefesselt und geknebelt, schaut zur Treppe
  const chair = new THREE.Group();
  chair.position.set(CHAIR.x, 0, CHAIR.z);
  cellar.add(chair);
  for (const [x, z] of [[-0.2, -0.2], [0.2, -0.2], [-0.2, 0.2], [0.2, 0.2]]) box(0.04, 0.45, 0.04, darkWood, x, 0.225, z, chair);
  box(0.46, 0.05, 0.46, darkWood, 0, 0.47, 0, chair);
  box(0.46, 0.55, 0.04, darkWood, 0, 0.77, -0.22, chair);
  chair.rotation.y = Math.atan2(-15.6 - CHAIR.x, -4.2 - CHAIR.z);   // schaut zur Treppe
  colliders.push({ x: CHAIR.x, z: CHAIR.z, r: 0.35 });
  const hostageFace = { x: CHAIR.x, z: CHAIR.z, ry: chair.rotation.y };

  // Seile um Bauch, Arme und Knöchel (verschwinden beim Losbinden)
  const ropes = new THREE.Group();
  chair.add(ropes);
  const ropeMat = M({ map: tex.rope() });
  box(0.42, 0.07, 0.3, ropeMat, 0, 0.68, -0.03, ropes);
  box(0.42, 0.07, 0.3, ropeMat, 0, 0.88, -0.03, ropes);
  box(0.36, 0.06, 0.12, ropeMat, 0, 0.12, 0.38, ropes);
  box(0.06, 0.25, 0.06, ropeMat, 0, 0.55, -0.27, ropes);          // Hände hinter der Lehne

  // Spinnweben, Rohre an der Decke
  const pipe = M({ color: 0x3a3a38 });
  box(cw - 0.4, 0.08, 0.08, pipe, ccx, CELLAR_H - 0.15, 2.6, cellar);
  box(0.08, 0.08, cd - 0.4, pipe, -11.0, CELLAR_H - 0.2, ccz, cellar);

  // --- Wege für den Mann (Wegpunkte und Verbindungen) ---
  const N = {
    door: { x: -7.9, z: -16.5 }, hall: { x: -10.5, z: -16.5 }, hallW: { x: -14.0, z: -16.5 }, back: { x: -16.2, z: -16.5 },
    livDoor: { x: -9.5, z: -15.4 }, living: { x: -8.6, z: -12.6 }, livWin: { x: -7.9, z: -12.3 },
    kitDoor: { x: -9.5, z: -17.6 }, kitchen: { x: -8.4, z: -19.3 }, kitWin: { x: -9.2, z: -20.75 },
    storeDoor: { x: -14.0, z: -15.4 }, store: { x: -14.3, z: -13.0 }, stairTop: { x: -15.6, z: -10.9 },
    stairMid: { x: -15.6, z: -7.3 }, stairBot: { x: -15.6, z: -4.0 }, cellar: { x: -14.6, z: -1.6 },
    cellarE: { x: -11.8, z: 1.6 }, cellarW: { x: -17.0, z: 1.2 },
    bedDoor: { x: -14.0, z: -17.6 }, bedroom: { x: -13.6, z: -19.9 }, bedWin: { x: -14.5, z: -21.0 },
  };
  const E = [['door', 'hall'], ['hall', 'hallW'], ['hallW', 'back'], ['hall', 'livDoor'], ['livDoor', 'living'],
    ['living', 'livWin'], ['hall', 'kitDoor'], ['kitDoor', 'kitchen'], ['kitchen', 'kitWin'], ['hallW', 'storeDoor'],
    ['storeDoor', 'store'], ['store', 'stairTop'], ['stairTop', 'stairMid'], ['stairMid', 'stairBot'],
    ['stairBot', 'cellar'], ['cellar', 'cellarE'], ['cellar', 'cellarW'], ['hallW', 'bedDoor'], ['bedDoor', 'bedroom'],
    ['bedroom', 'bedWin']];
  const nodes = Object.entries(N).map(([name, p]) => ({ name, x: p.x, z: p.z, next: [] }));
  const byName = Object.fromEntries(nodes.map((n) => [n.name, n]));
  for (const [a, b] of E) { byName[a].next.push(byName[b]); byName[b].next.push(byName[a]); }

  function floorAt(x, z) {
    if (z <= STAIR.z0) return 0;
    if (z >= STAIR.z1) return CELLAR_Y;
    return CELLAR_Y * (z - STAIR.z0) / (STAIR.z1 - STAIR.z0);
  }

  // Linie a->b frei? (Wände, Schränke, Regale)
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
  function clearLine(ax, az, bx, bz) {
    for (const b of blockers) if (!b.off && segBox(ax, az, bx, bz, b)) return false;
    return true;
  }

  // kürzester Weg über die Wegpunkte (Breitensuche), am Ende direkt zum Ziel
  function nearestNode(x, z) {
    let best = null, bd = Infinity;
    for (const n of nodes) {
      const d = Math.hypot(n.x - x, n.z - z) + (clearLine(x, z, n.x, n.z) ? 0 : 50);
      if (d < bd) { bd = d; best = n; }
    }
    return best;
  }
  function path(ax, az, bx, bz) {
    if (clearLine(ax, az, bx, bz) && Math.abs(floorAt(ax, az) - floorAt(bx, bz)) < 0.5) return [{ x: bx, z: bz }];
    const s = nearestNode(ax, az), g = nearestNode(bx, bz);
    const prev = new Map([[s, null]]);
    const q = [s];
    while (q.length) {
      const n = q.shift();
      if (n === g) break;
      for (const m of n.next) if (!prev.has(m)) { prev.set(m, n); q.push(m); }
    }
    const out = [];
    for (let n = g; n; n = prev.get(n)) out.unshift({ x: n.x, z: n.z });
    out.push({ x: bx, z: bz });
    return out;
  }

  // Ausgänge (E-Taste in der Nähe) und wo man draußen im Hof steht
  const exits = [
    { name: 'front', label: 'go outside', x: -7.75, z: -16.5, out: { x: -5.6, z: -16.5, yaw: -Math.PI / 2 } },
    { name: 'back', label: 'open the back door', x: -16.25, z: -16.5, out: { x: -17.9, z: -16.5, yaw: Math.PI / 2 } },
    { name: 'winLiving', label: 'climb out the window', x: -7.75, z: -12.2, out: { x: -6.0, z: -12.2, yaw: -Math.PI / 2 } },
    { name: 'winKitchenE', label: 'climb out the window', x: -7.75, z: -20.2, out: { x: -6.0, z: -20.2, yaw: -Math.PI / 2 } },
    { name: 'winKitchenS', label: 'climb out the window', x: -10.2, z: -20.85, out: { x: -10.2, z: -23.0, yaw: 0 } },
    { name: 'winBedroom', label: 'climb out the window', x: -14.5, z: -21.25, out: { x: -14.5, z: -23.0, yaw: 0 } },
  ];

  let flick = 0;
  return {
    scene,
    spawn: { x: -7.9, z: -16.5, yaw: Math.PI / 2 },
    entries: {
      front: { x: -7.9, z: -16.5, yaw: Math.PI / 2 },
      back: { x: -16.2, z: -16.5, yaw: -Math.PI / 2 },
    },
    manDoor: { out: { x: -6.2, z: -16.5 }, in: { x: -7.9, z: -16.5 } },
    exits,
    nodes,
    byName,
    rooms: ['living', 'kitchen', 'store', 'bedroom', 'hall', 'hallW', 'cellar', 'cellarE', 'cellarW', 'livWin', 'bedWin'],
    hostage: hostageFace,
    keyRack: KEYS,
    tvPoint: { x: -10.85, z: -12.6 },
    bedPoint: { x: -14.6, z: -19.4 },
    get tvMode() { return tvMode; },
    // Fernseher: 'off' | 'static' | 'black'
    setTV(mode) {
      tvMode = mode;
      tvScreen.material = mode === 'static' ? tvOn : mode === 'black' ? tvBlack : tvOff;
      tvLight.intensity = mode === 'static' ? 2.5 : 0;
    },
    phone: PHONE,
    cellarDoor: CDOOR,
    cellarDoorOpen: true,
    setKeys(on) {
      keyBunch.visible = on;
    },
    // Kellertür: 1 = offen, 0 = zu (und verriegelt)
    setCellarDoor(open) {
      cellarHinge.rotation.y = open * Math.PI / 2;
      cellarDoorBox.off = open > 0.5;
      this.cellarDoorOpen = open > 0.5;
    },
    ropes,
    dead,
    cellarY: CELLAR_Y,
    floorAt,
    clearLine,
    path,
    // im Keller? (der Mann hört dich durch den Boden schlechter)
    inCellar(z) {
      return z > STAIR.z0;
    },
    surfaceAt(x, z) {
      return z > STAIR.z1 ? 'asphalt' : 'wood';
    },
    collide(p, r, man = false) {
      for (const c of colliders) {
        if (c.off || (man && c.playerOnly)) continue;
        if (c.r !== undefined) {
          const dx = p.x - c.x, dz = p.z - c.z, rr = c.r + r;
          const d2 = dx * dx + dz * dz;
          if (d2 < rr * rr && d2 > 1e-8) {
            const d = Math.sqrt(d2);
            p.x = c.x + (dx / d) * rr;
            p.z = c.z + (dz / d) * rr;
          }
          continue;
        }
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
    },
    setBackDoor(open) {
      backHinge.rotation.y = open * 1.5;
    },
    update(dt) {
      // Rauschen im Fernseher
      if (tvMode === 'static') {
        const img = tvCtx.createImageData(32, 24);
        for (let i = 0; i < img.data.length; i += 4) {
          const v = 40 + Math.random() * 200;
          img.data[i] = v; img.data[i + 1] = v; img.data[i + 2] = v * 1.05; img.data[i + 3] = 255;
        }
        tvCtx.putImageData(img, 0, 0);
        tvTex.needsUpdate = true;
        tvLight.intensity = 1.8 + Math.random() * 1.4;
      }
      // die Kellerbirne flackert
      flick -= dt;
      if (flick <= 0) {
        const off = Math.random() < 0.12;
        cellarBulb.intensity = off ? 0.4 : 5 + Math.random() * 2;
        cellarBulbMesh.material.color.setHex(off ? 0x3a2a20 : 0xffd0a0);
        flick = off ? 0.05 + Math.random() * 0.12 : 0.15 + Math.random() * 1.2;
      }
    },
  };
}
