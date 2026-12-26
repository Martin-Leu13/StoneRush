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

  // Ausgang: ohne pan direkt, sonst links (-1) / rechts (+1)
  out(pan = 0) {
    if (!pan || !this.ctx.createStereoPanner) return this.master;
    const p = this.ctx.createStereoPanner();
    p.pan.value = Math.max(-1, Math.min(1, pan));
    p.connect(this.master);
    return p;
  }

  // kurzer gefilterter Rausch-Stoß
  burst({ type = 'bandpass', freq = 1000, q = 1, dur = 0.08, gain = 0.2, delay = 0, pan = 0 }) {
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
    src.connect(filter).connect(env).connect(this.out(pan));
    src.start(t, Math.random() * 1.5, dur + 0.05);
  }

  step(surface, running, volume = 1) {
    if (!this.ctx) return;
    const v = 0.85 + Math.random() * 0.3;
    const g = (running ? 1.35 : 1) * volume;
    if (surface === 'asphalt') {
      this.burst({ type: 'lowpass', freq: 220 * v, q: 0.7, dur: 0.06, gain: 0.35 * g });
      this.burst({ type: 'bandpass', freq: 1500 * v, q: 1.4, dur: 0.05, gain: 0.12 * g, delay: 0.01 });
    } else if (surface === 'wood') {
      // hohler Holzboden, manchmal knarrt eine Diele
      this.burst({ type: 'lowpass', freq: 170 * v, q: 0.8, dur: 0.08, gain: 0.4 * g });
      this.burst({ type: 'bandpass', freq: 900 * v, q: 2, dur: 0.05, gain: 0.1 * g, delay: 0.01 });
      if (Math.random() < 0.22) {
        this.sweep({ type: 'bandpass', f0: 380 + Math.random() * 200, f1: 260 + Math.random() * 120, q: 9, dur: 0.35, gain: 0.07 * g, delay: 0.03, attack: 0.08 });
      }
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
  swell({ type = 'bandpass', freq = 800, q = 0.7, attack = 0.1, hold = 0.1, release = 0.3, gain = 0.1, delay = 0, pan = 0 }) {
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
    src.connect(filter).connect(env).connect(this.out(pan));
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
  // Rauschen, dessen Filter in der Zeit von f0 nach f1 wandert
  sweep({ type = 'bandpass', f0, f1, q = 1, dur, gain, delay = 0, attack = 0.01 }) {
    const c = this.ctx;
    const t = c.currentTime + delay;
    const src = c.createBufferSource();
    src.buffer = this.noise;
    const filter = c.createBiquadFilter();
    filter.type = type;
    filter.Q.value = q;
    filter.frequency.setValueAtTime(f0, t);
    filter.frequency.exponentialRampToValueAtTime(f1, t + dur);
    const env = c.createGain();
    env.gain.setValueAtTime(0.0001, t);
    env.gain.exponentialRampToValueAtTime(gain, t + attack);
    env.gain.exponentialRampToValueAtTime(0.0001, t + dur);
    src.connect(filter).connect(env).connect(this.master);
    src.start(t, Math.random() * 1.5, dur + 0.05);
  }

  // kurzer Ton, der schnell ausklingt
  tone({ type = 'sine', f0, f1 = f0, dur, gain, delay = 0 }) {
    const c = this.ctx;
    const t = c.currentTime + delay;
    const o = c.createOscillator();
    o.type = type;
    o.frequency.setValueAtTime(f0, t);
    if (f1 !== f0) o.frequency.exponentialRampToValueAtTime(f1, t + dur);
    const g = c.createGain();
    g.gain.setValueAtTime(0.0001, t);
    g.gain.exponentialRampToValueAtTime(gain, t + 0.004);
    g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
    o.connect(g).connect(this.master);
    o.start(t);
    o.stop(t + dur + 0.05);
  }

  // Jumpscare: ein Messerstich.
  // Klinge zischt durch die Luft, metallisches Klirren, dumpfer nasser Stich,
  // Klinge wird herausgezogen, danach ein tiefer Schreck-Ton.
  // second: der zweite Stich (etwas tiefer, danach pfeift es in den Ohren)
  kill(second = false) {
    if (!this.ctx) return;
    if (second) {
      const hit = 0.1;
      this.sweep({ type: 'bandpass', f0: 1400, f1: 6000, q: 2.5, dur: 0.1, gain: 0.45, attack: 0.08 });
      this.tone({ f0: 100, f1: 30, dur: 0.3, gain: 1.0, delay: hit });
      this.burst({ type: 'lowpass', freq: 320, q: 1.2, dur: 0.14, gain: 1.0, delay: hit });
      this.sweep({ type: 'bandpass', f0: 1900, f1: 300, q: 4, dur: 0.2, gain: 0.6, delay: hit + 0.01, attack: 0.004 });
      this.sweep({ type: 'bandpass', f0: 700, f1: 180, q: 7, dur: 0.18, gain: 0.4, delay: hit + 0.08, attack: 0.004 });
      // Fallen: dumpfer Aufprall auf dem Boden
      this.tone({ f0: 80, f1: 35, dur: 0.35, gain: 0.8, delay: 0.42 });
      this.burst({ type: 'lowpass', freq: 200, q: 1, dur: 0.2, gain: 0.8, delay: 0.42 });
      // Ohrenpfeifen, das langsam verklingt
      this.tone({ f0: 3950, f1: 3900, dur: 4.5, gain: 0.05, delay: hit });
      this.tone({ f0: 46, f1: 30, dur: 3.5, gain: 0.25, delay: hit });
      return;
    }
    // 1. Klinge zischt (Filter steigt schnell)
    this.sweep({ type: 'bandpass', f0: 1800, f1: 7500, q: 2.5, dur: 0.14, gain: 0.5, attack: 0.1 });
    // 2. metallisches "Schiing" der Klinge
    for (const [f, v] of [[3150, 0.09], [4720, 0.06], [6380, 0.045], [8900, 0.03]]) {
      this.tone({ f0: f, f1: f * 0.985, dur: 0.55, gain: v, delay: 0.02 });
    }
    // 3. der Stich: dumpfer Schlag + nasses Reißen
    const hit = 0.14;
    this.tone({ f0: 120, f1: 38, dur: 0.22, gain: 0.9, delay: hit });
    this.burst({ type: 'lowpass', freq: 380, q: 1.2, dur: 0.11, gain: 1.0, delay: hit });
    this.sweep({ type: 'bandpass', f0: 2400, f1: 420, q: 3.5, dur: 0.16, gain: 0.55, delay: hit + 0.01, attack: 0.004 });
    this.sweep({ type: 'bandpass', f0: 900, f1: 260, q: 6, dur: 0.12, gain: 0.35, delay: hit + 0.06, attack: 0.004 });
    // 4. Klinge wird herausgezogen (nass, schmatzend)
    this.sweep({ type: 'bandpass', f0: 350, f1: 1600, q: 5, dur: 0.28, gain: 0.32, delay: hit + 0.45, attack: 0.03 });
    this.sweep({ type: 'bandpass', f0: 2600, f1: 5200, q: 4, dur: 0.18, gain: 0.12, delay: hit + 0.52, attack: 0.03 });
    // 5. tiefer, schräger Schreck-Ton darunter
    this.tone({ type: 'sawtooth', f0: 92, f1: 41, dur: 2.2, gain: 0.09, delay: hit });
    this.tone({ type: 'sawtooth', f0: 97, f1: 43, dur: 2.2, gain: 0.08, delay: hit });
  }

  // leises Summen der Glühbirne in der Garage (läuft weiter)
  bulbHum() {
    if (!this.ctx || this.hum) return;
    const c = this.ctx;
    this.humOsc = [];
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
      this.humOsc.push(o);
    }
    this.hum = g;
  }

  stopHum() {
    if (!this.hum) return;
    const t = this.ctx.currentTime;
    for (const o of this.humOsc) o.stop(t + 0.3);
    this.hum.gain.cancelScheduledValues(t);
    this.hum.gain.setTargetAtTime(0.0001, t, 0.08);
    this.hum = null;
    this.humOsc = [];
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

  // Brechstange aufheben: Metall klirrt auf Beton
  clank() {
    if (!this.ctx) return;
    this.tone({ f0: 1850, dur: 0.35, gain: 0.08 });
    this.tone({ f0: 2710, dur: 0.25, gain: 0.05 });
    this.burst({ type: 'bandpass', freq: 3200, q: 2, dur: 0.04, gain: 0.25 });
    this.burst({ type: 'bandpass', freq: 2400, q: 2, dur: 0.03, gain: 0.12, delay: 0.12 });
  }

  // Tor mit der Brechstange aufbiegen: Blech kreischt, laut
  pry() {
    if (!this.ctx) return;
    const c = this.ctx;
    const t = c.currentTime;
    const o = c.createOscillator();
    o.type = 'sawtooth';
    o.frequency.setValueAtTime(420 + Math.random() * 80, t);
    o.frequency.linearRampToValueAtTime(760 + Math.random() * 120, t + 0.45);
    const f = c.createBiquadFilter();
    f.type = 'bandpass';
    f.frequency.value = 1400;
    f.Q.value = 5;
    const g = c.createGain();
    g.gain.setValueAtTime(0.0001, t);
    g.gain.linearRampToValueAtTime(0.14, t + 0.08);
    g.gain.linearRampToValueAtTime(0.0001, t + 0.5);
    o.connect(f).connect(g).connect(this.master);
    o.start(t);
    o.stop(t + 0.55);
    this.burst({ type: 'lowpass', freq: 200, q: 1, dur: 0.15, gain: 0.5, delay: 0.42 });
    this.burst({ type: 'bandpass', freq: 900, q: 1.2, dur: 0.25, gain: 0.25, delay: 0.42 });
  }

  // drinnen im Haus fällt etwas um: er hat dich gehört
  thump() {
    if (!this.ctx) return;
    this.burst({ type: 'lowpass', freq: 110, q: 1, dur: 0.25, gain: 0.45 });
    this.burst({ type: 'lowpass', freq: 160, q: 1, dur: 0.15, gain: 0.25, delay: 0.5 });
  }

  // Haustür geht auf: langes Knarren
  houseDoor() {
    if (!this.ctx) return;
    const c = this.ctx;
    const t = c.currentTime;
    const o = c.createOscillator();
    o.type = 'sawtooth';
    o.frequency.setValueAtTime(180, t);
    o.frequency.linearRampToValueAtTime(240, t + 0.5);
    o.frequency.linearRampToValueAtTime(150, t + 1.1);
    const f = c.createBiquadFilter();
    f.type = 'bandpass';
    f.frequency.value = 650;
    f.Q.value = 7;
    const g = c.createGain();
    g.gain.setValueAtTime(0.0001, t);
    g.gain.linearRampToValueAtTime(0.09, t + 0.15);
    g.gain.linearRampToValueAtTime(0.0001, t + 1.15);
    o.connect(f).connect(g).connect(this.master);
    o.start(t);
    o.stop(t + 1.2);
    this.burst({ type: 'bandpass', freq: 1800, q: 3, dur: 0.04, gain: 0.15 });
  }

  // er hat dich gesehen: schriller Schreck-Ton
  spotted() {
    if (!this.ctx) return;
    this.tone({ type: 'sawtooth', f0: 880, f1: 830, dur: 0.9, gain: 0.05 });
    this.tone({ type: 'sawtooth', f0: 932, f1: 880, dur: 0.9, gain: 0.05 });
    this.tone({ f0: 70, f1: 45, dur: 1.2, gain: 0.5 });
    this.burst({ type: 'lowpass', freq: 120, q: 1, dur: 0.3, gain: 0.6 });
  }

  // ein Auto kommt die Straße entlang (wird lauter)
  carApproach() {
    if (!this.ctx) return;
    const c = this.ctx;
    const t = c.currentTime;
    const o = c.createOscillator();
    o.type = 'sawtooth';
    o.frequency.setValueAtTime(48, t);
    o.frequency.linearRampToValueAtTime(70, t + 3.2);
    o.frequency.linearRampToValueAtTime(38, t + 5);
    const f = c.createBiquadFilter();
    f.type = 'lowpass';
    f.frequency.value = 260;
    const g = c.createGain();
    g.gain.setValueAtTime(0.0001, t);
    g.gain.exponentialRampToValueAtTime(0.25, t + 3.2);
    g.gain.linearRampToValueAtTime(0.12, t + 4.5);
    g.gain.linearRampToValueAtTime(0.0001, t + 6.5);
    o.connect(f).connect(g).connect(this.master);
    o.start(t);
    o.stop(t + 6.6);
    // Reifen auf Asphalt
    this.swell({ type: 'bandpass', freq: 700, q: 0.6, attack: 3.0, hold: 0.3, release: 0.8, gain: 0.12 });
  }

  brakes() {
    if (!this.ctx) return;
    this.sweep({ type: 'bandpass', f0: 2600, f1: 1900, q: 8, dur: 1.0, gain: 0.18, attack: 0.05 });
    this.tone({ type: 'square', f0: 2200, f1: 1700, dur: 0.9, gain: 0.025 });
  }

  // ---------- Jumpscares ----------

  // Schrei, wenn er dich anspringt: unmenschlich, schrill, verzerrt, stotternd.
  // Mehrere Schichten: ein kreischender Chor, ein metallisches Quietschen (Ringmodulation),
  // ein tiefes Brüllen und ein Bass-Schlag. Die ersten 0,3 s flackert der Ton wie das Bild.
  scream() {
    if (!this.ctx) return;
    const c = this.ctx;
    const t = c.currentTime;
    const out = c.createGain();
    out.gain.setValueAtTime(0.0001, t);
    out.gain.exponentialRampToValueAtTime(1.0, t + 0.012);
    out.gain.setValueAtTime(1.0, t + 0.75);
    out.gain.exponentialRampToValueAtTime(0.0001, t + 1.6);
    // Stottern
    const gate = c.createGain();
    gate.gain.setValueAtTime(0.55, t);
    gate.gain.setValueAtTime(1, t + 0.32);
    const sq = c.createOscillator();
    sq.type = 'square';
    sq.frequency.value = 14;
    const sqg = c.createGain();
    sqg.gain.value = 0.45;
    sq.connect(sqg).connect(gate.gain);
    sq.start(t);
    sq.stop(t + 0.32);
    const shaper = c.createWaveShaper();
    const curve = new Float32Array(512);
    for (let i = 0; i < 512; i++) { const x = i / 256 - 1; curve[i] = Math.tanh(x * 6); }
    shaper.curve = curve;
    shaper.connect(gate).connect(out).connect(this.master);
    const osc = (type, f0, f1, f2, gain, dest, vibHz = 10) => {
      const o = c.createOscillator();
      o.type = type;
      o.frequency.setValueAtTime(f0, t);
      o.frequency.exponentialRampToValueAtTime(f1, t + 0.12);
      o.frequency.exponentialRampToValueAtTime(f2, t + 1.5);
      const vib = c.createOscillator();
      vib.frequency.value = vibHz + Math.random() * 5;
      const vg = c.createGain();
      vg.gain.value = f1 * 0.05;
      vib.connect(vg).connect(o.frequency);
      const g = c.createGain();
      g.gain.value = gain;
      o.connect(g).connect(dest);
      o.start(t); vib.start(t);
      o.stop(t + 1.65); vib.stop(t + 1.65);
    };
    // 1. kreischender Chor (schräg, nicht im Einklang)
    const formant = c.createBiquadFilter();
    formant.type = 'bandpass';
    formant.frequency.value = 1400;
    formant.Q.value = 0.8;
    formant.connect(shaper);
    for (const f of [520, 553, 611, 698, 760]) osc('sawtooth', f * 0.7, f * 1.35, f * 0.55, 0.16, formant);
    // 2. metallisches Quietschen: hohe Töne, ringmoduliert (klingt nicht mehr menschlich)
    const ring = c.createGain();
    ring.gain.value = 0;
    const rm = c.createOscillator();
    rm.frequency.value = 67;
    rm.connect(ring.gain);
    rm.start(t); rm.stop(t + 1.65);
    const hp = c.createBiquadFilter();
    hp.type = 'highpass';
    hp.frequency.value = 1500;
    ring.connect(hp).connect(gate);
    for (const f of [1870, 2010, 2390, 3150]) osc('sawtooth', f * 1.4, f, f * 0.62, 0.07, ring, 17);
    // 3. tiefes Brüllen
    const low = c.createBiquadFilter();
    low.type = 'lowpass';
    low.frequency.value = 420;
    low.connect(shaper);
    osc('sawtooth', 95, 74, 41, 0.5, low, 6);
    osc('square', 101, 77, 43, 0.3, low, 7);
    this.swell({ type: 'bandpass', freq: 380, q: 0.8, attack: 0.02, hold: 0.6, release: 0.6, gain: 0.5 });
    // 4. Bass-Schlag und Zischen
    this.tone({ f0: 70, f1: 22, dur: 1.1, gain: 1.0 });
    this.burst({ type: 'lowpass', freq: 90, q: 1, dur: 0.7, gain: 1.0 });
    this.burst({ type: 'highpass', freq: 3000, q: 0.6, dur: 0.6, gain: 0.5 });
  }

  // Vorspann: tiefer, dumpfer Schlag, der lange nachhallt (wie eine ferne Tür in einem großen Raum)
  introHit(last = false) {
    if (!this.ctx) return;
    this.tone({ f0: 62, f1: 30, dur: 2.8, gain: 0.7 });
    this.burst({ type: 'lowpass', freq: 110, q: 1, dur: 1.2, gain: 0.8 });
    this.swell({ type: 'lowpass', freq: 160, attack: 0.05, hold: 0.4, release: 3.2, gain: 0.12 });
    // leiser, schräger Ton darüber
    for (const f of last ? [196, 207.6] : [233, 246.9]) {
      this.tone({ type: 'triangle', f0: f, f1: f * 0.985, dur: 4.2, gain: 0.03, delay: 0.05 });
    }
  }

  // Schreck-Schlag (Musik-Hit): tiefer Knall + schräge hohe Töne
  sting(gain = 1) {
    if (!this.ctx) return;
    this.burst({ type: 'lowpass', freq: 85, q: 1, dur: 0.8, gain: 1.0 * gain });
    this.burst({ type: 'bandpass', freq: 1600, q: 0.7, dur: 0.35, gain: 0.35 * gain });
    for (const f of [1046, 1108, 1174, 1568]) {
      this.tone({ type: 'sawtooth', f0: f, f1: f * 0.96, dur: 1.6, gain: 0.045 * gain });
    }
    this.tone({ f0: 55, f1: 38, dur: 1.8, gain: 0.6 * gain });
  }

  // ---------- Stimmung ----------

  // Wind läuft immer (leise), Lautstärke mit setWind
  wind() {
    if (!this.ctx || this.windGain) return;
    const c = this.ctx;
    const src = c.createBufferSource();
    src.buffer = this.noise;
    src.loop = true;
    const lp = c.createBiquadFilter();
    lp.type = 'lowpass';
    lp.frequency.value = 420;
    const bp = c.createBiquadFilter();
    bp.type = 'bandpass';
    bp.frequency.value = 300;
    bp.Q.value = 0.7;
    // Böen: langsames Auf und Ab
    const lfo = c.createOscillator();
    lfo.frequency.value = 0.07;
    const lfoG = c.createGain();
    lfoG.gain.value = 180;
    lfo.connect(lfoG).connect(bp.frequency);
    const swell = c.createGain();
    swell.gain.value = 0.6;
    const lfo2 = c.createOscillator();
    lfo2.frequency.value = 0.11;
    const lfo2G = c.createGain();
    lfo2G.gain.value = 0.35;
    lfo2.connect(lfo2G).connect(swell.gain);
    this.windGain = c.createGain();
    this.windGain.gain.value = 0;
    src.connect(lp).connect(bp).connect(swell).connect(this.windGain).connect(this.master);
    src.start(); lfo.start(); lfo2.start();

    // tiefes Grollen der Angst (wird lauter, wenn er in der Nähe ist)
    this.dreadGain = c.createGain();
    this.dreadGain.gain.value = 0;
    const dl = c.createBiquadFilter();
    dl.type = 'lowpass';
    dl.frequency.value = 180;
    dl.connect(this.dreadGain).connect(this.master);
    for (const f of [49, 51.9, 73.4]) {
      const o = c.createOscillator();
      o.type = 'sawtooth';
      o.frequency.value = f;
      const g = c.createGain();
      g.gain.value = 0.33;
      o.connect(g).connect(dl);
      o.start();
    }
  }

  setWind(level) {
    if (!this.windGain) return;
    this.windGain.gain.setTargetAtTime(level * 0.55, this.ctx.currentTime, 0.8);
  }

  setDread(level) {
    if (!this.dreadGain) return;
    this.dreadGain.gain.setTargetAtTime(level * 0.16, this.ctx.currentTime, 0.6);
  }

  // ---------- Bus ----------

  // Druckluft zischt (Türen)
  hiss(delay = 0) {
    if (!this.ctx) return;
    this.swell({ type: 'highpass', freq: 3200, q: 0.5, attack: 0.03, hold: 0.35, release: 0.5, gain: 0.25, delay });
  }

  busDoor(delay = 0) {
    if (!this.ctx) return;
    this.hiss(delay);
    this.burst({ type: 'lowpass', freq: 160, q: 1, dur: 0.2, gain: 0.5, delay: delay + 0.75 });
    this.burst({ type: 'bandpass', freq: 1200, q: 3, dur: 0.06, gain: 0.15, delay: delay + 0.75 });
  }

  // Dieselmotor, der weiterläuft. set(drehzahl 0..1, lautstärke 0..1)
  busEngine() {
    if (!this.ctx) return { set() {}, stop() {} };
    const c = this.ctx;
    const o = c.createOscillator();
    o.type = 'sawtooth';
    o.frequency.value = 32;
    const o2 = c.createOscillator();
    o2.type = 'square';
    o2.frequency.value = 16;
    const f = c.createBiquadFilter();
    f.type = 'lowpass';
    f.frequency.value = 220;
    const g = c.createGain();
    g.gain.value = 0;
    const g2 = c.createGain();
    g2.gain.value = 0.35;
    o.connect(f);
    o2.connect(g2).connect(f);
    f.connect(g).connect(this.master);
    o.start(); o2.start();
    return {
      set: (rpm, vol) => {
        const t = c.currentTime;
        o.frequency.setTargetAtTime(32 + rpm * 38, t, 0.15);
        o2.frequency.setTargetAtTime(16 + rpm * 19, t, 0.15);
        f.frequency.setTargetAtTime(200 + rpm * 260, t, 0.15);
        g.gain.setTargetAtTime(vol * 0.3, t, 0.1);
      },
      stop: () => {
        const t = c.currentTime;
        g.gain.setTargetAtTime(0.0001, t, 0.2);
        o.stop(t + 1.5); o2.stop(t + 1.5);
      },
    };
  }

  // ---------- Telefonzelle ----------

  // ein Klingeln (2 Sekunden), wie ein altes Telefon
  phoneRing(vol = 1) {
    if (!this.ctx || vol < 0.01) return;
    const c = this.ctx;
    const t = c.currentTime;
    const g = c.createGain();
    g.gain.value = 0;
    // Klöppel: 20-mal pro Sekunde an und aus
    const am = c.createOscillator();
    am.type = 'square';
    am.frequency.value = 20;
    const amG = c.createGain();
    amG.gain.value = 0.5;
    const env = c.createGain();
    env.gain.setValueAtTime(0.0001, t);
    env.gain.linearRampToValueAtTime(0.09 * vol, t + 0.02);
    env.gain.setValueAtTime(0.09 * vol, t + 1.9);
    env.gain.linearRampToValueAtTime(0.0001, t + 2.0);
    am.connect(amG).connect(g.gain);
    g.gain.value = 0.5;
    const bp = c.createBiquadFilter();
    bp.type = 'bandpass';
    bp.frequency.value = 1600;
    bp.Q.value = 1.5;
    for (const f of [1180, 1420, 2350]) {
      const o = c.createOscillator();
      o.type = 'triangle';
      o.frequency.value = f;
      o.connect(g);
      o.start(t);
      o.stop(t + 2.05);
    }
    g.connect(bp).connect(env).connect(this.master);
    am.start(t);
    am.stop(t + 2.05);
  }

  // abgehoben: Rauschen in der Leitung, langsames Atmen, Flüstern, dann aufgelegt
  phoneVoice() {
    if (!this.ctx) return;
    this.burst({ type: 'bandpass', freq: 1500, q: 2, dur: 0.05, gain: 0.25 });   // Hörer klackt
    this.swell({ type: 'bandpass', freq: 1800, q: 0.8, attack: 0.3, hold: 7.5, release: 0.3, gain: 0.025, delay: 0.2 });
    for (let i = 0; i < 4; i++) {
      this.swell({ type: 'bandpass', freq: 700, q: 1.2, attack: 0.7, hold: 0.2, release: 0.9, gain: 0.07, delay: 0.6 + i * 1.9 });
    }
    // Flüstern: kurze hohe Rauschsilben
    const words = [2.4, 2.6, 2.85, 3.3, 3.5, 5.1, 5.3, 5.5, 5.8, 6.0];
    for (const w of words) {
      this.swell({ type: 'bandpass', freq: 2800 + Math.random() * 1800, q: 2.5, attack: 0.04, hold: 0.06, release: 0.1, gain: 0.09, delay: w });
    }
    this.burst({ type: 'bandpass', freq: 1200, q: 2, dur: 0.06, gain: 0.3, delay: 8.0 });   // aufgelegt
    this.tone({ f0: 480, dur: 1.4, gain: 0.025, delay: 8.2 });                               // Leitung tot
  }

  // ---------- Garage ----------

  // Vorhängeschloss schnappt zu (draußen)
  lockClick(delay = 0) {
    if (!this.ctx) return;
    this.burst({ type: 'bandpass', freq: 2600, q: 4, dur: 0.03, gain: 0.2, delay });
    this.burst({ type: 'bandpass', freq: 1700, q: 4, dur: 0.05, gain: 0.25, delay: delay + 0.09 });
    this.tone({ f0: 2900, dur: 0.2, gain: 0.03, delay: delay + 0.09 });
  }

  // am abgeschlossenen Tor rütteln: Blech scheppert, Schloss klappert draußen
  rattle() {
    if (!this.ctx) return;
    for (let i = 0; i < 9; i++) {
      this.burst({ type: 'bandpass', freq: 900 + Math.random() * 1400, q: 3, dur: 0.05, gain: 0.12 + Math.random() * 0.1, delay: i * 0.07 + Math.random() * 0.03 });
    }
    this.burst({ type: 'lowpass', freq: 180, q: 1, dur: 0.2, gain: 0.35 });
    this.burst({ type: 'lowpass', freq: 160, q: 1, dur: 0.2, gain: 0.3, delay: 0.32 });
    this.lockClick(0.2);
  }

  // Bus hupt (tief und laut, zwei Töne)
  horn() {
    if (!this.ctx) return;
    for (const f of [311, 392]) this.tone({ type: 'square', f0: f, dur: 1.1, gain: 0.07 });
    this.tone({ type: 'sawtooth', f0: 155, dur: 1.1, gain: 0.05 });
  }

  // vom Bus erwischt: dumpfer Aufprall, Knacken, Glas
  busHit() {
    if (!this.ctx) return;
    this.burst({ type: 'lowpass', freq: 70, q: 1, dur: 0.6, gain: 1.3 });
    this.tone({ f0: 90, f1: 30, dur: 0.6, gain: 0.9 });
    this.burst({ type: 'bandpass', freq: 700, q: 1, dur: 0.18, gain: 0.7 });
    for (let i = 0; i < 6; i++) {
      this.burst({ type: 'bandpass', freq: 900 + Math.random() * 1600, q: 3, dur: 0.04, gain: 0.35, delay: 0.02 + Math.random() * 0.15 });
    }
    for (let i = 0; i < 16; i++) {      // Glas klirrt
      this.burst({ type: 'highpass', freq: 4500 + Math.random() * 3000, q: 1, dur: 0.03 + Math.random() * 0.05, gain: 0.15, delay: 0.05 + Math.random() * 0.5 });
    }
  }

  // Räder rollen über einen drüber
  crunch(delay = 0) {
    if (!this.ctx) return;
    this.burst({ type: 'lowpass', freq: 110, q: 1, dur: 0.3, gain: 0.9, delay });
    for (let i = 0; i < 5; i++) {
      this.burst({ type: 'bandpass', freq: 500 + Math.random() * 900, q: 2, dur: 0.05, gain: 0.3, delay: delay + Math.random() * 0.12 });
    }
  }

  // Knacken im Nacken, wenn sein Kopf zuckt
  crack(vol = 1) {
    if (!this.ctx || vol < 0.02) return;
    this.burst({ type: 'bandpass', freq: 2200, q: 5, dur: 0.02, gain: 0.25 * vol });
    this.burst({ type: 'bandpass', freq: 1400, q: 5, dur: 0.025, gain: 0.2 * vol, delay: 0.035 });
    this.burst({ type: 'bandpass', freq: 1800, q: 6, dur: 0.02, gain: 0.15 * vol, delay: 0.07 });
  }

  // Glühbirne flackert: kurzes elektrisches Knistern
  buzz() {
    if (!this.ctx) return;
    this.tone({ type: 'square', f0: 120, dur: 0.12, gain: 0.03 });
    this.burst({ type: 'highpass', freq: 4000, q: 0.7, dur: 0.05, gain: 0.08 });
  }

  // schwerer Atem direkt hinter dir
  breathBehind() {
    if (!this.ctx) return;
    this.swell({ type: 'lowpass', freq: 650, attack: 0.6, hold: 0.25, release: 0.4, gain: 0.2 });
    this.swell({ type: 'lowpass', freq: 420, attack: 0.15, hold: 0.1, release: 1.0, gain: 0.24, delay: 1.3 });
  }

  // Haustür aufgebrochen: Holz splittert, Tür knallt auf
  doorBreak() {
    if (!this.ctx) return;
    this.crunch();
    this.burst({ type: 'bandpass', freq: 2600, q: 2, dur: 0.06, gain: 0.3, delay: 0.02 });
    this.burst({ type: 'lowpass', freq: 140, q: 1, dur: 0.3, gain: 0.6, delay: 0.35 });
    this.houseDoor();
  }

  // Tür fällt ins Schloss
  doorShut(vol = 1) {
    if (!this.ctx) return;
    this.burst({ type: 'lowpass', freq: 130, q: 1, dur: 0.18, gain: 0.5 * vol });
    this.burst({ type: 'bandpass', freq: 1100, q: 3, dur: 0.03, gain: 0.15 * vol, delay: 0.02 });
  }

  // durchs Fenster klettern: Rahmen knarrt, Kleidung schleift
  windowClimb() {
    if (!this.ctx) return;
    this.creak();
    this.drag(0.1, 0.7);
    this.burst({ type: 'lowpass', freq: 160, q: 1, dur: 0.2, gain: 0.4, delay: 0.75 });
  }

  // gedämpftes Wimmern hinter dem Knebel ("mmh... mmmh!")
  muffled(vol = 1) {
    if (!this.ctx) return;
    const c = this.ctx;
    const t0 = c.currentTime;
    const syll = 2 + Math.floor(Math.random() * 2);
    for (let i = 0; i < syll; i++) {
      const t = t0 + i * (0.32 + Math.random() * 0.12);
      const o = c.createOscillator();
      o.type = 'sawtooth';
      const f0 = 190 + Math.random() * 60;
      o.frequency.setValueAtTime(f0, t);
      o.frequency.linearRampToValueAtTime(f0 * (i === syll - 1 ? 1.35 : 0.9), t + 0.25);
      const lp = c.createBiquadFilter();
      lp.type = 'lowpass';
      lp.frequency.value = 520;
      lp.Q.value = 3;
      const gn = c.createGain();
      gn.gain.setValueAtTime(0.0001, t);
      gn.gain.linearRampToValueAtTime(0.07 * vol, t + 0.06);
      gn.gain.linearRampToValueAtTime(0.0001, t + 0.28);
      o.connect(lp).connect(gn).connect(this.master);
      o.start(t);
      o.stop(t + 0.3);
    }
  }

  // Seile aufknoten
  untie() {
    if (!this.ctx) return;
    this.drag(0, 1.8);
    for (let i = 0; i < 4; i++) this.burst({ type: 'bandpass', freq: 700 + Math.random() * 500, q: 2, dur: 0.12, gain: 0.12, delay: 0.3 + i * 0.4 });
  }

  click() {
    if (!this.ctx) return;
    this.burst({ type: 'highpass', freq: 2500, q: 0.8, dur: 0.018, gain: 0.35 });
    this.burst({ type: 'bandpass', freq: 1200, q: 3, dur: 0.025, gain: 0.2, delay: 0.035 });
  }

  // ---------- neue geheime Enden ----------

  // Schlüsselbund klimpert
  keys() {
    if (!this.ctx) return;
    for (let i = 0; i < 7; i++) {
      this.burst({ type: 'bandpass', freq: 3800 + Math.random() * 2600, q: 9, dur: 0.06 + Math.random() * 0.05, gain: 0.09, delay: i * 0.045 + Math.random() * 0.03 });
    }
  }

  // Auto: Tür, Anlasser orgelt, Motor springt an, fährt weg
  carStart() {
    if (!this.ctx) return;
    this.carDoor(0);
    for (let i = 0; i < 6; i++) this.burst({ type: 'lowpass', freq: 160, q: 2, dur: 0.12, gain: 0.35, delay: 0.9 + i * 0.14 });
    const c = this.ctx, t = c.currentTime + 1.8;
    const osc = c.createOscillator();
    osc.type = 'sawtooth';
    osc.frequency.setValueAtTime(30, t);
    osc.frequency.linearRampToValueAtTime(58, t + 0.5);
    osc.frequency.linearRampToValueAtTime(42, t + 1.4);
    osc.frequency.linearRampToValueAtTime(70, t + 3.5);
    const lp = c.createBiquadFilter();
    lp.type = 'lowpass';
    lp.frequency.value = 260;
    const env = c.createGain();
    env.gain.setValueAtTime(0.0001, t);
    env.gain.linearRampToValueAtTime(0.3, t + 0.3);
    env.gain.setValueAtTime(0.3, t + 3.0);
    env.gain.linearRampToValueAtTime(0.0001, t + 4.6);
    osc.connect(lp).connect(env).connect(this.master);
    osc.start(t);
    osc.stop(t + 4.7);
    this.burst({ type: 'bandpass', freq: 900, q: 0.8, dur: 0.6, gain: 0.12, delay: 3.0 });   // Kies spritzt
  }

  // Tür knallt zu, Riegel
  slam() {
    if (!this.ctx) return;
    this.burst({ type: 'lowpass', freq: 120, q: 1, dur: 0.4, gain: 0.95 });
    this.burst({ type: 'bandpass', freq: 600, q: 1.5, dur: 0.15, gain: 0.3 });
    this.burst({ type: 'bandpass', freq: 2400, q: 6, dur: 0.05, gain: 0.25, delay: 0.35 });
    this.burst({ type: 'bandpass', freq: 1500, q: 5, dur: 0.06, gain: 0.3, delay: 0.45 });
  }

  // er hämmert gegen die Tür
  bang(vol = 1) {
    if (!this.ctx) return;
    this.burst({ type: 'lowpass', freq: 90, q: 1, dur: 0.3, gain: 0.9 * vol });
    this.burst({ type: 'bandpass', freq: 380, q: 1.5, dur: 0.12, gain: 0.3 * vol });
  }

  // Telefon: Hörer ab, wählen, Stimme am anderen Ende
  dial() {
    if (!this.ctx) return;
    this.burst({ type: 'bandpass', freq: 1500, q: 2, dur: 0.05, gain: 0.25 });
    this.tone({ f0: 425, dur: 0.6, gain: 0.03, delay: 0.15 });
    [0.9, 1.25, 1.6].forEach((d, i) => {
      this.tone({ f0: [941, 697, 697][i], dur: 0.12, gain: 0.04, delay: d });
      this.tone({ f0: [1336, 1209, 1209][i], dur: 0.12, gain: 0.04, delay: d });
    });
    for (const d of [2.3, 4.3]) this.tone({ f0: 440, dur: 1.0, gain: 0.03, delay: d });
    for (let i = 0; i < 14; i++) {
      this.swell({ type: 'bandpass', freq: 900 + Math.random() * 900, q: 2, attack: 0.05, hold: 0.08, release: 0.1, gain: 0.08, delay: 5.6 + i * 0.16 });
    }
  }

  // Sirenen in der Ferne (level 0..1), läuft weiter, bis level 0
  setSiren(level) {
    if (!this.ctx) return;
    const c = this.ctx;
    if (!this.sirenGain) {
      this.sirenGain = c.createGain();
      this.sirenGain.gain.value = 0;
      const bp = c.createBiquadFilter();
      bp.type = 'bandpass';
      bp.frequency.value = 900;
      bp.Q.value = 0.6;
      bp.connect(this.sirenGain).connect(this.master);
      // zwei Sirenen, leicht verschoben, Ton wandert auf und ab
      for (const [base, rate] of [[760, 0.18], [700, 0.23]]) {
        const o = c.createOscillator();
        o.type = 'triangle';
        o.frequency.value = base;
        const lfo = c.createOscillator();
        lfo.frequency.value = rate;
        const lg = c.createGain();
        lg.gain.value = 260;
        lfo.connect(lg).connect(o.frequency);
        const g = c.createGain();
        g.gain.value = 0.5;
        o.connect(g).connect(bp);
        o.start(); lfo.start();
      }
    }
    this.sirenGain.gain.setTargetAtTime(level * 0.12, c.currentTime, 0.4);
  }

  // ---------- Gruselgeräusche (zufällig, aus einer Richtung) ----------

  // Flüstern: viele kurze, hohe Silben, ganz leise
  whisper(pan = 0, vol = 1) {
    if (!this.ctx) return;
    const n = 8 + ((Math.random() * 8) | 0);
    let t = 0;
    for (let i = 0; i < n; i++) {
      this.swell({ type: 'bandpass', freq: 2600 + Math.random() * 2200, q: 3, attack: 0.03, hold: 0.04 + Math.random() * 0.06, release: 0.08, gain: 0.05 * vol, delay: t, pan });
      t += 0.09 + Math.random() * (i % 4 === 3 ? 0.4 : 0.12);
    }
    this.swell({ type: 'bandpass', freq: 1800, q: 0.7, attack: 0.3, hold: t, release: 0.4, gain: 0.01 * vol, pan });
  }

  // Ast knackt hinter dir
  snap(pan = 0, vol = 1) {
    if (!this.ctx) return;
    this.burst({ type: 'bandpass', freq: 1900, q: 4, dur: 0.03, gain: 0.3 * vol, pan });
    this.burst({ type: 'bandpass', freq: 1200, q: 3, dur: 0.05, gain: 0.25 * vol, delay: 0.04, pan });
    this.burst({ type: 'lowpass', freq: 400, q: 1, dur: 0.08, gain: 0.15 * vol, delay: 0.05, pan });
  }

  // drei dumpfe Klopfer, weit weg
  knock(pan = 0, vol = 1) {
    if (!this.ctx) return;
    for (let i = 0; i < 3; i++) this.burst({ type: 'lowpass', freq: 160, q: 1.5, dur: 0.18, gain: 0.35 * vol, delay: i * 0.42 + (i === 2 ? 0.25 : 0), pan });
  }

  // Schritte in der Ferne, die plötzlich aufhören
  farSteps(pan = 0, vol = 1) {
    if (!this.ctx) return;
    const n = 4 + ((Math.random() * 4) | 0);
    for (let i = 0; i < n; i++) {
      this.burst({ type: 'lowpass', freq: 300, q: 1, dur: 0.1, gain: 0.12 * vol, delay: i * 0.55, pan });
      this.burst({ type: 'bandpass', freq: 1600, q: 2, dur: 0.04, gain: 0.03 * vol, delay: i * 0.55 + 0.01, pan });
    }
  }

  // tiefes Dröhnen, das langsam anschwillt und wieder weg ist
  groan(vol = 1) {
    if (!this.ctx) return;
    const c = this.ctx, t = c.currentTime;
    const lp = c.createBiquadFilter();
    lp.type = 'lowpass';
    lp.frequency.value = 200;
    const g = c.createGain();
    g.gain.setValueAtTime(0.0001, t);
    g.gain.linearRampToValueAtTime(0.1 * vol, t + 2.0);
    g.gain.linearRampToValueAtTime(0.0001, t + 4.6);
    lp.connect(g).connect(this.master);
    for (const [f0, f1] of [[46, 38], [49, 41]]) {
      const o = c.createOscillator();
      o.type = 'sawtooth';
      o.frequency.setValueAtTime(f0, t);
      o.frequency.linearRampToValueAtTime(f1, t + 4.6);
      o.connect(lp);
      o.start(t);
      o.stop(t + 4.7);
    }
    this.swell({ type: 'lowpass', freq: 220, attack: 2.0, hold: 0.8, release: 1.8, gain: 0.12 * vol });
  }

  // Fernseher rauscht
  tvStatic(sec = 8) {
    if (!this.ctx) return;
    this.swell({ type: 'highpass', freq: 2500, q: 0.5, attack: 0.05, hold: sec, release: 0.1, gain: 0.05 });
  }

  // Metall kratzt langsam
  scrape(pan = 0, vol = 1) {
    if (!this.ctx) return;
    this.sweep({ type: 'bandpass', f0: 900, f1: 1500, q: 12, dur: 1.6, gain: 0.05 * vol });
    this.swell({ type: 'bandpass', freq: 1200, q: 8, attack: 0.5, hold: 0.6, release: 0.5, gain: 0.05 * vol, pan });
  }
}
