// Auf der Straße: der Bus am Anfang, das Telefon in der Zelle,
// flackernde Laternen, wenn die Silhouette da ist.
//
// Bus: Man steigt gerade aus. Die Türen zischen zu, der Bus fährt weg,
//      die roten Rücklichter verschwinden im Nebel. Dann ist man allein.
// Telefon: Nach einer Weile klingelt es in der Telefonzelle. Geht man ran:
//      Atmen, Flüstern ("I can see you." / "Don't turn around.") - und
//      wenn man sich umdreht, steht er hinter einem.
import * as THREE from 'three';

const rand = (a, b) => a + Math.random() * (b - a);

// Ziel-Schild über der Frontscheibe: "14 VEXTOWN"
function destSign() {
  const c = document.createElement('canvas');
  c.width = 64;
  c.height = 12;
  const g = c.getContext('2d');
  g.fillStyle = '#0b0a08';
  g.fillRect(0, 0, 64, 12);
  g.fillStyle = '#ffb020';
  g.font = 'bold 9px Arial, sans-serif';
  g.textAlign = 'center';
  g.fillText('14  VEXTOWN', 32, 9.5);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  t.magFilter = THREE.NearestFilter;
  t.minFilter = THREE.NearestFilter;
  return t;
}

// Seitenfenster: hell erleuchtet, dunkle Rahmen, leere Sitze
function busWindows() {
  const c = document.createElement('canvas');
  c.width = 64;
  c.height = 16;
  const g = c.getContext('2d');
  g.fillStyle = '#1c1c1a';
  g.fillRect(0, 0, 64, 16);
  for (let i = 0; i < 4; i++) {
    const x = i * 16 + 2;
    g.fillStyle = '#b39a62';
    g.fillRect(x, 2, 12, 12);
    g.fillStyle = '#c9b27a';
    g.fillRect(x, 2, 12, 4);
    g.fillStyle = '#5a4a30';          // Sitzlehne
    g.fillRect(x + 3, 9, 6, 5);
  }
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  t.magFilter = THREE.NearestFilter;
  t.minFilter = THREE.NearestFilter;
  t.wrapS = THREE.RepeatWrapping;
  t.repeat.set(2.2, 1);
  return t;
}

function buildBus(look) {
  const M = (o) => look.applyTo(new THREE.MeshLambertMaterial(o));
  const B = (o) => look.applyTo(new THREE.MeshBasicMaterial(o));
  const g = new THREE.Group();
  const box = (w, h, d, mat, x, y, z) => {
    const s = (v) => Math.max(1, Math.ceil(v / 3));
    const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d, s(w), s(h), s(d)), mat);
    m.position.set(x, y, z);
    g.add(m);
    return m;
  };
  const L = 11, W = 2.5;
  // Bus fährt in +z, vorne ist +z, die Tür ist rechts (-x)
  box(W, 2.6, L, M({ color: 0x7e7a6a }), 0, 1.65, 0);
  box(W + 0.02, 0.28, L + 0.02, M({ color: 0x6e1c18 }), 0, 0.85, 0);          // roter Streifen
  box(W + 0.04, 0.1, L - 0.6, M({ color: 0x3a3a36 }), 0, 0.42, 0);            // unten dunkel
  // Fenster: innen brennt Licht, aber niemand sitzt drin
  const win = B({ color: 0x8c7a50 });
  const side = B({ map: busWindows() });
  for (const s of [-1, 1]) box(0.02, 0.85, 8.4, side, s * (W / 2 + 0.005), 2.25, -0.6);
  box(W - 0.3, 1.0, 0.02, B({ color: 0x24211a }), 0, 2.05, L / 2 + 0.005);       // Frontscheibe
  box(W - 0.3, 0.8, 0.02, win, 0, 2.25, -L / 2 - 0.005);                       // Heckscheibe
  const sign = new THREE.Mesh(new THREE.PlaneGeometry(1.6, 0.3), B({ map: destSign() }));
  sign.position.set(0, 2.75, L / 2 + 0.012);
  g.add(sign);
  // Fahrer: nur ein schwarzer Umriss hinter der Scheibe
  const black = B({ color: 0x000000 });
  box(0.42, 0.5, 0.3, black, 0.6, 1.75, 4.6);
  const head = new THREE.Mesh(new THREE.SphereGeometry(0.13, 6, 5), black);
  head.position.set(0.6, 2.15, 4.65);
  g.add(head);
  // Tür vorne rechts: offen = hell, zu = zwei dunkle Glasflügel
  const doorway = box(0.02, 2.0, 1.0, B({ color: 0x7a6a48 }), -W / 2 - 0.006, 1.35, 4.35);
  const doors = box(0.03, 2.0, 1.0, M({ color: 0x1a1d1f }), -W / 2 - 0.02, 1.35, 4.35);
  doors.visible = false;
  // Lichter
  const head1 = B({ color: 0xfff4d8, fog: false });
  box(0.3, 0.2, 0.04, head1, -0.85, 0.75, L / 2 + 0.02);
  box(0.3, 0.2, 0.04, head1, 0.85, 0.75, L / 2 + 0.02);
  const tail = B({ color: 0xff2010, fog: false });
  box(0.22, 0.32, 0.04, tail, -1.0, 0.9, -L / 2 - 0.02);
  box(0.22, 0.32, 0.04, tail, 1.0, 0.9, -L / 2 - 0.02);
  const glow = new THREE.PointLight(0xff2a10, 3, 9, 1.6);
  glow.position.set(0, 0.9, -L / 2 - 0.8);
  g.add(glow);
  const beam = new THREE.SpotLight(0xfff0d0, 90, 40, 0.5, 0.5, 1.3);
  beam.position.set(0, 0.8, L / 2 + 0.2);
  beam.target.position.set(0, 0, L / 2 + 14);
  g.add(beam, beam.target);
  // innen etwas Licht, das auf die Straße fällt
  const inner = new THREE.PointLight(0xd8b878, 4, 7, 1.6);
  inner.position.set(-W / 2 - 0.6, 1.6, 1);
  g.add(inner);
  // Räder
  const wheelGeo = new THREE.CylinderGeometry(0.5, 0.5, 0.3, 8);
  wheelGeo.rotateZ(Math.PI / 2);
  const rubber = M({ color: 0x141414 });
  for (const [x, z] of [[-1.15, 3.4], [1.15, 3.4], [-1.15, -3.3], [1.15, -3.3]]) {
    const w = new THREE.Mesh(wheelGeo, rubber);
    w.position.set(x, 0.5, z);
    g.add(w);
  }
  return { group: g, doorway, doors, L, W };
}

const HOME_Z = 150;      // so weit zurück (dem Bus nach) -> geheimes Ende

export class RoadEvents {
  constructor({ world, scene, player, sound, look, watcher, say, onRunOver, onSecret }) {
    this.onRunOver = onRunOver || (() => {});   // gerade erwischt
    this.onSecret = onSecret || (() => {});     // geheimes Ende zeigen
    this.setFade = () => {};                    // wird von main gesetzt
    this.world = world;
    this.player = player;
    this.sound = sound;
    this.watcher = watcher;
    this.say = say;
    this.bus = buildBus(look);
    this.bus.group.visible = false;
    scene.add(this.bus.group);
    this.prompt = null;
    this.promptText = '';
    this.engine = null;
    this.reset();

    // Bus ist im Weg, solange er dasteht/fährt
    world.extraCollide = (p, r) => {
      if (!this.bus.group.visible) return;
      const b = this.bus.group.position;
      const minX = b.x - this.bus.W / 2 - r, maxX = b.x + this.bus.W / 2 + r;
      const minZ = b.z - this.bus.L / 2 - r, maxZ = b.z + this.bus.L / 2 + r;
      if (p.x > minX && p.x < maxX && p.z > minZ && p.z < maxZ) {
        const l = p.x - minX, rt = maxX - p.x, bk = p.z - minZ, f = maxZ - p.z;
        const m = Math.min(l, rt, bk, f);
        if (m === l) p.x = minX;
        else if (m === rt) p.x = maxX;
        else if (m === bk) p.z = minZ;
        else p.z = maxZ;
      }
    };
  }

  reset() {
    this.t = 0;
    this.busT = -1;
    this.hit = -1;          // >= 0: vom Bus erwischt (Sekunden seitdem)
    this.home = -1;         // >= 0: geht nach Hause (geheimes Ende), Sekunden seitdem
    this.honked = false;
    this.player.cam.roll = 0;
    this.player.cam.shake = 0;
    const fl = document.getElementById('flash');
    if (fl && this.hit !== undefined) fl.style.display = 'none';
    this.bus.group.visible = false;
    if (this.engine) { this.engine.stop(); this.engine = null; }
    this.phone = 'waiting';
    this.phoneAt = rand(26, 34);       // klingelt nach so vielen Sekunden
    this.rings = 0;
    this.ringT = 0;
    this.callT = 0;
    this.setPrompt('');
    this.lampMemo = null;
    for (const l of this.world.lamps) { l.light.intensity = l.base; l.head.material = l.on; }
    if (this.world.booth) this.world.booth.light.intensity = 2.2;
  }

  // Bus steht da, man ist gerade ausgestiegen
  startBus() {
    this.busT = 0;
    const b = this.bus;
    b.group.visible = true;
    b.group.position.set(-5.55, 0, 7.4);
    b.doorway.visible = true;
    b.doors.visible = false;
    this.speed = 0;
    this.released = false;
    this.player.frozen = true;           // erst umschauen, dann losgehen
    this.engine = this.sound.busEngine();
    this.engine.set(0.05, 0.7);
  }

  updateBus(dt) {
    if (this.busT < 0) return;
    this.busT += dt;
    const t = this.busT;
    const b = this.bus;
    if (t >= 0.6 && !this.doorsShut) {
      this.doorsShut = true;
      this.sound.busDoor();
    }
    if (t >= 1.35) { b.doorway.visible = false; b.doors.visible = true; }
    // Türen zu: jetzt darf man loslaufen (nur einmal, nicht wenn man schon unter dem Bus liegt)
    if (t >= 1.8 && !this.released) {
      this.released = true;
      if (this.hit < 0) this.player.frozen = false;
    }
    if (t >= 2.2) {
      if (this.hit < 0) this.speed = Math.min(15, this.speed + dt * 1.7);
      b.group.position.z += this.speed * dt;
      // steht man vor dem fahrenden Bus? Erst Hupen, dann...
      if (this.hit < 0) {
        const p = this.player.pos;
        const front = b.group.position.z + this.bus.L / 2;
        const ahead = p.z - front;
        const inLane = Math.abs(p.x - b.group.position.x) < this.bus.W / 2 + 0.32;
        if (inLane && ahead > -0.8 && ahead < 10 && this.speed > 1.2 && !this.honked) {
          this.honked = true;
          this.sound.horn();
        }
        if (inLane && ahead > -0.8 && ahead < 0.65 && this.speed > 0.3) this.runOver();
      }
    }
    const d = Math.hypot(this.player.pos.x - b.group.position.x, this.player.pos.z - b.group.position.z);
    if (this.engine) {
      const rpm = t < 2.2 ? 0.05 : Math.min(1, 0.3 + (this.speed % 5) / 6);
      this.engine.set(rpm, Math.max(0, 0.8 - d / 110));
    }
    if (this.hit < 0 && (b.group.position.z > 270 || d > 140)) {
      b.group.visible = false;
      this.busT = -1;
      this.doorsShut = false;
      if (this.engine) { this.engine.stop(); this.engine = null; }
    }
  }

  // --- überfahren ---
  runOver() {
    this.hit = 0;
    const p = this.player;
    p.frozen = true;
    this.speed = Math.max(this.speed, 7);     // er bremst nicht mehr rechtzeitig
    p.pos.x = this.bus.group.position.x + 0.35;
    this.fromYaw = p.yaw;
    this.fromPitch = p.pitch;
    this.sound.busHit();
    this.flash = document.getElementById('flash');
    if (this.flash) { this.flash.style.display = 'block'; this.flash.style.opacity = '0.9'; }
    this.crunched = 0;
    this.setPrompt('');
    this.onRunOver();
  }

  updateHit(dt) {
    this.hit += dt;
    const t = this.hit;
    const p = this.player;
    const c = p.cam;
    const k = Math.min(t / 0.35, 1);
    const e = 1 - (1 - k) * (1 - k);
    // umgeworfen: auf den Rücken, Blick nach oben, Kopf zur Seite
    c.dy = -1.42 * e;
    c.roll = 0.6 * e;
    p.pitch = this.fromPitch + (0.5 - this.fromPitch) * e;
    p.yaw = this.fromYaw + 0.8 * e;
    c.shake = Math.max(0, 1.6 - t * 1.4);
    p.placeCamera();
    if (this.flash) this.flash.style.opacity = String(Math.max(0, 0.9 - t * 1.6));
    // Vorderräder, dann Hinterräder rollen drüber
    const front = this.bus.group.position.z + this.bus.L / 2;
    const over = front - p.pos.z;
    if (this.crunched === 0 && over > 1.6) { this.crunched = 1; this.sound.crunch(); c.shake = 1.8; }
    if (this.crunched === 1 && over > 8.6) { this.crunched = 2; this.sound.crunch(); c.shake = 1.4; this.sound.brakes(); }
    if (t > 1.9) this.speed = Math.max(0, this.speed - dt * 9);
    if (t > 1.6) this.setFade(Math.min((t - 1.6) / 0.8, 1));
    if (t >= 3.0) {
      this.hit = -2;    // fertig
      if (this.flash) this.flash.style.display = 'none';
      c.shake = 0;
      this.onSecret('bus');
    }
  }

  // --- Telefon ---
  nearPhone() {
    const b = this.world.booth;
    return b && Math.hypot(this.player.pos.x - b.x, this.player.pos.z - b.z) < 1.75;
  }

  actionLabel() {
    return this.phone === 'ringing' && this.nearPhone() ? 'answer the phone' : '';
  }

  action() {
    if (this.actionLabel() !== 'answer the phone') return;
    this.phone = 'call';
    this.callT = 0;
    this.setPrompt('');
    this.world.booth.light.intensity = 2.2;
    this.sound.phoneVoice();
  }

  setPrompt(text) {
    if (!this.prompt) this.prompt = document.getElementById('prompt');
    if (!this.prompt || text === this.promptText) return;
    this.promptText = text;
    this.prompt.textContent = text;
    this.prompt.style.display = text ? 'block' : 'none';
  }

  updatePhone(dt) {
    const b = this.world.booth;
    if (!b) return;
    const d = Math.hypot(this.player.pos.x - b.x, this.player.pos.z - b.z);
    if (this.phone === 'waiting') {
      if (this.t >= this.phoneAt && this.watcher.state === 'hidden' && this.watcher.grabTimer === null) {
        if (d < 75) { this.phone = 'ringing'; this.ringT = 0; this.rings = 0; }
        else this.phone = 'done';
      }
    } else if (this.phone === 'ringing') {
      this.ringT -= dt;
      if (this.ringT <= 0) {
        this.rings++;
        if (this.rings > 7) { this.phone = 'done'; b.light.intensity = 2.2; }
        else { this.sound.phoneRing(Math.max(0, 1 - d / 75)); this.ringT = 6; }
      }
      // das Licht in der Zelle zuckt beim Klingeln
      b.light.intensity = this.ringT > 4 ? (Math.random() < 0.5 ? 0.4 : 3.5) : 2.2;
      const label = this.actionLabel();
      this.setPrompt(label ? `E: ${label}` : '');
    } else if (this.phone === 'call') {
      const before = this.callT;
      this.callT += dt;
      const at = (s) => before < s && this.callT >= s;
      if (at(2.3)) this.say('"...I can see you."', 2.6);
      if (at(5.0)) this.say('"Don\'t turn around."', 2.6);
      if (at(7.6)) {
        // er steht hinter dir
        this.watcher.forceBehind(this.player);
        this.phone = 'done';
      }
    }
  }

  // Laterne in seiner Nähe flackert
  updateLamps() {
    const w = this.watcher;
    let near = null;
    if (w.group.visible && (w.state === 'watching' || w.state === 'leaving')) {
      let best = 14;
      for (const l of this.world.lamps) {
        const d = Math.hypot(l.x - w.group.position.x, l.z - w.group.position.z);
        if (d < best) { best = d; near = l; }
      }
    }
    for (const l of this.world.lamps) {
      if (l === near) {
        const on = Math.random() > 0.25;
        l.light.intensity = on ? l.base * (0.6 + Math.random() * 0.4) : l.base * 0.03;
        l.head.material = on ? l.on : l.off;
      } else if (l.light.intensity !== l.base) {
        l.light.intensity = l.base;
        l.head.material = l.on;
      }
    }
  }

  update(dt) {
    this.t += dt;
    this.updateBus(dt);
    if (this.hit >= 0) {
      this.updateHit(dt);
      return;
    }
    this.updateHome(dt);
    this.updatePhone(dt);
    this.updateLamps();
    // Angst-Grollen, wenn er da ist
    const w = this.watcher;
    const dread = w.group.visible ? (w.state === 'leaving' ? 0.7 : 1) : (this.phone === 'call' ? 0.8 : 0);
    this.sound.setDread(dread);
  }

  // Geheimes Ende "THE LONG WAY HOME": wer dem Bus hinterher geht (zurück, +z),
  // weit weg von der Haltestelle, geht einfach nach Hause.
  updateHome(dt) {
    const p = this.player;
    if (this.home === -1) {
      if (p.pos.z > HOME_Z && !p.frozen) {
        this.home = 0;
        this.say('...Forget the bus. I\'m walking home.', 4);
        this.watcher.grabAfter = 999;       // er holt dich nicht mehr
      }
      return;
    }
    if (this.home < 0) return;
    this.home += dt;
    if (this.home > 3) this.setFade(Math.min((this.home - 3) / 2.5, 1));
    if (this.home >= 6) {
      this.home = -2;
      this.onSecret('home');
    }
  }

  // Straße verlassen (Sack): Anzeigen weg
  leave() {
    this.setPrompt('');
    this.sound.setDread(0);
  }
}
