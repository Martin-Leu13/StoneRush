// Jumpscare: Er springt dich an.
// Die Kamera wird zu ihm gerissen, sein schwarzes Gesicht ohne Augen
// ist plötzlich direkt vor dir, ein Schrei, das Bild wackelt, ein Messerstich,
// rotes Aufblitzen - und sofort schwarz.

export class Jumpscare {
  constructor({ player, sound, camera }) {
    this.player = player;
    this.sound = sound;
    this.camera = camera;
    this.active = false;
    this.flash = document.createElement('div');
    this.flash.id = 'flash';
    document.body.append(this.flash);
  }

  // fig: der Mann (von makeFigure). onDone: danach den Tod zeigen.
  start(fig, onDone) {
    const p = this.player;
    this.fig = fig;
    this.onDone = onDone;
    this.active = true;
    this.t = 0;
    this.stabbed = false;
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
    fig.mouth.visible = true;
    fig.headPivot.rotation.z = 0.45;      // Kopf ganz schief
    fig.pose(0);
    if (fig.lean) fig.lean(0);
    fig.group.rotation.x = 0;
    // Arm hoch zum Zustechen
    fig.armR.rotation.x = -2.6;
    this.sound.scream();
    this.place(1.6);
  }

  // Abstand vor der Kamera; Gesicht etwas über der Bildmitte
  place(dist) {
    const p = this.player;
    const g = this.fig.group;
    const eyeY = this.camera.position.y;
    g.position.set(p.pos.x + this.dir.x * dist, eyeY - this.fig.headY, p.pos.z + this.dir.z * dist);
    this.fig.face(p.pos.x, p.pos.z);
  }

  update(dt) {
    if (!this.active) return;
    this.t += dt;
    const t = this.t;
    const p = this.player;
    // Kamera in 0,12 s zu ihm drehen
    const k = Math.min(t / 0.12, 1);
    let d = this.toYaw - this.fromYaw;
    while (d > Math.PI) d -= Math.PI * 2;
    while (d < -Math.PI) d += Math.PI * 2;
    p.yaw = this.fromYaw + d * k;
    p.pitch = this.fromPitch + (0.06 - this.fromPitch) * k;
    p.cam.shake = t < 0.9 ? 1.4 : 0;
    p.placeCamera();
    // er schnellt heran
    const near = Math.min(t / 0.16, 1);
    this.place(1.6 - near * 1.05 + Math.sin(t * 40) * 0.015);
    // Messer sticht zu
    if (t >= 0.42 && !this.stabbed) {
      this.stabbed = true;
      this.fig.armR.rotation.x = -0.4;
      this.sound.kill();
      this.flash.style.display = 'block';
      this.flash.style.opacity = '0.85';
    }
    if (this.stabbed) {
      this.flash.style.opacity = String(Math.max(0, 0.85 - (t - 0.42) * 2.2));
    }
    if (t >= 0.85) this.finish();
  }

  finish() {
    if (!this.active) return;
    this.active = false;
    const p = this.player;
    p.cam.shake = 0;
    this.fig.mouth.visible = false;
    this.fig.armR.rotation.x = 0;
    this.fig.group.rotation.x = 0;
    this.flash.style.display = 'none';
    this.onDone();
  }

  // beim Neustart
  cancel() {
    if (!this.active) return;
    this.active = false;
    this.player.cam.shake = 0;
    this.fig.mouth.visible = false;
    this.fig.armR.rotation.x = 0;
    this.flash.style.display = 'none';
  }
}
