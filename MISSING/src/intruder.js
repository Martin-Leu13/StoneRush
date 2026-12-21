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

export class GarageEvents {
  constructor({ garage, player, sound, look, onKill }) {
    this.garage = garage;
    this.player = player;
    this.sound = sound;
    this.onKill = onKill;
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
      { x: cab.outside.x + 0.1, z: cab.outside.z, look: cab.inside, wait: 5.5, cabinet: true },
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
      p.lookLimit = { yaw: cab.lookYaw, yawRange: 0.55, pitchRange: 0.35 };
      if (p.flashlightOn) p.flashlightOn = false;   // Licht aus, sonst sieht er dich
      this.garage.setHidden(true);
      this.slats.style.display = 'block';
    } else {
      this.garage.setHidden(false);
      this.hidden = false;
      p.frozen = false;
      p.lookLimit = null;
      p.pos.set(cab.outside.x, 0, cab.outside.z);
      this.slats.style.display = 'none';
    }
    p.placeCamera();
    this.sound.creak();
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
    if (this.hidden) return 'rauskommen';
    if (this.nearCabinet()) return 'verstecken';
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
    const label = this.actionLabel();
    this.setPrompt(label ? `E: ${label}` : '');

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
        if (this.t >= 3.2) {
          this.state = 'opening';
          this.t = 0;
          this.sound.garageDoorUp();
          const g = this.fig.group;
          g.position.set(this.outsidePt.x, 0, this.outsidePt.z);
          this.fig.face(0, 0);
          this.fig.pose(0);
          g.visible = true;
        }
        break;
      }

      case 'opening':
        this.garage.setDoor(this.t / 2.2);
        if (this.t >= 2.4) {
          this.state = 'walking';
          this.leg = 0;
          this.t = 0;
        }
        break;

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
        // leicht atmen / umsehen
        this.fig.group.rotation.y += Math.sin(this.t * 1.7) * 0.004;
        if (this.t >= pt.wait) this.nextLeg();
        break;
      }

      case 'closing':
        this.garage.setDoor(1 - this.t / 1.2);
        if (this.t >= 1.3) {
          this.state = 'away';
          this.timer = rand(35, 55);
        }
        break;

      case 'chase':
        if (this.moveTo(this.player.pos, CHASE, dt) || this.dist() < 0.95) {
          this.state = 'caught';
          this.fig.pose(0);
          this.onKill();
        }
        break;
    }
  }

  nextLeg() {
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
