// MISSING - Startpunkt. Baut alles zusammen und lässt das Spiel laufen.
import * as THREE from 'three';
import { createLook } from './look.js';
import { buildWorld } from './world/world.js';
import { Player } from './player.js';
import { Sound } from './sound.js';
import { TouchControls, probablyTouch } from './touch.js';
import { Watcher } from './watcher.js';
import { Kidnapping } from './events.js';
import { buildGarage, makeCrowbar } from './world/garage.js';
import { GarageEvents } from './intruder.js';
import { buildYard } from './world/yard.js';
import { YardEvents } from './escape.js';
import { buildHouse } from './world/house.js';
import { HouseEvents } from './house_events.js';
import { Hostage } from './hostage.js';
import { RoadEvents } from './road.js';
import { Jumpscare } from './jumpscare.js';
import { runIntro } from './intro.js';
import { Ambience } from './ambience.js';

const params = new URLSearchParams(location.search);
const TEST = params.has('test');   // nur für mich zum Testen: ?test&x=..&z=..&yaw=..

const canvas = document.getElementById('game');
const overlay = document.getElementById('overlay');
const overlayText = document.getElementById('overlay-text');
const hint = document.getElementById('hint');

const renderer = new THREE.WebGLRenderer({ canvas, antialias: false, powerPreference: 'high-performance' });
renderer.setPixelRatio(1);
const look = createLook(renderer);

const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(68, 1, 0.08, 220);
scene.add(camera);

const world = buildWorld(scene, look);
const sound = new Sound();
const player = new Player(camera, scene, world, sound);

// Die Silhouette, der Sack und die Garage
const watcher = new Watcher(scene, world, look, sound);
const garage = buildGarage(look);

// Untertitel (Flüstern am Telefon, Gedanken)
const subtitleEl = document.getElementById('subtitle');
let subtitleTimer = null;
function say(text, seconds = 3) {
  subtitleEl.textContent = text;
  subtitleEl.classList.add('show');
  clearTimeout(subtitleTimer);
  subtitleTimer = setTimeout(() => subtitleEl.classList.remove('show'), seconds * 1000);
}
function unsay() {
  clearTimeout(subtitleTimer);
  subtitleEl.classList.remove('show');
}

// Bus am Anfang, Telefon, flackernde Laternen
const roadEvents = new RoadEvents({
  world, scene, player, sound, look, watcher, say,
  // vom Bus angefahren: die Silhouette verschwindet, gleich kommt das geheime Ende
  onRunOver: () => { unsay(); touch.hide(); watcher.reset(); watcher.timer = 9999; },
  onSecret: (which) => ended(which || 'bus'),
});
roadEvents.setFade = setFade;
let introStarted = false;

// Er springt dich an
const jumpscare = new Jumpscare({ player, sound, camera });

let activeScene = scene;
let activeWorld = world;

// Schwarzblende (z.B. beim Rauskriechen)
const fadeEl = document.getElementById('fade');
function setFade(v) {
  fadeEl.style.opacity = String(v);
  fadeEl.style.display = v > 0.001 ? 'block' : 'none';
}

// Brechstange in der Hand (unten rechts im Bild)
// (eigenes, dunkles Material: die eigene Taschenlampe soll sie nicht grell machen)
const held = makeCrowbar(() => look.applyTo(new THREE.MeshBasicMaterial({ color: 0x3a0f0b, fog: false })));
held.scale.setScalar(0.75);
held.position.set(0.36, -0.44, -0.66);
held.rotation.set(-0.85, 0.3, -0.5);
held.visible = false;
camera.add(held);
function showCrowbar(on) { held.visible = on; }

// In der Garage: Schrank zum Verstecken, der Mann, der hereinkommt, und die Flucht
const garageEvents = new GarageEvents({
  garage, player, sound, look, setFade, say,
  onKill: (fig) => killed(fig),
  onEscape: () => enterYard(),
  onCrowbar: showCrowbar,
  onSecret: (which) => ended(which),
});

// Draußen im Hof, und das Haus des Mannes (mit dem Keller)
const yard = buildYard(look);
const house = buildHouse(look);
const hostage = new Hostage(look, sound);
const yardEvents = new YardEvents({
  yard, player, sound, look, setFade, say, hostage,
  onKill: (fig) => killed(fig),
  onEnd: (which) => ended(which || 'escape'),
  onEnterHouse: (which, info) => enterHouse(which, info),
  hasKeys: () => houseEvents.hasKeys,
});
const houseEvents = new HouseEvents({
  house, player, sound, look, setFade, say, hostage,
  onKill: (fig) => killed(fig),
  onExit: (exit) => leaveHouse(exit),
  onSecret: (which) => ended(which),
  onCall: () => { policeT = POLICE_TIME; },
});

// Polizei gerufen: so lange muss man noch durchhalten (Sirenen werden lauter, dann Blaulicht)
const POLICE_TIME = 45;
let policeT = -1;
const policeEl = document.getElementById('police');
function stopPolice() {
  policeT = -1;
  sound.setSiren(0);
  if (policeEl) policeEl.style.display = 'none';
}
function updatePolice(dt) {
  if (policeT < 0) return;
  policeT -= dt;
  const k = Math.min(1, Math.max(0, 1 - policeT / POLICE_TIME));
  sound.setSiren(0.12 + 0.88 * k * k);
  if (policeEl) {
    const on = policeT < 12 && (activeWorld === yard || activeWorld === house);
    policeEl.style.display = on ? 'block' : 'none';
    if (on) {
      const red = Math.floor(performance.now() / 260) % 2 === 0;
      policeEl.style.background = red ? 'rgba(255,20,20,0.10)' : 'rgba(30,70,255,0.12)';
      policeEl.style.opacity = String(Math.min(1, (12 - policeT) / 6));
    }
  }
  if (policeT <= 0) {
    yardEvents.stop();
    houseEvents.stop();
    policeT = -1;
    ended('police');
  }
}

// geheimes Ende DON'T TURN AROUND: nach dem Anruf steht er hinter dir - nicht umdrehen
let turnT = -1;
watcher.onNeverTurned = () => {
  turnT = 0;
  player.frozen = true;
  say('...He\'s gone. I never turned around.', 3.5);
};
function updateTurn(dt) {
  if (turnT < 0) return;
  turnT += dt;
  if (turnT > 2) setFade(Math.min(1, (turnT - 2) / 2.5));
  if (turnT >= 5) { turnT = -1; ended('turn'); }
}

// mehr Grusel: Geräusche, flackernde Lampe, jemand am Bildrand
const ambience = new Ambience({
  sound, player, look, roadScene: scene,
  nearMan: () => {
    const p = player.pos;
    const far = (g) => (g.visible ? Math.hypot(g.position.x - p.x, g.position.z - p.z) : Infinity);
    if (activeWorld === world) return far(watcher.group);
    if (activeWorld === garage) return far(garageEvents.fig.group);
    if (activeWorld === yard) return yardEvents.isOut() ? yardEvents.dist() : Infinity;
    if (activeWorld === house) return houseEvents.inside() && houseEvents.levelDiff() < 1.2 ? houseEvents.dist() : Infinity;
    return Infinity;
  },
  canGlimpse: () => activeWorld === world && state === 'playing' && watcher.state === 'hidden' && !kidnapping.active
    && roadEvents.busT < 0 && roadEvents.hit === -1 && roadEvents.home < 0 && !player.frozen,
});

function enterHouse(which, info) {
  yardEvents.stop();
  house.scene.add(camera);
  player.enterWorld(house, house.scene);
  activeScene = house.scene;
  activeWorld = house;
  houseEvents.enter(which, info);
  renderer.compile(house.scene, camera);
}

function leaveHouse(exit) {
  const info = houseEvents.leave();
  yard.scene.add(camera);
  player.enterWorld(yard, yard.scene);
  activeScene = yard.scene;
  activeWorld = yard;
  yardEvents.returnFromHouse(exit, info);
}

function enterYard() {
  garageEvents.stop();
  sound.stopHum();
  yard.scene.add(camera);
  player.enterWorld(yard, yard.scene);
  activeScene = yard.scene;
  activeWorld = yard;
  yardEvents.start();
  renderer.compile(yard.scene, camera);
}

function enterGarage() {
  watcher.group.visible = false;
  roadEvents.leave();
  garage.scene.add(camera);
  player.enterWorld(garage, garage.scene);
  activeScene = garage.scene;
  activeWorld = garage;
  garageEvents.start();
  renderer.compile(garage.scene, camera);
}

// --- "ER HAT DICH GEFUNDEN" ---
const deathEl = document.getElementById('death');
const deathText = document.getElementById('death-text');

// erwischt: zuerst der Jumpscare, dann "HE FOUND YOU"
function killed(fig) {
  state = 'scare';
  player.enabled = false;
  player.keys.clear();
  garageEvents.stop();
  yardEvents.stop();
  houseEvents.stop();
  stopPolice();
  ambience.reset();
  setFade(0);
  unsay();
  touch.hide();
  sound.setDread(0);
  if (fig) jumpscare.start(fig, showDeath);
  else { sound.kill(); showDeath(); }
}

function showDeath() {
  state = 'dead';
  deathText.textContent = touchMode ? 'Tap to start over' : 'Click to start over';
  // Animation neu starten
  deathEl.classList.remove('show');
  void deathEl.offsetWidth;
  deathEl.classList.add('show');
  if (document.pointerLockElement) document.exitPointerLock();
}

// nach dem Tod ganz von vorne: wieder auf der Straße, die Silhouette fängt neu an
function restart() {
  jumpscare.cancel();
  unsay();
  roadEvents.reset();
  introStarted = false;
  garageEvents.stop();
  garageEvents.reset();
  yardEvents.stop();
  yardEvents.reset();
  houseEvents.reset();
  stopPolice();
  ambience.reset();
  turnT = -1;
  setFade(0);
  showCrowbar(false);
  player.frozen = false;
  player.lookLimit = null;
  player.cam.dy = 0;
  sound.stopHum();
  scene.add(camera);
  player.enterWorld(world, scene);
  player.flashlightOn = true;
  activeScene = scene;
  activeWorld = world;
  watcher.reset();
}

// --- Enden ---
const endEl = document.getElementById('end');
const endText = document.getElementById('end-text');
const ENDINGS = {
  escape: { kind: '', title: 'YOU GOT OUT', sub: 'To be continued...' },
  bus: { kind: 'SECRET ENDING', title: 'LAST STOP', sub: 'Bus 14 never stops twice.' },
  home: { kind: 'SECRET ENDING', title: 'THE LONG WAY HOME', sub: 'You never looked back. Maybe that is why you made it.' },
  hide: { kind: 'SECRET ENDING', title: 'HIDE AND SEEK', sub: 'Three days later, a dog found you in the cabinet. Alive.' },
  ghost: { kind: 'SECRET ENDING', title: 'GHOST', sub: 'He never saw you leave. He is still searching the yard.' },
  hero: { kind: 'SECRET ENDING', title: 'THE HERO', sub: 'You went back for him. Because of you, one of them came home.' },
  ride: { kind: 'SECRET ENDING', title: 'STOLEN RIDE', sub: 'His own car took you home. The police found it parked outside your house.' },
  locked: { kind: 'SECRET ENDING', title: 'LOCKED IN', sub: 'You locked him in with what he had done. The police found him there at dawn.' },
  police: { kind: 'SECRET ENDING', title: 'SIRENS', sub: 'You called for help and stayed alive until they came. Five families finally got answers.' },
  turn: { kind: 'SECRET ENDING', title: 'DON\'T TURN AROUND', sub: 'You never turned around. At sunrise he was gone. Only his footprints were left, right behind yours.' },
  tv: { kind: 'SECRET ENDING', title: 'LATE NIGHT NEWS', sub: 'The news was about the missing children. The reflection in the screen was the last thing you saw.' },
  bed: { kind: 'SECRET ENDING', title: 'SWEET DREAMS', sub: 'You fell asleep in his bed. You never woke up in your own again.' },
};

const SECRET_COUNT = Object.values(ENDINGS).filter((e) => e.kind).length;

// gefundene geheime Enden (bleiben gespeichert) auf dem Titelbild zeigen
function showSecrets() {
  let found = [];
  try { found = JSON.parse(localStorage.getItem('missing_secrets') || '[]'); } catch { /* egal */ }
  document.getElementById('secrets').textContent = found.length
    ? `Secret endings found (${found.length}/${SECRET_COUNT}): ` + found.map(k => ENDINGS[k] ? ENDINGS[k].title : k).join(', ')
    : '';
}
showSecrets();

function ended(which = 'escape') {
  const e = ENDINGS[which];
  if (which === 'police') {
    if (policeEl) policeEl.style.display = 'none';
    policeT = -1;
  } else stopPolice();
  document.getElementById('end-kind').textContent = e.kind;
  document.getElementById('end-title').textContent = e.title;
  document.getElementById('end-sub').textContent = e.sub;
  if (e.kind) {
    try {
      const found = JSON.parse(localStorage.getItem('missing_secrets') || '[]');
      if (!found.includes(which)) found.push(which);
      localStorage.setItem('missing_secrets', JSON.stringify(found));
    } catch { /* egal */ }
    showSecrets();
  }
  state = 'ended';
  player.enabled = false;
  player.keys.clear();
  touch.hide();
  endText.textContent = touchMode ? 'Tap to play again' : 'Click to play again';
  endEl.classList.remove('show');
  void endEl.offsetWidth;
  endEl.classList.add('show');
  if (document.pointerLockElement) document.exitPointerLock();
}

endEl.addEventListener('click', () => {
  if (state !== 'ended') return;
  endEl.classList.remove('show');
  startOver();
});

deathEl.addEventListener('click', () => {
  if (state !== 'dead') return;
  deathEl.classList.remove('show');
  startOver();
});

function startOver() {
  restart();
  sound.start();
  if (touchMode) {
    play();
  } else {
    goFullscreen();
    const p = canvas.requestPointerLock();
    if (p && p.catch) p.catch(() => {});
  }
}

const kidnapping = new Kidnapping({
  player,
  sound,
  onBlack: enterGarage,
  onDone: () => { player.enabled = state === 'playing'; },
});

// steht man lange still, holt er einen - erst wenn das Telefon geklingelt hat (oder lange klingelt),
// nicht während Bus, Telefonat oder geheimem Ende
watcher.canStalk = () => (roadEvents.phone === 'done' || (roadEvents.phone === 'ringing' && roadEvents.rings >= 3))
  && roadEvents.busT < 0 && roadEvents.hit === -1
  && roadEvents.home < 0 && !player.frozen && !kidnapping.active;

watcher.onGrab = () => {
  roadEvents.leave();
  player.enabled = false;
  player.keys.clear();
  kidnapping.start();
};

function resize() {
  camera.aspect = innerWidth / innerHeight;
  camera.updateProjectionMatrix();
  look.resize(innerWidth, innerHeight);
}
addEventListener('resize', resize);
resize();

// --- Zustand: Titel, Spielen, Pause ---
// Maus-Modus (PC, iPad mit Trackpad) oder Touch-Modus (Handy, iPad).
// Entschieden wird beim ersten Tippen/Klicken, je nachdem womit es kam.
let state = 'title';
let touchMode = false;
let hintShown = false;
let lastPointerType = probablyTouch() ? 'touch' : 'mouse';

const touch = new TouchControls({
  onLook: (dx, dy) => { if (state === 'playing') player.look(dx, dy); },
  onFlashlight: () => { if (state === 'playing') player.toggleFlashlight(); },
  onPause: () => pause(),
  onAction: () => doAction(),
});

// E = verstecken, rauskommen, Brechstange nehmen, Tor aufhebeln, rauskriechen
function doAction() {
  if (state !== 'playing' || kidnapping.active) return;
  if (activeWorld === garage) garageEvents.action();
  else if (activeWorld === world) roadEvents.action();
  else if (activeWorld === yard) yardEvents.action();
  else if (activeWorld === house) houseEvents.action();
}
addEventListener('keydown', (e) => {
  if (e.code === 'KeyE' && !e.repeat) doAction();
});

if (lastPointerType === 'touch') {
  document.body.classList.add('touch');
  overlayText.textContent = 'Tap to start';
}

function play() {
  state = 'playing';
  player.enabled = !kidnapping.active;
  sound.wind();
  // ganz am Anfang: man steigt aus dem Bus
  if (!introStarted) {
    introStarted = true;
    if (!TEST && activeWorld === world) roadEvents.startBus();
  }
  overlay.classList.add('hidden');
  if (touchMode) touch.show();
  if (!hintShown) {
    hintShown = true;
    hint.textContent = touchMode
      ? 'Left: move (push all the way = run)  \u00b7  Swipe right side: look  \u00b7  LIGHT: flashlight'
      : 'WASD move \u00b7 Mouse look \u00b7 Shift run \u00b7 F flashlight \u00b7 Esc pause';
    hint.classList.remove('hidden');
    setTimeout(() => hint.classList.add('hidden'), 9000);
  }
}

function pause() {
  if (state !== 'playing') return;
  state = 'paused';
  player.enabled = false;
  player.keys.clear();
  touch.hide();
  overlayText.textContent = touchMode ? 'PAUSED  -  Tap to continue' : 'PAUSED  -  Click to continue';
  overlay.classList.remove('hidden');
}

function goFullscreen() {
  const el = document.documentElement;
  const req = el.requestFullscreen || el.webkitRequestFullscreen;
  if (!req || document.fullscreenElement || document.webkitFullscreenElement) return;
  try {
    const p = req.call(el);
    if (p && p.then) {
      p.then(() => screen.orientation?.lock?.('landscape').catch(() => {})).catch(() => {});
    }
  } catch { /* iPhone kann das nicht, macht nichts */ }
}

overlay.addEventListener('pointerdown', (e) => { lastPointerType = e.pointerType; });

overlay.addEventListener('click', () => {
  sound.start();
  const canLock = typeof canvas.requestPointerLock === 'function';
  touchMode = lastPointerType !== 'mouse' || !canLock;
  document.body.classList.toggle('touch', touchMode);
  if (touchMode) {
    player.touchMove = touch.move;
    goFullscreen();
    play();
  } else {
    player.touchMove = null;
    goFullscreen();
    const p = canvas.requestPointerLock();
    if (p && p.catch) p.catch(() => {});
  }
});

document.addEventListener('pointerlockchange', () => {
  if (document.pointerLockElement === canvas) play();
  else if (!touchMode) pause();
});

// App gewechselt / Bildschirm aus -> Pause
document.addEventListener('visibilitychange', () => {
  if (document.hidden) pause();
});

document.addEventListener('mousemove', (e) => {
  if (state === 'playing' && !touchMode) player.look(e.movementX, e.movementY);
});

// Vorspann (Warnung, INSPIRED BY REAL STORIES, VEXTAIL PRESENTS) - beim Testen nicht
if (TEST) document.getElementById('intro').remove();
else runIntro({ sound, touch: probablyTouch() });

if (TEST) {
  state = 'playing';
  player.enabled = true;
  overlay.classList.add('hidden');
  const num = (k, d) => (params.has(k) ? parseFloat(params.get(k)) : d);
  player.pos.x = num('x', player.pos.x);
  player.pos.z = num('z', player.pos.z);
  player.yaw = num('yaw', player.yaw);
  player.pitch = num('pitch', 0);
  player.flashlightOn = params.get('light') !== '0';
  if (params.has('touch')) {
    touchMode = true;
    document.body.classList.add('touch');
    player.touchMove = touch.move;
    touch.show();
  }
  player.placeCamera();
  player.lightDir.copy(player.forward());
  if (params.has('garage')) {
    enterGarage();
    player.pos.x = num('x', player.pos.x);
    player.pos.z = num('z', player.pos.z);
    player.yaw = num('yaw', player.yaw);
    player.pitch = num('pitch', 0);
    player.flashlightOn = params.get('light') !== '0';
    if (params.has('intruder')) garageEvents.timer = num('intruder', 0);
    if (params.has('hide')) {
      const o = garage.cabinet.outside;
      player.pos.set(o.x, 0, o.z);
      garageEvents.toggleHide();
      if (params.has('noslats')) { garageEvents.slats.style.display = 'none'; garage.noSlats = true; garage.setHidden(true); }
    }
    if (params.has('crowbar')) {
      garageEvents.haveCrowbar = true;
      garage.setCrowbar(false);
      showCrowbar(true);
    }
    if (params.has('pry')) { garageEvents.pry = num('pry', 4); garageEvents.doorShown = garageEvents.pry * 0.09; garage.setDoor(garageEvents.doorShown); }
    if (params.has('man')) {     // Mann steht vor dem Schrank
      const ge = garageEvents, pt = ge.route[3];
      ge.fig.group.position.set(pt.x, 0, pt.z);
      ge.fig.face(pt.look.x, pt.look.z);
      ge.fig.group.visible = true;
      ge.state = 'waiting';
      ge.leg = 3;
      ge.route[3] = { ...pt, wait: 999 };   // bleibt stehen (nur für Bilder)
      ge.t = num("mant", -1000);
      garage.setDoor(1);
    }
  }
  if (params.has('yard')) {
    enterYard();
    showCrowbar(true);
    yardEvents.intro = 0;
    player.frozen = false;
    player.cam.dy = 0;
    setFade(0);
    player.pos.x = num('x', player.pos.x);
    player.pos.z = num('z', player.pos.z);
    player.yaw = num('yaw', player.yaw);
    player.pitch = num('pitch', 0);
    player.flashlightOn = params.get('light') !== '0';
    player.placeCamera();
    if (params.has('out')) {    // Mann ist schon draußen und sucht
      yardEvents.comeOut = 0;
      yardEvents.update(0.01);
      yardEvents.t = 5;
      yardEvents.update(0.01);
      const g = yardEvents.fig.group.position;
      g.x = num('mx', g.x);
      g.z = num('mz', g.z);
      if (params.has('mface')) yardEvents.fig.face(player.pos.x, player.pos.z);
    }
    if (params.has('closed')) {    // er ist draußen und hat die Haustür zugezogen
      yardEvents.frontShut = true;
    }
    if (params.has('broken')) {    // Haustür schon aufgebrochen
      yardEvents.frontShut = true;
      yardEvents.broken = true;
      yard.setHouseDoor(0.95);
    }
    if (params.has('end')) {
      yardEvents.startEnding();
      for (let i = 0; i < num('endt', 0) * 60; i++) yardEvents.update(1 / 60);
    }
  }
  if (params.has('house')) {      // im Haus (Mann kommt nach 'manin' Sekunden, oder ist schon drin: manin=0)
    enterYard();
    showCrowbar(true);
    yardEvents.intro = 0;
    player.frozen = false;
    player.cam.dy = 0;
    yardEvents.broken = true;
    yardEvents.frontShut = true;
    yard.setHouseDoor(0.95);
    enterHouse('front', { manInside: params.get('manin') === '0', chasing: false });
    houseEvents.fadeIn = 0;
    setFade(0);
    if (params.has('manin') && params.get('manin') !== '0') houseEvents.arriveT = num('manin', 9);
    if (!params.has('manin')) houseEvents.arriveT = 9999;
    if (params.has('freed')) {
      hostage.free(house);
      hostage.attach(house, player);
    }
    player.pos.x = num('x', player.pos.x);
    player.pos.z = num('z', player.pos.z);
    player.yaw = num('yaw', player.yaw);
    player.pitch = num('pitch', 0);
    player.flashlightOn = params.get('light') !== '0';
    player.placeCamera();
    if (params.has('freed')) hostage.attach(house, player);
    if (params.has('mx')) {
      const g = houseEvents.fig.group.position;
      g.set(num('mx', g.x), house.floorAt(num('mx', g.x), num('mz', g.z)), num('mz', g.z));
      houseEvents.fig.group.visible = true;
      if (params.has('mface')) houseEvents.fig.face(player.pos.x, player.pos.z);
      if (params.has('mstay')) { houseEvents.state = 'wait'; houseEvents.waitFor = 9999; houseEvents.goal = {}; }
    }
  }
  introStarted = true;
  if (params.has('scare')) {     // Jumpscare anhalten bei Zeit t (nur für Bilder)
    const fig = activeWorld === yard ? yardEvents.fig : activeWorld === house ? houseEvents.fig : garageEvents.fig;
    fig.group.position.set(player.pos.x + 2, 0, player.pos.z - 2);
    fig.group.visible = true;
    killed(fig);
    for (let i = 0; i < num('scare', 0.2) * 60; i++) jumpscare.update(1 / 60);
    jumpscare.active = false;
    player.cam.shake = 0;
  }
  if (params.has('bus')) roadEvents.startBus();
  if (params.has('runover')) {   // Bild: unter dem Bus, Zeit t nach dem Aufprall (nur für Tests)
    watcher.timer = 9999;
    roadEvents.phoneAt = 9999;
    roadEvents.startBus();
    for (let i = 0; i < 180; i++) roadEvents.update(1 / 60);
    const b = roadEvents.bus.group.position;
    player.pos.set(b.x, 0, b.z + roadEvents.bus.L / 2 + 0.3);
    roadEvents.runOver();
    for (let i = 0; i < num('runover', 0.5) * 60; i++) roadEvents.update(1 / 60);
    roadEvents.update = () => {};
    player.cam.shake = 0;
  }
  if (params.has('phone')) roadEvents.phoneAt = num('phone', 0);
  if (params.has('behind')) watcher.forceBehind(player);
  if (params.has('watch')) watcher.forceAppear(player);
  if (params.has('watchat')) {   // Silhouette d Meter vor dir (nur für Bilder)
    const d = num('watchat', 12);
    watcher.group.position.set(player.pos.x - Math.sin(player.yaw) * d, 0, player.pos.z - Math.cos(player.yaw) * d);
    watcher.group.visible = true;
    watcher.state = 'watching';
    watcher.t = 0;
    watcher.watchFor = 999;
    watcher.face(player.pos.x, player.pos.z);
  }
  if (params.has('grab')) setTimeout(() => watcher.grab(player), num('grab', 0) * 1000);
}

// Am PC (start.bat): dem kleinen Server sagen, dass das Spiel noch offen ist.
// Sonst beendet er sich nach 2 Stunden. Auf der Website passiert hier nichts.
if (location.hostname === 'localhost' || location.hostname === '127.0.0.1') {
  setInterval(() => fetch('/__alive', { cache: 'no-store' }).catch(() => {}), 5000);
}

// Wind draußen (in der Garage nur gedämpft), Angst-Grollen, wenn er nah ist
function updateMood() {
  if (activeWorld === world) {
    sound.setWind(kidnapping.active ? 0.3 : 1);
  } else if (activeWorld === garage) {
    sound.setWind(0.2);
    const ge = garageEvents;
    const near = ['approach', 'opening', 'walking', 'waiting', 'chase'].includes(ge.state) || ge.knifeScare > 0;
    sound.setDread(near ? 1 : 0);
  } else if (activeWorld === yard) {
    sound.setWind(0.9);
    const ye = yardEvents;
    sound.setDread(ye.isOut() ? Math.max(0.15, 1 - ye.dist() / 25) : 0.1);
  } else if (activeWorld === house) {
    sound.setWind(0.15);
    const he = houseEvents;
    sound.setDread(he.inside() ? Math.max(0.3, 1 - he.dist() / 14) : 0.25);
  }
}

// --- Spielschleife ---
let last = performance.now();
function frame(now) {
  const dt = Math.min(Math.max((now - last) / 1000, 0), 0.05);
  last = now;
  if (state === 'playing') {
    if (player.enabled) player.update(dt);
    if (kidnapping.active) kidnapping.update(dt);
    else if (activeWorld === world) {
      watcher.update(dt, player, camera);
      roadEvents.update(dt);
    } else if (activeWorld === garage) garageEvents.update(dt);
    else if (activeWorld === yard) yardEvents.update(dt);
    else if (activeWorld === house) houseEvents.update(dt);
    if (state === 'playing') updatePolice(dt);
    if (state === 'playing') updateTurn(dt);
    if (state === 'playing' && !kidnapping.active) {
      ambience.update(dt, activeWorld === world ? 'road' : activeWorld === garage ? 'garage' : activeWorld === yard ? 'yard' : 'house');
    }
    updateMood();
  } else if (state === 'scare') {
    jumpscare.update(dt);
  }
  activeWorld.update(dt, camera);
  const label = state !== 'playing' || kidnapping.active ? ''
    : activeWorld === garage ? garageEvents.actionLabel()
    : activeWorld === world ? roadEvents.actionLabel()
    : activeWorld === yard ? yardEvents.actionLabel()
    : activeWorld === house ? houseEvents.actionLabel() : '';
  touch.setAction(label || null);
  look.render(activeScene, camera, now / 1000);
  requestAnimationFrame(frame);
}
requestAnimationFrame(frame);

window.__missing = { ambience, updateTurn, getPolice: () => policeT, setPolice: (t) => { policeT = t; }, updatePolice, house, houseEvents, hostage, enterHouse, leaveHouse, roadEvents, jumpscare, scene, world, yard, yardEvents, setFade, held, camera, player, renderer, watcher, kidnapping, garage, sound, garageEvents, getState: () => state };
