// Der Gefangene im Keller (der Fünfte von den Plakaten, lebt noch).
// Erst sitzt er gefesselt und geknebelt auf dem Stuhl. Nach dem Losbinden folgt er
// dir: er läuft deinen Weg nach (eine Spur aus deinen letzten Schritten), so bleibt
// er nicht an Wänden hängen. Er kommt mit durch Fenster und Türen und über den Hof.
import { makePerson } from './people.js';
import { tex } from './world/textures.js';

export const HOSTAGE = 4;     // welche Person von den Plakaten

export class Hostage {
  constructor(look, sound) {
    this.sound = sound;
    this.person = makePerson(look, HOSTAGE, { gag: true });
    this.gagMap = this.person.faceMat.map;
    this.freeMap = tex.personFace(HOSTAGE);
    this.state = 'tied';
    this.trail = [];
    this.walkT = 0;
    this.t = 0;
  }

  get group() {
    return this.person.group;
  }

  get following() {
    return this.state === 'follow';
  }

  // gefesselt auf den Stuhl im Keller setzen
  reset(house) {
    this.state = 'tied';
    this.trail = [];
    house.scene.add(this.group);
    const h = house.hostage;
    this.group.position.set(h.x, house.cellarY, h.z);
    this.group.rotation.set(0, h.ry, 0);
    this.person.sit();
    this.person.faceMat.map = this.gagMap;
    this.person.faceMat.needsUpdate = true;
    house.ropes.visible = true;
  }

  // losgebunden: Knebel ab, aufstehen
  free(house) {
    this.state = 'follow';
    house.ropes.visible = false;
    this.person.faceMat.map = this.freeMap;
    this.person.faceMat.needsUpdate = true;
    this.person.walk(0);
    // einen Schritt vom Stuhl weg (nach vorne)
    const g = this.group;
    g.position.x += Math.sin(g.rotation.y) * 0.55;
    g.position.z += Math.cos(g.rotation.y) * 0.55;
  }

  // in eine andere Welt mitnehmen und hinter den Spieler stellen
  attach(world, player) {
    world.scene.add(this.group);
    const back = { x: player.pos.x + Math.sin(player.yaw) * 1.1, z: player.pos.z + Math.cos(player.yaw) * 1.1 };
    this.group.position.set(back.x, 0, back.z);
    this.collide(world);
    this.group.position.y = world.floorAt ? world.floorAt(back.x, back.z) : 0;
    this.trail = [];
    this.person.face(player.pos.x, player.pos.z);
  }

  collide(world) {
    const p = this.group.position;
    const q = { x: p.x, z: p.z };
    world.collide(q, 0.25);
    p.x = q.x;
    p.z = q.z;
  }

  // Kopf dreht sich zu dir, wenn er gefesselt ist; zappelt
  lookAt(px, pz, dt) {
    this.t += dt;
    const g = this.group;
    const want = Math.atan2(px - g.position.x, pz - g.position.z) - g.rotation.y;
    let a = want;
    while (a > Math.PI) a -= Math.PI * 2;
    while (a < -Math.PI) a += Math.PI * 2;
    a = Math.max(-1.1, Math.min(1.1, a));
    const n = this.person.neck;
    n.rotation.y += (a - n.rotation.y) * Math.min(1, dt * 4);
    n.rotation.x = Math.sin(this.t * 0.9) * 0.08;
    // zerrt an den Fesseln
    this.person.torso.rotation.z = Math.sin(this.t * 7) * 0.04 * (Math.sin(this.t * 0.7) > 0.4 ? 1 : 0);
  }

  update(dt, player, world) {
    if (this.state !== 'follow') return;
    const g = this.group.position;
    const p = player.pos;
    // Spur: alle 35 cm ein Punkt
    const last = this.trail[this.trail.length - 1];
    if (!last || Math.hypot(p.x - last.x, p.z - last.z) > 0.35) {
      this.trail.push({ x: p.x, z: p.z });
      if (this.trail.length > 240) this.trail.shift();
    }
    while (this.trail.length && Math.hypot(this.trail[0].x - g.x, this.trail[0].z - g.z) < 0.3) this.trail.shift();
    const dist = Math.hypot(p.x - g.x, p.z - g.z);
    let moving = false;
    if (dist > 1.3 && this.trail.length) {
      const t = this.trail[0];
      const dx = t.x - g.x, dz = t.z - g.z;
      const d = Math.hypot(dx, dz) || 1;
      const speed = dist > 4 ? 4.3 : player.running ? 3.9 : 2.1;
      const s = Math.min(d, speed * dt);
      g.x += (dx / d) * s;
      g.z += (dz / d) * s;
      this.collide(world);
      this.person.face(t.x, t.z);
      moving = true;
      const before = Math.floor(this.walkT / Math.PI);
      this.walkT += dt * (speed > 3 ? 12 : 6.5);
      this.person.walk(Math.sin(this.walkT), speed > 3 ? 1.6 : 1);
      if (Math.floor(this.walkT / Math.PI) !== before) {
        this.sound.step(world.surfaceAt(g.x, g.z), speed > 3, 0.25);
      }
    }
    if (!moving) {
      this.person.walk(0);
      if (dist < 3) this.person.face(p.x, p.z);
    }
    g.y = world.floorAt ? world.floorAt(g.x, g.z) : 0;
  }
}
