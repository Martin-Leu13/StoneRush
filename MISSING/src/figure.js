// Der schwarze Mann (Körper). Wird von der Silhouette auf der Straße und vom
// Mann in der Garage benutzt.
import * as THREE from 'three';

export function makeFigure(look) {
  // ohne Nebel: bleibt auch in der Ferne tiefschwarz
  const mat = look.applyTo(new THREE.MeshBasicMaterial({ color: 0x000000, fog: false }));
  const g = new THREE.Group();
  g.rotation.order = 'YXZ';   // erst drehen, dann nach vorne lehnen (beim Rennen)
  const part = (geo, x, y, z) => {
    const m = new THREE.Mesh(geo, mat);
    m.position.set(x, y, z);
    return m;
  };
  // Rumpf, Kopf, Hals
  g.add(part(new THREE.CylinderGeometry(0.24, 0.17, 0.85, 6), 0, 1.3, 0));
  g.add(part(new THREE.SphereGeometry(0.13, 6, 5), 0, 1.86, 0));
  g.add(part(new THREE.CylinderGeometry(0.05, 0.06, 0.12, 5), 0, 1.74, 0));
  // Beine und Arme hängen an Gelenken, damit sie schwingen können
  const limb = (len, w, x, y) => {
    const pivot = new THREE.Group();
    pivot.position.set(x, y, 0);
    pivot.add(part(new THREE.BoxGeometry(w, len, w), 0, -len / 2, 0));
    g.add(pivot);
    return pivot;
  };
  const fig = {
    group: g,
    legL: limb(0.9, 0.12, -0.1, 0.9),
    legR: limb(0.9, 0.12, 0.1, 0.9),
    armL: limb(0.78, 0.08, -0.29, 1.68),
    armR: limb(0.78, 0.08, 0.29, 1.68),
    // swing: -1..1 (Schrittphase), amp: 1 = gehen, 1.7 = rennen
    pose(swing, amp = 1) {
      fig.legL.rotation.x = swing * 0.5 * amp;
      fig.legR.rotation.x = -swing * 0.5 * amp;
      fig.armL.rotation.x = -swing * 0.35 * amp;
      fig.armR.rotation.x = swing * 0.35 * amp;
      g.rotation.x = amp > 1 ? 0.22 : 0;
    },
    // schaut zu einem Punkt (dreht sich um die Hochachse)
    face(x, z) {
      g.rotation.y = Math.atan2(x - g.position.x, z - g.position.z);
    },
  };
  // Gesicht: nur beim Jumpscare. Keine Augen (die sieht man nie), nur ein dunkler, offener Mund.
  const face = new THREE.Group();
  // schiefer, offener Mund
  const mouthMat = look.applyTo(new THREE.MeshBasicMaterial({ color: 0x1e0202, fog: false }));
  const mouth = new THREE.Mesh(new THREE.BoxGeometry(0.06, 0.05, 0.01), mouthMat);
  mouth.position.set(0.006, 1.805, 0.118);
  mouth.rotation.z = -0.12;
  face.add(mouth);
  face.visible = false;
  g.add(face);
  fig.mouth = face;
  fig.armL.rotation.z = -0.06;
  fig.armR.rotation.z = 0.06;
  return fig;
}
