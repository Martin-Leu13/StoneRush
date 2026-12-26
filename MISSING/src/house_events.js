// Im Haus: der Mann sucht dich, Raum für Raum. Im Keller sind die Entführten.
//
//  - Bricht man die Haustür auf und geht hinein, kommt er nach ein paar Sekunden
//    hinterher (wenn er einen gerade jagt, sofort).
//  - Er läuft über Wegpunkte von Raum zu Raum und leuchtet herum.
//  - Er hört dich rennen (Holzboden!), Gehen hört er nur ganz nah.
//  - Sieht er dich (in seinem Licht, ganz nah, oder deine Taschenlampe), jagt er dich.
//  - Raus geht es durch die Haustür, die Hintertür oder durch Fenster.
//  - Im Keller: vier Tote und einer, der noch lebt. Den kann man losbinden,
//    dann läuft er hinter dir her.
//  - Geheime Enden: Autoschlüssel vom Schlüsselbrett nehmen (draußen wegfahren),
//    ihn im Keller einsperren (Kellertür zuschlagen, wenn er unten ist),
//    mit dem Wandtelefon die Polizei rufen und durchhalten, bis sie kommt.
import * as THREE from 'three';
import { makeFigure } from './figure.js';

const WALK = 1.4;
const CHASE = 4.05;          // etwas schneller als du rennst (3,8) - Ecken und Türen helfen dir
const rand = (a, b) => a + Math.random() * (b - a);
const angDiff = (a, b) => {
  let d = a - b;
  while (d > Math.PI) d -= Math.PI * 2;
  while (d < -Math.PI) d += Math.PI * 2;
  return d;
};

export class HouseEvents {
  constructor({ house, player, sound, look, setFade, say, hostage, onKill, onExit, onSecret, onCall }) {
    this.house = house;
    this.player = player;
    this.sound = sound;
    this.setFade = setFade;
    this.say = say;
    this.hostage = hostage;
    this.onKill = onKill;
    this.onExit = onExit;
    this.onSecret = onSecret || (() => {});
    this.onCall = onCall || (() => {});
    this.running = false;

    this.fig = makeFigure(look);
    this.fig.group.visible = false;
    house.scene.add(this.fig.group);
    this.torch = new THREE.SpotLight(0xfff0d0, 0, 22, 0.36, 0.45, 1.2);
    house.scene.add(this.torch, this.torch.target);
    this.bulb = new THREE.Mesh(new THREE.BoxGeometry(0.09, 0.09, 0.09),
      look.applyTo(new THREE.MeshBasicMaterial({ color: 0xfff4d8, fog: false })));
    this.bulb.position.set(0.3, 1.0, 0.22);
    this.fig.group.add(this.bulb);
    this.prompt = document.getElementById('prompt');
    this.reset();
  }

  reset() {
    this.running = false;
    this.state = 'away';         // away: nicht im Haus, coming: kommt gleich, enter/walk/wait/chase: drin
    this.t = 0;
    this.arriveT = 0;
    this.route = [];
    this.repath = 0;
    this.walk = 0;
    this.heart = 0;
    this.spot = 0;
    this.lost = 0;
    this.sweep = 0;
    this.alerted = false;        // hat er gemerkt, dass du hier bist?
    this.exitT = -1;
    this.exit = null;
    this.untieT = -1;
    this.fadeIn = 0;
    this.sawCellar = false;
    this.whimperT = 2;
    this.lastStep = Math.floor(this.player.stepPhase);
    this.fig.group.visible = false;
    this.torch.intensity = 0;
    this.house.setBackDoor(0);
    this.house.setCellarDoor(1);
    this.house.setKeys(true);
    this.hasKeys = false;        // Autoschlüssel genommen?
    this.phoneUsed = false;
    this.callT = -1;
    this.lockT = -1;
    this.seq = null;             // laufende Szene für ein geheimes Ende (Fernseher, Bett)
    this.house.setTV('off');
    this.hostage.reset(this.house);
    this.setPrompt('');
  }

  // Man kommt herein. manInside: er ist schon im Haus. chasing: er ist dir direkt auf den Fersen.
  enter(entry, { manInside = false, chasing = false } = {}) {
    this.running = true;
    const e = this.house.entries[entry] || this.house.entries.front;
    const p = this.player;
    p.pos.set(e.x, 0, e.z);
    p.yaw = e.yaw;
    p.pitch = 0;
    p.frozen = false;
    p.placeCamera();
    p.lightDir.copy(p.forward());
    this.lastStep = Math.floor(p.stepPhase);
    this.exitT = -1;
    this.fadeIn = 0.6;
    this.setFade(1);
    if (entry === 'back') this.house.setBackDoor(1);
    if (this.hostage.following) this.hostage.attach(this.house, p);
    if (manInside) {
      // er ist irgendwo weiter weg im Haus und sucht
      const far = this.house.rooms
        .map((n) => this.house.byName[n])
        .filter((n) => Math.hypot(n.x - e.x, n.z - e.z) > 5);
      const n = far[(Math.random() * far.length) | 0] || this.house.byName.cellar;
      const g = this.fig.group;
      g.position.set(n.x, this.house.floorAt(n.x, n.z), n.z);
      g.visible = true;
      this.patrol();
    } else {
      this.state = 'coming';
      this.fig.group.visible = false;
      this.arriveT = chasing ? 2.0 : rand(7, 11);
      this.alerted = chasing;
    }
  }

  // Man geht hinaus. Gibt zurück, wo der Mann ist.
  leave() {
    const inside = this.inside();
    const info = {
      manInside: inside,
      chasing: this.state === 'chase',
      alerted: this.alerted || this.state === 'chase',
      coming: this.state === 'coming',
    };
    this.running = false;
    this.torch.intensity = 0;
    this.setPrompt('');
    if (inside) {
      // drinnen lässt er nicht so schnell locker
    } else {
      this.state = 'away';
      this.fig.group.visible = false;
    }
    return info;
  }

  stop() {
    this.running = false;
    this.torch.intensity = 0;
    this.setPrompt('');
  }

  inside() {
    return ['enter', 'walk', 'wait', 'chase'].includes(this.state);
  }

  setPrompt(text) {
    if (!this.prompt) return;
    if (this.prompt.textContent === text && (text ? this.prompt.style.display === 'block' : true)) return;
    this.prompt.textContent = text;
    this.prompt.style.display = text ? 'block' : 'none';
  }

  // --- Entfernungen ---
  dist() {
    const g = this.fig.group.position, p = this.player.pos;
    return Math.hypot(p.x - g.x, p.z - g.z);
  }

  levelDiff() {
    const g = this.fig.group.position, p = this.player.pos;
    return Math.abs(this.house.floorAt(g.x, g.z) - this.house.floorAt(p.x, p.z));
  }

  nearHostage() {
    const h = this.house.hostage, p = this.player.pos;
    return this.house.inCellar(p.z) && Math.hypot(p.x - h.x, p.z - h.z) < 1.35;
  }

  nearExit() {
    const p = this.player.pos;
    return this.house.exits.find((e) => Math.hypot(p.x - e.x, p.z - e.z) < 0.85) || null;
  }

  near(pt, r) {
    const p = this.player.pos;
    return Math.hypot(p.x - pt.x, p.z - pt.z) < r;
  }

  // er ist unten (Treppe oder Keller), du oben an der Kellertür
  canLock() {
    const p = this.player.pos, g = this.fig.group.position;
    return this.house.cellarDoorOpen && this.inside() && this.state !== 'enter'
      && g.z > -9.6 && p.z < -10.35 && this.near(this.house.cellarDoor, 1.1);
  }

  actionLabel() {
    if (!this.running || this.exitT >= 0 || this.untieT >= 0 || this.lockT >= 0 || this.seq || this.state === 'caught') return '';
    if (this.hostage.state === 'tied' && this.nearHostage()) return 'untie him';
    if (this.canLock()) return 'slam the cellar door';
    if (!this.hasKeys && this.near(this.house.keyRack, 0.75)) return 'take the car keys';
    if (!this.phoneUsed && this.callT < 0 && this.near(this.house.phone, 0.8)) return 'call for help';
    if (this.house.tvMode === 'off' && this.near(this.house.tvPoint, 0.75)) return 'turn on the TV';
    if (this.near(this.house.bedPoint, 0.85)) return 'lie down in the bed';
    const e = this.nearExit();
    return e ? e.label : '';
  }

  action() {
    const label = this.actionLabel();
    if (!label) return;
    if (label === 'slam the cellar door') {
      this.lockT = 0;
      this.bangI = 0;
      this.saidLock = false;
      this.state = 'locked';
      this.route = [];
      this.fig.pose(0);
      this.torch.intensity = 0;
      this.house.setCellarDoor(0);
      this.player.frozen = true;
      this.sound.slam();
      this.say('You slam the door and shove the bolt shut.', 3);
      return;
    }
    if (label === 'take the car keys') {
      this.hasKeys = true;
      this.house.setKeys(false);
      this.sound.keys();
      this.makeNoise(0.08);
      this.say('His car keys. The car is parked right outside...', 4);
      return;
    }
    if (label === 'turn on the TV' || label === 'lie down in the bed') {
      this.seq = { kind: label === 'turn on the TV' ? 'tv' : 'bed', t: 0, step: 0, yaw: this.player.yaw, pitch: this.player.pitch };
      this.player.frozen = true;
      this.setPrompt('');
      if (this.seq.kind === 'tv') {
        this.house.setTV('static');
        this.sound.click();
        this.sound.tvStatic(8.5);
        this.makeNoise(0.35);
      } else {
        this.sound.drag(0, 0.8);
      }
      return;
    }
    if (label === 'call for help') {
      this.phoneUsed = true;
      this.callT = 0;
      this.callStep = 0;
      this.player.frozen = true;
      this.sound.dial();
      return;
    }
    if (label === 'untie him') {
      this.untieT = 0;
      this.player.frozen = true;
      this.sound.untie();
      this.makeNoise(0.25);
      return;
    }
    const e = this.nearExit();
    if (e) {
      this.exit = e;
      this.exitT = 0;
      this.player.frozen = true;
      if (e.name === 'back') { this.house.setBackDoor(1); this.sound.houseDoor(); } else if (e.name === 'front') this.sound.creak();
      else this.sound.windowClimb();
      this.makeNoise(e.name.startsWith('win') ? 0.3 : 0.15);
    }
  }

  // Lärm, den er hört (0..1)
  makeNoise(loud) {
    if (!this.inside() || this.state === 'chase') return;
    const d = this.dist() * (this.levelDiff() > 1.2 ? 2 : 1);
    if (loud * 40 > d) {
      this.alerted = true;
      this.investigate(this.player.pos.x, this.player.pos.z);
    }
  }

  // --- der Mann ---
  lookDir() {
    return this.fig.group.rotation.y + this.sweep;
  }

  sees() {
    if (!this.inside() || this.state === 'enter') return false;
    if (this.levelDiff() > 1.2) return false;
    const g = this.fig.group.position, p = this.player.pos;
    const dx = p.x - g.x, dz = p.z - g.z;
    const d = Math.hypot(dx, dz);
    const ang = Math.abs(angDiff(Math.atan2(dx, dz), this.lookDir()));
    const ok = d < 1.6
      || (d < 13 && ang < 0.42)                                // in seinem Lichtkegel
      || (d < 5.5 && ang < 1.25)                               // nah vor ihm
      || (this.player.flashlightOn && d < 18 && ang < 1.4);    // deine Lampe verrät dich
    return ok && this.house.clearLine(g.x, g.z, p.x, p.z);
  }

  goTo(x, z, opts = {}) {
    const g = this.fig.group.position;
    this.route = this.house.path(g.x, g.z, x, z);
    this.goal = { x, z, ...opts };
    this.state = 'walk';
    this.t = 0;
  }

  // nächsten Raum aussuchen: oft den, der dir am nächsten ist
  patrol() {
    const g = this.fig.group.position, p = this.player.pos;
    const rooms = this.house.rooms.map((n) => this.house.byName[n]);
    let pick;
    if (Math.random() < 0.45) {
      pick = rooms.reduce((a, b) => (Math.hypot(b.x - p.x, b.z - p.z) < Math.hypot(a.x - p.x, a.z - p.z) ? b : a));
    } else {
      const others = rooms.filter((n) => Math.hypot(n.x - g.x, n.z - g.z) > 2.5);
      pick = others[(Math.random() * others.length) | 0];
    }
    this.goTo(pick.x, pick.z, { wait: rand(2, 3.5) });
  }

  investigate(x, z) {
    this.goTo(x, z, { wait: 3, search: true });
  }

  moveTo(pt, speed, dt) {
    const g = this.fig.group.position;
    const dx = pt.x - g.x, dz = pt.z - g.z;
    const d = Math.hypot(dx, dz);
    if (d < 0.08) return true;
    const s = Math.min(d, speed * dt);
    g.x += (dx / d) * s;
    g.z += (dz / d) * s;
    this.house.collide(g, 0.3, true);
    g.y = this.house.floorAt(g.x, g.z);
    this.fig.face(pt.x, pt.z);
    const before = Math.floor(this.walk / Math.PI);
    this.walk += dt * (speed > 2 ? 13 : 6);
    this.fig.pose(Math.sin(this.walk), speed > 2 ? 1.7 : 1);
    if (Math.floor(this.walk / Math.PI) !== before) {
      const vol = Math.min(0.9, Math.max(0.05, 1.1 - this.dist() / 16)) * (this.levelDiff() > 1.2 ? 0.5 : 1);
      this.sound.step(this.house.surfaceAt(g.x, g.z), speed > 2, vol);
    }
    return d - s < 0.08;
  }

  // dem Weg folgen. true = angekommen
  follow(speed, dt) {
    while (this.route.length) {
      if (this.moveTo(this.route[0], speed, dt)) this.route.shift();
      else return false;
    }
    return true;
  }

  // deine Schritte
  listen() {
    const p = this.player;
    const step = Math.floor(p.stepPhase);
    if (step === this.lastStep) return;
    this.lastStep = step;
    if (!this.inside() || this.state === 'enter') return;
    const cellar = this.house.surfaceAt(p.pos.x, p.pos.z) !== 'wood';
    let loud = p.running ? (cellar ? 0.25 : 0.4) : (cellar ? 0.02 : 0.06);
    if (this.levelDiff() > 1.2) loud *= 0.4;
    const d = this.dist();
    if (this.state === 'chase') {
      if (loud >= 0.15 && d < 14) this.lastSeen = { x: p.pos.x, z: p.pos.z };
      return;
    }
    if (loud >= 0.35 && d < 12) {
      this.startChase();
    } else if ((loud >= 0.15 && d < 18) || (loud > 0.03 && d < 4.5)) {
      this.alerted = true;
      this.investigate(p.pos.x, p.pos.z);
    }
  }

  startChase() {
    this.alerted = true;
    this.state = 'chase';
    this.lost = 0;
    this.repath = 0;
    this.lastSeen = { x: this.player.pos.x, z: this.player.pos.z };
    this.sound.spotted();
  }

  update(dt) {
    if (!this.running) return;
    const p = this.player;
    this.t += dt;

    // Bild wird hell nach dem Hineingehen
    if (this.fadeIn > 0) {
      this.fadeIn -= dt;
      this.setFade(Math.max(0, this.fadeIn / 0.6));
    }

    // hinausklettern / hinausgehen
    if (this.exitT >= 0) {
      this.exitT += dt;
      this.setFade(Math.min(this.exitT / 0.7, 1));
      if (this.exitT >= 0.8) {
        this.exitT = -1;
        this.setPrompt('');
        this.onExit(this.exit);
      }
      return;
    }

    // er ist im Keller eingesperrt: er hämmert gegen die Tür
    if (this.lockT >= 0) {
      this.lockT += dt;
      const bangs = [1.2, 1.7, 2.2, 3.3, 3.6, 3.9, 4.2];
      while (this.bangI < bangs.length && this.lockT >= bangs[this.bangI]) {
        this.sound.bang(1);
        p.cam.dy = -0.02;
        this.bangI++;
      }
      p.cam.dy *= 0.8;
      p.placeCamera();
      if (this.lockT >= 2.4 && !this.saidLock) {
        this.saidLock = true;
        this.say('He\'s trapped down there. He can\'t get out.', 3.5);
      }
      if (this.lockT >= 5.5) {
        this.lockT = -1;
        this.running = false;
        this.setPrompt('');
        this.onSecret('locked');
      }
      return;
    }

    // geheime Enden: Fernseher (LATE NIGHT NEWS) und Bett (SWEET DREAMS)
    if (this.seq) {
      const q = this.seq;
      q.t += dt;
      const lines = q.kind === 'tv' ? [
        [1.2, '"...the five missing children of Vextown. Police still have no suspect..."', 4],
        [5.4, '"...if you see this man, do not approach him. Do not let him see you..."', 3.6],
        [8.6, 'The screen goes black. In the reflection... someone is standing right behind me.', 4],
      ] : [
        [0.3, 'Just for a second... I\'m so tired.', 3],
        [3.2, 'The bed smells like him.', 2.5],
      ];
      while (q.step < lines.length && q.t >= lines[q.step][0]) {
        this.say(lines[q.step][1], lines[q.step][2]);
        if (q.kind === 'tv' && q.step === 2) { this.house.setTV('black'); this.sound.sting(1); }
        q.step++;
      }
      if (q.kind === 'bed') {
        // hinlegen: tiefer, an die Decke schauen, Augen fallen zu
        const k = Math.min(1, q.t / 1.2);
        p.cam.dy = -1.15 * k;
        p.pitch = q.pitch + (1.25 - q.pitch) * k;
        p.placeCamera();
        if (q.t > 2.2) this.setFade(Math.min(1, (q.t - 2.2) / 3));
        if (q.t >= 6.2) { this.seq = null; this.running = false; this.onSecret('bed'); return; }
      } else {
        if (q.t > 11) this.setFade(Math.min(1, (q.t - 11) / 1.5));
        if (q.t >= 12.8) { this.seq = null; this.running = false; this.onSecret('tv'); return; }
      }
    }

    // am Telefon: Notruf
    if (this.callT >= 0) {
      this.callT += dt;
      const lines = [
        [0.2, '(You dial 9-1-1...)', 2.5],
        [5.6, '"911, what is your emergency?"', 2.4],
        [7.8, '"Please help! The man from the missing posters... they\'re in his cellar! Hurry!"', 3.5],
        [11.0, '"Officers are on the way. Stay hidden. Do not hang up."', 4],
      ];
      while (this.callStep < lines.length && this.callT >= lines[this.callStep][0]) {
        const [, text, sec] = lines[this.callStep];
        this.say(text, sec);
        if (this.callStep === 2) this.makeNoise(0.55);       // du redest laut - er hört dich vielleicht
        this.callStep++;
      }
      if (this.callT >= 11.0 && p.frozen && this.callStep >= 4) {
        p.frozen = false;
        this.callT = -1;
        this.onCall();
      }
    }

    // losbinden
    if (this.untieT >= 0) {
      this.untieT += dt;
      // runterbeugen und an den Knoten ziehen
      p.pitch += (-0.55 - p.pitch) * Math.min(1, dt * 4);
      p.cam.dy = -0.35 * Math.min(1, this.untieT * 2);
      p.placeCamera();
      if (this.untieT >= 2.4) {
        this.untieT = -1;
        p.cam.dy = 0;
        p.frozen = false;
        this.hostage.free(this.house);
        this.say('"Thank you... thank you. Please, get me out of here."', 4.5);
      }
    }

    const label = this.actionLabel();
    this.setPrompt(label ? `E: ${label}` : '');

    // im Keller: die Plakate, die Toten - und einer lebt noch
    if (!this.sawCellar && p.pos.z > -4.4) {
      this.sawCellar = true;
      this.sound.sting(0.8);
      this.say('The missing posters... It\'s them. All of them.', 4.5);
      this.whimperT = 4.8;
    }
    if (this.hostage.state === 'tied') {
      this.hostage.lookAt(p.pos.x, p.pos.z, dt);
      if (this.house.inCellar(p.pos.z)) {
        this.whimperT -= dt;
        if (this.whimperT <= 0) {
          const d = Math.hypot(p.pos.x - this.house.hostage.x, p.pos.z - this.house.hostage.z);
          this.sound.muffled(Math.max(0.3, 1.2 - d / 8));
          if (this.sawCellar && !this.saidAlive) {
            this.saidAlive = true;
            this.say('...One of them is still alive!', 3.5);
          }
          this.whimperT = rand(3, 5.5);
        }
      }
    } else {
      this.hostage.update(dt, p, this.house);
    }

    this.listen();

    // Herzklopfen
    if (this.inside() && this.levelDiff() < 1.2) {
      const d = this.dist();
      if (d < 7 || this.state === 'chase') {
        this.heart -= dt;
        if (this.heart <= 0) {
          this.sound.heartbeat(d < 3.5 || this.state === 'chase' ? 1.2 : 0.7);
          this.heart = this.state === 'chase' ? 0.45 : d < 3.5 ? 0.6 : 0.85;
        }
      }
    }

    // entdeckt?
    if (this.inside() && this.state !== 'chase' && this.state !== 'enter') {
      if (this.sees()) {
        this.spot += dt;
        if (this.spot > (this.dist() < 3.5 ? 0.12 : 0.45)) this.startChase();
      } else {
        this.spot = Math.max(0, this.spot - dt * 0.5);
      }
    }

    const g = this.fig.group;
    switch (this.state) {
      case 'coming':
        this.arriveT -= dt;
        if (this.arriveT <= 0) {
          // er kommt durch die Haustür herein
          const d = this.house.manDoor;
          g.position.set(d.out.x, 0, d.out.z);
          g.visible = true;
          this.fig.face(d.in.x, d.in.z);
          this.state = 'enter';
          this.route = [{ x: d.in.x, z: d.in.z }];
          this.sound.creak();
          if (this.alerted) this.sound.spotted();
          else this.say('...Footsteps at the door. He\'s inside.', 3.5);
        }
        break;

      case 'enter':
        if (this.follow(WALK * 1.3, dt)) {
          if (this.alerted && this.sees()) this.startChase();
          else this.patrol();
        }
        break;

      case 'walk': {
        this.sweep = Math.sin(this.t * 1.1) * 0.45;
        if (this.follow(this.goal && this.goal.search ? WALK * 1.25 : WALK, dt)) {
          this.fig.pose(0);
          this.state = 'wait';
          this.t = 0;
          this.waitFor = this.goal && this.goal.wait ? this.goal.wait : 2;
          if (this.goal && this.goal.search) this.sound.manBreath(0.2);
        }
        break;
      }

      case 'wait':
        this.sweep = Math.sin(this.t * 1.6) * (this.goal && this.goal.search ? 1.3 : 0.9);
        if (this.fig.idle(dt, this.t) && this.dist() < 12) this.sound.crack(Math.max(0, 1 - this.dist() / 12));
        if (this.t >= this.waitFor) this.patrol();
        break;

      case 'chase': {
        this.sweep += (0 - this.sweep) * Math.min(1, dt * 8);
        if (this.sees()) {
          this.lost = 0;
          this.lastSeen = { x: p.pos.x, z: p.pos.z };
        } else {
          this.lost += dt;
        }
        // Weg neu berechnen (direkt, wenn er dich sieht)
        this.repath -= dt;
        if (this.repath <= 0) {
          this.repath = 0.3;
          const tgt = this.lost === 0 ? p.pos : this.lastSeen;
          this.route = this.house.path(g.position.x, g.position.z, tgt.x, tgt.z);
        }
        this.follow(CHASE, dt);
        if (this.dist() < 0.95 && this.levelDiff() < 0.8) {
          this.state = 'caught';
          this.fig.pose(0);
          this.torch.intensity = 0;
          this.setPrompt('');
          this.onKill(this.fig);
          return;
        }
        if (this.lost > 5) {
          this.spot = 0;
          this.investigate(this.lastSeen.x, this.lastSeen.z);
        }
        break;
      }
    }

    // seine Lampe
    if (this.inside() && g.visible) {
      const a = this.lookDir();
      const fy = this.house.floorAt(g.position.x, g.position.z);
      const hx = g.position.x + Math.sin(g.rotation.y) * 0.3, hz = g.position.z + Math.cos(g.rotation.y) * 0.3;
      this.torch.position.set(hx, fy + 1.3, hz);
      this.torch.target.position.set(hx + Math.sin(a) * 8, fy, hz + Math.cos(a) * 8);
      this.torch.intensity = 200;
    } else {
      this.torch.intensity = 0;
    }
  }
}
