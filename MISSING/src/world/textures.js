// Alle Texturen werden hier klein und pixelig gemalt (keine Bilddateien nötig).
import * as THREE from 'three';

// Zufall mit festem Startwert: die Welt sieht jedes Mal gleich aus.
export function rng(seed) {
  return function () {
    seed |= 0;
    seed = (seed + 0x6D2B79F5) | 0;
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function canvasTex(w, h, seed, paint, repeatX = 1, repeatY = 1) {
  const canvas = document.createElement('canvas');
  canvas.width = w;
  canvas.height = h;
  const g = canvas.getContext('2d');
  paint(g, w, h, rng(seed));
  const t = new THREE.CanvasTexture(canvas);
  t.colorSpace = THREE.SRGBColorSpace;
  t.magFilter = THREE.NearestFilter;
  t.minFilter = THREE.NearestMipmapNearestFilter;
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.repeat.set(repeatX, repeatY);
  return t;
}

function fill(g, w, h, color) {
  g.fillStyle = color;
  g.fillRect(0, 0, w, h);
}

function speckle(g, w, h, r, colors, count, size = 1) {
  for (let i = 0; i < count; i++) {
    g.fillStyle = colors[(r() * colors.length) | 0];
    g.fillRect((r() * w) | 0, (r() * h) | 0, size, size);
  }
}

export const tex = {
  asphalt(rx, ry) {
    return canvasTex(64, 64, 11, (g, w, h, r) => {
      fill(g, w, h, '#2c2c2e');
      speckle(g, w, h, r, ['#363639', '#242426', '#3e3e41', '#1d1d1f', '#30302f'], 1400);
      // Risse
      g.fillStyle = '#18181a';
      for (let i = 0; i < 4; i++) {
        let x = r() * w, y = r() * h;
        for (let k = 0; k < 22; k++) {
          g.fillRect(((x % w) + w) % w | 0, ((y % h) + h) % h | 0, 1, 1);
          x += (r() - 0.5) * 2.4;
          y += r() * 1.5;
        }
      }
    }, rx, ry);
  },

  gravel(rx, ry) {
    return canvasTex(32, 32, 12, (g, w, h, r) => {
      fill(g, w, h, '#3d3a34');
      speckle(g, w, h, r, ['#4f4a41', '#2c2a26', '#5c564b', '#46423a', '#332f2a'], 700);
    }, rx, ry);
  },

  grass(rx, ry) {
    return canvasTex(32, 32, 13, (g, w, h, r) => {
      fill(g, w, h, '#1c2615');
      speckle(g, w, h, r, ['#26331b', '#151d10', '#2f3a1f', '#3a3d22', '#202b16'], 500);
      // kleine Halme
      for (let i = 0; i < 60; i++) {
        g.fillStyle = r() < 0.5 ? '#334224' : '#121a0d';
        g.fillRect((r() * w) | 0, (r() * h) | 0, 1, 2);
      }
    }, rx, ry);
  },

  bark() {
    return canvasTex(16, 32, 14, (g, w, h, r) => {
      fill(g, w, h, '#2b2118');
      for (let x = 0; x < w; x++) {
        if (r() < 0.45) {
          g.fillStyle = r() < 0.5 ? '#1c150f' : '#3a2d21';
          g.fillRect(x, 0, 1, h);
        }
      }
      speckle(g, w, h, r, ['#16110c', '#41332a'], 60);
    });
  },

  needles() {
    return canvasTex(32, 32, 15, (g, w, h, r) => {
      fill(g, w, h, '#16261a');
      speckle(g, w, h, r, ['#1f3323', '#0e1810', '#294030', '#12201a'], 600);
    });
  },

  concrete(rx = 1, ry = 1) {
    return canvasTex(32, 32, 16, (g, w, h, r) => {
      fill(g, w, h, '#5e5d58');
      speckle(g, w, h, r, ['#6a6964', '#53524d', '#73716b', '#4a4944'], 500);
      // Wasserflecken
      g.fillStyle = 'rgba(30,30,25,0.25)';
      for (let i = 0; i < 4; i++) g.fillRect((r() * w) | 0, 0, 1 + (r() * 2) | 0, (h * (0.3 + r() * 0.7)) | 0);
    }, rx, ry);
  },

  metal(rx = 1, ry = 1) {
    return canvasTex(16, 16, 17, (g, w, h, r) => {
      fill(g, w, h, '#6d7072');
      speckle(g, w, h, r, ['#7c7f81', '#5c5f61', '#5a4a3a', '#74706a'], 90);
    }, rx, ry);
  },

  // Leitplanke: verzinkter Stahl mit Flecken, Rostspuren und Straßendreck unten.
  // x = Höhe der Planke (links unten, rechts oben), y = Länge (4 m pro Bild).
  guardrail() {
    return canvasTex(32, 128, 41, (g, w, h, r) => {
      fill(g, w, h, '#82868a');
      // Zink-Flecken (typisch für verzinkten Stahl)
      for (let i = 0; i < 260; i++) {
        g.fillStyle = ['#8c9094', '#777b7e', '#90918e', '#7a7d7c'][(r() * 4) | 0];
        g.fillRect((r() * w) | 0, (r() * h) | 0, 1 + ((r() * 3) | 0), 1 + ((r() * 4) | 0));
      }
      // Dreck von der Straße: unten dunkler, Spritzer
      const grime = g.createLinearGradient(0, 0, w, 0);
      grime.addColorStop(0, 'rgba(38,34,28,0.55)');
      grime.addColorStop(0.35, 'rgba(38,34,28,0.18)');
      grime.addColorStop(1, 'rgba(38,34,28,0)');
      g.fillStyle = grime;
      g.fillRect(0, 0, w, h);
      speckle(g, 12, h, r, ['#4a4236', '#3c362c', '#5a5040'], 160);
      // Rost: Flecken, von denen braune Streifen nach unten laufen
      for (let i = 0; i < 7; i++) {
        const x = 8 + ((r() * 22) | 0), y = (r() * h) | 0;
        const len = 4 + ((r() * 12) | 0);
        for (let k = 0; k < len; k++) {
          g.fillStyle = `rgba(${110 + ((r() * 30) | 0)},${58 + ((r() * 15) | 0)},${30},${0.55 * (1 - k / len)})`;
          g.fillRect(x - k, y + (((r() - 0.5) * 1.5) | 0), 1, 1 + ((r() * 2) | 0));
        }
        g.fillStyle = '#6a3c1e';
        g.fillRect(x, y, 2, 2);
      }
      // ein paar Kratzer (hell, schräg)
      g.fillStyle = 'rgba(200,200,195,0.35)';
      for (let i = 0; i < 4; i++) {
        const x = (r() * w) | 0, y = (r() * h) | 0;
        for (let k = 0; k < 6; k++) g.fillRect(x + ((k / 3) | 0), y + k, 1, 1);
      }
    });
  },

  // Wand aus Betonsteinen (Garage)
  blocks(rx = 1, ry = 1) {
    return canvasTex(32, 32, 21, (g, w, h, r) => {
      fill(g, w, h, '#5d5b55');
      speckle(g, w, h, r, ['#67655e', '#55534d', '#6e6c65', '#4c4a45'], 320);
      g.fillStyle = '#3c3a36';
      for (let y = 0; y < h; y += 8) {
        g.fillRect(0, y, w, 1);
        const off = (y / 8) % 2 ? 8 : 0;
        for (let x = off; x < w; x += 16) g.fillRect(x, y, 1, 8);
      }
      // Feuchtigkeit unten
      g.fillStyle = 'rgba(25,25,20,0.25)';
      g.fillRect(0, h - 6, w, 6);
    }, rx, ry);
  },

  // Rolltor aus Blech mit waagerechten Rillen (Garage)
  garageDoor(rx = 1, ry = 1) {
    return canvasTex(32, 32, 22, (g, w, h, r) => {
      fill(g, w, h, '#6f716d');
      for (let y = 0; y < h; y += 4) {
        g.fillStyle = '#4a4c49';
        g.fillRect(0, y, w, 1);
        g.fillStyle = '#82847f';
        g.fillRect(0, y + 1, w, 1);
      }
      speckle(g, w, h, r, ['#6a4a32', '#5a3f2b', '#787a75'], 60);
    }, rx, ry);
  },

  // Holzverkleidung des Hauses (waagerechte Bretter, alte Farbe)
  siding(rx = 1, ry = 1) {
    return canvasTex(32, 32, 23, (g, w, h, r) => {
      fill(g, w, h, '#5b5a4c');
      speckle(g, w, h, r, ['#666553', '#4f4e42', '#6f6d5a', '#47463b'], 260);
      for (let y = 0; y < h; y += 6) {
        g.fillStyle = '#34342b';
        g.fillRect(0, y + 5, w, 1);
        g.fillStyle = 'rgba(120,118,100,0.35)';
        g.fillRect(0, y, w, 1);
      }
      g.fillStyle = 'rgba(30,28,20,0.3)';
      for (let i = 0; i < 3; i++) g.fillRect((r() * w) | 0, 0, 1, (h * (0.4 + r() * 0.6)) | 0);
    }, rx, ry);
  },

  // Dachschindeln
  shingles(rx = 1, ry = 1) {
    return canvasTex(32, 32, 24, (g, w, h, r) => {
      fill(g, w, h, '#2a2624');
      speckle(g, w, h, r, ['#332e2b', '#1f1c1a', '#3a3431'], 300);
      g.fillStyle = '#151312';
      for (let y = 0; y < h; y += 8) {
        g.fillRect(0, y, w, 1);
        const off = (y / 8) % 2 ? 5 : 0;
        for (let x = off; x < w; x += 10) g.fillRect(x, y, 1, 8);
      }
    }, rx, ry);
  },

  // Fenster mit warmem Licht. withFigure: ein schwarzer Mann steht dahinter.
  houseWindow(lit, withFigure = false) {
    return canvasTex(32, 40, withFigure ? 26 : 25, (g, w, h, r) => {
      fill(g, w, h, lit ? '#d9a35a' : '#0d0f12');
      if (lit) {
        // Vorhang links und rechts, Licht in der Mitte heller
        g.fillStyle = '#e9bd75';
        g.fillRect(9, 6, 14, 28);
        g.fillStyle = '#a8743a';
        g.fillRect(2, 2, 6, 36);
        g.fillRect(24, 2, 6, 36);
        speckle(g, w, h, r, ['rgba(120,70,20,0.35)'], 60);
      }
      if (withFigure) {
        g.fillStyle = '#000';
        g.beginPath();
        g.arc(16, 11, 4, 0, Math.PI * 2);   // Kopf
        g.fill();
        g.fillRect(14, 14, 4, 2);            // Hals
        g.fillRect(9, 16, 14, 24);           // Schultern, Körper
      }
      // Fensterkreuz und Rahmen
      g.fillStyle = '#2a261f';
      g.fillRect(0, 0, w, 2);
      g.fillRect(0, h - 2, w, 2);
      g.fillRect(0, 0, 2, h);
      g.fillRect(w - 2, 0, 2, h);
      g.fillRect(15, 0, 2, h);
      g.fillRect(0, 19, w, 2);
    });
  },

  // Blut (durchsichtiger Hintergrund). kind: 'pool', 'drips', 'smear', 'hand', 'trail'
  blood(kind, seed = 30) {
    return canvasTex(64, 64, seed, (g, w, h, r) => {
      g.clearRect(0, 0, w, h);
      const dark = ['#4a0606', '#5c0808', '#3a0404', '#6a0d0a'];
      const blob = (x, y, rad) => {
        g.fillStyle = dark[(r() * dark.length) | 0];
        g.beginPath();
        g.arc(x, y, rad, 0, Math.PI * 2);
        g.fill();
      };
      if (kind === 'pool') {
        for (let i = 0; i < 26; i++) blob(32 + (r() - 0.5) * 30, 32 + (r() - 0.5) * 24, 3 + r() * 9);
        for (let i = 0; i < 30; i++) blob(32 + (r() - 0.5) * 58, 32 + (r() - 0.5) * 58, 0.8 + r() * 1.6);
      } else if (kind === 'drips') {
        for (let i = 0; i < 9; i++) {
          const x = 6 + r() * 52, len = 10 + r() * 46;
          g.fillStyle = dark[(r() * dark.length) | 0];
          g.fillRect(x | 0, 0, 2 + (r() * 2 | 0), len | 0);
          blob(x + 1.5, len, 2.2);
        }
        for (let i = 0; i < 10; i++) blob(r() * w, r() * 10, 2 + r() * 4);
      } else if (kind === 'smear') {
        for (let i = 0; i < 5; i++) {
          g.fillStyle = dark[(r() * dark.length) | 0];
          const y = 14 + i * 7 + r() * 4;
          g.beginPath();
          g.moveTo(4, y);
          g.quadraticCurveTo(32, y - 8 + r() * 10, 60, y + 4 + r() * 8);
          g.lineTo(60, y + 7);
          g.quadraticCurveTo(32, y + 2 + r() * 6, 4, y + 5);
          g.fill();
        }
      } else if (kind === 'hand') {
        g.fillStyle = '#5a0707';
        g.beginPath();
        g.ellipse(32, 40, 11, 13, 0, 0, Math.PI * 2);   // Handfläche
        g.fill();
        const fingers = [[17, 30, -0.7, 9], [24, 18, -0.2, 13], [32, 15, 0, 15], [40, 17, 0.15, 13], [46, 24, 0.35, 10]];
        for (const [x, y, a, l] of fingers) {
          g.save();
          g.translate(x, y);
          g.rotate(a);
          g.fillRect(-2.5, -l / 2, 5, l);
          g.restore();
        }
        // herunterlaufende Tropfen
        for (let i = 0; i < 4; i++) g.fillRect(24 + i * 5 + (r() * 3 | 0), 50, 2, 6 + r() * 12);
      } else {
        // Schleifspur
        for (let i = 0; i < 40; i++) blob(10 + r() * 44, i * 1.6, 1.5 + r() * 4);
      }
    });
  },

  // grünes Autobahnschild (erfundener Ort)
  exitSign() {
    return canvasTex(128, 64, 18, (g, w, h, r) => {
      fill(g, w, h, '#0d4f2e');
      g.strokeStyle = '#d9d6c8';
      g.lineWidth = 2;
      g.strokeRect(3, 3, w - 6, h - 6);
      g.fillStyle = '#d9d6c8';
      g.textAlign = 'center';
      g.font = 'bold 11px Arial, sans-serif';
      g.fillText('EXIT 7', w / 2, 17);
      g.font = 'bold 18px Arial, sans-serif';
      g.fillText('VEXTOWN', w / 2, 38);
      g.font = 'bold 11px Arial, sans-serif';
      g.fillText('1/2 MILE', w / 2, 55);
      speckle(g, w, h, r, ['rgba(0,0,0,0.35)', 'rgba(120,110,90,0.3)'], 220);
    });
  },

  busSign() {
    return canvasTex(32, 32, 19, (g, w, h, r) => {
      fill(g, w, h, '#c8c2ae');
      g.fillStyle = '#7a1a14';
      g.fillRect(0, 0, w, 11);
      g.fillStyle = '#e8e2cc';
      g.font = 'bold 9px Arial, sans-serif';
      g.textAlign = 'center';
      g.fillText('BUS', w / 2, 9);
      g.fillStyle = '#2a2a2a';
      g.font = 'bold 12px Arial, sans-serif';
      g.fillText('14', w / 2, 26);
      speckle(g, w, h, r, ['rgba(60,40,20,0.4)'], 70);
    });
  },

  // --- im Haus ---
  // alte, fleckige Streifentapete
  wallpaper(rx = 1, ry = 1) {
    return canvasTex(32, 32, 51, (g, w, h, r) => {
      fill(g, w, h, '#5a5440');
      for (let x = 0; x < w; x += 8) {
        g.fillStyle = '#4c4734';
        g.fillRect(x, 0, 3, h);
        g.fillStyle = 'rgba(140,120,80,0.25)';
        g.fillRect(x + 5, 0, 1, h);
      }
      speckle(g, w, h, r, ['rgba(30,25,15,0.35)', 'rgba(120,110,80,0.25)'], 160);
      // Wasserflecken von oben
      g.fillStyle = 'rgba(40,30,15,0.28)';
      for (let i = 0; i < 3; i++) g.fillRect((r() * w) | 0, 0, 2 + (r() * 3 | 0), (h * (0.2 + r() * 0.5)) | 0);
    }, rx, ry);
  },

  // Holzdielen
  floorboards(rx = 1, ry = 1) {
    return canvasTex(32, 32, 52, (g, w, h, r) => {
      fill(g, w, h, '#4a3624');
      for (let x = 0; x < w; x += 8) {
        g.fillStyle = ['#523c28', '#45321f', '#4d3925', '#3f2d1c'][(x / 8) % 4];
        g.fillRect(x, 0, 7, h);
        g.fillStyle = '#21170e';
        g.fillRect(x + 7, 0, 1, h);
        g.fillRect(x, (r() * h) | 0, 7, 1);     // Stoß
      }
      speckle(g, w, h, r, ['rgba(20,12,6,0.4)', 'rgba(110,80,50,0.25)'], 120);
    }, rx, ry);
  },

  // Decke: Putz mit Rissen
  plaster(rx = 1, ry = 1) {
    return canvasTex(32, 32, 53, (g, w, h, r) => {
      fill(g, w, h, '#5c5a52');
      speckle(g, w, h, r, ['#65635a', '#525048', 'rgba(40,35,25,0.4)'], 300);
      g.fillStyle = 'rgba(25,22,18,0.6)';
      let x = r() * w, y = 0;
      for (let i = 0; i < 40; i++) { g.fillRect(x | 0, y | 0, 1, 1); x += (r() - 0.5) * 3; y += 0.8; }
    }, rx, ry);
  },

  // Seil (Fesseln)
  rope() {
    return canvasTex(16, 16, 54, (g, w, h, r) => {
      fill(g, w, h, '#7a6440');
      g.fillStyle = '#4e3d22';
      for (let y = -16; y < h; y += 4) {
        g.beginPath();
        g.moveTo(0, y); g.lineTo(w, y + 8); g.lineTo(w, y + 9.5); g.lineTo(0, y + 1.5);
        g.fill();
      }
      speckle(g, w, h, r, ['#8e7650', '#3e301a'], 30);
    });
  },

  // Gesicht vorne auf dem Kopf (klein und pixelig). i = Person von den Plakaten.
  // gag: Tuch über dem Mund. dead: Augen zu, ganz blass.
  personFace(i, { gag = false, dead = false } = {}) {
    const f = FACES[i % FACES.length];
    return canvasTex(24, 28, 60 + i + (gag ? 10 : 0) + (dead ? 20 : 0), (g, w, h, r) => {
      fill(g, w, h, dead ? shade(f.skin, 0.62) : f.skin);
      speckle(g, w, h, r, ['rgba(0,0,0,0.12)', 'rgba(255,255,255,0.08)'], 40);
      g.fillStyle = 'rgba(40,20,10,0.25)';
      g.fillRect(0, h - 5, w, 5);                          // Kinnschatten
      // Haare oben (Pony je nach Frisur)
      g.fillStyle = f.hair;
      const fringe = f.style === 'mop' ? 9 : f.style === 'short' ? 4 : f.style === 'afro' ? 5 : 6;
      g.fillRect(0, 0, w, fringe);
      if (f.style === 'long' || f.style === 'mop') { g.fillRect(0, 0, 3, h - 6); g.fillRect(w - 3, 0, 3, h - 6); }
      // Augen
      const ey = 11;
      if (dead) {
        g.fillStyle = 'rgba(30,15,10,0.8)';
        g.fillRect(5, ey + 1, 4, 1);
        g.fillRect(15, ey + 1, 4, 1);
      } else {
        g.fillStyle = '#e6e0d4';
        g.fillRect(5, ey, 4, 2);
        g.fillRect(15, ey, 4, 2);
        g.fillStyle = '#1e140c';
        g.fillRect(7, ey, 2, 2);
        g.fillRect(15, ey, 2, 2);
        g.fillStyle = shade(f.hair, 1);
        g.fillRect(4, ey - 2, 5, 1);
        g.fillRect(15, ey - 2, 5, 1);
      }
      if (f.glasses) {
        g.strokeStyle = '#141210';
        g.lineWidth = 1;
        g.strokeRect(4.5, ey - 1.5, 6, 4);
        g.strokeRect(13.5, ey - 1.5, 6, 4);
        g.fillStyle = '#141210';
        g.fillRect(10, ey, 4, 1);
      }
      // Nase
      g.fillStyle = 'rgba(60,30,20,0.35)';
      g.fillRect(12, ey + 3, 1, 5);
      g.fillRect(11, ey + 8, 3, 1);
      if (f.freckles) speckle(g, w, h, r, ['rgba(110,60,30,0.6)'], 10);
      if (gag) {
        // graues Tuch über dem Mund, hinten verknotet
        g.fillStyle = '#8a8478';
        g.fillRect(0, ey + 9, w, 5);
        g.fillStyle = '#6a655b';
        g.fillRect(0, ey + 13, w, 1);
        speckle(g, w, h, r, ['rgba(60,50,40,0.5)'], 14);
      } else {
        g.fillStyle = shade(f.skin, 0.45);
        g.fillRect(8, ey + 11, 8, 1);
      }
      if (dead) {
        // Blut aus Nase und Mund, über das Gesicht gelaufen
        g.fillStyle = '#4a0606';
        g.fillRect(11, ey + 8, 2, 9);
        g.fillRect(9, ey + 12, 2, 6);
        g.fillStyle = 'rgba(80,8,6,0.6)';
        g.fillRect(14, 2, 6, 5);
      }
    });
  },

  // Vermisst-Plakat an der Bushaltestelle: Kopie eines Fotos (schwarz-weiß, körnig).
  // i = 0..4: fünf verschiedene, erfundene Kinder/Jugendliche.
  missingPoster(i = 0) {
    return canvasTex(96, 144, 40 + i, (g, w, h, r) => {
      // Papier, unterschiedlich vergilbt
      fill(g, w, h, ['#cfc7ab', '#c4bb9c', '#d2cbb4', '#bfb491', '#cac2a4'][i % 5]);
      speckle(g, w, h, r, ['rgba(120,100,60,0.18)', 'rgba(255,255,240,0.25)'], 500);
      g.fillStyle = '#161514';
      g.textAlign = 'center';
      g.font = 'bold 21px Arial, sans-serif';
      g.fillText('MISSING', w / 2, 21);
      // Foto
      g.fillStyle = '#2a2824';
      g.fillRect(15, 26, 66, 72);
      paintFace(g, 17, 28, 62, 68, FACES[i % FACES.length], r);
      photocopy(g, 17, 28, 62, 68, r);
      g.fillStyle = '#161514';
      g.font = 'bold 9px Arial, sans-serif';
      g.fillText('HAVE YOU SEEN ME?', w / 2, 110);
      // unleserlicher Text (Name, Alter, zuletzt gesehen ...)
      g.fillStyle = '#3a372f';
      for (let y = 116; y < 138; y += 4) g.fillRect(12, y, (30 + r() * 42) | 0, 2);
      // Klebeband oben
      g.fillStyle = 'rgba(235,230,200,0.55)';
      g.fillRect(4, 0, 18, 7);
      g.fillRect(w - 22, 0, 18, 7);
      // Wasserflecken, Knicke
      g.fillStyle = 'rgba(110,85,45,0.22)';
      g.beginPath();
      g.ellipse(r() * w, h * (0.6 + r() * 0.4), 20 + r() * 25, 12 + r() * 14, r() * 3, 0, Math.PI * 2);
      g.fill();
      g.fillStyle = 'rgba(60,50,30,0.25)';
      g.fillRect(0, (h * 0.5) | 0, w, 1);
      if (i % 2) g.fillRect((w * 0.5) | 0, 0, 1, h);
    });
  },
};

// --- Gesichter für die Plakate (alle erfunden) ---
// skin/hair: Farben (werden später schwarz-weiß), style: Frisur
export const FACES = [
  { skin: '#e2b896', hair: '#4a2e1c', style: 'long', smile: 0.4, bg: '#8a96a4', shirt: '#d8d4c8', collar: true, faceW: 12.5 },
  { skin: '#6a4330', hair: '#121010', style: 'short', smile: 0.1, bg: '#9a9a96', shirt: '#2c3440', collar: false, faceW: 13 },
  { skin: '#8a5a3c', hair: '#16120f', style: 'afro', smile: 0.7, bg: '#b8b4a8', shirt: '#8a4030', collar: false, faceW: 12.5 },
  { skin: '#d6a888', hair: '#7a5a32', style: 'pigtails', smile: 0.9, bg: '#5e6c5a', shirt: '#a04848', collar: true, faceW: 12, freckles: true },
  { skin: '#c89870', hair: '#2e2218', style: 'mop', smile: 0, bg: '#a0a6aa', shirt: '#5a5040', collar: true, faceW: 13.5, glasses: true },
];

function shade(hex, k) {
  const n = parseInt(hex.slice(1), 16);
  const c = (v) => Math.max(0, Math.min(255, Math.round(v * k)));
  return `rgb(${c(n >> 16)},${c((n >> 8) & 255)},${c(n & 255)})`;
}

// malt ein Portrait-Foto in das Rechteck (x, y, w, h)
function paintFace(g, x, y, w, h, f, r) {
  g.save();
  g.beginPath();
  g.rect(x, y, w, h);
  g.clip();
  g.translate(x, y);
  const cx = w / 2, cy = h * 0.47;
  const fw = f.faceW, fh = fw * 1.27;
  const ell = (ex, ey, rx, ry, color, rot = 0) => {
    g.fillStyle = color;
    g.beginPath();
    g.ellipse(ex, ey, rx, ry, rot, 0, Math.PI * 2);
    g.fill();
  };
  // Hintergrund (Schulfoto)
  const bg = g.createLinearGradient(0, 0, w, h);
  bg.addColorStop(0, shade(f.bg, 1.15));
  bg.addColorStop(1, shade(f.bg, 0.75));
  g.fillStyle = bg;
  g.fillRect(0, 0, w, h);
  // näher ran (Passfoto): alles Weitere 1,5-mal so groß
  g.translate(cx, cy + 5);
  g.scale(1.5, 1.5);
  g.translate(-cx, -(cy + 5));
  // Haare hinten
  if (f.style === 'long') {
    g.fillStyle = f.hair;
    g.beginPath();
    g.moveTo(cx - fw - 3, cy - 8);
    g.quadraticCurveTo(cx - fw - 6, cy + 22, cx - fw - 2, cy + 30);
    g.lineTo(cx + fw + 2, cy + 30);
    g.quadraticCurveTo(cx + fw + 6, cy + 22, cx + fw + 3, cy - 8);
    g.fill();
  } else if (f.style === 'afro') {
    ell(cx, cy - 6, fw + 10, fh + 6, f.hair);
  } else if (f.style === 'pigtails') {
    ell(cx - fw - 5, cy + 6, 4.5, 10, f.hair, 0.25);
    ell(cx + fw + 5, cy + 6, 4.5, 10, f.hair, -0.25);
  }
  // Schultern und Kleidung
  ell(cx, h + 4, w * 0.48, 17, f.shirt);
  ell(cx, h + 4, w * 0.48, 17, 'rgba(0,0,0,0)');
  // Hals
  const neck = g.createLinearGradient(cx - 6, 0, cx + 6, 0);
  neck.addColorStop(0, shade(f.skin, 0.62));
  neck.addColorStop(0.5, shade(f.skin, 0.85));
  neck.addColorStop(1, shade(f.skin, 0.6));
  g.fillStyle = neck;
  g.fillRect(cx - 5.5, cy + fh * 0.6, 11, 14);
  g.fillStyle = shade(f.skin, 0.5);                       // Schatten unterm Kinn
  g.fillRect(cx - 5.5, cy + fh * 0.6, 11, 3);
  if (f.collar) {
    g.fillStyle = shade(f.shirt, 1.12);
    g.beginPath();
    g.moveTo(cx - 9, h - 8); g.lineTo(cx, h - 2); g.lineTo(cx - 2, h - 12); g.fill();
    g.beginPath();
    g.moveTo(cx + 9, h - 8); g.lineTo(cx, h - 2); g.lineTo(cx + 2, h - 12); g.fill();
  }
  // Ohren
  ell(cx - fw, cy + 1, 2.2, 3.8, shade(f.skin, 0.8));
  ell(cx + fw, cy + 1, 2.2, 3.8, shade(f.skin, 0.8));
  // Gesicht mit Licht von links oben
  const face = g.createRadialGradient(cx - 3, cy - 4, 2, cx, cy, fh * 1.05);
  face.addColorStop(0, shade(f.skin, 1.12));
  face.addColorStop(0.55, f.skin);
  face.addColorStop(1, shade(f.skin, 0.62));
  g.fillStyle = face;
  g.beginPath();
  g.ellipse(cx, cy, fw, fh, 0, 0, Math.PI * 2);
  g.fill();
  // Wangen- und Kieferschatten
  g.fillStyle = 'rgba(60,30,20,0.16)';
  g.beginPath();
  g.ellipse(cx + fw * 0.55, cy + 4, fw * 0.4, fh * 0.55, 0, 0, Math.PI * 2);
  g.fill();
  // Augen
  const ey = cy - 1.5, ex = fw * 0.42;
  for (const s of [-1, 1]) {
    const px = cx + s * ex;
    ell(px, ey - 1.2, 3.6, 2.2, 'rgba(40,20,10,0.22)');        // Augenhöhle
    ell(px, ey, 2.7, 1.35, '#e8e4dc');                          // Weiß
    ell(px + 0.2, ey + 0.1, 1.3, 1.3, '#2a1d14');               // Iris
    ell(px - 0.3, ey - 0.4, 0.4, 0.4, 'rgba(255,255,255,0.8)'); // Lichtpunkt
    g.fillStyle = 'rgba(20,10,5,0.8)';                          // Oberlid
    g.fillRect(px - 2.8, ey - 1.5, 5.6, 0.8);
    // Augenbraue
    g.fillStyle = shade(f.hair, f.hair === '#b08a50' ? 0.7 : 1);
    g.save();
    g.translate(px, ey - 4.2);
    g.rotate(s * -0.12);
    g.fillRect(-3, -0.6, 6, 1.2);
    g.restore();
  }
  // Nase: Schatten rechts, Nasenlöcher
  g.fillStyle = 'rgba(60,30,20,0.3)';
  g.beginPath();
  g.moveTo(cx + 0.5, ey + 1); g.lineTo(cx + 2.4, ey + 8.5); g.lineTo(cx + 0.4, ey + 8.6); g.fill();
  ell(cx - 1.4, ey + 8.8, 0.8, 0.5, 'rgba(40,15,10,0.6)');
  ell(cx + 1.6, ey + 8.8, 0.8, 0.5, 'rgba(40,15,10,0.6)');
  ell(cx - 0.6, ey + 3, 0.6, 2.4, 'rgba(255,240,230,0.25)');    // Licht auf dem Nasenrücken
  // Mund
  const my = cy + fh * 0.5, mw = 4.6 + f.smile * 1.2;
  g.strokeStyle = shade(f.skin, 0.45);
  g.lineWidth = 0.9;
  g.beginPath();
  g.moveTo(cx - mw, my - f.smile * 0.8);
  g.quadraticCurveTo(cx, my + f.smile * 2.2, cx + mw, my - f.smile * 0.8);
  g.stroke();
  if (f.smile > 0.6) {                                          // Zähne beim Lächeln
    g.fillStyle = 'rgba(240,235,220,0.85)';
    g.beginPath();
    g.moveTo(cx - mw + 1, my - 0.3);
    g.quadraticCurveTo(cx, my + 2.2, cx + mw - 1, my - 0.3);
    g.fill();
  }
  ell(cx, my + 2.4, mw * 0.55, 1.1, shade(f.skin, 0.8));       // Unterlippe
  if (f.freckles) {
    for (let k = 0; k < 22; k++) {
      const a = r() * Math.PI * 2, d = r() * 6;
      ell(cx + Math.cos(a) * d * 1.4 + (k % 2 ? 4 : -4), ey + 4 + Math.sin(a) * d * 0.5, 0.35, 0.35, 'rgba(110,60,30,0.6)');
    }
  }
  // Haare vorne
  g.fillStyle = f.hair;
  const top = cy - fh;
  if (f.style === 'short') {
    g.beginPath();
    g.ellipse(cx, cy - fh * 0.45, fw + 0.8, fh * 0.62, 0, Math.PI, Math.PI * 2);
    g.fill();
    g.fillRect(cx - fw - 0.8, cy - fh * 0.45, 2.4, 5);
    g.fillRect(cx + fw - 1.6, cy - fh * 0.45, 2.4, 5);
  } else if (f.style === 'afro') {
    g.beginPath();
    g.ellipse(cx, cy - fh * 0.55, fw + 5, fh * 0.72, 0, Math.PI * 1.02, Math.PI * 1.98);
    g.fill();
    g.fillRect(cx - fw - 4, cy - fh * 0.6, 5, 10);
    g.fillRect(cx + fw - 1, cy - fh * 0.6, 5, 10);
  } else if (f.style === 'long') {
    // Mittelscheitel, Haare fallen links und rechts ums Gesicht
    g.beginPath();
    g.moveTo(cx, top - 1);
    g.quadraticCurveTo(cx - fw - 4, top, cx - fw - 1, cy + 8);
    g.lineTo(cx - fw + 3, cy + 6);
    g.quadraticCurveTo(cx - fw + 2, top + 7, cx, top + 3);
    g.quadraticCurveTo(cx + fw - 2, top + 7, cx + fw - 3, cy + 6);
    g.lineTo(cx + fw + 1, cy + 8);
    g.quadraticCurveTo(cx + fw + 4, top, cx, top - 1);
    g.fill();
  } else if (f.style === 'pigtails' || f.style === 'mop') {
    // Pony (bei mop: lang und dicht bis über die Ohren)
    const low = f.style === 'mop' ? 9 : 7;
    g.beginPath();
    g.ellipse(cx, cy - fh * 0.4, fw + (f.style === 'mop' ? 3 : 1), fh * 0.7, 0, Math.PI, Math.PI * 2);
    g.fill();
    g.fillRect(cx - fw + 1, cy - fh * 0.42, fw * 2 - 2, low - 3);
    if (f.style === 'mop') {
      g.fillRect(cx - fw - 3, cy - fh * 0.4, 4, 14);
      g.fillRect(cx + fw - 1, cy - fh * 0.4, 4, 14);
    }
  }
  // Haarsträhnen (dunkler)
  g.fillStyle = 'rgba(0,0,0,0.25)';
  for (let k = 0; k < 18; k++) g.fillRect(cx - fw + r() * fw * 2, top + r() * 8, 0.6, 2 + r() * 4);
  // Brille
  if (f.glasses) {
    g.strokeStyle = '#1a1612';
    g.lineWidth = 0.8;
    for (const s of [-1, 1]) {
      g.beginPath();
      g.ellipse(cx + s * ex, ey + 0.3, 3.9, 3.2, 0, 0, Math.PI * 2);
      g.stroke();
    }
    g.beginPath();
    g.moveTo(cx - ex + 3.9, ey); g.lineTo(cx + ex - 3.9, ey); g.stroke();
  }
  g.restore();
}

// Kopierer-Look: schwarz-weiß, harter Kontrast, Körnung
function photocopy(g, x, y, w, h, r) {
  const img = g.getImageData(x, y, w, h);
  const d = img.data;
  // erst grau, dann etwas weichzeichnen (sieht mehr nach echtem Foto aus als nach Zeichnung)
  const lum = new Float32Array(w * h);
  for (let k = 0; k < w * h; k++) lum[k] = d[k * 4] * 0.3 + d[k * 4 + 1] * 0.59 + d[k * 4 + 2] * 0.11;
  const soft = new Float32Array(w * h);
  for (let yy = 0; yy < h; yy++) {
    for (let xx = 0; xx < w; xx++) {
      let sum = 0, n = 0;
      for (let oy = -1; oy <= 1; oy++) {
        for (let ox = -1; ox <= 1; ox++) {
          const px = xx + ox, py = yy + oy;
          if (px < 0 || py < 0 || px >= w || py >= h) continue;
          const wt = ox === 0 && oy === 0 ? 4 : (ox === 0 || oy === 0 ? 2 : 1);
          sum += lum[py * w + px] * wt;
          n += wt;
        }
      }
      soft[yy * w + xx] = sum / n;
    }
  }
  for (let k = 0; k < d.length; k += 4) {
    let v = soft[k / 4];
    v = (v - 128) * 1.15 + 128 + (r() - 0.5) * 26;
    v = Math.max(8, Math.min(240, v));
    d[k] = v * 1.02;
    d[k + 1] = v * 0.98;
    d[k + 2] = v * 0.88;
  }
  g.putImageData(img, x, y);
}

