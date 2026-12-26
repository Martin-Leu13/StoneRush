// Die schwarze Silhouette.
//  - taucht in der Ferne auf (meist im Nebel) und beobachtet den Spieler
//  - kommt man ihr zu nah, dreht sie sich um und rennt weg
//  - nach ein paar Begegnungen steht sie irgendwann unbemerkt hinter dem Spieler
//    -> dann wird onGrab() aufgerufen (der Sack)
//  - steht man lange still (AFK), kommt er langsam auf einen zu und holt einen.
//    Bewegt man sich, solange er noch weit weg ist, rennt er weg. Ist er schon nah: zu spät.
import * as THREE from 'three';
import { makeFigure } from './figure.js';

const TOO_CLOSE = 16;       // näher als das -> sie rennt weg
const GONE_DIST = 48;       // so weit weg -> sie verschwindet im Nebel
const RUN_SPEED = 7;        // Meter pro Sekunde, schneller als der Spieler rennen kann
const STALK_AFTER = 15;     // so lange still stehen -> er kommt dich holen
const STALK_SPEED = 1.15;   // langsames, gruseliges Gehen
const TOO_LATE = 7;         // näher als das: bewegst du dich jetzt, rennt er auf dich zu

const rand = (a, b) => a + Math.random() * (b - a);

export class Watcher {
  constructor(scene, world, look, sound) {
    this.world = world;
    this.sound = sound;
    this.onGrab = null;

    const fig = makeFigure(look);
    const g = fig.group;
    this.fig = fig;
    this.legL = fig.legL;
    this.legR = fig.legR;
    this.armL = fig.armL;
    this.armR = fig.armR;

    g.visible = false;
    scene.add(g);
    this.group = g;

    this.state = 'hidden';
    this.timer = rand(20, 32);       // bis zum ersten Auftauchen
    this.t = 0;
    this.walk = 0;
    this.dir = new THREE.Vector2();
    this.sightings = 0;
    this.grabAfter = 4 + Math.floor(Math.random() * 3);   // nach 4 bis 6 Begegnungen
    this.grabTimer = null;
    this.behind = false;
    this.idleT = 0;          // wie lange der Spieler schon still steht
    this.lastPos = null;
    this.canStalk = () => true;   // wird von main gesetzt (nicht beim Bus, nicht am Telefon)
  }

  inView(camera) {
    const p = new THREE.Vector3(this.group.position.x, 1.3, this.group.position.z).project(camera);
    return p.z < 1 && Math.abs(p.x) < 1.05 && Math.abs(p.y) < 1.05;
  }

  distTo(player) {
    return Math.hypot(player.pos.x - this.group.position.x, player.pos.z - this.group.position.z);
  }

  hide(next) {
    this.group.visible = false;
    this.state = 'hidden';
    this.timer = next;
  }

  ok(x, z) {
    const b = this.world.bounds;
    if (x < b.minX + 2 || x > b.maxX - 2 || z < b.minZ + 2 || z > b.maxZ - 2) return false;
    const p = { x, z };
    this.world.collide(p, 0.45);
    return Math.abs(p.x - x) + Math.abs(p.z - z) < 0.01;   // steckt nicht in etwas drin
  }

  // sucht eine Stelle 24-34 m entfernt, schräg vor dem Spieler.
  // Am liebsten im Licht einer Laterne, da sieht man sie am besten.
  appear(player) {
    const px = player.pos.x, pz = player.pos.z;
    const fx = -Math.sin(player.yaw), fz = -Math.cos(player.yaw);
    const lit = [], free = [];
    for (const s of this.world.litSpots || []) {
      for (let k = 0; k < 3; k++) {
        const x = s.x + rand(-2.5, 2.5), z = s.z + rand(-3, 3);
        const d = Math.hypot(x - px, z - pz);
        const ahead = ((x - px) * fx + (z - pz) * fz) / (d || 1);
        if (d > 22 && d < 38 && ahead > 0.3) lit.push([x, z]);
      }
    }
    for (let i = 0; i < 25; i++) {
      const a = player.yaw + (Math.random() < 0.5 ? -1 : 1) * rand(0.3, 0.9);
      const d = rand(24, 34);
      free.push([px - Math.sin(a) * d, pz - Math.cos(a) * d]);
    }
    // meistens zuerst im Laternenlicht versuchen, sonst irgendwo - und immer einen Ersatz haben
    const candidates = lit.length && Math.random() >= 0.4 ? lit.concat(free) : free.concat(lit);
    for (const [x, z] of candidates) {
      if (!this.ok(x, z)) continue;
      this.group.position.set(x, 0, z);
      this.group.visible = true;
      this.state = 'watching';
      this.t = 0;
      this.watchFor = rand(12, 24);
      this.sightings++;
      this.pose(0);
      return true;
    }
    return false;
  }

  face(x, z) {
    const dx = x - this.group.position.x, dz = z - this.group.position.z;
    this.group.rotation.y = Math.atan2(dx, dz);
  }

  pose(swing, amp = 1) {
    this.fig.pose(swing, amp);
  }

  update(dt, player, camera) {
    this.t += dt;

    // steht der Spieler still?
    const lp = this.lastPos;
    if (!lp || Math.hypot(player.pos.x - lp.x, player.pos.z - lp.z) > 0.05) {
      this.lastPos = { x: player.pos.x, z: player.pos.z };
      this.idleT = 0;
    } else {
      this.idleT += dt;
    }
    // (steht er nach dem Telefon hinter dir, zählt Stillstehen nicht)
    const afk = this.idleT >= STALK_AFTER && this.canStalk() && !this.behind;

    if (this.state === 'stalk') {
      this.updateStalk(dt, player);
      return;
    }
    if (afk && this.state === 'watching') {
      this.startStalk();
      return;
    }
    if (afk && this.state === 'hidden') {
      // taucht vor dir auf und kommt dann auf dich zu
      if (this.appear(player)) this.startStalk();
      return;
    }

    if (this.state === 'hidden') {
      // genug Begegnungen -> irgendwann, wenn man nicht damit rechnet
      if (this.sightings >= this.grabAfter) {
        if (this.grabTimer === null) this.grabTimer = rand(15, 40);
        this.grabTimer -= dt;
        if (this.grabTimer <= 0) this.grab(player);
        return;
      }
      this.timer -= dt;
      if (this.timer <= 0 && !this.appear(player)) this.timer = 2;
      return;
    }

    if (this.state === 'watching' && this.behind) {
      // steht hinter dir (nach dem Telefon). Drehst du dich um: Schreck, er rennt weg.
      this.face(player.pos.x, player.pos.z);
      this.fig.idle(dt, this.t);
      if (this.inView(camera)) {
        this.behind = false;
        if (this.sound) this.sound.sting(1);
        this.startLeaving(player);
      } else if (this.t > 14) {
        // nicht umgedreht: geheimes Ende DON'T TURN AROUND (wenn main es will)
        this.behind = false;
        if (this.onNeverTurned) {
          this.group.visible = false;
          this.state = 'gone';
          this.onNeverTurned();
        } else this.hide(rand(12, 24));
      }
      return;
    }

    if (this.state === 'watching') {
      this.face(player.pos.x, player.pos.z);
      // Kopf hängt schief und zuckt (mit Knacken, wenn man nah genug ist)
      const d0 = this.distTo(player);
      if (this.fig.idle(dt, this.t) && this.sound) this.sound.crack(Math.max(0, 1 - d0 / 32) * 0.8);
      // schaut man weg, steht er plötzlich näher
      this.creepT = (this.creepT ?? 6) - dt;
      if (this.creepT <= 0) {
        this.creepT = 5 + Math.random() * 4;
        if (!this.inView(camera) && d0 > TOO_CLOSE + 5) {
          const p = this.group.position;
          const k = Math.min(0.35, (d0 - TOO_CLOSE - 3) / d0);
          const nx = p.x + (player.pos.x - p.x) * k, nz = p.z + (player.pos.z - p.z) * k;
          if (this.ok(nx, nz)) { p.x = nx; p.z = nz; }
        }
      }
      // ganz leichtes Atmen
      this.group.position.y = Math.sin(this.t * 1.3) * 0.008;
      if (this.distTo(player) < TOO_CLOSE) {
        this.startLeaving(player);
      } else if (this.t > this.watchFor && !this.inView(camera)) {
        this.hide(rand(12, 28));
      }
      return;
    }

    if (this.state === 'leaving') {
      const p = this.group.position;
      const nx = p.x + this.dir.x * RUN_SPEED * dt;
      const nz = p.z + this.dir.y * RUN_SPEED * dt;
      const q = { x: nx, z: nz };
      this.world.collide(q, 0.4);
      p.x = q.x;
      p.z = q.z;
      this.face(p.x + this.dir.x, p.z + this.dir.y);
      const before = Math.floor(this.walk / Math.PI);
      this.walk += dt * 14;
      this.pose(Math.sin(this.walk), 1.7);
      p.y = Math.abs(Math.sin(this.walk)) * 0.09;
      const d = this.distTo(player);
      // Schritte: je weiter weg, desto leiser
      if (this.sound && Math.floor(this.walk / Math.PI) !== before) {
        const vol = Math.pow(Math.max(0, 1 - d / GONE_DIST), 1.5) * 0.9;
        if (vol > 0.02) this.sound.step(this.world.surfaceAt(p.x, p.z), true, vol);
      }
      if (d > GONE_DIST || (this.t > 2 && !this.inView(camera)) || this.t > 8) {
        this.hide(rand(12, 28));
      }
    }
  }

  startStalk() {
    this.state = 'stalk';
    this.behind = false;
    this.t = 0;
    this.rush = false;
  }

  // er kommt langsam auf dich zu. Bewegst du dich, solange er weit weg ist: er rennt weg.
  // Ist er schon nah, rennt er auf dich zu.
  updateStalk(dt, player) {
    const p = this.group.position;
    const d = this.distTo(player);
    const moving = this.idleT < 0.3;
    if (moving && !this.rush) {
      if (d > TOO_LATE) { this.startLeaving(player); return; }
      this.rush = true;
      if (this.sound) this.sound.spotted();
    }
    if (d < 1.1) { this.grab(player); return; }
    const speed = this.rush ? 6.5 : STALK_SPEED;
    const s = Math.min(d - 1.0, speed * dt);
    p.x += ((player.pos.x - p.x) / d) * s;
    p.z += ((player.pos.z - p.z) / d) * s;
    p.y = 0;
    this.face(player.pos.x, player.pos.z);
    const before = Math.floor(this.walk / Math.PI);
    this.walk += dt * (this.rush ? 14 : 5);
    this.pose(Math.sin(this.walk), this.rush ? 1.7 : 0.8);
    if (!this.rush && this.fig.idle(dt, this.t) && this.sound) this.sound.crack(Math.max(0, 1 - d / 30));
    if (this.sound && Math.floor(this.walk / Math.PI) !== before) {
      const vol = Math.max(0.05, 1 - d / 35) * 0.8;
      this.sound.step(this.world.surfaceAt(p.x, p.z), this.rush, vol);
    }
  }

  // stellt sich direkt hinter den Spieler (man sieht sie nicht).
  // Ist er schon ganz nah (kam auf dich zu), bleibt er, wo er ist.
  grab(player) {
    this.state = 'grab';
    if (this.distTo(player) > 1.6) {
      const bx = player.pos.x + Math.sin(player.yaw) * 0.9;
      const bz = player.pos.z + Math.cos(player.yaw) * 0.9;
      this.group.position.set(bx, 0, bz);
    }
    this.face(player.pos.x, player.pos.z);
    this.pose(0);
    this.group.visible = true;
    if (this.onGrab) this.onGrab();
  }

  // nach dem Tod: alles wie beim ersten Start
  reset() {
    this.group.visible = false;
    this.state = 'hidden';
    this.timer = rand(20, 32);
    this.t = 0;
    this.walk = 0;
    this.sightings = 0;
    this.grabAfter = 4 + Math.floor(Math.random() * 3);
    this.grabTimer = null;
    this.behind = false;
    this.idleT = 0;
    this.lastPos = null;
  }

  startLeaving(player) {
    this.state = 'leaving';
    this.t = 0;
    const dx = this.group.position.x - player.pos.x, dz = this.group.position.z - player.pos.z;
    const len = Math.hypot(dx, dz) || 1;
    // weg vom Spieler, etwas zur Seite (Richtung Wald)
    const side = this.group.position.x < 0 ? -0.6 : 0.6;
    this.dir.set(dx / len + side, dz / len).normalize();
  }

  // nach dem Anruf: steht ein paar Meter hinter dem Spieler
  forceBehind(player) {
    const bx = Math.sin(player.yaw), bz = Math.cos(player.yaw);   // nach hinten
    for (const d of [7, 9, 5, 11]) {
      for (const side of [0, 0.5, -0.5, 1, -1]) {
        const x = player.pos.x + bx * d + bz * side * 2;      // etwas seitlich versetzt
        const z = player.pos.z + bz * d - bx * side * 2;
        if (!this.ok(x, z)) continue;
        this.group.position.set(x, 0, z);
        this.group.visible = true;
        this.state = 'watching';
        this.behind = true;
        this.t = 0;
        this.sightings++;
        this.pose(0);
        this.face(player.pos.x, player.pos.z);
        return true;
      }
    }
    return false;
  }

  // für Tests: sofort vor dem Spieler auftauchen
  forceAppear(player) {
    this.appear(player);
  }
}
