import * as THREE from 'three';
import { BLOOM_LAYER } from './post-processing.js';

const CAMERA_FOV = 50;
const PLANE_Z = -2.6;
const TUBE_RADIUS = 0.012;
const TUBE_RADIAL_SEGMENTS = 8;
const REBUILD_EVERY = 1;
const STROKE_COLOR = 0x00fff0;
const EMISSIVE_INTENSITY = 0.8;
const PRIMITIVE_LINE_WIDTH = 2;
const SCALE_LERP = 0.25;
const SCALE_MIN = 0.1;
const SCALE_MAX = 8.0;

function computePlaneSize(aspect) {
  const fovRad = (CAMERA_FOV * Math.PI) / 180;
  const vert = 2 * Math.abs(PLANE_Z) * Math.tan(fovRad / 2);
  const horz = vert * aspect;
  return { width: horz, height: vert };
}

function enableBloom(object) {
  object.layers.enable(BLOOM_LAYER);
  if (object.children && object.children.length > 0) {
    for (const child of object.children) {
      enableBloom(child);
    }
  }
}

export function createScene(canvas) {
  const renderer = new THREE.WebGLRenderer({
    canvas,
    alpha: true,
    antialias: true,
    premultipliedAlpha: false,
  });
  renderer.setPixelRatio(window.devicePixelRatio);
  renderer.setSize(window.innerWidth, window.innerHeight);
  renderer.setClearColor(0x000000, 0);
  renderer.setClearAlpha(0);
  renderer.autoClear = true;
  renderer.autoClearColor = true;
  renderer.autoClearAlpha = true;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.05;

  const scene = new THREE.Scene();
  scene.background = null;
  const aspect = window.innerWidth / window.innerHeight;
  const camera = new THREE.PerspectiveCamera(CAMERA_FOV, aspect, 0.1, 100);
  camera.position.set(0, 0, 0);
  camera.lookAt(0, 0, -1);
  camera.layers.enable(BLOOM_LAYER);

  const figureGroup = new THREE.Group();
  scene.add(figureGroup);

  const planeState = computePlaneSize(aspect);

  window.addEventListener('resize', () => {
    const nextAspect = window.innerWidth / window.innerHeight;
    camera.aspect = nextAspect;
    camera.updateProjectionMatrix();
    renderer.setSize(window.innerWidth, window.innerHeight);
    const next = computePlaneSize(nextAspect);
    planeState.width = next.width;
    planeState.height = next.height;
  });

  return { renderer, scene, camera, figureGroup, planeState };
}

function projectPoint(x, y, planeState) {
  const sx = (x - 0.5) * planeState.width;
  const sy = -(y - 0.5) * planeState.height;
  return new THREE.Vector3(sx, sy, PLANE_Z);
}

function strokeMaterial() {
  return new THREE.MeshStandardMaterial({
    color: STROKE_COLOR,
    emissive: STROKE_COLOR,
    emissiveIntensity: EMISSIVE_INTENSITY,
    metalness: 0.0,
    roughness: 0.5,
    transparent: true,
    opacity: 0.95,
  });
}

function primitiveMaterial() {
  return new THREE.LineBasicMaterial({
    color: STROKE_COLOR,
    transparent: true,
    opacity: 0.95,
    linewidth: PRIMITIVE_LINE_WIDTH,
  });
}

function createStrokeRecord(strokeId) {
  return { id: strokeId, points: [], mesh: null, lastBuiltCount: 0 };
}

function rebuildStrokeMesh(record, group) {
  if (record.points.length < 2) return;
  const curve = new THREE.CatmullRomCurve3(record.points, false, 'catmullrom', 0.5);
  const segments = Math.max(record.points.length * 6, 12);
  const geometry = new THREE.TubeGeometry(
    curve,
    segments,
    TUBE_RADIUS,
    TUBE_RADIAL_SEGMENTS,
    false,
  );
  if (record.mesh) {
    group.remove(record.mesh);
    record.mesh.geometry.dispose();
    record.mesh.material.dispose();
  }
  const mesh = new THREE.Mesh(geometry, strokeMaterial());
  enableBloom(mesh);
  group.add(mesh);
  record.mesh = mesh;
  record.lastBuiltCount = record.points.length;
}

function disposeMesh(group, mesh) {
  if (!mesh) return;
  group.remove(mesh);
  if (mesh.geometry) mesh.geometry.dispose();
  if (mesh.material) mesh.material.dispose();
}

function makePolylineMesh(vertices, closed) {
  const geometry = new THREE.BufferGeometry().setFromPoints(vertices);
  const material = primitiveMaterial();
  const obj = closed
    ? new THREE.LineLoop(geometry, material)
    : new THREE.Line(geometry, material);
  enableBloom(obj);
  return obj;
}

function makeArrowTipMesh(start, end) {
  const direction = end.clone().sub(start);
  const len = direction.length();
  if (len < 1e-6) return null;
  direction.normalize();
  const tipSize = Math.min(0.08, len * 0.18);
  const perp = new THREE.Vector3(-direction.y, direction.x, 0).multiplyScalar(
    tipSize * 0.4,
  );
  const base = end.clone().sub(direction.clone().multiplyScalar(tipSize));
  const wing1 = base.clone().add(perp);
  const wing2 = base.clone().sub(perp);
  return makePolylineMesh([wing1, end.clone(), wing2], false);
}

function createPrimitiveMesh(primitive, planeState) {
  if (primitive.type === 'line') {
    return makePolylineMesh(
      [
        projectPoint(primitive.start.x, primitive.start.y, planeState),
        projectPoint(primitive.end.x, primitive.end.y, planeState),
      ],
      false,
    );
  }
  if (primitive.type === 'arrow') {
    const group = new THREE.Group();
    const start = projectPoint(primitive.start.x, primitive.start.y, planeState);
    const end = projectPoint(primitive.end.x, primitive.end.y, planeState);
    group.add(makePolylineMesh([start, end], false));
    const tip = makeArrowTipMesh(start, end);
    if (tip !== null) group.add(tip);
    enableBloom(group);
    return group;
  }
  if (primitive.type === 'circle') {
    const center = projectPoint(primitive.center.x, primitive.center.y, planeState);
    const radiusWorld = primitive.radius * planeState.width;
    const segments = 64;
    const vertices = [];
    for (let i = 0; i < segments; i += 1) {
      const t = (i / segments) * Math.PI * 2;
      vertices.push(
        new THREE.Vector3(
          center.x + Math.cos(t) * radiusWorld,
          center.y + Math.sin(t) * radiusWorld,
          PLANE_Z,
        ),
      );
    }
    return makePolylineMesh(vertices, true);
  }
  if (primitive.type === 'triangle') {
    return makePolylineMesh(
      [
        projectPoint(primitive.v0.x, primitive.v0.y, planeState),
        projectPoint(primitive.v1.x, primitive.v1.y, planeState),
        projectPoint(primitive.v2.x, primitive.v2.y, planeState),
      ],
      true,
    );
  }
  if (primitive.type === 'rectangle') {
    const tl = projectPoint(primitive.top_left.x, primitive.top_left.y, planeState);
    const br = projectPoint(primitive.bottom_right.x, primitive.bottom_right.y, planeState);
    return makePolylineMesh(
      [
        tl,
        new THREE.Vector3(br.x, tl.y, PLANE_Z),
        br,
        new THREE.Vector3(tl.x, br.y, PLANE_Z),
      ],
      true,
    );
  }
  if (primitive.type === 'square') {
    const center = projectPoint(primitive.center.x, primitive.center.y, planeState);
    const half = (primitive.side * planeState.width) / 2;
    return makePolylineMesh(
      [
        new THREE.Vector3(center.x - half, center.y - half, PLANE_Z),
        new THREE.Vector3(center.x + half, center.y - half, PLANE_Z),
        new THREE.Vector3(center.x + half, center.y + half, PLANE_Z),
        new THREE.Vector3(center.x - half, center.y + half, PLANE_Z),
      ],
      true,
    );
  }
  return null;
}

export function createFigureController(figureGroup, planeState) {
  const strokes = new Map();
  const primitives = new Map();
  const state = { currentScale: 1.0, targetScale: 1.0 };
  let pointCount = 0;
  let yaw = 0;
  let targetYaw = 0;
  let shapesRecognized = 0;
  let lastShapeType = null;
  const recentRecognitionMs = [];
  const strokeEndTimes = new Map();
  let lastStrokeLatencyMs = 0;

  function handleStrokeStart(strokeId, point) {
    const record = createStrokeRecord(strokeId);
    record.points.push(projectPoint(point.x, point.y, planeState));
    strokes.set(strokeId, record);
    pointCount += 1;
  }

  function handleStrokePoint(strokeId, point) {
    let record = strokes.get(strokeId);
    if (!record) {
      record = createStrokeRecord(strokeId);
      strokes.set(strokeId, record);
    }
    record.points.push(projectPoint(point.x, point.y, planeState));
    pointCount += 1;
    if (record.points.length - record.lastBuiltCount >= REBUILD_EVERY) {
      rebuildStrokeMesh(record, figureGroup);
    }
  }

  function handleStrokeEnd(strokeId) {
    const record = strokes.get(strokeId);
    if (record) rebuildStrokeMesh(record, figureGroup);
    strokeEndTimes.set(strokeId, performance.now());
  }

  function handleShapeRecognized(replacedStrokeId, primitive) {
    const record = strokes.get(replacedStrokeId);
    if (record) {
      disposeMesh(figureGroup, record.mesh);
      strokes.delete(replacedStrokeId);
    }
    const mesh = createPrimitiveMesh(primitive, planeState);
    if (mesh) {
      enableBloom(mesh);
      figureGroup.add(mesh);
      primitives.set(primitive.id, mesh);
    }
    shapesRecognized += 1;
    lastShapeType = primitive.type;
    const endedAt = strokeEndTimes.get(replacedStrokeId);
    strokeEndTimes.delete(replacedStrokeId);
    if (typeof endedAt === 'number') {
      const elapsed = performance.now() - endedAt;
      recentRecognitionMs.push(elapsed);
      while (recentRecognitionMs.length > 20) recentRecognitionMs.shift();
    }
  }

  function handleFigureClear() {
    strokes.forEach((record) => disposeMesh(figureGroup, record.mesh));
    strokes.clear();
    primitives.forEach((mesh) => disposeMesh(figureGroup, mesh));
    primitives.clear();
    strokeEndTimes.clear();
    pointCount = 0;
    yaw = 0;
    targetYaw = 0;
    state.targetScale = 1.0;
    state.currentScale = 1.0;
    figureGroup.rotation.y = 0;
    figureGroup.scale.set(1, 1, 1);
  }

  function applyRotationDelta(delta) {
    targetYaw += delta;
  }

  function applyTargetScale(scale) {
    state.targetScale = Math.max(SCALE_MIN, Math.min(SCALE_MAX, scale));
  }

  function apply(event) {
    const t0 = performance.now();
    switch (event.type) {
      case 'stroke_start':
        handleStrokeStart(event.stroke_id, event.point);
        lastStrokeLatencyMs = performance.now() - t0;
        break;
      case 'stroke_point':
        handleStrokePoint(event.stroke_id, event.point);
        lastStrokeLatencyMs = performance.now() - t0;
        break;
      case 'stroke_end':
        handleStrokeEnd(event.stroke_id);
        break;
      case 'figure_clear':
        handleFigureClear();
        break;
      case 'rotation_delta':
        applyRotationDelta(event.delta_yaw);
        break;
      case 'zoom_delta':
        applyTargetScale(event.target_scale);
        break;
      case 'shape_recognized':
        handleShapeRecognized(event.replaced_stroke_id, event.primitive);
        break;
      default:
        break;
    }
  }

  function tick(dt) {
    const yawLerp = Math.min(1.0, dt * 14.0);
    yaw += (targetYaw - yaw) * yawLerp;
    state.currentScale += (state.targetScale - state.currentScale) * SCALE_LERP;
    figureGroup.rotation.y = yaw;
    figureGroup.scale.setScalar(state.currentScale);
  }

  return {
    apply,
    handleStrokeStart,
    handleStrokePoint,
    handleStrokeEnd,
    handleShapeRecognized,
    handleFigureClear,
    applyRotationDelta,
    applyTargetScale,
    tick,
    state,
    getStrokePointCount: () => pointCount,
    getYawDegrees: () => (yaw * 180) / Math.PI,
    getScale: () => state.currentScale,
    getTargetScale: () => state.targetScale,
    getShapesRecognized: () => shapesRecognized,
    getLastShapeType: () => lastShapeType,
    getRecognitionAvgMs: () => {
      if (recentRecognitionMs.length === 0) return 0;
      const sum = recentRecognitionMs.reduce((a, b) => a + b, 0);
      return sum / recentRecognitionMs.length;
    },
    getLastStrokeLatencyMs: () => lastStrokeLatencyMs,
  };
}
