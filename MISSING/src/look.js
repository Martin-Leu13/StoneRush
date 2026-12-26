// Der "Low Quality"-Look: wie eine alte Konsole auf einem alten Fernseher.
//  - Das Bild wird in kleiner Auflösung (240 Zeilen) gerendert und grob hochskaliert.
//  - Ecken von Objekten rasten auf ein grobes Pixelraster ein -> alles wackelt leicht.
//  - Wenige Farben mit Dithering, dazu Rauschen und dunkle Ränder.
//  - Düster: Schatten werden tiefer, Farben blasser und kalt, die Ränder sehr dunkel.
//    Helles (Taschenlampe, Laternen) bleibt hell -> starker Kontrast.
import * as THREE from 'three';

const LINES = 240;          // Höhe des kleinen Bildes in Pixeln
const SNAP = 0.35;          // wie stark die Ecken wackeln (kleiner = mehr Wackeln)
const COLOR_LEVELS = 31.0;  // Farbstufen pro Kanal (PS1: 32)

const postVertex = /* glsl */`
  varying vec2 vUv;
  void main() {
    vUv = uv;
    gl_Position = vec4(position.xy, 0.0, 1.0);
  }
`;

const postFragment = /* glsl */`
  uniform sampler2D tScene;
  uniform vec2 uRes;
  uniform float uTime;
  uniform float uGrain;
  varying vec2 vUv;

  const float BAYER[16] = float[16](
     0.0,  8.0,  2.0, 10.0,
    12.0,  4.0, 14.0,  6.0,
     3.0, 11.0,  1.0,  9.0,
    15.0,  7.0, 13.0,  5.0);

  vec3 toSRGB(vec3 c) {
    c = clamp(c, 0.0, 1.0);
    return mix(c * 12.92, 1.055 * pow(c, vec3(1.0 / 2.4)) - 0.055, step(0.0031308, c));
  }

  float hash(vec2 p) {
    return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453);
  }

  void main() {
    vec2 px = floor(vUv * uRes);
    vec3 c = toSRGB(texture2D(tScene, (px + 0.5) / uRes).rgb);

    // Filmkorn, jedes Bild anders. Der Bildzähler fängt alle 25 Sekunden von vorn an,
    // sonst wird das Rauschen mit der Zeit immer schwächer und verschwindet ganz
    // (große Zahlen rechnet die Grafikkarte ungenau).
    float frame = 120.0 + mod(floor(uTime * 24.0), 600.0);
    float n = hash(px + frame * vec2(17.0, 31.0));
    c += (n - 0.5) * uGrain;

    // düster: Farben blasser und etwas kalt, Schatten tiefer (Helles bleibt hell)
    float lum = dot(c, vec3(0.299, 0.587, 0.114));
    c = mix(vec3(lum), c, 0.8) * vec3(0.93, 0.97, 1.0);
    c = pow(max(c, vec3(0.0)), vec3(1.15));   // nie unter 0 (sonst bunte Fehlpixel)

    // dunkle Ränder
    vec2 q = vUv - 0.5;
    c *= clamp(1.0 - dot(q, q) * 1.6, 0.0, 1.0);

    // wenige Farben + Dithering
    int i = int(mod(px.x, 4.0)) + int(mod(px.y, 4.0)) * 4;
    float d = BAYER[i] / 16.0 - 0.5;
    c = floor(c * COLOR_LEVELS + 0.5 + d) / COLOR_LEVELS;

    gl_FragColor = vec4(clamp(c, 0.0, 1.0), 1.0);
  }
`;

export function createLook(renderer) {
  const snapGrid = { value: new THREE.Vector2(1, 1) };

  const target = new THREE.WebGLRenderTarget(1, 1, {
    minFilter: THREE.NearestFilter,
    magFilter: THREE.NearestFilter,
    depthBuffer: true,
  });

  const post = new THREE.ShaderMaterial({
    uniforms: {
      tScene: { value: target.texture },
      uRes: { value: new THREE.Vector2(1, 1) },
      uTime: { value: 0 },
      uGrain: { value: 0.045 },
    },
    defines: { COLOR_LEVELS: COLOR_LEVELS.toFixed(1) },
    vertexShader: postVertex,
    fragmentShader: postFragment,
    depthTest: false,
    depthWrite: false,
  });
  const postScene = new THREE.Scene();
  postScene.add(new THREE.Mesh(new THREE.PlaneGeometry(2, 2), post));
  const postCamera = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);

  return {
    // Gibt einem Material den Wackel-Effekt.
    applyTo(material) {
      material.onBeforeCompile = (shader) => {
        shader.uniforms.uSnap = snapGrid;
        shader.vertexShader = 'uniform vec2 uSnap;\n' + shader.vertexShader.replace(
          '#include <project_vertex>',
          `#include <project_vertex>
          if (gl_Position.w > 0.0) {
            vec2 ndc = gl_Position.xy / gl_Position.w;
            ndc = floor(ndc * uSnap + 0.5) / uSnap;
            gl_Position.xy = ndc * gl_Position.w;
          }`
        );
      };
      material.customProgramCacheKey = () => 'ps1-snap';
      return material;
    },

    resize(width, height) {
      const h = LINES;
      const w = Math.max(1, Math.round(LINES * width / height));
      target.setSize(w, h);
      post.uniforms.uRes.value.set(w, h);
      snapGrid.value.set(w * SNAP, h * SNAP);
      renderer.setSize(width, height);
    },

    render(scene, camera, time) {
      renderer.setRenderTarget(target);
      renderer.render(scene, camera);
      renderer.setRenderTarget(null);
      post.uniforms.uTime.value = time;
      renderer.render(postScene, postCamera);
    },
  };
}
