import {
  LeftHandFsm,
  RightHandFsm,
  isFist,
  isOpenPalm,
  isPinch,
} from './gesture-state-machine.js';

const LANDMARKS_EMIT_HZ = 60;
const LANDMARKS_PERIOD_MS = 1000 / LANDMARKS_EMIT_HZ;
const LEFT_THRESHOLD = 0.05;
const RIGHT_THRESHOLD = 0.06;

function clamp01(value) {
  if (value < 0) return 0;
  if (value > 1) return 1;
  return value;
}

export function createGestureInterpreter() {
  const figureId = crypto.randomUUID();
  const left = new LeftHandFsm({
    pinchThreshold: LEFT_THRESHOLD,
    strokeSampleHz: 60,
    figureClearHoldMs: 600,
  });
  const right = new RightHandFsm({
    pinchThreshold: RIGHT_THRESHOLD,
    rotationGain: 4.0,
    zoomGain: 1.8,
  });
  let lastLandmarksMs = -1;

  function buildLandmarksEvent(hands, timestampMs) {
    if (hands.length === 0) return null;
    if (
      lastLandmarksMs >= 0 &&
      timestampMs - lastLandmarksMs < LANDMARKS_PERIOD_MS
    ) {
      return null;
    }
    lastLandmarksMs = timestampMs;
    const payloads = [];
    for (const hand of hands) {
      if (!hand.points || hand.points.length === 0) continue;
      const threshold = hand.handedness === 'left' ? LEFT_THRESHOLD : RIGHT_THRESHOLD;
      payloads.push({
        handedness: hand.handedness,
        confidence: hand.confidence,
        points: hand.points.map((p) => ({ x: clamp01(p.x), y: clamp01(p.y) })),
        pinch_active: isPinch(hand, threshold),
        is_fist: isFist(hand),
        is_open_palm: isOpenPalm(hand),
      });
    }
    if (payloads.length === 0) return null;
    return {
      type: 'hand_landmarks',
      timestamp_ms: timestampMs,
      hands: payloads,
    };
  }

  return {
    figureId,
    interpret(hands, timestampMs) {
      const events = [];
      const leftHand = hands.find((h) => h.handedness === 'left') || null;
      const rightHand = hands.find((h) => h.handedness === 'right') || null;
      events.push(...left.update(leftHand, timestampMs, figureId));
      events.push(...right.update(rightHand, timestampMs, figureId));
      const landmarks = buildLandmarksEvent(hands, timestampMs);
      if (landmarks) events.push(landmarks);
      return events;
    },
  };
}
