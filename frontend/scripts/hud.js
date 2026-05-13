export function createHud() {
  const leftEl = document.getElementById('left-chip');
  const rightEl = document.getElementById('right-chip');
  const fpsEl = document.getElementById('fps');
  const wsEl = document.getElementById('ws-status');

  let frames = 0;
  let last = performance.now();
  let leftState = 'idle';
  let rightState = 'idle';
  let leftIdleSince = performance.now();
  let rightIdleSince = performance.now();

  const RIGHT_IDLE_AFTER_MS = 250;

  function renderLeft(pointCount) {
    if (leftState === 'drawing') {
      leftEl.textContent = `LEFT DRAWING (${pointCount} pts)`;
    } else {
      leftEl.textContent = 'LEFT IDLE';
    }
  }

  function renderRight(yawDeg, scale) {
    if (rightState === 'rotating') {
      rightEl.textContent = `RIGHT ROT ${yawDeg.toFixed(1)}°`;
    } else if (rightState === 'zooming') {
      rightEl.textContent = `RIGHT ZOOM ×${scale.toFixed(2)}`;
    } else {
      rightEl.textContent = 'RIGHT IDLE';
    }
  }

  return {
    setLeft(state) {
      leftState = state;
      if (state === 'idle') leftIdleSince = performance.now();
    },
    setRight(state) {
      rightState = state;
      if (state !== 'idle') rightIdleSince = performance.now();
    },
    setWsStatus(status) {
      wsEl.textContent = `WS ${String(status).toUpperCase()}`;
      wsEl.classList.toggle('dim', status !== 'connected');
    },
    tick(scene) {
      frames += 1;
      const now = performance.now();
      const elapsed = now - last;
      if (elapsed >= 250) {
        const fps = (frames * 1000) / elapsed;
        fpsEl.textContent = `FPS ${fps.toFixed(0)}`;
        frames = 0;
        last = now;
      }
      if (rightState !== 'idle' && now - rightIdleSince > RIGHT_IDLE_AFTER_MS) {
        rightState = 'idle';
      }
      renderLeft(scene.getStrokePointCount());
      renderRight(scene.getYawDegrees(), scene.getScale());
    },
    pulseRight() {
      rightIdleSince = performance.now();
    },
  };
}
