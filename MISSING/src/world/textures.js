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

  // Vermisst-Plakat an der Bushaltestelle. Noch ohne Namen: das kommt mit der Story.
  missingPoster() {
    return canvasTex(48, 72, 20, (g, w, h, r) => {
      fill(g, w, h, '#bdb49a');
      g.fillStyle = '#1b1b1b';
      g.font = 'bold 10px Arial, sans-serif';
      g.textAlign = 'center';
      g.fillText('MISSING', w / 2, 11);
      // Foto
      g.fillStyle = '#6b665a';
      g.fillRect(10, 15, 28, 30);
      g.fillStyle = '#2b2925';
      g.beginPath();
      g.arc(24, 27, 7, 0, Math.PI * 2);
      g.fill();
      g.fillRect(13, 36, 22, 9);
      // unleserlicher Text
      g.fillStyle = '#3a372f';
      for (let y = 50; y < 68; y += 3) g.fillRect(6, y, 16 + (r() * 20) | 0, 1);
      speckle(g, w, h, r, ['rgba(80,60,30,0.35)', 'rgba(255,255,240,0.15)'], 260);
      // Wasserschaden
      g.fillStyle = 'rgba(90,70,40,0.3)';
      g.fillRect(0, (h * 0.75) | 0, w, h);
    });
  },
};
