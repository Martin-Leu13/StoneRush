// Der schwarze Mann (Körper). Wird von der Silhouette auf der Straße und vom
// Mann in der Garage benutzt.
//
// Gruselig gemacht: sehr groß und dünn (gut 2,2 m), ein langer Hals, die Arme
// hängen bis unter die Knie, lange dünne Finger. Der Kopf hängt schief und
// zuckt ab und zu ruckartig zur anderen Seite (idle). Keine Augen.
import * as THREE from 'three';

export function makeFigure(look) {
  // ohne Nebel: bleibt auch in der Ferne tiefschwarz
  const mat = look.applyTo(new THREE.MeshBasicMaterial({ color: 0x000000, fog: false }));
  const g = new THREE.Group();
  g.rotation.order = 'YXZ';   // erst drehen, dann nach vorne lehnen (beim Rennen)
  const part = (geo, x, y, z, parent = g) => {
    const m = new THREE.Mesh(geo, mat);
    m.position.set(x, y, z);
    parent.add(m);
    return m;
  };
  // Rumpf: schmal, oben breiter (knochige Schultern), leicht nach vorne gebeugt
  const torso = new THREE.Group();
  torso.position.y = 1.0;
  torso.rotation.x = 0.1;
  g.add(torso);
  part(new THREE.CylinderGeometry(0.21, 0.12, 0.92, 6), 0, 0.46, 0, torso);
  part(new THREE.BoxGeometry(0.5, 0.07, 0.14), 0, 0.88, 0, torso);             // Schultern
  part(new THREE.CylinderGeometry(0.035, 0.05, 0.26, 5), 0, 1.02, 0.02, torso); // langer, dünner Hals
  // Kopf an einem Gelenk, damit er schief hängen und zucken kann
  const headPivot = new THREE.Group();
  headPivot.position.set(0, 1.14, 0.03);
  torso.add(headPivot);
  const head = part(new THREE.SphereGeometry(0.115, 6, 5), 0, 0.11, 0, headPivot);
  head.scale.set(0.92, 1.3, 1);                                                 // länglich
  // Beine und Arme hängen an Gelenken, damit sie schwingen können
  const limb = (len, w, x, y, parent = g) => {
    const pivot = new THREE.Group();
    pivot.position.set(x, y, 0);
    part(new THREE.BoxGeometry(w, len, w), 0, -len / 2, 0, pivot);
    parent.add(pivot);
    return pivot;
  };
  const armL = limb(1.02, 0.06, -0.25, 0.86, torso);
  const armR = limb(1.02, 0.06, 0.25, 0.86, torso);
  // lange dünne Finger
  for (const arm of [armL, armR]) {
    for (let i = 0; i < 4; i++) {
      const f = part(new THREE.BoxGeometry(0.012, 0.2, 0.012), (i - 1.5) * 0.017, -1.1, 0.01 * i, arm);
      f.rotation.x = 0.1 - i * 0.05;
    }
  }
  const fig = {
    group: g,
    headPivot,
    torso,
    headY: 2.24,                 // Höhe der Kopfmitte (für den Jumpscare)
    legL: limb(1.0, 0.09, -0.09, 1.0),
    legR: limb(1.0, 0.09, 0.09, 1.0),
    armL,
    armR,
    tilt: 0.38,                  // Kopf hängt schief
    twitchT: 2 + Math.random() * 4,
    // swing: -1..1 (Schrittphase), amp: 1 = gehen, 1.7 = rennen
    pose(swing, amp = 1) {
      fig.legL.rotation.x = swing * 0.5 * amp;
      fig.legR.rotation.x = -swing * 0.5 * amp;
      fig.armL.rotation.x = -swing * 0.3 * amp;
      fig.armR.rotation.x = swing * 0.3 * amp;
      g.rotation.x = amp > 1 ? 0.22 : 0;
    },
    // schaut zu einem Punkt (dreht sich um die Hochachse)
    face(x, z) {
      g.rotation.y = Math.atan2(x - g.position.x, z - g.position.z);
    },
    // sich vorbeugen (0 = aufrecht, 1 = tief gebückt, z.B. um in den Schrank zu schauen)
    lean(k) {
      torso.rotation.x = 0.1 + k * 0.62;
      headPivot.rotation.x = 0.12 - k * 0.5;     // Kopf bleibt nach vorne gerichtet
    },
    // im Stehen: Kopf pendelt langsam, zuckt manchmal ruckartig auf die andere Seite.
    // Gibt true zurück, wenn er gerade gezuckt hat (für ein Knack-Geräusch).
    idle(dt, t) {
      let twitched = false;
      fig.twitchT -= dt;
      if (fig.twitchT <= 0) {
        fig.tilt = (fig.tilt > 0 ? -1 : 1) * (0.3 + Math.random() * 0.25);
        fig.twitchT = 1.5 + Math.random() * 4.5;
        twitched = true;
      }
      headPivot.rotation.z = fig.tilt + Math.sin(t * 0.7) * 0.05;
      headPivot.rotation.x = 0.12 - (torso.rotation.x - 0.1) * 0.8 + Math.sin(t * 0.43) * 0.06;
      // Finger/Arme zucken leicht
      fig.armL.rotation.z = -0.05 + Math.sin(t * 1.9) * 0.015;
      fig.armR.rotation.z = 0.05 - Math.sin(t * 2.3) * 0.015;
      return twitched;
    },
  };
  // Gesicht: nur beim Jumpscare. Keine Augen (die sieht man nie), nur ein dunkler, offener Mund.
  const face = new THREE.Group();
  const mouthMat = look.applyTo(new THREE.MeshBasicMaterial({ color: 0x1e0202, fog: false }));
  const mouth = new THREE.Mesh(new THREE.BoxGeometry(0.05, 0.07, 0.01), mouthMat);
  mouth.position.set(0.004, 0.04, 0.108);
  mouth.rotation.z = -0.12;
  face.add(mouth);
  face.visible = false;
  headPivot.add(face);
  fig.mouth = face;
  headPivot.rotation.z = fig.tilt;
  headPivot.rotation.x = 0.12;
  armL.rotation.z = -0.05;
  armR.rotation.z = 0.05;
  return fig;
}
