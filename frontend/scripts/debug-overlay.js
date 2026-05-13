const POLL_INTERVAL_MS = 500;

export function createDebugOverlay({ getSceneController, getStats, getVideoFps }) {
  const overlay = document.getElementById('debug-overlay');
  const trackerFpsEl = document.getElementById('dbg-tracker-fps');
  const rendererFpsEl = document.getElementById('dbg-renderer-fps');
  const videoFpsEl = document.getElementById('dbg-video-fps');
  const wsConnEl = document.getElementById('dbg-ws-conn');
  const wsRateEl = document.getElementById('dbg-ws-rate');
  const wsLastEl = document.getElementById('dbg-ws-last');
  const zoomEventsEl = document.getElementById('dbg-zoom-events');
  const currentScaleEl = document.getElementById('dbg-current-scale');
  const rotEventsEl = document.getElementById('dbg-rot-events');
  const rotYawEl = document.getElementById('dbg-rot-yaw');
  const strokePointsEl = document.getElementById('dbg-stroke-points');
  const strokeLatencyEl = document.getElementById('dbg-stroke-latency');
  const shapesEl = document.getElementById('dbg-shapes');
  const lastShapeEl = document.getElementById('dbg-last-shape');
  const recogMsEl = document.getElementById('dbg-recog-ms');

  let visible = false;
  let pollHandle = null;
  let liveHandle = null;
  let wsConnected = false;
  let wsMessagesInWindow = 0;
  let wsRateLast = performance.now();
  let lastWsType = '-';

  async function pollServer() {
    if (!visible) return;
    try {
      const res = await fetch('/pipeline/status', { cache: 'no-store' });
      if (!res.ok) return;
      const data = await res.json();
      trackerFpsEl.textContent = data.tracker_fps.toFixed(1);
      rendererFpsEl.textContent = data.renderer_fps.toFixed(1);
      videoFpsEl.textContent = data.video_native_fps.toFixed(1);
    } catch (_) {
      void 0;
    }
  }

  function pollClient() {
    if (!visible) return;
    wsConnEl.textContent = wsConnected ? 'true' : 'false';
    const scene = getSceneController();
    if (scene) {
      shapesEl.textContent = String(scene.getShapesRecognized());
      lastShapeEl.textContent = scene.getLastShapeType() ?? '-';
      recogMsEl.textContent = scene.getRecognitionAvgMs().toFixed(1);
      currentScaleEl.textContent = scene.getScale().toFixed(2);
      strokeLatencyEl.textContent = scene.getLastStrokeLatencyMs().toFixed(1);
    }
    const stats = getStats();
    if (stats) {
      zoomEventsEl.textContent = String(stats.zoomEventsReceived);
      rotEventsEl.textContent = String(stats.rotationEventsReceived);
      rotYawEl.textContent = stats.lastRotationYawDeg.toFixed(1);
      strokePointsEl.textContent = String(stats.strokePointsTotal);
    }
    if (typeof getVideoFps === 'function') {
      videoFpsEl.textContent = getVideoFps().toFixed(1);
    }
  }

  function tickWsRate() {
    if (!visible) return;
    const now = performance.now();
    const elapsed = now - wsRateLast;
    if (elapsed >= 1000) {
      const rate = (wsMessagesInWindow * 1000) / elapsed;
      wsRateEl.textContent = rate.toFixed(0);
      wsLastEl.textContent = lastWsType;
      wsMessagesInWindow = 0;
      wsRateLast = now;
    }
  }

  function show() {
    visible = true;
    overlay.classList.add('visible');
    if (pollHandle === null) pollHandle = setInterval(pollServer, POLL_INTERVAL_MS);
    if (liveHandle === null) liveHandle = setInterval(pollClient, 100);
    pollServer();
    pollClient();
  }

  function hide() {
    visible = false;
    overlay.classList.remove('visible');
    if (pollHandle !== null) {
      clearInterval(pollHandle);
      pollHandle = null;
    }
    if (liveHandle !== null) {
      clearInterval(liveHandle);
      liveHandle = null;
    }
  }

  function toggle() {
    if (visible) hide();
    else show();
  }

  window.addEventListener('keydown', (event) => {
    if (event.key === 'F1') {
      event.preventDefault();
      toggle();
    }
  });

  setInterval(tickWsRate, 250);

  return {
    recordWsEvent(type) {
      wsMessagesInWindow += 1;
      lastWsType = type ?? '-';
    },
    setWsConnected(value) {
      wsConnected = !!value;
    },
    isVisible() {
      return visible;
    },
  };
}
