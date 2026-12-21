// MISSING - Startpunkt. Baut alles zusammen und lässt das Spiel laufen.
import * as THREE from 'three';
import { createLook } from './look.js';
import { buildWorld } from './world/world.js';
import { Player } from './player.js';
import { Sound } from './sound.js';
import { TouchControls, probablyTouch } from './touch.js';
import { Watcher } from './watcher.js';
import { Kidnapping } from './events.js';
import { buildGarage } from './world/garage.js';
import { GarageEvents } from './intruder.js';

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
let activeScene = scene;
let activeWorld = world;

// In der Garage: Schrank zum Verstecken und der Mann, der hereinkommt
const garageEvents = new GarageEvents({ garage, player, sound, look, onKill: () => killed() });

function enterGarage() {
  watcher.group.visible = false;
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

function killed() {
  state = 'dead';
  player.enabled = false;
  player.keys.clear();
  garageEvents.stop();
  touch.hide();
  sound.kill();
  deathText.textContent = touchMode ? 'Tippen zum Weitermachen' : 'Klicken zum Weitermachen';
  // Animation neu starten
  deathEl.classList.remove('show');
  void deathEl.offsetWidth;
  deathEl.classList.add('show');
  if (document.pointerLockElement) document.exitPointerLock();
}

// nochmal in der Garage aufwachen (nicht ganz von vorne)
deathEl.addEventListener('click', () => {
  if (state !== 'dead') return;
  deathEl.classList.remove('show');
  player.enterWorld(garage, garage.scene);
  player.flashlightOn = true;
  garageEvents.start();
  sound.start();
  if (touchMode) {
    play();
  } else {
    goFullscreen();
    const p = canvas.requestPointerLock();
    if (p && p.catch) p.catch(() => {});
  }
});

const kidnapping = new Kidnapping({
  player,
  sound,
  onBlack: enterGarage,
  onDone: () => { player.enabled = state === 'playing'; },
});

watcher.onGrab = () => {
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
  onAction: () => { if (state === 'playing') garageEvents.toggleHide(); },
});

// E = verstecken / rauskommen
addEventListener('keydown', (e) => {
  if (e.code === 'KeyE' && !e.repeat && state === 'playing' && activeWorld === garage) garageEvents.toggleHide();
});

if (lastPointerType === 'touch') {
  document.body.classList.add('touch');
  overlayText.textContent = 'Tippen zum Starten';
}

function play() {
  state = 'playing';
  player.enabled = !kidnapping.active;
  overlay.classList.add('hidden');
  if (touchMode) touch.show();
  if (!hintShown) {
    hintShown = true;
    hint.textContent = touchMode
      ? 'Links: laufen (ganz schieben = rennen)  \u00b7  Rechts wischen: umschauen  \u00b7  LICHT: Taschenlampe'
      : 'WASD laufen \u00b7 Maus umschauen \u00b7 Shift rennen \u00b7 F Taschenlampe \u00b7 Esc Pause';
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
  overlayText.textContent = touchMode ? 'PAUSE  -  Tippen zum Weitermachen' : 'PAUSE  -  Klicken zum Weitermachen';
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
      if (params.has('noslats')) garageEvents.slats.style.display = 'none';
    }
    if (params.has('man')) {     // Mann steht vor dem Schrank
      const ge = garageEvents, pt = ge.route[3];
      ge.fig.group.position.set(pt.x, 0, pt.z);
      ge.fig.face(pt.look.x, pt.look.z);
      ge.fig.group.visible = true;
      ge.state = 'waiting';
      ge.leg = 3;
      ge.t = -1000;
      garage.setDoor(1);
    }
  }
  if (params.has('watch')) watcher.forceAppear(player);
  if (params.has('grab')) setTimeout(() => watcher.grab(player), num('grab', 0) * 1000);
}

// Am PC (start.bat): dem kleinen Server sagen, dass das Spiel noch offen ist.
// Sonst beendet er sich nach 2 Stunden. Auf der Website passiert hier nichts.
if (location.hostname === 'localhost' || location.hostname === '127.0.0.1') {
  setInterval(() => fetch('/__alive', { cache: 'no-store' }).catch(() => {}), 5000);
}

// --- Spielschleife ---
let last = performance.now();
function frame(now) {
  const dt = Math.min(Math.max((now - last) / 1000, 0), 0.05);
  last = now;
  if (state === 'playing') {
    if (player.enabled) player.update(dt);
    if (kidnapping.active) kidnapping.update(dt);
    else if (activeWorld === world) watcher.update(dt, player, camera);
    else if (activeWorld === garage) garageEvents.update(dt);
  }
  activeWorld.update(dt, camera);
  const label = state === 'playing' && activeWorld === garage ? garageEvents.actionLabel() : '';
  touch.setAction(label || null);
  look.render(activeScene, camera, now / 1000);
  requestAnimationFrame(frame);
}
requestAnimationFrame(frame);

window.__missing = { scene, camera, player, renderer, watcher, kidnapping, garage, sound, garageEvents, getState: () => state };
