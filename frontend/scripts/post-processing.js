import * as THREE from 'three';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { ShaderPass } from 'three/addons/postprocessing/ShaderPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';

export const BLOOM_LAYER = 1;

const DARK_MATERIAL = new THREE.MeshBasicMaterial({
  color: 0x000000,
  transparent: true,
  opacity: 0,
});

const COMBINE_FRAGMENT = `
  uniform sampler2D baseTexture;
  uniform sampler2D bloomTexture;
  varying vec2 vUv;
  void main() {
    vec4 base = texture2D(baseTexture, vUv);
    vec4 bloom = texture2D(bloomTexture, vUv);
    gl_FragColor = vec4(base.rgb + bloom.rgb, base.a);
  }
`;

const COMBINE_VERTEX = `
  varying vec2 vUv;
  void main() {
    vUv = uv;
    gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
  }
`;

export function createComposers(renderer, scene, camera) {
  const w = window.innerWidth;
  const h = window.innerHeight;

  const bloomTarget = new THREE.WebGLRenderTarget(w, h, {
    format: THREE.RGBAFormat,
    type: THREE.HalfFloatType,
    stencilBuffer: false,
  });

  const bloomComposer = new EffectComposer(renderer, bloomTarget);
  bloomComposer.renderToScreen = false;
  bloomComposer.addPass(new RenderPass(scene, camera));
  bloomComposer.addPass(
    new UnrealBloomPass(new THREE.Vector2(w, h), 0.7, 0.5, 0.85),
  );

  const finalTarget = new THREE.WebGLRenderTarget(w, h, {
    format: THREE.RGBAFormat,
    type: THREE.UnsignedByteType,
    stencilBuffer: false,
  });

  const finalComposer = new EffectComposer(renderer, finalTarget);
  finalComposer.addPass(new RenderPass(scene, camera));

  const combinePass = new ShaderPass(
    new THREE.ShaderMaterial({
      uniforms: {
        baseTexture: { value: null },
        bloomTexture: { value: bloomComposer.renderTarget2.texture },
      },
      vertexShader: COMBINE_VERTEX,
      fragmentShader: COMBINE_FRAGMENT,
      transparent: true,
    }),
    'baseTexture',
  );
  combinePass.needsSwap = true;
  finalComposer.addPass(combinePass);
  finalComposer.addPass(new OutputPass());
  finalComposer.renderToScreen = true;

  const materialsCache = new Map();
  const bloomLayerObj = new THREE.Layers();
  bloomLayerObj.set(BLOOM_LAYER);

  function maskNonBloomed(obj) {
    if (obj.isMesh && !bloomLayerObj.test(obj.layers)) {
      materialsCache.set(obj.uuid, obj.material);
      obj.material = DARK_MATERIAL;
    }
  }

  function restoreMaterial(obj) {
    const cached = materialsCache.get(obj.uuid);
    if (cached !== undefined) {
      obj.material = cached;
      materialsCache.delete(obj.uuid);
    }
  }

  function render() {
    scene.traverse(maskNonBloomed);
    bloomComposer.render();
    scene.traverse(restoreMaterial);
    finalComposer.render();
  }

  function resize(width, height) {
    bloomComposer.setSize(width, height);
    finalComposer.setSize(width, height);
  }

  return { render, resize, bloomComposer, finalComposer };
}
