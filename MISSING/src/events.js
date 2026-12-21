// Der Sack: Die Silhouette zieht dem Spieler von hinten einen Sack über den Kopf.
// Danach wird alles schwarz, und kurz später ist man in der geschlossenen Garage.
//
// Zeitablauf (Sekunden):
//  0.0  Sack rutscht von oben über das Bild, Rascheln, Kamera ruckt
//  0.4  unter dem Sack: schnelles Atmen, man wird über den Boden geschleift
//  2.2  es wird dunkel
//  3.6  komplett schwarz -> Wechsel in die Garage
//  3.9  Autotür knallt, Motor brummt
//  6.2  Garagentor rattert herunter und schlägt zu
//  8.0  Sack wird abgenommen, das Bild wird langsam hell, Glühbirne summt
// 10.0  man kann sich wieder bewegen

// grober Sackstoff (Jute), Pixel für Pixel, unregelmäßig
function burlapImage() {
  const S = 96;
  const c = document.createElement('canvas');
  c.width = c.height = S;
  const g = c.getContext('2d');
  const img = g.createImageData(S, S);
  // jeder Faden ist etwas anders hell
  const rowShade = Array.from({ length: S }, () => (Math.random() - 0.5) * 30);
  const colShade = Array.from({ length: S }, () => (Math.random() - 0.5) * 30);
  for (let y = 0; y < S; y++) {
    for (let x = 0; x < S; x++) {
      const over = ((x >> 1) + (y >> 1)) % 2 === 0;   // Fäden liegen abwechselnd oben
      let v = (over ? rowShade[y] : colShade[x]) + (Math.random() - 0.5) * 22;
      if (x % 3 === 0 || y % 3 === 0) v -= 16;
      let r = 50 + v * 0.7, gg = 40 + v * 0.6, b = 26 + v * 0.45;
      // kleine Lücken im Gewebe, durch die etwas Licht kommt
      if (x % 3 === 1 && y % 3 === 1 && Math.random() < 0.04) { r = 120; gg = 102; b = 72; }
      const i = (y * S + x) * 4;
      img.data[i] = r; img.data[i + 1] = gg; img.data[i + 2] = b; img.data[i + 3] = 255;
    }
  }
  g.putImageData(img, 0, 0);
  return c.toDataURL();
}

export class Kidnapping {
  constructor({ player, sound, onBlack, onDone }) {
    this.player = player;
    this.sound = sound;
    this.onBlack = onBlack;   // jetzt in die Garage wechseln
    this.onDone = onDone;     // Spieler darf wieder laufen
    this.active = false;
    this.t = 0;

    this.sackEl = document.createElement('div');
    this.sackEl.id = 'sack';
    this.sackEl.style.backgroundImage =
      `radial-gradient(ellipse at 50% 45%, rgba(0,0,0,0.25) 10%, rgba(0,0,0,0.92) 85%), url(${burlapImage()})`;
    this.darkEl = document.createElement('div');
    this.darkEl.id = 'sack-dark';
    document.body.append(this.sackEl, this.darkEl);
  }

  start() {
    this.active = true;
    this.t = 0;
    this.switched = false;
    this.unsacked = false;
    this.startPitch = this.player.pitch;
    this.sackEl.style.display = 'block';
    this.darkEl.style.display = 'block';
    this.darkEl.style.opacity = '0';
    const s = this.sound;
    s.sting(1.1);   // Schreck!
    s.sack();
    s.breathing(0.35, 7, 0.42, 0.2);    // Panik
    s.drag(0.7, 2.6);
    s.carDoor(3.9);
    s.engine(4.3, 1.8);
    s.garageDoor(6.2);
    s.breathing(8.6, 4, 0.8, 0.09);     // ruhiger werdend
  }

  update(dt) {
    if (!this.active) return;
    this.t += dt;
    const t = this.t;
    const p = this.player;
    const c = p.cam;
    const clamp01 = (v) => Math.min(Math.max(v, 0), 1);

    // Sack rutscht von oben herunter
    const down = clamp01(t / 0.35);
    let sackY = -110 + 110 * (1 - (1 - down) * (1 - down));

    if (t < 3.6) {
      // Kopf wird nach hinten gerissen, dann weggezogen
      const jerk = clamp01(t / 0.3);
      p.pitch = this.startPitch + 0.45 * jerk - 0.25 * clamp01((t - 0.5) / 1.5);
      c.roll = 0.18 * jerk;
      c.dy = -0.5 * clamp01((t - 0.3) / 1.2);
      c.shake = t < 2.4 ? 0.6 : 0.25;
    }

    // dunkel werden
    let dark = clamp01((t - 2.2) / 1.4);

    if (t >= 3.6 && !this.switched) {
      this.switched = true;
      c.dy = 0;
      c.roll = 0;
      c.shake = 0;
      this.onBlack();
    }

    if (t >= 8.0) {
      if (!this.unsacked) {
        this.unsacked = true;
        this.sound.unsack();
        this.sound.bulbHum();
      }
      // Sack wird nach oben abgezogen, Bild wird hell
      const up = clamp01((t - 8.0) / 0.5);
      sackY = -110 * up * up;
      dark = 1 - clamp01((t - 8.0) / 2.0);
    }

    this.sackEl.style.transform = `translateY(${sackY}%)`;
    this.darkEl.style.opacity = String(dark);
    p.placeCamera();

    if (t >= 10.0) {
      this.active = false;
      this.sackEl.style.display = 'none';
      this.darkEl.style.display = 'none';
      this.onDone();
    }
  }
}
