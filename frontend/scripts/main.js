import { createScene, createFigureController } from './scene.js';
import { createComposers } from './post-processing.js';
import { connectGestureWs } from './gesture-ws.js';
import { createHud } from './hud.js';
import { createDebugOverlay } from './debug-overlay.js';
import { createHandOverlay } from './hand-overlay.js';
import { createWebcamSource } from './camera/webcam-source.js';
import { createHandTracker } from './vision/hand-tracker.js';
import { createGestureInterpreter } from './vision/gesture-interpreter.js';
import { buildMirroredHands } from './vision/mirror.js';
import { createWelcomeOverlay } from './welcome-overlay.js';

const TELEMETRY_REPORT_INTERVAL_MS = 2000;

const stats = {
  zoomEventsReceived: 0,
  rotationEventsReceived: 0,
  accumulatedYaw: 0,
  lastRotationYawDeg: 0,
  strokePointsTotal: 0,
};

const welcome = createWelcomeOverlay();
welcome.setPending();

const videoFromHtml = document.getElementById('camera-feed');
let webcam;
try {
  webcam = await createWebcamSource();
  webcam.video.id = 'camera-feed';
  webcam.video.autoplay = true;
  webcam.video.playsInline = true;
  webcam.video.muted = true;
  if (videoFromHtml && videoFromHtml.parentNode) {
    videoFromHtml.parentNode.replaceChild(webcam.video, videoFromHtml);
  } else {
    document.body.prepend(webcam.video);
  }
  await webcam.ready;
  welcome.setGranted();
} catch (err) {
  welcome.setDenied(err?.name || err?.message || '');
  console.error('webcam unavailable', err);
  throw err;
}

const tracker = await createHandTracker();
const interpreter = createGestureInterpreter();

const overlayCanvas = document.getElementById('overlay-canvas');
const sceneCanvas = document.getElementById('scene-canvas');
const { renderer, scene, camera, figureGroup, planeState } = createScene(sceneCanvas);
const composers = createComposers(renderer, scene, camera);
const figure = createFigureController(figureGroup, planeState);

window.addEventListener('resize', () => {
  renderer.setSize(window.innerWidth, window.innerHeight);
  composers.resize(window.innerWidth, window.innerHeight);
});
const handOverlay = createHandOverlay(overlayCanvas, figure.state);
const hud = createHud();

const debugOverlay = createDebugOverlay({
  getSceneController: () => figure,
  getStats: () => stats,
  getVideoFps: () => webcam.getNativeFps(),
});

const ws = connectGestureWs(figure, {
  onStatus(status) {
    hud.setWsStatus(status);
    debugOverlay.setWsConnected(status === 'connected');
  },
  onEvent(event) {
    debugOverlay.recordWsEvent(event.type);
  },
});

hud.setLeft('idle');
hud.setRight('idle');
hud.setWsStatus('disconnected');

let trackerFrames = 0;
let trackerWindowStart = performance.now();
let trackerFps = 0;

let rendererFrames = 0;
let rendererWindowStart = performance.now();
let rendererFps = 0;

let lastVideoTime = -1;

function updateHudFromEvent(event) {
  switch (event.type) {
    case 'stroke_start':
    case 'stroke_point':
      hud.setLeft('drawing');
      stats.strokePointsTotal += 1;
      break;
    case 'stroke_end':
      hud.setLeft('idle');
      break;
    case 'figure_clear':
      hud.setLeft('idle');
      hud.setRight('idle');
      stats.accumulatedYaw = 0;
      stats.lastRotationYawDeg = 0;
      break;
    case 'rotation_delta':
      hud.setRight('rotating');
      hud.pulseRight();
      handOverlay.recordRotation(event.delta_yaw);
      stats.rotationEventsReceived += 1;
      stats.accumulatedYaw += event.delta_yaw;
      stats.lastRotationYawDeg = (stats.accumulatedYaw * 180) / Math.PI;
      break;
    case 'zoom_delta':
      hud.setRight('zooming');
      hud.pulseRight();
      stats.zoomEventsReceived += 1;
      break;
    default:
      break;
  }
}

async function reportTelemetry(payload) {
  try {
    await fetch('/pipeline/client-telemetry', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
      cache: 'no-store',
    });
  } catch (_) {
    void 0;
  }
}

let lastTelemetryReportMs = performance.now();

function maybeReportTelemetry(now) {
  if (now - lastTelemetryReportMs < TELEMETRY_REPORT_INTERVAL_MS) return;
  lastTelemetryReportMs = now;
  reportTelemetry({
    renderer_fps: rendererFps,
    tracker_fps: trackerFps,
    video_native_fps: webcam.getNativeFps(),
  });
}

function updateTrackerFps(now) {
  trackerFrames += 1;
  const elapsed = now - trackerWindowStart;
  if (elapsed >= 1000) {
    trackerFps = (trackerFrames * 1000) / elapsed;
    trackerFrames = 0;
    trackerWindowStart = now;
  }
}

function updateRendererFps(now) {
  rendererFrames += 1;
  const elapsed = now - rendererWindowStart;
  if (elapsed >= 1000) {
    rendererFps = (rendererFrames * 1000) / elapsed;
    rendererFrames = 0;
    rendererWindowStart = now;
  }
}

let prevTs = performance.now();

function frame() {
  const now = performance.now();
  const dt = Math.min(0.1, (now - prevTs) / 1000);
  prevTs = now;

  if (
    webcam.video.readyState >= 2 &&
    webcam.video.currentTime !== lastVideoTime
  ) {
    lastVideoTime = webcam.video.currentTime;
    try {
      const result = tracker.detect(webcam.video, now);
      const hands = buildMirroredHands(result);
      handOverlay.render(hands);
      const events = interpreter.interpret(hands, now);
      for (const event of events) {
        figure.apply(event);
        ws.send(event);
        updateHudFromEvent(event);
      }
      updateTrackerFps(now);
    } catch (err) {
      console.warn('tracker frame error', err);
    }
  }

  figure.tick(dt);
  composers.render();
  handOverlay.tick();
  hud.tick(figure);
  updateRendererFps(now);
  maybeReportTelemetry(now);
  requestAnimationFrame(frame);
}

requestAnimationFrame(frame);
