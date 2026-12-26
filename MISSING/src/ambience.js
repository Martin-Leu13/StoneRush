// Mehr Grusel zwischendurch (der Mann selbst bleibt, wie er ist: schwarz):
//  - unheimliche Geräusche aus einer zufälligen Richtung (Flüstern, Knacken hinter dir,
//    Klopfen, ferne Schritte, Dröhnen, Kratzen)
//  - die Taschenlampe setzt manchmal aus, öfter, wenn er in der Nähe ist
//  - auf der Straße steht manchmal ganz kurz jemand am Bildrand. Schaut man hin,
//    ist er weg.
import { makeFigure } from './figure.js';

const rand = (a, b) => a + Math.random() * (b - a);
const pick = (list) => list[(Math.random() * list.length) | 0];

export class Ambience {
  // nearMan(): Abstand zum Mann (Infinity, wenn er nicht da ist)
  // canGlimpse(): darf gerade jemand am Bildrand auftauchen?
  constructor({ sound, player, look, roadScene, nearMan, canGlimpse }) {
    this.sound = sound;
    this.player = player;
    this.nearMan = nearMan || (() => Infinity);
    this.canGlimpse = canGlimpse || (() => false);
    this.fig = makeFigure(look);
    this.fig.group.visible = false;
    this.fig.pose(0);
    roadScene.add(this.fig.group);
    this.reset();
  }

  reset() {
    this.soundT = rand(25, 45);
    this.flickT = rand(40, 80);
    this.glimpseT = rand(70, 120);
    this.glimpse = -1;
    this.fig.group.visible = false;
  }

  // Richtung relativ zum Blick: -1 links, +1 rechts (hinten klingt wie seitlich)
  panFor(angle) {
    return Math.sin(angle) * 0.9;
  }

  playSound(world) {
    const s = this.sound;
    const behind = Math.random() < 0.5;
    const pan = behind ? rand(-0.4, 0.4) : pick([-1, 1]) * rand(0.5, 1);
    const indoor = world === 'garage' || world === 'house';
    const list = indoor
      ? ['whisper', 'knock', 'knock', 'farSteps', 'groan', 'scrape']
      : ['whisper', 'snap', 'snap', 'farSteps', 'groan', 'knock'];
    const k = pick(list);
    if (k === 'groan') s.groan(0.9);
    else if (k === 'snap') s.snap(pan, behind ? 0.8 : 0.5);
    else s[k](pan, k === 'whisper' ? 0.8 : 0.7);
  }

  startGlimpse() {
    const p = this.player;
    const side = Math.random() < 0.5 ? -1 : 1;
    const a = p.yaw + side * rand(0.72, 0.86);     // gerade noch im Bild
    const d = rand(20, 30);
    const g = this.fig.group;
    g.position.set(p.pos.x - Math.sin(a) * d, 0, p.pos.z - Math.cos(a) * d);
    this.fig.face(p.pos.x, p.pos.z);
    g.visible = true;
    this.glimpse = 0;
    this.glimpseA = a;
  }

  endGlimpse(seen) {
    this.fig.group.visible = false;
    this.glimpse = -1;
    this.glimpseT = rand(80, 150);
    if (seen && Math.random() < 0.5) this.sound.breathBehind();
  }

  // world: 'road' | 'garage' | 'yard' | 'house'
  update(dt, world) {
    // Geräusche
    this.soundT -= dt;
    if (this.soundT <= 0) {
      this.playSound(world);
      this.soundT = rand(22, 50);
    }

    // Taschenlampe: ab und zu von selbst, in seiner Nähe oft
    const d = this.nearMan();
    this.flickT -= dt * (d < 8 ? 6 : d < 18 ? 2.5 : 1);
    if (this.flickT <= 0) {
      if (this.player.flickerOut(rand(0.8, 1.8))) this.sound.buzz && this.sound.buzz();
      this.flickT = rand(45, 90);
    }

    // jemand am Bildrand (nur auf der Straße)
    if (this.glimpse >= 0) {
      this.glimpse += dt;
      const p = this.player;
      const g = this.fig.group.position;
      const ang = Math.atan2(-(g.x - p.pos.x), -(g.z - p.pos.z));
      let diff = ang - p.yaw;
      while (diff > Math.PI) diff -= Math.PI * 2;
      while (diff < -Math.PI) diff += Math.PI * 2;
      if (world !== 'road' || !this.canGlimpse()) this.endGlimpse(false);
      else if (Math.abs(diff) < 0.4) this.endGlimpse(true);      // hingeschaut: weg
      else if (this.glimpse > 2.2) this.endGlimpse(false);
    } else if (world === 'road') {
      this.glimpseT -= dt;
      if (this.glimpseT <= 0) {
        if (this.canGlimpse()) this.startGlimpse();
        else this.glimpseT = rand(10, 20);
      }
    }
  }
}
