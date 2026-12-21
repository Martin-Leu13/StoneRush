// Jumpscare: Er springt dich an.
// Erst wird alles schwarz, ein Schrei - dann ist er da, direkt vor dir: ein schwarzer
// Kopf ohne Gesicht, der wild zuckt, das Bild flackert, lange Finger greifen nach dir.
// Er sticht zu, zieht aus, sticht noch einmal. Du fällst zu Boden, er steht über dir
// und schaut auf dich herab - dann schwarz.

const FINISH = 1.55;

export class Jumpscare {
  constructor({ player, sound, camera }) {
    this.player = player;
    this.sound = sound;
    this.camera = camera;
    this.active = false;
    this.flash = document.createElement('div');
    this.flash.id = 'flash';
    this.black = document.createElement('div');
    Object.assign(this.black.style, {
      display: 'none', position: 'fixed', inset: '0', zIndex: '5', background: '#000', pointerEvents: 'none',
    });
    document.body.append(this.flash, this.black);
  }

  // fig: der Mann (von makeFigure). onDone: danach den Tod zeigen.
  start(fig, onDone) {
    const p = this.player;
    this.fig = fig;
    this.onDone = onDone;
    this.active = true;
    this.t = 0;
    this.stabs = 0;
    this.eyeY = undefined;
    p.frozen = true;
    p.lookLimit = null;
    // Blick zu ihm reißen
    const g = fig.group.position;
    const dx = g.x - p.pos.x, dz = g.z - p.pos.z;
    const len = Math.hypot(dx, dz) || 1;
    this.dir = { x: dx / len, z: dz / len };
    if (len < 0.01) this.dir = { x: -Math.sin(p.yaw), z: -Math.cos(p.yaw) };
    this.fromYaw = p.yaw;
    this.toYaw = Math.atan2(-this.dir.x, -this.dir.z);
    this.fromPitch = p.pitch;
    fig.group.visible = true;
    fig.pose(0);
    if (fig.lean) fig.lean(0);
    fig.group.rotation.x = 0;
    // ein Arm hoch zum Zustechen, der andere greift nach dir
    fig.armR.rotation.x = -2.6;
    fig.armL.rotation.x = -1.25;
    fig.armL.rotation.z = -0.35;
    this.black.style.display = 'block';       // kurz alles schwarz
    this.black.style.opacity = '1';
    this.sound.scream();
    this.place(1.6);
  }

  // Abstand vor der Kamera; Kopf auf Augenhöhe (auch wenn man schon fällt)
  place(dist) {
    const p = this.player;
    const g = this.fig.group;
    const eyeY = this.eyeY ?? this.camera.position.y;
    g.position.set(p.pos.x + this.dir.x * dist, eyeY - this.fig.headY, p.pos.z + this.dir.z * dist);
    this.fig.face(p.pos.x, p.pos.z);
  }

  stab(t) {
    this.stabs++;
    this.fig.armR.rotation.x = -0.4;
    this.sound.kill(this.stabs > 1);
    this.stabT = t;
    this.flash.style.display = 'block';
    this.flash.style.opacity = '0.9';
    this.jolt = 0.18;
  }

  update(dt) {
    if (!this.active) return;
    this.t += dt;
    const t = this.t;
    const p = this.player;
    const fig = this.fig;
    const rnd = (a) => (Math.random() - 0.5) * 2 * a;

    // Kamera in 0,1 s zu ihm drehen
    const k = Math.min(t / 0.1, 1);
    let d = this.toYaw - this.fromYaw;
    while (d > Math.PI) d -= Math.PI * 2;
    while (d < -Math.PI) d += Math.PI * 2;
    p.yaw = this.fromYaw + d * k;
    this.jolt = Math.max(0, (this.jolt || 0) - dt * 1.2);
    // ab 0,95 s: man fällt nach hinten zu Boden und schaut zu ihm hoch
    const fall = Math.min(Math.max((t - 0.95) / 0.35, 0), 1);
    const f = fall * fall * (3 - 2 * fall);
    p.pitch = this.fromPitch + (0.06 - this.fromPitch) * k - this.jolt + f * 0.85;
    p.cam.shake = t < 1.0 ? 1.8 : 0.5;
    p.cam.dy = -1.3 * f;
    p.cam.roll = 0.55 * f;
    p.placeCamera();
    if (this.eyeY === undefined) this.eyeY = this.camera.position.y;

    // schwarz -> er ist da und schnellt heran
    if (t >= 0.07) {
      const near = Math.min((t - 0.07) / 0.12, 1);
      this.place(1.6 - near * 1.1 + Math.sin(t * 47) * 0.02);
    }
    // Kopf zuckt wild hin und her, Körper bebt
    if (t < 0.95) {
      fig.headPivot.rotation.z = 0.45 + rnd(0.55);
      fig.headPivot.rotation.x = 0.1 + rnd(0.35);
      fig.headPivot.rotation.y = rnd(0.4);
      fig.torso.rotation.z = rnd(0.06);
      fig.armL.rotation.x = -1.25 + rnd(0.15);
    } else {
      // über dir: Kopf neigt sich langsam zu dir herunter
      fig.headPivot.rotation.y = 0;
      fig.headPivot.rotation.z += (0.7 - fig.headPivot.rotation.z) * Math.min(1, dt * 6);
      fig.headPivot.rotation.x += (0.55 - fig.headPivot.rotation.x) * Math.min(1, dt * 6);
      fig.torso.rotation.z = 0;
    }

    // Bild flackert schwarz
    if (t < 0.07) this.black.style.opacity = '1';
    else if (t < 0.4) this.black.style.opacity = Math.floor(t * 28) % 3 === 0 ? '1' : '0';
    else if (t < 1.15) this.black.style.opacity = '0';
    else this.black.style.opacity = String(Math.min(1, (t - 1.15) / 0.3));

    // Messer: Stich, rausziehen, noch ein Stich
    if (t >= 0.42 && this.stabs === 0) this.stab(t);
    if (t >= 0.6 && t < 0.72) fig.armR.rotation.x = -2.6;
    if (t >= 0.72 && this.stabs === 1) this.stab(t);
    if (this.stabs) {
      this.flash.style.opacity = String(Math.max(0.35 * f, 0.9 - (t - this.stabT) * 2.4));
    }
    if (t >= FINISH) this.finish();
  }

  // alles zurücksetzen (Kamera, Mann, Bildschirm)
  clear() {
    this.active = false;
    const p = this.player;
    p.cam.shake = 0;
    p.cam.dy = 0;
    p.cam.roll = 0;
    const fig = this.fig;
    if (fig) {
      fig.armR.rotation.x = 0;
      fig.armL.rotation.x = 0;
      fig.armL.rotation.z = -0.05;
      fig.headPivot.rotation.y = 0;
      fig.torso.rotation.z = 0;
      fig.group.rotation.x = 0;
    }
    this.flash.style.display = 'none';
    this.black.style.display = 'none';
  }

  finish() {
    if (!this.active) return;
    this.clear();
    this.onDone();
  }

  // beim Neustart
  cancel() {
    if (!this.active) return;
    this.clear();
  }
}
