import { isOpenPalm, isPinch } from './vision/gesture-state-machine.js';

const HAND_CONNECTIONS = [
  [0, 1], [1, 2], [2, 3], [3, 4],
  [0, 5], [5, 6], [6, 7], [7, 8],
  [5, 9], [9, 10], [10, 11], [11, 12],
  [9, 13], [13, 14], [14, 15], [15, 16],
  [13, 17], [0, 17], [17, 18], [18, 19], [19, 20],
];

const PALM_RING = [0, 1, 5, 9, 13, 17];
const FINGERTIP_INDICES = new Set([4, 8, 12, 16, 20]);
const INDEX_TIP = 8;
const PALM_BASE = 9;
const LEFT_COLOR = '#00fff0';
const RIGHT_COLOR = '#ff00d4';
const LEFT_THRESHOLD = 0.05;
const RIGHT_THRESHOLD = 0.06;
const STALE_AFTER_MS = 600;
const ROTATION_ARC_RADIUS_PX = 80;
const ZOOM_BAR_HEIGHT_PX = 100;
const ZOOM_BAR_WIDTH_PX = 12;
const ZOOM_BAR_OFFSET_PX = 90;
const ROTATION_VELOCITY_WINDOW = 6;
const ROTATION_DECAY_AFTER_MS = 300;

export function createHandOverlay(canvas, sceneState) {
  const ctx = canvas.getContext('2d');
  let dpr = window.devicePixelRatio || 1;
  let latestHands = [];
  let receivedAtMs = 0;
  const rotationHistory = [];
  let lastRotationAtMs = 0;

  function resize() {
    dpr = window.devicePixelRatio || 1;
    canvas.width = window.innerWidth * dpr;
    canvas.height = window.innerHeight * dpr;
    canvas.style.width = `${window.innerWidth}px`;
    canvas.style.height = `${window.innerHeight}px`;
  }

  resize();
  window.addEventListener('resize', resize);

  function setHands(hands) {
    latestHands = hands || [];
    receivedAtMs = performance.now();
  }

  function render(hands) {
    setHands(hands);
    tick();
  }

  function recordRotation(deltaYaw) {
    rotationHistory.push({ delta: deltaYaw, t: performance.now() });
    while (rotationHistory.length > ROTATION_VELOCITY_WINDOW) {
      rotationHistory.shift();
    }
    lastRotationAtMs = performance.now();
  }

  function currentAngularVelocity() {
    if (rotationHistory.length === 0) return 0;
    const now = performance.now();
    if (now - lastRotationAtMs > ROTATION_DECAY_AFTER_MS) return 0;
    let sum = 0;
    for (const entry of rotationHistory) sum += entry.delta;
    return sum / rotationHistory.length;
  }

  function pickColor(handedness) {
    return handedness === 'left' ? LEFT_COLOR : RIGHT_COLOR;
  }

  function projectX(nx) {
    return nx * canvas.width;
  }

  function projectY(ny) {
    return ny * canvas.height;
  }

  function clear() {
    ctx.clearRect(0, 0, canvas.width, canvas.height);
  }

  function drawPalmFill(hand, color) {
    ctx.save();
    ctx.fillStyle = color;
    ctx.globalAlpha = 0.08;
    ctx.beginPath();
    let started = false;
    for (const idx of PALM_RING) {
      if (idx >= hand.points.length) continue;
      const point = hand.points[idx];
      const x = projectX(point.x);
      const y = projectY(point.y);
      if (!started) {
        ctx.moveTo(x, y);
        started = true;
      } else {
        ctx.lineTo(x, y);
      }
    }
    ctx.closePath();
    ctx.fill();
    ctx.restore();
  }

  function drawHand(hand) {
    const color = pickColor(hand.handedness);
    const alpha = hand.confidence < 0.5 ? 0.4 : 1.0;
    const threshold = hand.handedness === 'left' ? LEFT_THRESHOLD : RIGHT_THRESHOLD;
    const pinchActive = isPinch(hand, threshold);
    const palmActive = isOpenPalm(hand) && !pinchActive;

    ctx.save();
    ctx.globalAlpha = alpha;

    drawPalmFill(hand, color);

    ctx.strokeStyle = color;
    ctx.lineWidth = 1.5 * dpr;
    ctx.beginPath();
    for (const [a, b] of HAND_CONNECTIONS) {
      if (a >= hand.points.length || b >= hand.points.length) continue;
      const pa = hand.points[a];
      const pb = hand.points[b];
      ctx.moveTo(projectX(pa.x), projectY(pa.y));
      ctx.lineTo(projectX(pb.x), projectY(pb.y));
    }
    ctx.stroke();

    for (let i = 0; i < hand.points.length; i += 1) {
      const point = hand.points[i];
      const isTip = FINGERTIP_INDICES.has(i);
      const baseRadius = isTip ? 5 : 3;
      const radius = baseRadius * dpr;
      ctx.fillStyle = color;
      ctx.beginPath();
      ctx.arc(projectX(point.x), projectY(point.y), radius, 0, Math.PI * 2);
      ctx.fill();
    }

    if (hand.handedness === 'left' && pinchActive && hand.points.length > INDEX_TIP) {
      drawIndexHalo(hand.points[INDEX_TIP], color);
    }

    ctx.restore();

    if (hand.handedness === 'right' && hand.points.length > PALM_BASE) {
      drawRightHandIndicators(hand, pinchActive, palmActive);
    }
  }

  function drawIndexHalo(tip, color) {
    const cx = projectX(tip.x);
    const cy = projectY(tip.y);
    const glow = 12 * dpr;
    const gradient = ctx.createRadialGradient(cx, cy, 0, cx, cy, glow);
    gradient.addColorStop(0, color);
    gradient.addColorStop(1, 'rgba(0,0,0,0)');
    ctx.fillStyle = gradient;
    ctx.beginPath();
    ctx.arc(cx, cy, glow, 0, Math.PI * 2);
    ctx.fill();

    ctx.fillStyle = color;
    ctx.beginPath();
    ctx.arc(cx, cy, 8 * dpr, 0, Math.PI * 2);
    ctx.fill();
  }

  function drawRightHandIndicators(hand, pinchActive, palmActive) {
    const center = hand.points[PALM_BASE];
    const cx = projectX(center.x);
    const cy = projectY(center.y);
    const angularVelocity = currentAngularVelocity();

    if (palmActive && Math.abs(angularVelocity) > 0.0005) {
      drawRotationArc(cx, cy, angularVelocity);
    }
    if (pinchActive) {
      const scale = sceneState ? sceneState.currentScale : 1.0;
      drawZoomGauge(cx, cy, scale);
    }
  }

  function drawRotationArc(cx, cy, angularVelocity) {
    const radius = ROTATION_ARC_RADIUS_PX * dpr;
    const magnitude = Math.min(1.0, Math.abs(angularVelocity) * 20);
    ctx.save();
    ctx.strokeStyle = RIGHT_COLOR;
    ctx.globalAlpha = 0.25 + 0.6 * magnitude;
    ctx.lineWidth = 3 * dpr;
    ctx.beginPath();
    const sweep = (Math.PI / 3) * Math.sign(angularVelocity || 1);
    const startAngle = -Math.PI / 2 - sweep / 2;
    ctx.arc(cx, cy, radius, startAngle, startAngle + sweep, sweep < 0);
    ctx.stroke();

    const arrowAngle = startAngle + sweep;
    const ax = cx + Math.cos(arrowAngle) * radius;
    const ay = cy + Math.sin(arrowAngle) * radius;
    ctx.beginPath();
    ctx.arc(ax, ay, 4 * dpr, 0, Math.PI * 2);
    ctx.fillStyle = RIGHT_COLOR;
    ctx.fill();
    ctx.restore();
  }

  function drawZoomGauge(cx, cy, scale) {
    const barH = ZOOM_BAR_HEIGHT_PX * dpr;
    const barW = ZOOM_BAR_WIDTH_PX * dpr;
    const offset = ZOOM_BAR_OFFSET_PX * dpr;
    const x = cx + offset;
    const yTop = cy - barH / 2;

    ctx.save();
    ctx.strokeStyle = RIGHT_COLOR;
    ctx.globalAlpha = 0.55;
    ctx.lineWidth = 1.5 * dpr;
    ctx.strokeRect(x, yTop, barW, barH);

    const logScale = Math.log(Math.max(scale, 1e-3)) / Math.log(8);
    const filledRatio = Math.max(-1, Math.min(1, logScale));
    const half = barH / 2;
    const centerY = yTop + half;
    ctx.fillStyle = RIGHT_COLOR;
    ctx.globalAlpha = 0.7;
    if (filledRatio >= 0) {
      const fillH = filledRatio * half;
      ctx.fillRect(x, centerY - fillH, barW, fillH);
    } else {
      const fillH = -filledRatio * half;
      ctx.fillRect(x, centerY, barW, fillH);
    }

    ctx.globalAlpha = 0.9;
    ctx.fillStyle = RIGHT_COLOR;
    ctx.font = `${10 * dpr}px ui-monospace, monospace`;
    ctx.textAlign = 'left';
    ctx.textBaseline = 'middle';
    ctx.fillText(`x${scale.toFixed(2)}`, x + barW + 6 * dpr, centerY);
    ctx.restore();
  }

  function tick() {
    clear();
    if (latestHands.length === 0) return;
    const age = performance.now() - receivedAtMs;
    if (age > STALE_AFTER_MS) {
      latestHands = [];
      return;
    }
    for (const hand of latestHands) {
      drawHand(hand);
    }
  }

  return { render, setHands, recordRotation, tick };
}
