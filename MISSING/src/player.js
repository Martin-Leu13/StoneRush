// Der Spieler: First Person, Laufen, Umschauen, Taschenlampe, Schritte.
import * as THREE from 'three';

const EYE = 1.62;          // Augenhöhe in Metern
const WALK = 2.0;          // Meter pro Sekunde
const RUN = 3.8;
const RADIUS = 0.3;
const STRIDE = 0.8;        // Meter pro Schritt
const MOUSE = 0.0022;

export class Player {
  constructor(camera, scene, world, sound) {
    this.camera = camera;
    this.world = world;
    this.sound = sound;
    this.enabled = false;

    this.pos = new THREE.Vector3(world.spawn.x, 0, world.spawn.z);
    this.vel = new THREE.Vector2();
    this.yaw = world.spawn.yaw;
    this.pitch = 0;
    this.keys = new Set();
    this.touchMove = null;   // wird bei Touch-Steuerung gesetzt
    this.frozen = false;     // z.B. im Schrank: nicht laufen, nur schauen
    this.lookLimit = null;   // { yaw, yawRange, pitchRange }: Blick eingeschränkt
    this.running = false;

    this.stepPhase = 0;   // zählt Schritte (1 = ein Schritt)
    this.bob = 0;
    // Zusätzliche Kamera-Bewegung für Szenen (z.B. der Sack): Höhe, Kippen, Wackeln
    this.cam = { dy: 0, roll: 0, shake: 0 };

    // Taschenlampe: folgt dem Blick mit etwas Verzögerung
    this.flashlightOn = true;
    this.light = new THREE.SpotLight(0xfff0d2, 0, 30, 0.36, 0.55, 1.5);
    scene.add(this.light, this.light.target);
    this.lightDir = new THREE.Vector3();
    this.flicker = 0;

    addEventListener('keydown', (e) => this.key(e, true));
    addEventListener('keyup', (e) => this.key(e, false));
    addEventListener('blur', () => this.keys.clear());

    this.camera.rotation.order = 'YXZ';
    this.placeCamera();
    this.lightDir.copy(this.forward());
  }

  key(e, down) {
    if (down) {
      this.keys.add(e.code);
      if (e.code === 'KeyF' && this.enabled && !e.repeat) this.toggleFlashlight();
    } else {
      this.keys.delete(e.code);
    }
  }

  // in eine andere Welt wechseln (z.B. Garage). Die Taschenlampe kommt mit.
  enterWorld(world, scene) {
    this.world = world;
    scene.add(this.light, this.light.target);
    this.pos.set(world.spawn.x, 0, world.spawn.z);
    this.vel.set(0, 0);
    this.yaw = world.spawn.yaw;
    this.pitch = 0;
    this.placeCamera();
    this.lightDir.copy(this.forward());
  }

  toggleFlashlight() {
    this.flashlightOn = !this.flashlightOn;
    this.sound.click();
  }

  look(dx, dy) {
    this.yaw -= dx * MOUSE;
    this.pitch -= dy * MOUSE;
    this.pitch = Math.max(-1.45, Math.min(1.45, this.pitch));
    const l = this.lookLimit;
    if (l) {
      this.yaw = Math.max(l.yaw - l.yawRange, Math.min(l.yaw + l.yawRange, this.yaw));
      this.pitch = Math.max(-l.pitchRange, Math.min(l.pitchRange, this.pitch));
    }
  }

  forward(out = new THREE.Vector3()) {
    return this.camera.getWorldDirection(out);
  }

  update(dt) {
    if (this.frozen) {
      this.vel.set(0, 0);
      this.bob += (0 - this.bob) * (1 - Math.exp(-8 * dt));
      this.placeCamera();
      this.updateFlashlight(dt);
      return;
    }
    const k = this.keys;
    let f = (k.has('KeyW') || k.has('ArrowUp') ? 1 : 0) - (k.has('KeyS') || k.has('ArrowDown') ? 1 : 0);
    let s = (k.has('KeyD') || k.has('ArrowRight') ? 1 : 0) - (k.has('KeyA') || k.has('ArrowLeft') ? 1 : 0);
    // Joystick auf Handy/iPad (Werte zwischen -1 und 1)
    const t = this.touchMove;
    if (t) { s += t.x; f += t.y; }
    let len = Math.hypot(s, f);
    if (len > 1) { s /= len; f /= len; len = 1; }

    this.running = f > 0.3 && ((k.has('ShiftLeft') || k.has('ShiftRight')) || (t && t.run));

    const sin = Math.sin(this.yaw), cos = Math.cos(this.yaw);
    const speed = this.running ? RUN : WALK;
    const wx = (s * cos - f * sin) * speed;
    const wz = (-s * sin - f * cos) * speed;

    const blend = 1 - Math.exp(-(len > 0 ? 9 : 12) * dt);
    this.vel.x += (wx - this.vel.x) * blend;
    this.vel.y += (wz - this.vel.y) * blend;

    const oldX = this.pos.x, oldZ = this.pos.z;
    this.pos.x += this.vel.x * dt;
    this.pos.z += this.vel.y * dt;
    this.world.collide(this.pos, RADIUS);
    const moved = Math.hypot(this.pos.x - oldX, this.pos.z - oldZ);

    // Schritte und Kopfwippen
    const before = Math.floor(this.stepPhase);
    this.stepPhase += moved / STRIDE;
    if (Math.floor(this.stepPhase) !== before) {
      this.sound.step(this.world.surfaceAt(this.pos.x, this.pos.z), this.running);
    }
    const targetBob = Math.min(moved / dt / WALK, 1.6);
    this.bob += ((dt > 0 ? targetBob : 0) - this.bob) * (1 - Math.exp(-8 * dt));

    this.placeCamera();
    this.updateFlashlight(dt);
  }

  placeCamera() {
    const ph = this.stepPhase * Math.PI;
    const b = this.bob;
    const sway = Math.cos(ph) * 0.018 * b;
    const c = this.cam;
    const sh = () => (Math.random() - 0.5) * c.shake;
    // Bodenhöhe (z.B. Treppe in den Keller), sonst 0
    const floor = this.world.floorAt ? this.world.floorAt(this.pos.x, this.pos.z) : 0;
    this.camera.position.set(
      this.pos.x + Math.cos(this.yaw) * sway + sh() * 0.05,
      floor + EYE + c.dy + (Math.abs(Math.sin(ph)) * 0.045 - 0.02) * b + sh() * 0.05,
      this.pos.z - Math.sin(this.yaw) * sway,
    );
    this.camera.rotation.set(this.pitch + sh() * 0.03, this.yaw + sh() * 0.03, Math.sin(ph) * 0.004 * b + c.roll);
    this.camera.updateMatrixWorld();
  }

  updateFlashlight(dt) {
    const fwd = this.forward(new THREE.Vector3());
    this.lightDir.lerp(fwd, 1 - Math.exp(-11 * dt));
    if (this.lightDir.dot(fwd) < 0.3) this.lightDir.copy(fwd);   // nie nach hinten leuchten
    this.lightDir.normalize();

    const c = this.camera.position;
    const right = new THREE.Vector3(Math.cos(this.yaw), 0, -Math.sin(this.yaw));
    this.light.position.set(c.x + right.x * 0.2, c.y - 0.15, c.z + right.z * 0.2);
    this.light.target.position.copy(this.light.position).addScaledVector(this.lightDir, 10);

    // ganz leichtes Flackern, wie eine alte Batterie
    this.flicker += dt;
    const wobble = 0.96 + Math.sin(this.flicker * 23) * 0.015 + Math.sin(this.flicker * 7.3) * 0.025;
    let k = 1;
    // Aussetzer: die Lampe flackert ein paar Mal stark und geht kurz ganz aus
    if (this.outT > 0) {
      this.outT -= dt;
      this.outFlip -= dt;
      if (this.outFlip <= 0) {
        this.outOn = !this.outOn;
        this.outFlip = this.outOn ? 0.03 + Math.random() * 0.12 : 0.04 + Math.random() * (this.outT < 0.5 ? 0.4 : 0.15);
      }
      k = this.outOn ? 0.35 + Math.random() * 0.5 : 0.0;
      if (this.outT <= 0) k = 1;
    }
    this.light.intensity = this.flashlightOn ? 120 * wobble * k : 0;
  }

  // Taschenlampe setzt eine Weile aus (Sekunden)
  flickerOut(sec = 1.2) {
    if (!this.flashlightOn || this.outT > 0) return false;
    this.outT = sec;
    this.outFlip = 0;
    this.outOn = true;
    return true;
  }
}
