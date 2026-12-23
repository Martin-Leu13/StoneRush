// In der Garage: der Schrank zum Verstecken und der Mann, der hereinkommt.
//
// Ablauf, wenn der Mann kommt:
//  1. draußen Schritte, die näher kommen (ca. 3 Sekunden)
//  2. das Rolltor rattert hoch, man sieht ihn draußen stehen
//  3. er kommt herein und sucht: bei den Reifen, hinten, und lange vor dem Schrank
//  4. er geht wieder hinaus, das Tor geht zu. Später kommt er wieder.
// Ist man nicht im Schrank, wenn er drin ist (oder kommt raus), sieht er einen,
// rennt los und findet einen -> onKill().
import { makeFigure } from './figure.js';

const WALK = 1.25;
const CHASE = 3.6;
const rand = (a, b) => a + Math.random() * (b - a);
const angleTo = (a, b) => {
  let d = a - b;
  while (d > Math.PI) d -= Math.PI * 2;
  while (d < -Math.PI) d += Math.PI * 2;
  return d;
};

export class GarageEvents {
  constructor({ garage, player, sound, look, onKill, onEscape, onCrowbar, setFade, say, onSecret }) {
    this.onSecret = onSecret || (() => {});
    this.say = say || (() => {});
    this.garage = garage;
    this.player = player;
    this.sound = sound;
    this.onKill = onKill;
    this.onEscape = onEscape;     // unter dem Tor durchgekrochen -> draußen
    this.onCrowbar = onCrowbar;   // Brechstange in der Hand zeigen
    this.setFade = setFade;
    this.running = false;

    this.fig = makeFigure(look);
    this.fig.group.visible = false;
    garage.scene.add(this.fig.group);

    const f = garage.front;
    const cab = garage.cabinet;
    this.outsidePt = { x: 0.2, z: f - 6 };
    this.doorPt = { x: 0, z: f + 1.0 };
    this.route = [
      this.doorPt,
      { x: 1.3, z: -1.5, look: { x: 2.45, z: -2.5 }, wait: 2.2 },
      { x: 0.6, z: 2.0, look: { x: 2.4, z: 2.8 }, wait: 2.0 },
      // weit genug weg, dass er beim Vorbeugen nicht mit dem Kopf durch die Schranktür kommt
      { x: cab.outside.x + 0.45, z: cab.outside.z, look: cab.inside, wait: 5.5, cabinet: true },
      this.doorPt,
      this.outsidePt,
    ];

    // Blick durch die Lüftungsschlitze, wenn man im Schrank ist
    this.slats = document.createElement('div');
    this.slats.id = 'slats';
    this.prompt = document.createElement('div');
    this.prompt.id = 'prompt';
    document.body.append(this.slats, this.prompt);
    this.promptText = '';

    this.reset();
  }

  // Ausgangszustand (beim Aufwachen und nach "er hat dich gefunden")
  reset() {
    this.hidden = false;
    this.player.frozen = false;
    this.player.lookLimit = null;
    this.slats.style.display = 'none';
    this.garage.setHidden(false);
    this.fig.group.visible = false;
    this.state = 'away';
    this.timer = rand(20, 30);      // Zeit zum Umschauen, bis er das erste Mal kommt
    this.t = 0;
    this.walk = 0;
    this.heart = 0;
    this.garage.setDoor(0);
    // Flucht: Brechstange, Tor aufbiegen, rauskriechen
    this.haveCrowbar = false;
    this.garage.setCrowbar(true);
    this.visits = 0;         // wie oft er schon drin war
    this.hideStreak = 0;     // so viele Besuche hintereinander nur im Schrank verbracht
    this.visitHidden = false;
    this.secretT = -1;       // >= 0: geheimes Ende läuft
    this.unlocked = false;   // erst beim 2. Mal vergisst er das Schloss
    this.knifeScare = 0;     // 0 = noch nicht, >0 = läuft, -1 = vorbei
    this.garage.setBulb(1);
    this.pry = 0;            // wie oft schon gehebelt (4 = Spalt groß genug)
    this.pryCool = 0;
    this.doorShown = 0;
    this.crawl = -1;
    this.player.cam.dy = 0;
  }

  start() {
    this.running = true;
    this.reset();
  }

  stop() {
    this.running = false;
    this.setPrompt('');
  }

  // --- Schrank ---
  nearCabinet() {
    const o = this.garage.cabinet.outside;
    return Math.hypot(this.player.pos.x - o.x, this.player.pos.z - o.z) < 1.1;
  }

  toggleHide() {
    if (!this.running) return;
    const p = this.player;
    const cab = this.garage.cabinet;
    if (!this.hidden) {
      if (!this.nearCabinet() || this.state === 'chase') return;
      this.hidden = true;
      p.frozen = true;
      p.pos.set(cab.inside.x, 0, cab.inside.z);
      p.yaw = cab.lookYaw;
      p.pitch = -0.05;
      p.lookLimit = { yaw: cab.lookYaw, yawRange: 0.55, pitchRange: 0.6 };
      this.garage.setHidden(true);
      this.slats.style.display = 'block';
    } else {
      this.garage.setHidden(false);
      this.hidden = false;
      this.hideStreak = 0;        // rausgekommen: zählt nicht mehr
      this.visitHidden = false;
      p.frozen = false;
      p.lookLimit = null;
      p.pos.set(cab.outside.x, 0, cab.outside.z);
      this.slats.style.display = 'none';
    }
    p.placeCamera();
    this.sound.creak();
  }

  // --- Flucht ---
  nearCrowbar() {
    const c = this.garage.crowbar;
    return !this.haveCrowbar && Math.hypot(this.player.pos.x - c.x, this.player.pos.z - c.z) < 1.15;
  }

  nearDoor() {
    const p = this.player.pos;
    return p.z < this.garage.front + 1.1 && Math.abs(p.x) < 2.3;
  }

  // Das Tor geht nur, wenn er nicht gerade drin ist
  manAway() {
    return this.state === 'away' || this.state === 'approach';
  }

  // E-Taste / Knopf: macht, was gerade geht
  action() {
    if (!this.running || this.crawl >= 0) return;
    const label = this.actionLabel();
    if (label === 'hide' || label === 'get out') this.toggleHide();
    else if (label === 'take crowbar') {
      this.haveCrowbar = true;
      this.garage.setCrowbar(false);
      this.sound.clank();
      if (this.onCrowbar) this.onCrowbar(true);
    } else if (label === 'pry door open') {
      if (this.pryCool > 0) return;
      this.pry++;
      this.pryCool = 0.55;
      this.sound.pry();
      // das ist laut: er kommt vielleicht früher
      if (this.state === 'away') this.timer = Math.max(1.5, this.timer - 5);
    } else if (label === 'crawl out') {
      this.startCrawl();
    } else if (label === 'try the door') {
      if (this.pryCool > 0) return;
      this.pryCool = 0.8;
      this.sound.rattle();
      if (!this.unlocked && this.visits === 0) this.say('Locked. There\'s a padlock on the outside.', 3.5);
      else if (!this.unlocked) this.say('Still locked... Maybe one time he forgets to lock it.', 4);
      else this.say('Not locked anymore, but it\'s stuck. I need something to pry it open.', 4);
    }
  }

  startCrawl() {
    const p = this.player;
    this.crawl = 0;
    this.hidden = false;
    p.frozen = true;
    p.lookLimit = null;
    this.crawlFrom = { x: p.pos.x, z: p.pos.z, yaw: p.yaw, pitch: p.pitch };
    this.crawlX = Math.max(-1.6, Math.min(1.6, p.pos.x));
    this.setPrompt('');
    this.sound.drag(0, 1.6);
  }

  updateCrawl(dt) {
    const p = this.player;
    this.crawl += dt;
    const t = this.crawl;
    const f = this.garage.front;
    const ease = (k) => { k = Math.min(Math.max(k, 0), 1); return k * k * (3 - 2 * k); };
    // runter auf den Boden, zum Tor drehen
    const a = ease(t / 0.8);
    p.cam.dy = -1.25 * a;
    p.yaw = this.crawlFrom.yaw + angleTo(0, this.crawlFrom.yaw) * a;
    p.pitch = this.crawlFrom.pitch + (0.05 - this.crawlFrom.pitch) * a;
    // unter dem Tor durch
    const b = ease((t - 0.5) / 1.9);
    const zA = this.crawlFrom.z, xA = this.crawlFrom.x;
    p.pos.x = xA + (this.crawlX - xA) * b;
    p.pos.z = zA + (f - 1.0 - zA) * b;
    p.placeCamera();
    if (t > 1.6) this.setFade(Math.min((t - 1.6) / 0.8, 1));
    if (t >= 2.6) {
      this.crawl = -1;
      this.running = false;
      this.setPrompt('');
      this.onEscape();
    }
  }

  setPrompt(text) {
    if (text === this.promptText) return;
    this.promptText = text;
    this.prompt.textContent = text;
    this.prompt.style.display = text ? 'block' : 'none';
  }

  // Text für die Anzeige unten (oder leer)
  actionLabel() {
    if (!this.running || this.state === 'chase') return '';
    if (this.crawl >= 0) return '';
    if (this.hidden) return 'get out';
    if (this.nearCabinet()) return 'hide';
    if (this.nearCrowbar()) return 'take crowbar';
    if (this.nearDoor() && this.manAway()) {
      if (this.haveCrowbar && this.unlocked) return this.pry >= 4 ? 'crawl out' : 'pry door open';
      return 'try the door';
    }
    return '';
  }

  // --- der Mann ---
  dist() {
    const g = this.fig.group.position;
    return Math.hypot(this.player.pos.x - g.x, this.player.pos.z - g.z);
  }

  // Ist er drin bzw. in der Toröffnung? Dann sieht er alles in der kleinen Garage.
  canSee() {
    return this.fig.group.visible && this.fig.group.position.z > this.garage.front - 1.5;
  }

  moveTo(pt, speed, dt) {
    const g = this.fig.group.position;
    const dx = pt.x - g.x, dz = pt.z - g.z;
    const d = Math.hypot(dx, dz);
    const before = Math.floor(this.walk / Math.PI);
    if (d < 0.05) return true;
    const s = Math.min(d, speed * dt);
    g.x += (dx / d) * s;
    g.z += (dz / d) * s;
    this.fig.face(pt.x, pt.z);
    this.walk += dt * (speed > 2 ? 13 : 6);
    this.fig.pose(Math.sin(this.walk), speed > 2 ? 1.7 : 1);
    if (Math.floor(this.walk / Math.PI) !== before) {
      const vol = g.z > this.garage.front ? 0.55 : 0.35;
      this.sound.step(g.z > this.garage.front ? 'asphalt' : 'gravel', speed > 2, vol);
    }
    return d - s < 0.05;
  }

  update(dt) {
    if (!this.running) return;
    this.t += dt;
    if (this.crawl >= 0) {
      this.updateCrawl(dt);
      return;
    }
    const label = this.actionLabel();
    this.setPrompt(label ? `E: ${label}` : '');

    // die Messer: wenn man sie das erste Mal sieht, geht das Licht aus und hinter dir atmet jemand
    if (this.knifeScare === 0 && this.manAway() && !this.hidden) {
      const k = this.garage.knives;
      if (Math.hypot(this.player.pos.x - k.x, this.player.pos.z - k.z) < 1.0) {
        this.knifeScare = 0.001;
        this.garage.setBulb(0);
        this.sound.buzz();
        this.sound.breathBehind();
      }
    } else if (this.knifeScare > 0) {
      this.knifeScare += dt;
      if (this.knifeScare > 2.6) {
        this.knifeScare = -1;
        this.garage.setBulb(1);
        this.sound.buzz();
      }
    }

    // aufgehebeltes Tor: geht ruckartig ein Stück hoch
    this.pryCool = Math.max(0, this.pryCool - dt);
    if (this.manAway()) {
      const want = this.pry * 0.09;
      if (this.doorShown < want) {
        this.doorShown = Math.min(want, this.doorShown + dt * 0.6);
        this.garage.setDoor(this.doorShown);
      }
    }

    // Herzklopfen, wenn man versteckt ist und er da ist
    if (this.hidden && this.fig.group.visible && this.canSee()) {
      const close = this.dist() < 1.6;
      this.heart -= dt;
      if (this.heart <= 0) {
        this.sound.heartbeat(close ? 1.2 : 0.8);
        this.heart = close ? 0.55 : 0.8;
      }
    }

    // gesehen?
    if (!this.hidden && this.canSee() && this.state !== 'chase' && this.state !== 'caught') {
      this.state = 'chase';
      this.setPrompt('');
    }

    switch (this.state) {
      case 'away':
        this.timer -= dt;
        if (this.timer <= 0) {
          this.state = 'approach';
          this.t = 0;
          this.stepT = 0;
        }
        break;

      case 'approach': {
        // Schritte draußen, die lauter werden
        this.stepT -= dt;
        if (this.stepT <= 0) {
          this.sound.step('gravel', false, 0.12 + Math.min(this.t / 3.2, 1) * 0.45);
          this.stepT = 0.55;
        }
        // die Glühbirne flackert, wenn er kommt
        if (Math.random() < dt * 6) {
          this.garage.setBulb(Math.random() < 0.5 ? 0.05 : 0.6);
          if (Math.random() < 0.5) this.sound.buzz();
        } else if (Math.random() < dt * 10) {
          this.garage.setBulb(1);
        }
        if (this.t >= 3.2) {
          this.state = 'opening';
          this.t = 0;
          this.visits++;
          this.visitHidden = this.hidden;
          this.garage.setBulb(1);
          if (this.knifeScare > 0) this.knifeScare = 2.6;
          if (!this.unlocked) this.sound.lockClick();   // er schließt auf
          this.sound.garageDoorUp(this.unlocked ? 0 : 0.5);
          const g = this.fig.group;
          g.position.set(this.outsidePt.x, 0, this.outsidePt.z);
          this.fig.face(0, 0);
          this.fig.pose(0);
          g.visible = true;
        }
        break;
      }

      case 'opening': {
        const t = this.unlocked ? this.t : this.t - 0.5;
        this.garage.setDoor(Math.max(this.doorShown, t / 2.2));
        if (t >= 2.4) {
          this.state = 'walking';
          this.leg = 0;
          this.t = 0;
        }
        break;
      }

      case 'walking': {
        const pt = this.route[this.leg];
        if (this.moveTo(pt, WALK, dt)) {
          this.fig.pose(0);
          if (pt.wait) {
            this.state = 'waiting';
            this.t = 0;
            if (pt.look) this.fig.face(pt.look.x, pt.look.z);
            if (pt.cabinet) this.sound.manBreath(0.6);
          } else {
            this.nextLeg();
          }
        }
        break;
      }

      case 'waiting': {
        const pt = this.route[this.leg];
        // leicht atmen / umsehen, Kopf zuckt
        this.fig.group.rotation.y += Math.sin(this.t * 1.7) * 0.004;
        if (this.fig.idle(dt, this.t)) this.sound.crack(this.dist() < 3 ? 0.9 : 0.4);
        // vor dem Schrank: er beugt sich langsam herunter und schaut durch die Schlitze
        if (pt.cabinet) this.fig.lean(Math.min(1, Math.max(0, (this.t - 0.6) / 2.2)) * (this.t < pt.wait - 0.8 ? 1 : 0.3));
        if (this.t >= pt.wait) this.nextLeg();
        break;
      }

      case 'closing':
        this.garage.setDoor(1 - this.t / 1.2);
        if (this.t >= 1.3) {
          // er hat das Tor wieder ganz zugemacht: nochmal hebeln
          this.pry = 0;
          this.doorShown = 0;
          if (this.visits >= 2 && !this.unlocked) {
            // diesmal kein Klicken vom Schloss
            this.unlocked = true;
            this.say('...no click. He didn\'t lock it this time.', 5);
          } else if (!this.unlocked) {
            this.sound.lockClick(0.4);
            this.say('*click* ...He locked it again.', 3.5);
          }
          this.state = 'away';
          // den ganzen Besuch im Schrank geblieben?
          if (this.visitHidden && this.hidden) this.hideStreak++;
          if (this.hideStreak >= 3) {
            this.secretT = 0;
            this.state = 'gone';
            this.say('...He didn\'t come back. Hours. Then days.', 6);
            break;
          }
          // nach dem 1. Besuch kommt er bald wieder, später seltener
          this.timer = this.visits < 2 ? rand(20, 28) : rand(35, 55);
        }
        break;

      case 'gone':
        // geheimes Ende "HIDE AND SEEK": er kommt nie wieder
        this.secretT += dt;
        if (this.secretT > 3) this.setFade(Math.min((this.secretT - 3) / 3, 1));
        if (this.secretT >= 6.5 && this.secretT < 99) {
          this.secretT = 99;
          this.onSecret('hide');
        }
        break;

      case 'chase':
        if (this.moveTo(this.player.pos, CHASE, dt) || this.dist() < 0.95) {
          this.state = 'caught';
          this.fig.pose(0);
          this.onKill(this.fig);
        }
        break;
    }
  }

  nextLeg() {
    this.fig.lean(0);
    this.leg++;
    this.state = 'walking';
    this.t = 0;
    if (this.leg >= this.route.length) {
      // draußen angekommen: Tor zu
      this.fig.group.visible = false;
      this.state = 'closing';
      this.t = 0;
      this.sound.garageDoor(0);
    }
  }
}
