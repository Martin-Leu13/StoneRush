// Steuerung für Handy und iPad:
//  linke Hälfte  = Joystick zum Laufen (ganz an den Rand schieben = rennen)
//  rechte Hälfte = wischen zum Umschauen
//  Knöpfe        = Taschenlampe, Pause

const STICK_RADIUS = 60;     // Pixel, so weit lässt sich der Knopf schieben
const RUN_AT = 0.92;         // ab hier wird gerannt
const LOOK_SPEED = 1.7;      // wie schnell man sich mit dem Finger umschaut

export class TouchControls {
  constructor({ onLook, onFlashlight, onPause, onAction }) {
    this.onLook = onLook;
    this.move = { x: 0, y: 0, run: false };   // x = seitwärts, y = vorwärts

    this.stickId = null;
    this.lookId = null;
    this.stickOrigin = { x: 0, y: 0 };
    this.lookLast = { x: 0, y: 0 };

    const layer = document.createElement('div');
    layer.id = 'touch';
    layer.className = 'hidden';
    layer.innerHTML = `
      <div class="stick-base"><div class="stick-knob"></div></div>
      <button class="tbtn tbtn-light" type="button">LIGHT</button>
      <button class="tbtn tbtn-pause" type="button" aria-label="Pause">II</button>
      <button class="tbtn tbtn-act" type="button"></button>
    `;
    document.body.appendChild(layer);
    this.layer = layer;
    this.base = layer.querySelector('.stick-base');
    this.knob = layer.querySelector('.stick-knob');

    const press = (el, fn) => el.addEventListener('pointerdown', (e) => {
      e.preventDefault();
      e.stopPropagation();
      fn();
    });
    press(layer.querySelector('.tbtn-light'), onFlashlight);
    press(layer.querySelector('.tbtn-pause'), onPause);
    this.actBtn = layer.querySelector('.tbtn-act');
    this.actLabel = null;
    press(this.actBtn, () => { if (onAction) onAction(); });
    this.setAction(null);

    layer.addEventListener('pointerdown', (e) => this.down(e));
    layer.addEventListener('pointermove', (e) => this.moveEvent(e));
    layer.addEventListener('pointerup', (e) => this.up(e));
    layer.addEventListener('pointercancel', (e) => this.up(e));
    // iOS: kein Zoomen, kein Scrollen, kein Lupen-Menü
    layer.addEventListener('touchstart', (e) => e.preventDefault(), { passive: false });
    layer.addEventListener('touchmove', (e) => e.preventDefault(), { passive: false });
    document.addEventListener('gesturestart', (e) => e.preventDefault());
    layer.addEventListener('contextmenu', (e) => e.preventDefault());

    this.resetStick();
  }

  // Knopf für Aktionen (z.B. "VERSTECKEN"). null = Knopf weg.
  setAction(label) {
    if (label === this.actLabel) return;
    this.actLabel = label;
    this.actBtn.textContent = label || '';
    this.actBtn.style.display = label ? 'block' : 'none';
  }

  show() {
    this.layer.classList.remove('hidden');
  }

  hide() {
    this.layer.classList.add('hidden');
    this.release();
  }

  release() {
    this.stickId = null;
    this.lookId = null;
    this.move.x = this.move.y = 0;
    this.move.run = false;
    this.resetStick();
  }

  down(e) {
    e.preventDefault();
    if (e.clientX < innerWidth / 2) {
      if (this.stickId !== null) return;
      this.stickId = e.pointerId;
      this.stickOrigin = { x: e.clientX, y: e.clientY };
      this.base.classList.add('active');
      this.placeBase(e.clientX, e.clientY);
      this.setKnob(0, 0);
    } else {
      if (this.lookId !== null) return;
      this.lookId = e.pointerId;
      this.lookLast = { x: e.clientX, y: e.clientY };
    }
    try { this.layer.setPointerCapture(e.pointerId); } catch { /* egal */ }
  }

  moveEvent(e) {
    if (e.pointerId === this.stickId) {
      let dx = e.clientX - this.stickOrigin.x;
      let dy = e.clientY - this.stickOrigin.y;
      const len = Math.hypot(dx, dy);
      if (len > STICK_RADIUS) {
        dx = (dx / len) * STICK_RADIUS;
        dy = (dy / len) * STICK_RADIUS;
      }
      this.setKnob(dx, dy);
      // m = wie weit geschoben (0..1). Kleine tote Zone, damit man nicht aus Versehen läuft.
      const m = Math.min(len / STICK_RADIUS, 1);
      const strength = m < 0.12 ? 0 : (m - 0.12) / 0.88;
      const cl = Math.hypot(dx, dy) || 1;
      this.move.x = (dx / cl) * strength;
      this.move.y = -(dy / cl) * strength;
      this.move.run = m >= RUN_AT;
      this.base.classList.toggle('run', this.move.run);
    } else if (e.pointerId === this.lookId) {
      const dx = e.clientX - this.lookLast.x;
      const dy = e.clientY - this.lookLast.y;
      this.lookLast = { x: e.clientX, y: e.clientY };
      this.onLook(dx * LOOK_SPEED, dy * LOOK_SPEED);
    }
  }

  up(e) {
    if (e.pointerId === this.stickId) {
      this.stickId = null;
      this.move.x = this.move.y = 0;
      this.move.run = false;
      this.resetStick();
    } else if (e.pointerId === this.lookId) {
      this.lookId = null;
    }
  }

  // Ruheposition: unten links, halb durchsichtig
  resetStick() {
    this.base.classList.remove('active', 'run');
    this.base.style.left = '';
    this.base.style.top = '';
    this.setKnob(0, 0);
  }

  placeBase(x, y) {
    this.base.style.left = `${x}px`;
    this.base.style.top = `${y}px`;
  }

  setKnob(dx, dy) {
    this.knob.style.transform = `translate(calc(-50% + ${dx}px), calc(-50% + ${dy}px))`;
  }
}

// Erkennt Geräte, die hauptsächlich mit dem Finger bedient werden.
export function probablyTouch() {
  return matchMedia('(pointer: coarse)').matches || (navigator.maxTouchPoints > 0 && !matchMedia('(pointer: fine)').matches);
}
