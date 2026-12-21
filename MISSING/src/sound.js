// Geräusche, alle im Code erzeugt (keine Sounddateien nötig).
// Abschnitt 1: nur Schritte und das Klicken der Taschenlampe.
// Abschnitt 2 bringt Wind, Grillen und ferne Autos dazu.

export class Sound {
  constructor() {
    this.ctx = null;
  }

  // Browser erlauben Ton erst nach einem Klick.
  start() {
    if (this.ctx) {
      if (this.ctx.state === 'suspended') this.ctx.resume();
      return;
    }
    const AC = window.AudioContext || window.webkitAudioContext;
    if (!AC) return;
    // iPhone: Ton auch dann, wenn der Stumm-Schalter an ist
    try { if (navigator.audioSession) navigator.audioSession.type = 'playback'; } catch { /* egal */ }
    this.ctx = new AC();
    this.master = this.ctx.createGain();
    this.master.gain.value = 0.9;
    this.master.connect(this.ctx.destination);

    const len = this.ctx.sampleRate * 2;
    this.noise = this.ctx.createBuffer(1, len, this.ctx.sampleRate);
    const data = this.noise.getChannelData(0);
    for (let i = 0; i < len; i++) data[i] = Math.random() * 2 - 1;
  }

  // kurzer gefilterter Rausch-Stoß
  burst({ type = 'bandpass', freq = 1000, q = 1, dur = 0.08, gain = 0.2, delay = 0 }) {
    const c = this.ctx;
    const t = c.currentTime + delay;
    const src = c.createBufferSource();
    src.buffer = this.noise;
    const filter = c.createBiquadFilter();
    filter.type = type;
    filter.frequency.value = freq;
    filter.Q.value = q;
    const env = c.createGain();
    env.gain.setValueAtTime(0.0001, t);
    env.gain.exponentialRampToValueAtTime(gain, t + 0.006);
    env.gain.exponentialRampToValueAtTime(0.0001, t + dur);
    src.connect(filter).connect(env).connect(this.master);
    src.start(t, Math.random() * 1.5, dur + 0.05);
  }

  step(surface, running, volume = 1) {
    if (!this.ctx) return;
    const v = 0.85 + Math.random() * 0.3;
    const g = (running ? 1.35 : 1) * volume;
    if (surface === 'asphalt') {
      this.burst({ type: 'lowpass', freq: 220 * v, q: 0.7, dur: 0.06, gain: 0.35 * g });
      this.burst({ type: 'bandpass', freq: 1500 * v, q: 1.4, dur: 0.05, gain: 0.12 * g, delay: 0.01 });
    } else if (surface === 'gravel') {
      this.burst({ type: 'lowpass', freq: 260 * v, q: 0.7, dur: 0.06, gain: 0.25 * g });
      for (let i = 0; i < 4; i++) {
        this.burst({ type: 'bandpass', freq: 2600 + Math.random() * 2400, q: 2, dur: 0.03, gain: 0.1 * g, delay: 0.01 + Math.random() * 0.07 });
      }
    } else {
      this.burst({ type: 'bandpass', freq: 650 * v, q: 0.6, dur: 0.15, gain: 0.16 * g });
      this.burst({ type: 'highpass', freq: 3800 * v, q: 0.5, dur: 0.11, gain: 0.04 * g, delay: 0.02 });
    }
  }

  // Rauschen mit weichem An- und Abschwellen (für Atmen, Schleifen, Motor-Rumpeln)
  swell({ type = 'bandpass', freq = 800, q = 0.7, attack = 0.1, hold = 0.1, release = 0.3, gain = 0.1, delay = 0 }) {
    const c = this.ctx;
    const t = c.currentTime + delay;
    const src = c.createBufferSource();
    src.buffer = this.noise;
    const filter = c.createBiquadFilter();
    filter.type = type;
    filter.frequency.value = freq;
    filter.Q.value = q;
    const env = c.createGain();
    env.gain.setValueAtTime(0.0001, t);
    env.gain.linearRampToValueAtTime(gain, t + attack);
    env.gain.setValueAtTime(gain, t + attack + hold);
    env.gain.linearRampToValueAtTime(0.0001, t + attack + hold + release);
    src.connect(filter).connect(env).connect(this.master);
    const dur = attack + hold + release + 0.05;
    src.start(t, Math.random() * Math.max(0, this.noise.duration - dur - 0.01), dur);
  }

  // dumpfes, schnelles Atmen unter dem Sack
  breathing(delay, count, gap = 0.5, gain = 0.16) {
    if (!this.ctx) return;
    for (let i = 0; i < count; i++) {
      const d = delay + i * gap + Math.random() * 0.06;
      const inhale = i % 2 === 0;
      this.swell({
        type: 'lowpass', freq: inhale ? 1300 : 900, q: 0.8,
        attack: inhale ? 0.12 : 0.05, hold: 0.05, release: inhale ? 0.15 : 0.28,
        gain: gain * (inhale ? 0.8 : 1), delay: d,
      });
    }
  }

  // man wird über den Boden geschleift
  drag(delay, duration) {
    if (!this.ctx) return;
    for (let t = 0; t < duration; t += 0.2 + Math.random() * 0.1) {
      this.swell({
        type: 'bandpass', freq: 300 + Math.random() * 450, q: 0.9,
        attack: 0.05, hold: 0.1, release: 0.12, gain: 0.07 + Math.random() * 0.06, delay: delay + t,
      });
    }
  }

  // Autotür knallt zu
  carDoor(delay) {
    if (!this.ctx) return;
    this.burst({ type: 'lowpass', freq: 95, q: 1, dur: 0.35, gain: 0.8, delay });
    this.burst({ type: 'bandpass', freq: 2600, q: 5, dur: 0.05, gain: 0.12, delay: delay + 0.01 });
    this.burst({ type: 'bandpass', freq: 700, q: 2, dur: 0.12, gain: 0.15, delay });
  }

  // Motor brummt eine Weile (gedämpft, man liegt im Kofferraum)
  engine(delay, duration) {
    if (!this.ctx) return;
    const c = this.ctx;
    const t = c.currentTime + delay;
    const osc = c.createOscillator();
    osc.type = 'sawtooth';
    osc.frequency.setValueAtTime(36, t);
    osc.frequency.linearRampToValueAtTime(52, t + duration * 0.6);
    osc.frequency.linearRampToValueAtTime(40, t + duration);
    const filter = c.createBiquadFilter();
    filter.type = 'lowpass';
    filter.frequency.value = 170;
    const env = c.createGain();
    env.gain.setValueAtTime(0.0001, t);
    env.gain.linearRampToValueAtTime(0.22, t + 0.4);
    env.gain.setValueAtTime(0.22, t + duration - 0.5);
    env.gain.linearRampToValueAtTime(0.0001, t + duration);
    osc.connect(filter).connect(env).connect(this.master);
    osc.start(t);
    osc.stop(t + duration + 0.05);
    this.swell({ type: 'lowpass', freq: 130, attack: 0.4, hold: duration - 0.9, release: 0.5, gain: 0.18, delay });
  }

  // Garagentor rattert herunter und schlägt unten auf
  garageDoor(delay) {
    if (!this.ctx) return;
    this.swell({ type: 'lowpass', freq: 260, attack: 0.1, hold: 1.0, release: 0.15, gain: 0.16, delay });
    for (let i = 0; i < 38; i++) {
      this.burst({
        type: 'bandpass', freq: 1500 + Math.random() * 2200, q: 4, dur: 0.03,
        gain: 0.05 + Math.random() * 0.07, delay: delay + i * 0.03 + Math.random() * 0.02,
      });
    }
    const hit = delay + 1.2;
    this.burst({ type: 'lowpass', freq: 120, q: 1, dur: 0.45, gain: 0.75, delay: hit });
    this.burst({ type: 'bandpass', freq: 520, q: 3, dur: 0.35, gain: 0.25, delay: hit });
    this.burst({ type: 'bandpass', freq: 1900, q: 8, dur: 0.6, gain: 0.07, delay: hit });
  }

  // Garagentor rattert hoch (geht auf)
  garageDoorUp(delay = 0) {
    if (!this.ctx) return;
    this.swell({ type: 'lowpass', freq: 240, attack: 0.15, hold: 1.8, release: 0.2, gain: 0.15, delay });
    for (let i = 0; i < 55; i++) {
      this.burst({
        type: 'bandpass', freq: 1400 + Math.random() * 2200, q: 4, dur: 0.03,
        gain: 0.04 + Math.random() * 0.06, delay: delay + i * 0.038 + Math.random() * 0.02,
      });
    }
    this.burst({ type: 'bandpass', freq: 900, q: 3, dur: 0.2, gain: 0.18, delay: delay + 2.15 });
  }

  // Schranktür quietscht leise
  creak() {
    if (!this.ctx) return;
    const c = this.ctx;
    const t = c.currentTime;
    const o = c.createOscillator();
    o.type = 'sawtooth';
    o.frequency.setValueAtTime(310 + Math.random() * 60, t);
    o.frequency.linearRampToValueAtTime(420 + Math.random() * 80, t + 0.3);
    const f = c.createBiquadFilter();
    f.type = 'bandpass';
    f.frequency.value = 900;
    f.Q.value = 6;
    const g = c.createGain();
    g.gain.setValueAtTime(0.0001, t);
    g.gain.linearRampToValueAtTime(0.06, t + 0.05);
    g.gain.linearRampToValueAtTime(0.0001, t + 0.35);
    o.connect(f).connect(g).connect(this.master);
    o.start(t);
    o.stop(t + 0.4);
    this.burst({ type: 'bandpass', freq: 2200, q: 3, dur: 0.03, gain: 0.12, delay: 0.32 });
  }

  // eigenes Herz klopft (im Schrank)
  heartbeat(strength = 1) {
    if (!this.ctx) return;
    this.burst({ type: 'lowpass', freq: 75, q: 1, dur: 0.12, gain: 0.5 * strength });
    this.burst({ type: 'lowpass', freq: 65, q: 1, dur: 0.12, gain: 0.33 * strength, delay: 0.19 });
  }

  // der Mann atmet tief und langsam
  manBreath(delay = 0) {
    if (!this.ctx) return;
    this.swell({ type: 'lowpass', freq: 520, attack: 0.5, hold: 0.2, release: 0.5, gain: 0.11, delay });
    this.swell({ type: 'lowpass', freq: 380, attack: 0.2, hold: 0.1, release: 0.9, gain: 0.13, delay: delay + 1.3 });
  }

  // er hat dich gefunden
  kill() {
    if (!this.ctx) return;
    this.burst({ type: 'lowpass', freq: 80, q: 1, dur: 0.7, gain: 1.0 });
    this.burst({ type: 'bandpass', freq: 1100, q: 0.6, dur: 0.5, gain: 0.45 });
    this.burst({ type: 'highpass', freq: 3000, q: 0.5, dur: 0.25, gain: 0.25 });
    const c = this.ctx;
    const t = c.currentTime;
    const o = c.createOscillator();
    o.type = 'sawtooth';
    o.frequency.setValueAtTime(220, t);
    o.frequency.exponentialRampToValueAtTime(35, t + 1.6);
    const f = c.createBiquadFilter();
    f.type = 'lowpass';
    f.frequency.value = 600;
    const g = c.createGain();
    g.gain.setValueAtTime(0.25, t);
    g.gain.exponentialRampToValueAtTime(0.0001, t + 1.8);
    o.connect(f).connect(g).connect(this.master);
    o.start(t);
    o.stop(t + 1.9);
  }

  // leises Summen der Glühbirne in der Garage (läuft weiter)
  bulbHum() {
    if (!this.ctx || this.hum) return;
    const c = this.ctx;
    const g = c.createGain();
    g.gain.setValueAtTime(0.0001, c.currentTime);
    g.gain.linearRampToValueAtTime(0.02, c.currentTime + 2);
    g.connect(this.master);
    for (const [f, v] of [[120, 1], [240, 0.45], [360, 0.15]]) {
      const o = c.createOscillator();
      o.frequency.value = f;
      const og = c.createGain();
      og.gain.value = v;
      o.connect(og).connect(g);
      o.start();
    }
    this.hum = g;
  }

  // Sack über den Kopf: Stoff raschelt laut, dumpfer Stoß
  sack() {
    if (!this.ctx) return;
    this.burst({ type: 'lowpass', freq: 140, q: 0.8, dur: 0.3, gain: 0.7 });
    for (let i = 0; i < 9; i++) {
      this.burst({
        type: 'bandpass', freq: 900 + Math.random() * 2200, q: 0.9,
        dur: 0.12 + Math.random() * 0.2, gain: 0.22, delay: Math.random() * 1.1,
      });
    }
  }

  // Sack wird abgenommen: leises Rascheln
  unsack() {
    if (!this.ctx) return;
    for (let i = 0; i < 4; i++) {
      this.burst({ type: 'bandpass', freq: 1200 + Math.random() * 1500, q: 0.9, dur: 0.15, gain: 0.1, delay: Math.random() * 0.5 });
    }
  }

  click() {
    if (!this.ctx) return;
    this.burst({ type: 'highpass', freq: 2500, q: 0.8, dur: 0.018, gain: 0.35 });
    this.burst({ type: 'bandpass', freq: 1200, q: 3, dur: 0.025, gain: 0.2, delay: 0.035 });
  }
}
