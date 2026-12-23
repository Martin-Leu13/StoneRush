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

const posterCache = [];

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

  // Vermisst-Plakat an der Bushaltestelle: Kopie eines Fotos (schwarz-weiß, körnig).
  // i = 0..4: fünf verschiedene, erfundene Kinder/Jugendliche.
  missingPoster(i = 0) {
    // jedes Plakat nur einmal malen (hängt an der Haltestelle und im Keller)
    if (posterCache[i]) return posterCache[i];
    // doppelte Auflösung (192 x 288), gezeichnet wird in 96 x 144
    return (posterCache[i] = canvasTex(192, 288, 40 + i, (g, W, H, r) => {
      g.scale(2, 2);
      const w = 96, h = 144;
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
      g.save();
      g.setTransform(1, 0, 0, 1, 0, 0);
      photocopy(g, 34, 56, 124, 136, r);
      g.restore();
      g.fillStyle = '#161514';
      g.font = 'bold 9px Arial, sans-serif';
      g.fillText('HAVE YOU SEEN ME?', w / 2, 110);
      // unleserlicher Text (Name, Alter, zuletzt gesehen ...)
      g.fillStyle = '#3a372f';
      for (let y = 116; y < 138; y += 4) g.fillRect(12, y, (30 + r() * 42) | 0, 1.5);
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
      g.fillRect(0, h * 0.5, w, 0.6);
      if (i % 2) g.fillRect(w * 0.5, 0, 0.6, h);
    }));
  },

  // Stoff (hell, wird mit der Kleidungsfarbe eingefärbt)
  fabric() {
    return canvasTex(32, 32, 55, (g, w, h, r) => {
      fill(g, w, h, '#d8d8d8');
      for (let y = 0; y < h; y += 2) { g.fillStyle = 'rgba(0,0,0,0.06)'; g.fillRect(0, y, w, 1); }
      for (let x = 0; x < w; x += 2) { g.fillStyle = 'rgba(255,255,255,0.05)'; g.fillRect(x, 0, 1, h); }
      speckle(g, w, h, r, ['rgba(0,0,0,0.1)', 'rgba(255,255,255,0.12)'], 120);
      // Falten
      g.fillStyle = 'rgba(0,0,0,0.12)';
      for (let i = 0; i < 4; i++) g.fillRect((r() * w) | 0, 0, 1, h);
    }, 2, 2);
  },

  // Kopf rundum (für eine Kugel): vorne (u = 0,25) das Gesicht, oben und hinten Haare.
  // gag: Tuch über dem Mund, hinten verknotet. dead: Augen zu, blass, Blut.
  headSkin(i, { gag = false, dead = false } = {}) {
    const f = FACES[i % FACES.length];
    return canvasTex(256, 128, 90 + i + (gag ? 10 : 0) + (dead ? 20 : 0), (g, w, h, r) => {
      const skin = dead ? shade(f.skin, 0.8) : f.skin;
      const sg = g.createLinearGradient(0, 0, w, 0);
      sg.addColorStop(0, shade(skin, 0.78));
      sg.addColorStop(0.25, skin);
      sg.addColorStop(0.5, shade(skin, 0.78));
      sg.addColorStop(0.75, shade(skin, 0.66));
      sg.addColorStop(1, shade(skin, 0.78));
      g.fillStyle = sg;
      g.fillRect(0, 0, w, h);
      // Ohren (links und rechts vom Gesicht)
      for (const ex of [0, 128, 256]) {
        g.fillStyle = shade(skin, 0.7);
        g.beginPath(); g.ellipse(ex, 62, 5, 9, 0, 0, Math.PI * 2); g.fill();
        g.fillStyle = shade(skin, 0.5);
        g.beginPath(); g.ellipse(ex, 62, 2.2, 5.5, 0, 0, Math.PI * 2); g.fill();
      }
      g.save();
      g.translate(64, 62);
      g.scale(2.3, 2.3);
      faceFeatures(g, 0, 0, f, r, { oval: false, gag, dead });
      g.restore();
      // Haare: oben rundum, hinten je nach Frisur tiefer, vorne der Pony
      const backLow = { long: 0.98, mop: 0.78, short: 0.5, afro: 0.62, pigtails: 0.7 }[f.style] || 0.6;
      const frontLow = { long: 0.27, mop: 0.37, short: 0.24, afro: 0.27, pigtails: 0.3 }[f.style] || 0.27;
      const hairG = g.createLinearGradient(0, 0, 0, h);
      hairG.addColorStop(0, shade(f.hair, 1.25));
      hairG.addColorStop(1, shade(f.hair, 0.8));
      g.fillStyle = hairG;
      g.beginPath();
      g.moveTo(0, 0);
      for (let x = 0; x <= w; x += 4) {
        // Abstand zum Gesicht (vorne bei x = 64): vorne hoch, hinten tief
        const a = Math.cos(((x - 64) / w) * Math.PI * 2);           // 1 vorne, -1 hinten
        const k = (1 - a) / 2;                                       // 0 vorne, 1 hinten
        let y = h * (frontLow + (backLow - frontLow) * Math.pow(k, 0.7));
        if (f.style === 'long' && k < 0.35 && k > 0.12) y = h * 0.9;  // lange Haare seitlich am Gesicht
        y += Math.sin(x * 0.7) * 1.5 + (r() - 0.5) * 2;
        g.lineTo(x, y);
      }
      g.lineTo(w, 0);
      g.closePath();
      g.fill();
      // Strähnen
      g.save();
      g.clip();
      for (let k = 0; k < 700; k++) {
        const x = r() * w, y = r() * h;
        g.strokeStyle = r() < 0.5 ? 'rgba(0,0,0,0.22)' : `rgba(255,240,220,${0.05 + r() * 0.07})`;
        g.lineWidth = 0.6;
        g.beginPath();
        g.moveTo(x, y);
        g.lineTo(x + (r() - 0.5) * 2, y + 4 + r() * 8);
        g.stroke();
      }
      g.restore();
      if (f.style === 'afro') {
        speckle(g, w, h * 0.3, r, ['rgba(0,0,0,0.25)', 'rgba(255,255,255,0.06)'], 500, 2);
      }
      if (gag) {
        // Tuch rundum auf Mundhöhe, hinten ein Knoten
        const y0 = 77, y1 = 91;
        const cg = g.createLinearGradient(0, y0, 0, y1);
        cg.addColorStop(0, '#9a9488');
        cg.addColorStop(0.5, '#87816f');
        cg.addColorStop(1, '#5e594c');
        g.fillStyle = cg;
        g.fillRect(0, y0, w, y1 - y0);
        g.strokeStyle = 'rgba(40,35,25,0.35)';
        g.lineWidth = 0.8;
        for (let x = 0; x < w; x += 7) { g.beginPath(); g.moveTo(x, y0 + 1); g.lineTo(x + 3, y1 - 1); g.stroke(); }
        speckle(g, w, h, r, ['rgba(60,50,40,0)'], 1);
        g.fillStyle = '#6e6858';
        g.beginPath(); g.ellipse(192, 84, 7, 6, 0, 0, Math.PI * 2); g.fill();
        g.fillRect(186, 88, 4, 14); g.fillRect(194, 88, 4, 12);
        // Speichel-/Schmutzfleck vorne
        g.fillStyle = 'rgba(50,40,30,0.3)';
        g.beginPath(); g.ellipse(64, 85, 7, 3.5, 0, 0, Math.PI * 2); g.fill();
      }
      if (dead) {
        g.fillStyle = 'rgba(110,120,135,0.16)';     // fahl, leicht bläulich
        g.fillRect(0, 0, w, h);
      }
    });
  },
};

// --- Gesichter für die Plakate (alle erfunden) ---
// skin/hair: Farben (werden später schwarz-weiß), style: Frisur
export const FACES = [
  { skin: '#e2b896', hair: '#4a2e1c', style: 'long', smile: 0.4, bg: '#8a96a4', shirt: '#d8d4c8', collar: true, faceW: 12.5, eye: '#5a3a20', lip: '#b8706a' },
  { skin: '#6a4330', hair: '#121010', style: 'short', smile: 0.1, bg: '#9a9a96', shirt: '#2c3440', collar: false, faceW: 13, eye: '#24170e', lip: '#6e4036' },
  { skin: '#8a5a3c', hair: '#16120f', style: 'afro', smile: 0.7, bg: '#b8b4a8', shirt: '#8a4030', collar: false, faceW: 12.5, eye: '#2a1a10', lip: '#8a4e44' },
  { skin: '#d6a888', hair: '#7a5a32', style: 'pigtails', smile: 0.9, bg: '#5e6c5a', shirt: '#a04848', collar: true, faceW: 12, freckles: true, eye: '#4a6a7a', lip: '#c07068' },
  { skin: '#c89870', hair: '#2e2218', style: 'mop', smile: 0, bg: '#a0a6aa', shirt: '#5a5040', collar: true, faceW: 13.5, glasses: true, eye: '#3a2a18', lip: '#a06458' },
];

function shade(color, k) {
  let rr, gg, bb;
  if (color[0] === '#') {
    const n = parseInt(color.slice(1), 16);
    rr = n >> 16; gg = (n >> 8) & 255; bb = n & 255;
  } else {
    [rr, gg, bb] = color.match(/[\d.]+/g).map(Number);
  }
  const c = (v) => Math.max(0, Math.min(255, Math.round(v * k)));
  return `rgb(${c(rr)},${c(gg)},${c(bb)})`;
}

// weicher Fleck (Licht oder Schatten), läuft nach außen aus
function soft(g, x, y, rad, color) {
  const gr = g.createRadialGradient(x, y, 0, x, y, rad);
  gr.addColorStop(0, color);
  gr.addColorStop(1, 'rgba(0,0,0,0)');
  g.fillStyle = gr;
  g.fillRect(x - rad, y - rad, rad * 2, rad * 2);
}

function ellipse(g, x, y, rx, ry, color, rot = 0) {
  g.fillStyle = color;
  g.beginPath();
  g.ellipse(x, y, rx, ry, rot, 0, Math.PI * 2);
  g.fill();
}

// Gesicht (Haut, Augen, Brauen, Nase, Mund) um (cx, cy). Maße in "Gesichts-Einheiten":
// halbe Gesichtsbreite = f.faceW. Licht kommt von links oben.
// oval: Gesichtsform mit Rand-Schatten malen (für Fotos). Auf der Kopf-Kugel nicht nötig.
function faceFeatures(g, cx, cy, f, r, { oval = true, gag = false, dead = false } = {}) {
  const fw = f.faceW, fh = fw * 1.27;
  const skin = dead ? shade(f.skin, 0.8) : f.skin;
  if (oval) {
    // Kopfform: breite Stirn, Wangenknochen, schmaleres Kinn
    g.beginPath();
    g.moveTo(cx, cy - fh);
    g.bezierCurveTo(cx + fw * 0.95, cy - fh, cx + fw * 1.05, cy - fh * 0.2, cx + fw * 0.98, cy + fh * 0.15);
    g.bezierCurveTo(cx + fw * 0.9, cy + fh * 0.6, cx + fw * 0.45, cy + fh * 0.98, cx, cy + fh);
    g.bezierCurveTo(cx - fw * 0.45, cy + fh * 0.98, cx - fw * 0.9, cy + fh * 0.6, cx - fw * 0.98, cy + fh * 0.15);
    g.bezierCurveTo(cx - fw * 1.05, cy - fh * 0.2, cx - fw * 0.95, cy - fh, cx, cy - fh);
    const grad = g.createRadialGradient(cx - fw * 0.25, cy - fh * 0.25, 1, cx, cy, fh * 1.1);
    grad.addColorStop(0, shade(skin, 1.12));
    grad.addColorStop(0.55, skin);
    grad.addColorStop(1, shade(skin, 0.6));
    g.fillStyle = grad;
    g.fill();
    g.save();
    g.clip();
    const side = g.createLinearGradient(cx, 0, cx + fw, 0);
    side.addColorStop(0, 'rgba(50,25,15,0)');
    side.addColorStop(1, 'rgba(50,25,15,0.32)');
    g.fillStyle = side;
    g.fillRect(cx, cy - fh, fw * 1.1, fh * 2);
    g.restore();
  }
  // Licht und Schatten im Gesicht
  soft(g, cx - fw * 0.15, cy - fh * 0.6, fw * 0.6, 'rgba(255,245,235,0.16)');     // Stirn
  soft(g, cx + fw * 0.56, cy + fh * 0.2, fw * 0.42, 'rgba(60,25,15,0.2)');        // unter dem Wangenknochen
  soft(g, cx - fw * 0.56, cy + fh * 0.2, fw * 0.34, 'rgba(60,25,15,0.1)');
  if (!dead) {
    soft(g, cx - fw * 0.5, cy + fh * 0.12, fw * 0.3, 'rgba(210,90,80,0.14)');     // Wangen
    soft(g, cx + fw * 0.5, cy + fh * 0.12, fw * 0.3, 'rgba(210,90,80,0.1)');
  }
  soft(g, cx, cy + fh * 0.85, fw * 0.3, 'rgba(255,240,230,0.1)');                 // Kinn
  // Hautporen
  for (let k = 0; k < 260; k++) {
    g.fillStyle = r() < 0.5 ? 'rgba(255,255,255,0.05)' : 'rgba(60,30,20,0.06)';
    g.fillRect(cx + (r() - 0.5) * fw * 1.8, cy + (r() - 0.5) * fh * 1.8, 0.45, 0.45);
  }

  // --- Augen ---
  const ey = cy - fh * 0.1, ex = fw * 0.42;
  const eyeW = 3.0, eyeH = 1.45;
  for (const s of [-1, 1]) {
    const px = cx + s * ex;
    const L = px - eyeW, R = px + eyeW;
    soft(g, px, ey - 0.6, 4.4, 'rgba(50,25,15,0.24)');          // Augenhöhle
    soft(g, px, ey + 2.4, 3, 'rgba(80,40,35,0.14)');            // Schatten unterm Auge
    const upper = () => {
      g.moveTo(L, ey + 0.2);
      g.bezierCurveTo(L + 1.2, ey - eyeH * 1.25, R - 1.6, ey - eyeH * 1.3, R, ey - 0.1);
    };
    g.beginPath();
    upper();
    g.bezierCurveTo(R - 1.3, ey + eyeH * 0.95, L + 1.3, ey + eyeH * 0.95, L, ey + 0.2);
    if (dead) {
      g.fillStyle = shade(skin, 0.82);                         // Augen zu
      g.fill();
      g.strokeStyle = 'rgba(30,15,10,0.8)';
      g.lineWidth = 0.5;
      g.beginPath();
      g.moveTo(L, ey + 0.3);
      g.quadraticCurveTo(px, ey + eyeH * 0.9, R, ey + 0.1);
      g.stroke();
    } else {
      g.fillStyle = '#e6e0d6';
      g.fill();
      g.save();
      g.clip();
      g.fillStyle = 'rgba(80,60,50,0.35)';                     // Lid wirft Schatten aufs Auge
      g.fillRect(L, ey - eyeH * 1.4, eyeW * 2, 1.1);
      const ix = px + 0.1, iy = ey + 0.05, ir = 1.45;
      const ig = g.createRadialGradient(ix - 0.3, iy - 0.3, 0.1, ix, iy, ir);
      ig.addColorStop(0, shade(f.eye, 1.7));
      ig.addColorStop(0.7, f.eye);
      ig.addColorStop(1, shade(f.eye, 0.4));
      g.fillStyle = ig;
      g.beginPath();
      g.arc(ix, iy, ir, 0, Math.PI * 2);
      g.fill();
      ellipse(g, ix, iy, 0.6, 0.6, '#0a0705');                // Pupille
      g.fillStyle = 'rgba(255,255,255,0.85)';                  // Lichtpunkt
      g.fillRect(ix - 0.8, iy - 0.8, 0.5, 0.5);
      g.restore();
    }
    // Oberlid mit Wimpern
    g.strokeStyle = 'rgba(25,12,8,0.9)';
    g.lineWidth = 0.55;
    g.beginPath();
    upper();
    g.stroke();
    g.lineWidth = 0.3;
    for (let k = 0; k < 5; k++) {
      const t = s > 0 ? 0.55 + k * 0.1 : 0.45 - k * 0.1;
      const lx = L + (R - L) * t, ly = ey - eyeH * 0.95 * (1 - Math.pow((t - 0.5) * 2, 2)) + 0.1;
      g.beginPath();
      g.moveTo(lx, ly);
      g.lineTo(lx + s * 0.4, ly - 0.75);
      g.stroke();
    }
    // Lidfalte, Unterlid
    g.strokeStyle = 'rgba(60,30,20,0.32)';
    g.lineWidth = 0.4;
    g.beginPath();
    g.moveTo(L + 0.4, ey - 1.0);
    g.quadraticCurveTo(px, ey - eyeH * 2.3, R - 0.2, ey - 1.1);
    g.stroke();
    g.strokeStyle = 'rgba(90,50,40,0.28)';
    g.beginPath();
    g.moveTo(L + 0.6, ey + 0.8);
    g.quadraticCurveTo(px, ey + eyeH * 1.2, R - 0.4, ey + 0.6);
    g.stroke();
    // Augenbraue aus vielen kurzen Härchen
    const light = parseInt(f.hair.slice(1, 3), 16) > 0x60;
    g.strokeStyle = shade(f.hair, light ? 0.75 : 1.1);
    for (let k = 0; k < 18; k++) {
      const t = k / 17;
      const bx = px - s * 3.2 + s * t * 6.6;
      const by = ey - 4.1 - Math.sin(t * Math.PI) * 0.9 + t * 0.4;
      g.globalAlpha = 0.85 - t * 0.3;
      g.lineWidth = 0.6 - t * 0.25;
      g.beginPath();
      g.moveTo(bx, by + 0.5);
      g.lineTo(bx + s * 0.9, by - 0.25);
      g.stroke();
    }
    g.globalAlpha = 1;
  }

  // --- Nase ---
  const ny = ey + fh * 0.48;
  soft(g, cx + 1.2, ey + 4, 2.3, 'rgba(60,30,20,0.16)');
  g.fillStyle = 'rgba(60,30,20,0.2)';
  g.beginPath();
  g.moveTo(cx + 0.6, ey + 1);
  g.quadraticCurveTo(cx + 1.6, ny - 2, cx + 2.2, ny);
  g.lineTo(cx + 0.9, ny);
  g.closePath();
  g.fill();
  soft(g, cx - 0.4, ey + 3.2, 1.2, 'rgba(255,245,235,0.2)');      // Licht auf dem Nasenrücken
  soft(g, cx - 0.2, ny - 0.6, 1.5, 'rgba(255,240,230,0.24)');     // Nasenspitze
  g.strokeStyle = 'rgba(70,35,25,0.42)';
  g.lineWidth = 0.45;
  for (const s of [-1, 1]) {
    g.beginPath();
    g.moveTo(cx + s * 2.6, ny - 0.7);
    g.quadraticCurveTo(cx + s * 3.0, ny + 0.8, cx + s * 1.4, ny + 0.9);
    g.stroke();
    ellipse(g, cx + s * 1.2, ny + 0.75, 0.75, 0.38, 'rgba(35,15,10,0.7)');   // Nasenlöcher
  }
  soft(g, cx, ny + 2.0, 2.2, 'rgba(60,25,15,0.16)');
  g.strokeStyle = 'rgba(80,40,30,0.18)';                          // Rinne zur Oberlippe
  for (const s of [-1, 1]) {
    g.beginPath();
    g.moveTo(cx + s * 0.5, ny + 1.5);
    g.lineTo(cx + s * 0.7, ny + 3.0);
    g.stroke();
  }

  // --- Mund ---
  const my = cy + fh * 0.56, mw = 4.4 + f.smile * 0.9, up = f.smile * 0.9;
  const lip = dead ? '#7a6066' : f.lip;
  if (!gag) {
    g.fillStyle = shade(lip, 0.82);                              // Oberlippe mit Amorbogen
    g.beginPath();
    g.moveTo(cx - mw, my - up);
    g.quadraticCurveTo(cx - mw * 0.5, my - 1.4 - up * 0.3, cx - 0.5, my - 1.2);
    g.lineTo(cx, my - 0.9);
    g.lineTo(cx + 0.5, my - 1.2);
    g.quadraticCurveTo(cx + mw * 0.5, my - 1.4 - up * 0.3, cx + mw, my - up);
    g.quadraticCurveTo(cx, my + up * 0.8 + 0.1, cx - mw, my - up);
    g.fill();
    const lg = g.createLinearGradient(0, my, 0, my + 2.6);       // Unterlippe
    lg.addColorStop(0, lip);
    lg.addColorStop(1, shade(lip, 0.72));
    g.fillStyle = lg;
    g.beginPath();
    g.moveTo(cx - mw * 0.92, my - up * 0.9);
    g.quadraticCurveTo(cx, my + up * 0.8 + 0.2, cx + mw * 0.92, my - up * 0.9);
    g.quadraticCurveTo(cx + mw * 0.5, my + 2.6, cx, my + 2.6);
    g.quadraticCurveTo(cx - mw * 0.5, my + 2.6, cx - mw * 0.92, my - up * 0.9);
    g.fill();
    soft(g, cx - 0.6, my + 1.2, 1.3, 'rgba(255,240,235,0.22)');
    if (f.smile > 0.6) {                                         // Zähne beim Lächeln
      g.fillStyle = 'rgba(238,232,218,0.9)';
      g.beginPath();
      g.moveTo(cx - mw * 0.75, my - up * 0.7);
      g.quadraticCurveTo(cx, my + up * 0.9 - 0.2, cx + mw * 0.75, my - up * 0.7);
      g.quadraticCurveTo(cx, my + up * 0.2 - 0.3, cx - mw * 0.75, my - up * 0.7);
      g.fill();
    }
    g.strokeStyle = 'rgba(40,15,12,0.75)';
    g.lineWidth = 0.45;
    g.beginPath();
    g.moveTo(cx - mw, my - up);
    g.quadraticCurveTo(cx, my + up * 0.8 + 0.1, cx + mw, my - up);
    g.stroke();
    soft(g, cx, my + 4.2, 2.6, 'rgba(60,25,15,0.14)');
  }
  if (f.freckles) {
    for (let k = 0; k < 30; k++) {
      const a = r() * Math.PI * 2, d = r() * 6;
      ellipse(g, cx + Math.cos(a) * d * 1.4 + (k % 2 ? 4 : -4), ey + 4 + Math.sin(a) * d * 0.5, 0.32, 0.32, 'rgba(110,60,30,0.5)');
    }
  }
  if (dead) {
    // Blut aus Nase und Mund, eine Wunde an der Stirn
    g.fillStyle = 'rgba(90,6,6,0.9)';
    g.fillRect(cx - 1.5, ny + 0.8, 0.8, 5.5);
    g.fillRect(cx + 1.6, my - 0.4, 0.8, 7);
    ellipse(g, cx + 2.0, my + 6.8, 0.8, 1.0, 'rgba(90,6,6,0.9)');
    soft(g, cx + fw * 0.45, cy - fh * 0.6, 3.2, 'rgba(100,10,8,0.6)');
    soft(g, cx, cy, fw * 1.1, 'rgba(110,120,135,0.12)');
  }
  if (f.glasses) {
    g.strokeStyle = '#15120f';
    g.lineWidth = 0.75;
    for (const s of [-1, 1]) {
      g.beginPath();
      g.ellipse(cx + s * ex, ey + 0.3, 4.0, 3.3, 0, 0, Math.PI * 2);
      g.stroke();
      g.strokeStyle = 'rgba(255,255,255,0.25)';                // Spiegelung im Glas
      g.lineWidth = 0.5;
      g.beginPath();
      g.moveTo(cx + s * ex - 1.8, ey - 1.6);
      g.lineTo(cx + s * ex - 0.4, ey - 2.4);
      g.stroke();
      g.strokeStyle = '#15120f';
      g.lineWidth = 0.75;
    }
    g.beginPath();
    g.moveTo(cx - ex + 4.0, ey);
    g.quadraticCurveTo(cx, ey - 1.1, cx + ex - 4.0, ey);
    g.stroke();
  }
}

// Haare vorne (über der Stirn), je nach Frisur, mit Strähnen
function hairFront(g, cx, cy, f, r) {
  const fw = f.faceW, fh = fw * 1.27;
  const top = cy - fh;
  const hg = g.createLinearGradient(0, top - 4, 0, cy);
  hg.addColorStop(0, shade(f.hair, 1.3));
  hg.addColorStop(1, shade(f.hair, 0.85));
  g.fillStyle = hg;
  g.beginPath();
  if (f.style === 'short') {
    g.ellipse(cx, cy - fh * 0.45, fw + 0.8, fh * 0.62, 0, Math.PI, Math.PI * 2);
    g.fill();
    g.fillRect(cx - fw - 0.8, cy - fh * 0.45, 2.4, 5);
    g.fillRect(cx + fw - 1.6, cy - fh * 0.45, 2.4, 5);
  } else if (f.style === 'afro') {
    g.ellipse(cx, cy - fh * 0.55, fw + 5, fh * 0.72, 0, Math.PI * 1.02, Math.PI * 1.98);
    g.fill();
    g.fillRect(cx - fw - 4, cy - fh * 0.6, 5, 10);
    g.fillRect(cx + fw - 1, cy - fh * 0.6, 5, 10);
  } else if (f.style === 'long') {
    g.moveTo(cx, top - 1);
    g.quadraticCurveTo(cx - fw - 4, top, cx - fw - 1, cy + 8);
    g.lineTo(cx - fw + 3, cy + 6);
    g.quadraticCurveTo(cx - fw + 2, top + 7, cx, top + 3);
    g.quadraticCurveTo(cx + fw - 2, top + 7, cx + fw - 3, cy + 6);
    g.lineTo(cx + fw + 1, cy + 8);
    g.quadraticCurveTo(cx + fw + 4, top, cx, top - 1);
    g.fill();
  } else {
    // Pony (bei mop: lang und dicht bis über die Ohren)
    const low = f.style === 'mop' ? 9 : 7;
    g.ellipse(cx, cy - fh * 0.4, fw + (f.style === 'mop' ? 3 : 1), fh * 0.7, 0, Math.PI, Math.PI * 2);
    g.fill();
    g.beginPath();
    g.moveTo(cx - fw + 1, cy - fh * 0.42);
    for (let x = cx - fw + 1; x <= cx + fw - 1; x += 1.6) g.lineTo(x, cy - fh * 0.42 + low - 3 + (r() - 0.3) * 1.8);
    g.lineTo(cx + fw - 1, cy - fh * 0.42);
    g.fill();
    if (f.style === 'mop') {
      g.fillRect(cx - fw - 3, cy - fh * 0.4, 4, 14);
      g.fillRect(cx + fw - 1, cy - fh * 0.4, 4, 14);
    }
  }
  // Strähnen: dunkle und helle feine Linien
  for (let k = 0; k < 60; k++) {
    const x = cx - fw - 2 + r() * (fw * 2 + 4), y = top - 2 + r() * 9;
    g.strokeStyle = r() < 0.6 ? 'rgba(0,0,0,0.25)' : 'rgba(255,240,220,0.12)';
    g.lineWidth = 0.35;
    g.beginPath();
    g.moveTo(x, y);
    g.quadraticCurveTo(x + (r() - 0.5) * 2, y + 2, x + (r() - 0.5) * 3, y + 3 + r() * 4);
    g.stroke();
  }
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
  // Hintergrund (Schulfoto, wolkig)
  const bg = g.createLinearGradient(0, 0, w, h);
  bg.addColorStop(0, shade(f.bg, 1.15));
  bg.addColorStop(1, shade(f.bg, 0.75));
  g.fillStyle = bg;
  g.fillRect(0, 0, w, h);
  for (let k = 0; k < 6; k++) soft(g, r() * w, r() * h, 10 + r() * 14, r() < 0.5 ? 'rgba(255,255,255,0.08)' : 'rgba(0,0,0,0.08)');
  // näher ran (Passfoto): alles Weitere 1,5-mal so groß
  g.translate(cx, cy + 5);
  g.scale(1.5, 1.5);
  g.translate(-cx, -(cy + 5));
  // Haare hinten
  if (f.style === 'long') {
    g.fillStyle = shade(f.hair, 0.85);
    g.beginPath();
    g.moveTo(cx - fw - 3, cy - 8);
    g.quadraticCurveTo(cx - fw - 6, cy + 22, cx - fw - 2, cy + 30);
    g.lineTo(cx + fw + 2, cy + 30);
    g.quadraticCurveTo(cx + fw + 6, cy + 22, cx + fw + 3, cy - 8);
    g.fill();
  } else if (f.style === 'afro') {
    ellipse(g, cx, cy - 6, fw + 10, fh + 6, f.hair);
    for (let k = 0; k < 200; k++) ellipse(g, cx + (r() - 0.5) * (fw + 9) * 2, cy - 6 + (r() - 0.5) * (fh + 5) * 2, 0.7, 0.7, r() < 0.5 ? 'rgba(0,0,0,0.3)' : 'rgba(255,255,255,0.08)');
  } else if (f.style === 'pigtails') {
    ellipse(g, cx - fw - 5, cy + 6, 4.5, 10, f.hair, 0.25);
    ellipse(g, cx + fw + 5, cy + 6, 4.5, 10, f.hair, -0.25);
  }
  // Schultern und Kleidung (mit Falten und Schatten)
  const sh = g.createLinearGradient(cx - w * 0.5, 0, cx + w * 0.5, 0);
  sh.addColorStop(0, shade(f.shirt, 1.1));
  sh.addColorStop(1, shade(f.shirt, 0.7));
  g.fillStyle = sh;
  const shY = cy + fh + 9;           // Mitte der Schultern
  g.beginPath();
  g.ellipse(cx, shY, fw * 2.3, 12, 0, 0, Math.PI * 2);
  g.fill();
  g.fillRect(cx - fw * 2.3, shY, fw * 4.6, 30);
  g.strokeStyle = 'rgba(0,0,0,0.2)';
  g.lineWidth = 0.6;
  for (const s of [-1, 1]) {
    g.beginPath();
    g.moveTo(cx + s * fw * 0.9, shY - 6);
    g.quadraticCurveTo(cx + s * fw * 1.3, shY, cx + s * fw * 1.2, shY + 10);
    g.stroke();
  }
  // Hals
  const neck = g.createLinearGradient(cx - fw * 0.55, 0, cx + fw * 0.55, 0);
  neck.addColorStop(0, shade(f.skin, 0.62));
  neck.addColorStop(0.5, shade(f.skin, 0.85));
  neck.addColorStop(1, shade(f.skin, 0.58));
  g.fillStyle = neck;
  g.fillRect(cx - fw * 0.55, cy + fh * 0.6, fw * 1.1, fh * 0.4 + 6);
  const chin = g.createLinearGradient(0, cy + fh * 0.75, 0, cy + fh * 0.75 + 5);
  chin.addColorStop(0, 'rgba(40,20,10,0.55)');
  chin.addColorStop(1, 'rgba(40,20,10,0)');
  g.fillStyle = chin;
  g.fillRect(cx - fw * 0.55, cy + fh * 0.75, fw * 1.1, 5);
  if (f.collar) {
    g.fillStyle = shade(f.shirt, 1.12);
    g.beginPath();
    g.moveTo(cx - 9, shY - 6); g.lineTo(cx, shY + 2); g.lineTo(cx - 3, shY - 11); g.fill();
    g.beginPath();
    g.moveTo(cx + 9, shY - 6); g.lineTo(cx, shY + 2); g.lineTo(cx + 3, shY - 11); g.fill();
  }
  // Ohren mit Innenschatten
  for (const s of [-1, 1]) {
    ellipse(g, cx + s * fw * 0.97, cy + 1, 2.3, 3.9, shade(f.skin, 0.82));
    ellipse(g, cx + s * fw * 0.97, cy + 1.3, 1.1, 2.4, shade(f.skin, 0.55));
  }
  faceFeatures(g, cx, cy, f, r, { oval: true });
  hairFront(g, cx, cy, f, r);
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

