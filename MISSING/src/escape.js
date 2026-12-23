// Draußen im Hof: die Flucht.
//
// Der Mann ist erst im Haus (manchmal steht er im Fenster). Er kommt heraus,
//   - wenn man Lärm macht (Rennen auf dem Kies ist laut, Gras ist leise)
//   - oder nach einer Weile sowieso, um nach dir in der Garage zu sehen.
// Draußen schaut er zuerst in die Garage, dann sucht er mit einer Taschenlampe
// die Einfahrt ab. Sieht er dich (in seinem Lichtkegel, ganz nah, oder weil
// DEINE Taschenlampe an ist), rennt er los. Hinter Büschen, Bäumen, dem Auto
// und den Häusern sieht er dich nicht.
// Erreicht man die Straße, kommt ein Auto -> Ende von Kapitel 1.
//
// Wenn er herauskommt, macht er die Haustür hinter sich zu. Dann kann man sie mit
// der Brechstange aufbrechen (laut!) und ins Haus gehen. Hat man den Gefangenen aus
// dem Keller befreit und erreicht mit ihm die Straße -> geheimes Ende THE HERO.
// Hat man im Haus seine Autoschlüssel genommen, kann man mit seinem Auto wegfahren
// -> geheimes Ende STOLEN RIDE (mit dem Befreiten: THE HERO).
import * as THREE from 'three';
import { makeFigure } from './figure.js';

const WALK = 1.45;
const CHASE = 4.9;           // schneller als du rennst (3,8)
const rand = (a, b) => a + Math.random() * (b - a);
const angDiff = (a, b) => {
  let d = a - b;
  while (d > Math.PI) d -= Math.PI * 2;
  while (d < -Math.PI) d += Math.PI * 2;
  return d;
};

// Suchweg auf und neben der Einfahrt (geht ums Auto herum)
const PATROL = [
  { x: 2.8, z: -7.5 },
  { x: 3.2, z: -19 },
  { x: 0, z: -27, wait: 1.5 },
  { x: 3.6, z: -33.5 },
  { x: -1.5, z: -41 },
  { x: 0.5, z: -47.5, wait: 2 },
  { x: 3.2, z: -56 },
  { x: -1, z: -64, wait: 2 },
  { x: 2.6, z: -72 },
  { x: 0, z: -80, wait: 3 },
  { x: -2.8, z: -69 },
  { x: 2.4, z: -58 },
  { x: -2.8, z: -45 },
  { x: 2.4, z: -29 },
  { x: -2.8, z: -21, wait: 1.5 },
  { x: -2.6, z: -8, wait: 2 },
];

export class YardEvents {
  constructor({ yard, player, sound, look, setFade, onKill, onEnd, say, hostage, onEnterHouse, hasKeys }) {
    this.say = say || (() => {});
    this.hostage = hostage;
    this.onEnterHouse = onEnterHouse;
    this.hasKeys = hasKeys || (() => false);
    this.prompt = document.getElementById('prompt');
    this.yard = yard;
    this.player = player;
    this.sound = sound;
    this.setFade = setFade;
    this.onKill = onKill;
    this.onEnd = onEnd;
    this.running = false;

    this.fig = makeFigure(look);
    yard.scene.add(this.fig.group);
    // seine Taschenlampe
    this.torch = new THREE.SpotLight(0xfff0d0, 0, 28, 0.34, 0.45, 1.2);
    yard.scene.add(this.torch, this.torch.target);
    // die Lampe selbst: ein heller Punkt in seiner Hand (sieht man von weit weg)
    this.bulb = new THREE.Mesh(new THREE.BoxGeometry(0.09, 0.09, 0.09),
      look.applyTo(new THREE.MeshBasicMaterial({ color: 0xfff4d8, fog: false })));
    this.bulb.position.set(0.3, 1.0, 0.22);
    this.fig.group.add(this.bulb);
    this.reset();
  }

  reset() {
    this.state = 'inside';
    this.t = 0;
    this.comeOut = rand(45, 60);        // spätestens dann schaut er nach dir
    this.windowT = rand(6, 10);
    this.noise = 0;
    this.spot = 0;
    this.lost = 0;
    this.walk = 0;
    this.sweep = 0;
    this.heart = 0;
    this.leg = 0;
    this.route = null;
    this.target = null;
    this.intro = 0;
    this.ending = -1;
    this.wasOut = false;       // war er draußen und hat gesucht?
    this.noticed = false;      // hat er dich gesehen oder gehört?
    this.lastStep = Math.floor(this.player.stepPhase);
    this.fig.group.visible = false;
    this.torch.intensity = 0;
    this.yard.setWindowFigure(true);
    this.yard.setPorch(false);
    this.yard.setHouseDoor(0);
    this.yard.setBeams(0);
    this.yard.passing.visible = false;
    // Haustür: zu und abgeschlossen, solange er drin ist. Kommt er heraus, zieht er sie
    // hinter sich zu (nicht abgeschlossen) -> mit der Brechstange aufbrechen.
    this.frontShut = false;
    this.broken = false;
    this.backOpen = false;
    this.pry = 0;
    this.pryCool = 0;
    this.closeT = -1;
    this.enterT = -1;
    this.fadeIn = 0;
    this.searchAt = null;
    this.driveT = -1;
    this.yard.setBackDoor(0);
  }

  get rescued() {
    return !!(this.hostage && this.hostage.following);
  }

  // gerade unter dem Tor durchgekrochen: aufstehen, Bild wird hell
  start() {
    this.running = true;
    this.reset();
    this.intro = 1.6;
    this.player.frozen = true;
    this.player.cam.dy = -1.25;
    this.setFade(1);
  }

  stop() {
    this.running = false;
    this.torch.intensity = 0;
    this.setPrompt('');
  }

  setPrompt(text) {
    if (!this.prompt) return;
    if (this.prompt.textContent === text && (text ? this.prompt.style.display === 'block' : true)) return;
    this.prompt.textContent = text;
    this.prompt.style.display = text ? 'block' : 'none';
  }

  // --- Haustür / Hintertür ---
  nearFront() {
    const d = this.yard.door, p = this.player.pos;
    return Math.hypot(p.x - (d.x + 0.3), p.z - d.z) < 1.4;
  }

  nearBack() {
    const b = this.yard.backDoor, p = this.player.pos;
    return Math.hypot(p.x - b.x, p.z - b.z) < 1.3;
  }

  // an der Fahrertür seines Autos
  nearCar() {
    const p = this.player.pos;
    return Math.hypot(p.x - this.yard.carDoor.x, p.z - this.yard.carDoor.z) < 1.2;
  }

  actionLabel() {
    if (!this.running || this.intro > 0 || this.ending >= 0 || this.enterT >= 0 || this.driveT >= 0 || this.state === 'caught') return '';
    if (this.hasKeys() && this.nearCar()) return 'drive away';
    if (this.nearFront()) {
      if (this.broken) return 'go inside';
      if (this.state === 'chase' || this.state === 'door' || this.closeT >= 0) return '';
      if (this.frontShut && this.state !== 'inside') return 'pry door open';
      return 'try the door';
    }
    if (this.backOpen && this.nearBack()) return 'go inside';
    return '';
  }

  action() {
    const label = this.actionLabel();
    if (!label) return;
    if (label === 'drive away') {
      this.driveT = 0;
      this.player.frozen = true;
      this.setPrompt('');
      this.sound.carStart();
      if (this.rescued) this.say('"Get in! Get in!"', 2);
      return;
    }
    if (label === 'go inside') {
      this.startEnter(this.nearFront() ? 'front' : 'back');
    } else if (label === 'pry door open') {
      if (this.pryCool > 0) return;
      this.pry++;
      this.pryCool = 0.55;
      this.sound.pry();
      // das hört er! Er kommt nachsehen.
      if (this.isOut() && this.state !== 'chase' && this.dist() < 45) {
        this.noticed = true;
        const d = this.yard.door;
        this.goTo(this.aroundHouse(this.fig.group.position, { x: d.x + 1.3, z: d.z, wait: 3, search: true }));
      }
      if (this.pry >= 4) {
        this.broken = true;
        this.sound.doorBreak();
        this.yard.setHouseDoor(0.95);
      }
    } else if (label === 'try the door') {
      if (this.pryCool > 0) return;
      this.pryCool = 0.8;
      this.sound.rattle();
      this.say(this.state === 'inside' ? 'Locked. He\'s in there.' : 'It\'s shut. Wait until he closes it.', 3);
    }
  }

  // zur Tür, Bild wird schwarz, dann drinnen
  startEnter(which) {
    this.enterT = 0;
    this.enterWhich = which;
    this.player.frozen = true;
    this.setPrompt('');
    this.sound.creak();
  }

  // zurück aus dem Haus (durch eine Tür oder ein Fenster)
  returnFromHouse(exit, info) {
    this.running = true;
    this.enterT = -1;
    const p = this.player;
    p.pos.set(exit.out.x, 0, exit.out.z);
    p.yaw = exit.out.yaw;
    p.pitch = 0;
    p.frozen = false;
    p.cam.dy = 0;
    p.placeCamera();
    p.lightDir.copy(p.forward());
    this.lastStep = Math.floor(p.stepPhase);
    this.fadeIn = 0.6;
    this.setFade(1);
    if (exit.name === 'back') {
      this.backOpen = true;
      this.yard.setBackDoor(1);
    }
    if (this.rescued) this.hostage.attach(this.yard, p);
    if (info.manInside) {
      // er ist noch drin - kommt aber bald heraus und sucht dort, wo du raus bist
      this.state = 'inside';
      this.fig.group.visible = false;
      this.torch.intensity = 0;
      this.comeOut = info.chasing ? 1.5 : info.alerted ? rand(5, 8) : rand(10, 16);
      this.searchAt = { x: exit.out.x, z: exit.out.z };
      this.yard.setWindowFigure(false);
    } else if (info.coming && this.isOut() && this.state !== 'chase') {
      // er war auf dem Weg ins Haus
      const d = this.yard.door;
      this.goTo(this.aroundHouse(this.fig.group.position, { x: d.x + 1.3, z: d.z, wait: 2.5, search: true }));
    }
  }

  // Weg zu einem Punkt, der hinter einer Hausecke liegt (sonst läuft er gegen die Wand)
  aroundHouse(from, target) {
    const out = [];
    const H = { minX: -17, maxX: -7, minZ: -22, maxZ: -10 };
    const side = (pt) => (pt.x > H.maxX ? 'e' : pt.x < H.minX ? 'w' : pt.z < H.minZ ? 's' : pt.z > H.maxZ ? 'n' : 'e');
    const a = side(from), b = side(target);
    const corner = { se: { x: -5.8, z: -23.2 }, sw: { x: -18.2, z: -23.2 }, ne: { x: -5.8, z: -8.8 }, nw: { x: -18.2, z: -8.8 } };
    if (a !== b) {
      const key = (s1, s2) => [s1, s2].sort().join('');
      const pairs = { es: ['se'], ew: ['se', 'sw'], sw: ['sw'], en: ['ne'], nw: ['nw'], ns: ['nw', 'sw'] };
      const via = pairs[key(a, b)] || [];
      const list = via.map((c) => corner[c]);
      if (key(a, b) === 'ew' && a === 'w') list.reverse();
      if (key(a, b) === 'ns' && a === 's') list.reverse();
      out.push(...list);
    }
    out.push(target);
    return out;
  }

  // --- der Mann ---
  dist() {
    const g = this.fig.group.position;
    return Math.hypot(this.player.pos.x - g.x, this.player.pos.z - g.z);
  }

  lookDir() {
    return this.fig.group.rotation.y + this.sweep;
  }

  isOut() {
    return ['door', 'walk', 'wait', 'chase'].includes(this.state);
  }

  // Sieht er dich?
  sees() {
    if (!this.isOut() || this.state === 'door') return false;
    const g = this.fig.group.position, p = this.player.pos;
    const dx = p.x - g.x, dz = p.z - g.z;
    const d = Math.hypot(dx, dz);
    const ang = Math.abs(angDiff(Math.atan2(dx, dz), this.lookDir()));
    const ok = d < 1.8
      || (d < 15 && ang < 0.38)                              // im Lichtkegel seiner Lampe
      || (d < 7 && ang < 1.2)                                // nah vor ihm
      || (this.player.flashlightOn && d < 32 && ang < 1.35); // deine Lampe verrät dich
    return ok && this.yard.clearLine(g.x, g.z, p.x, p.z);
  }

  goTo(route) {
    this.route = route;
    this.leg = 0;
    this.state = 'walk';
    this.t = 0;
  }

  // zum nächsten Punkt des Suchwegs zurück
  resumePatrol() {
    const g = this.fig.group.position;
    let best = 0, bd = Infinity;
    PATROL.forEach((pt, i) => {
      const d = Math.hypot(pt.x - g.x, pt.z - g.z);
      if (d < bd) { bd = d; best = i; }
    });
    const loop = PATROL.slice(best).concat(PATROL.slice(0, best));
    loop.patrol = true;
    this.goTo(loop);
  }

  moveTo(pt, speed, dt) {
    const g = this.fig.group.position;
    const dx = pt.x - g.x, dz = pt.z - g.z;
    const d = Math.hypot(dx, dz);
    if (d < 0.05) return true;
    const s = Math.min(d, speed * dt);
    g.x += (dx / d) * s;
    g.z += (dz / d) * s;
    this.yard.collide(g, 0.3);
    this.fig.face(pt.x, pt.z);
    const before = Math.floor(this.walk / Math.PI);
    this.walk += dt * (speed > 2 ? 13 : 6);
    this.fig.pose(Math.sin(this.walk), speed > 2 ? 1.7 : 1);
    if (Math.floor(this.walk / Math.PI) !== before) {
      const vol = Math.min(0.8, Math.max(0.04, 1.1 - this.dist() / 22));
      this.sound.step(this.yard.surfaceAt(g.x, g.z), speed > 2, vol);
    }
    return d - s < 0.05;
  }

  // Lärm von deinen Schritten
  listen() {
    const p = this.player;
    const step = Math.floor(p.stepPhase);
    if (step === this.lastStep) return;
    this.lastStep = step;
    const surf = this.yard.surfaceAt(p.pos.x, p.pos.z);
    const loud = surf === 'gravel' ? (p.running ? 0.5 : 0.15)
      : surf === 'asphalt' ? (p.running ? 0.2 : 0.05)
      : (p.running ? 0.12 : 0);
    this.noise += loud;
    if (this.state === 'inside') {
      if (this.noise >= 1 && this.comeOut > 1.2) {
        this.comeOut = 1.2;                   // er hat dich gehört!
        this.noticed = true;
        this.sound.thump();
      }
      return;
    }
    const d = this.dist();
    // Rennen hört er von weit weg: dann rennt er sofort hinterher
    const hunt = (loud >= 0.45 && d < 30) || (loud >= 0.12 && p.running && d < 16);
    if (this.state === 'chase') {
      if (hunt) { this.lastSeen = { x: p.pos.x, z: p.pos.z }; if (this.lost > 0) this.lost = 0.01; }
      return;
    }
    if (this.state === 'walk' || this.state === 'wait') {
      if (hunt) {
        this.noticed = true;
        this.state = 'chase';
        this.lost = 0.01;
        this.lastSeen = { x: p.pos.x, z: p.pos.z };
        this.sound.spotted();
      } else if ((loud >= 0.12 && d < 10) || (loud > 0 && d < 5)) {
        this.noticed = true;
        this.investigate(p.pos.x, p.pos.z);
      }
    }
  }

  investigate(x, z) {
    const r = [{ x, z, wait: 3, search: true }];
    this.goTo(r);
  }

  update(dt) {
    if (!this.running) return;
    const p = this.player;
    this.t += dt;

    // aufstehen nach dem Rauskriechen
    if (this.intro > 0) {
      this.intro -= dt;
      const k = 1 - Math.max(this.intro, 0) / 1.6;
      p.cam.dy = -1.25 * (1 - k * k * (3 - 2 * k));
      this.setFade(Math.max(0, 1 - k * 2));
      if (this.intro <= 0) {
        p.cam.dy = 0;
        p.frozen = false;
        this.setFade(0);
      }
      p.placeCamera();
    }

    // zurück aus dem Haus: Bild wird hell
    if (this.fadeIn > 0) {
      this.fadeIn -= dt;
      this.setFade(Math.max(0, this.fadeIn / 0.6));
    }

    // mit seinem Auto wegfahren
    if (this.driveT >= 0) {
      this.driveT += dt;
      // einsteigen: tiefer, dann Motor, dann schwarz
      p.cam.dy = -0.45 * Math.min(1, this.driveT / 0.8);
      p.placeCamera();
      if (this.driveT > 3.4) this.setFade(Math.min((this.driveT - 3.4) / 1.2, 1));
      if (this.driveT >= 5.2) {
        this.driveT = -1;
        this.running = false;
        this.setPrompt('');
        this.onEnd(this.rescued ? 'hero' : 'ride');
      }
      return;
    }

    // ins Haus gehen
    if (this.enterT >= 0) {
      this.enterT += dt;
      this.setFade(Math.min(this.enterT / 0.6, 1));
      if (this.enterT >= 0.7) {
        this.enterT = -1;
        this.running = false;
        this.torch.intensity = 0;
        this.onEnterHouse(this.enterWhich, { manInside: this.state === 'inside', chasing: this.state === 'chase' });
      }
      return;
    }

    // er zieht die Haustür hinter sich zu
    if (this.closeT >= 0) {
      this.closeT += dt;
      const k = Math.min(Math.max((this.closeT - 0.4) / 0.6, 0), 1);
      this.yard.setHouseDoor(1 - k);
      if (k >= 1) {
        this.closeT = -1;
        this.frontShut = true;
        const d = this.yard.door;
        this.sound.doorShut(Math.max(0.15, 1 - Math.hypot(p.pos.x - d.x, p.pos.z - d.z) / 35));
      }
    }
    this.pryCool = Math.max(0, this.pryCool - dt);
    const label = this.actionLabel();
    this.setPrompt(label ? `E: ${label}` : '');
    if (this.rescued && this.ending < 0) this.hostage.update(dt, p, this.yard);

    // Ende: auf der Straße
    if (this.ending >= 0) {
      this.updateEnding(dt);
      return;
    }
    if (p.pos.z < this.yard.roadZ && this.state !== 'caught') {
      this.startEnding();
      return;
    }

    this.noise = Math.max(0, this.noise - dt * 0.15);
    this.listen();

    // Herzklopfen, wenn er draußen und nah ist
    if (this.isOut()) {
      const d = this.dist();
      if (d < 9 || this.state === 'chase') {
        this.heart -= dt;
        if (this.heart <= 0) {
          this.sound.heartbeat(d < 4 || this.state === 'chase' ? 1.2 : 0.7);
          this.heart = this.state === 'chase' ? 0.45 : d < 4 ? 0.6 : 0.85;
        }
      }
    }

    // entdeckt?
    if (this.isOut() && this.state !== 'chase') {
      if (this.sees()) {
        this.spot += dt;
        if (this.spot > 0.3) this.noticed = true;
        if (this.spot > (this.dist() < 4 ? 0.15 : 0.6)) {
          this.state = 'chase';
          this.lost = 0;
          this.sound.spotted();
        }
      } else {
        this.spot = Math.max(0, this.spot - dt * 0.5);
      }
    }

    const g = this.fig.group;
    switch (this.state) {
      case 'inside':
        // steht manchmal im Fenster
        this.windowT -= dt;
        if (this.windowT <= 0) {
          this.yard.setWindowFigure(!this.yard.windowFigure);
          this.windowT = this.yard.windowFigure ? rand(5, 9) : rand(7, 14);
        }
        this.comeOut -= dt;
        if (this.comeOut <= 0) {
          this.state = 'door';
          this.t = 0;
          this.yard.setWindowFigure(false);
          this.yard.setPorch(true);
          this.sound.houseDoor();
          const d = this.yard.door;
          g.position.set(d.x - 0.5, 0, d.z);
          this.fig.face(d.x + 5, d.z);
          this.fig.pose(0);
          g.visible = true;
        }
        break;

      case 'door':
        if (!this.broken) this.yard.setHouseDoor(Math.min(this.t / 0.8, 1));
        if (this.t >= 1.6 && this.searchAt) {
          // nach dem Haus: dort suchen, wo du hinausgeklettert bist
          const d = this.yard.door;
          const at = this.searchAt;
          this.searchAt = null;
          this.goTo([{ x: d.x + 1.2, z: d.z }, ...this.aroundHouse({ x: d.x + 1.2, z: d.z }, { x: at.x, z: at.z, wait: 3.5, search: true })]);
        } else if (this.t >= 1.6) {
          // Tür hinter sich zuziehen
          if (!this.broken) this.closeT = 0;
          // zuerst in die Garage schauen
          const d = this.yard.door, f = this.yard.garageFront;
          this.goTo([
            { x: d.x + 1.2, z: d.z },
            { x: -2.6, z: d.z },
            { x: -2.6, z: -6 },
            { x: f.x, z: f.z, wait: 3.5, look: { x: 0, z: 0 }, garage: true },
          ]);
        }
        break;

      case 'walk': {
        this.wasOut = true;
        const pt = this.route[this.leg];
        this.sweep = Math.sin(this.t * 1.1) * 0.45;
        if (this.moveTo(pt, WALK, dt)) {
          this.fig.pose(0);
          if (pt.wait) {
            this.state = 'wait';
            this.t = 0;
            if (pt.look) this.fig.face(pt.look.x, pt.look.z);
            if (pt.garage) this.sound.manBreath(0.4);
          } else {
            this.nextLeg();
          }
        }
        break;
      }

      case 'wait': {
        const pt = this.route[this.leg];
        // umsehen, mit der Lampe hin und her, Kopf zuckt
        this.sweep = Math.sin(this.t * 1.6) * (pt.search ? 1.3 : 0.7);
        if (this.fig.idle(dt, this.t) && this.dist() < 15) this.sound.crack(Math.max(0, 1 - this.dist() / 15));
        if (this.t >= pt.wait) this.nextLeg();
        break;
      }

      case 'chase': {
        this.sweep += (0 - this.sweep) * Math.min(1, dt * 8);
        const seen = this.sees();
        if (seen) {
          this.lost = 0;
          this.lastSeen = { x: p.pos.x, z: p.pos.z };
        } else {
          this.lost += dt;
        }
        const tgt = this.lost === 0 ? p.pos : this.lastSeen || p.pos;
        this.moveTo(tgt, CHASE, dt);
        if (this.dist() < 0.95) {
          this.state = 'caught';
          this.fig.pose(0);
          this.torch.intensity = 0;
          this.onKill(this.fig);
          return;
        }
        // aus den Augen verloren: dort suchen, wo er dich zuletzt gesehen hat
        if (this.lost > 4) {
          const ls = this.lastSeen || { x: p.pos.x, z: p.pos.z };
          this.spot = 0;
          this.investigate(ls.x, ls.z);
        }
        break;
      }
    }

    // seine Lampe
    if (this.isOut()) {
      const a = this.lookDir();
      const hx = g.position.x + Math.sin(g.rotation.y) * 0.3, hz = g.position.z + Math.cos(g.rotation.y) * 0.3;
      this.torch.position.set(hx, 1.3, hz);
      this.torch.target.position.set(hx + Math.sin(a) * 9, 0, hz + Math.cos(a) * 9);
      this.torch.intensity = this.state === 'door' ? 0 : 260;
      this.bulb.visible = this.state !== 'door';
    } else {
      this.torch.intensity = 0;
    }
  }

  nextLeg() {
    this.leg++;
    this.state = 'walk';
    this.t = 0;
    if (this.leg >= this.route.length) {
      if (this.route.patrol) this.leg = 0;
      else this.resumePatrol();
    }
  }

  // --- Ende von Kapitel 1: ein Auto kommt ---
  startEnding() {
    this.ending = 0;
    this.setPrompt('');
    const p = this.player;
    p.frozen = true;
    this.startYaw = p.yaw;
    this.startPitch = p.pitch;
    if (this.state === 'chase' || this.state === 'walk') this.fig.pose(0);
    this.sound.carApproach();
    this.yard.passing.visible = true;
    this.yard.passing.position.set(-75, 0, this.yard.roadZ - 2.3);
  }

  updateEnding(dt) {
    this.ending += dt;
    const t = this.ending;
    const p = this.player;
    // langsam zum Auto drehen (es kommt von links)
    const k = Math.min(t / 2.5, 1);
    const s = k * k * (3 - 2 * k);
    p.yaw = this.startYaw + angDiff(Math.PI / 2 - 0.25, this.startYaw) * s;
    p.pitch = this.startPitch + (-0.05 - this.startPitch) * s;
    p.placeCamera();
    // Auto fährt heran und bremst
    const car = this.yard.passing;
    const u = Math.min(t / 4.2, 1);
    car.position.x = -75 + (p.pos.x - 7 + 75) * (1 - (1 - u) * (1 - u));
    this.yard.setBeams(60 + 140 * u);
    if (t >= 3.4 && !this.braked) {
      this.braked = true;
      this.sound.brakes();
    }
    if (t > 4.6) this.setFade(Math.min((t - 4.6) / 1.4, 1));
    if (t >= 6.2) {
      this.running = false;
      this.braked = false;
      // GHOST: er war draußen und hat gesucht, aber dich nie bemerkt
      // THE HERO: mit dem Befreiten entkommen
      this.onEnd(this.rescued ? 'hero' : this.wasOut && !this.noticed ? 'ghost' : 'escape');
    }
  }
}
