import { OneEuroFilter } from './one-euro-filter.js';

export const INDEX_TIP = 8;
export const THUMB_TIP = 4;
export const WRIST = 0;
export const PALM_BASE = 9;
export const FINGER_TIPS = [8, 12, 16, 20];

export function pinchDistance(hand) {
  const t = hand.points[THUMB_TIP];
  const i = hand.points[INDEX_TIP];
  return Math.hypot(t.x - i.x, t.y - i.y);
}

export function isPinch(hand, threshold) {
  return pinchDistance(hand) < threshold;
}

export function isOpenPalm(hand) {
  const wrist = hand.points[WRIST];
  for (const idx of FINGER_TIPS) {
    const tip = hand.points[idx];
    if (Math.hypot(tip.x - wrist.x, tip.y - wrist.y) < 0.20) return false;
  }
  return true;
}

export function isFist(hand) {
  const wrist = hand.points[WRIST];
  for (const idx of FINGER_TIPS) {
    const tip = hand.points[idx];
    if (Math.hypot(tip.x - wrist.x, tip.y - wrist.y) > 0.18) return false;
  }
  return true;
}

function clamp01(value) {
  if (value < 0) return 0;
  if (value > 1) return 1;
  return value;
}

export class LeftHandFsm {
  constructor({
    pinchThreshold = 0.05,
    strokeSampleHz = 60,
    figureClearHoldMs = 600,
  } = {}) {
    this._pinchThreshold = pinchThreshold;
    this._samplePeriodMs = 1000 / Math.max(strokeSampleHz, 1);
    this._clearHoldMs = figureClearHoldMs;
    this._isPinching = false;
    this._currentStrokeId = null;
    this._lastEmitMs = 0;
    this._openPalmSinceMs = null;
    this._clearEmittedForSession = false;
    this._filterX = new OneEuroFilter(2.5, 0.02, 1.0);
    this._filterY = new OneEuroFilter(2.5, 0.02, 1.0);
  }

  update(hand, timestampMs, figureId) {
    const events = [];
    if (!hand) {
      if (this._isPinching && this._currentStrokeId !== null) {
        events.push({
          type: 'stroke_end',
          timestamp_ms: timestampMs,
          figure_id: figureId,
          stroke_id: this._currentStrokeId,
        });
      }
      this._isPinching = false;
      this._currentStrokeId = null;
      this._openPalmSinceMs = null;
      this._clearEmittedForSession = false;
      return events;
    }

    const index = hand.points[INDEX_TIP];
    const tSec = timestampMs / 1000;
    const fx = clamp01(this._filterX.filter(index.x, tSec));
    const fy = clamp01(this._filterY.filter(index.y, tSec));
    const point = { x: fx, y: fy };

    const pinchNow = isPinch(hand, this._pinchThreshold);
    const palmNow = isOpenPalm(hand) && !pinchNow;

    if (pinchNow && !this._isPinching) {
      this._currentStrokeId = crypto.randomUUID();
      this._isPinching = true;
      this._lastEmitMs = timestampMs;
      events.push({
        type: 'stroke_start',
        timestamp_ms: timestampMs,
        figure_id: figureId,
        stroke_id: this._currentStrokeId,
        point,
      });
    } else if (pinchNow && this._isPinching) {
      if (timestampMs - this._lastEmitMs >= this._samplePeriodMs) {
        events.push({
          type: 'stroke_point',
          timestamp_ms: timestampMs,
          figure_id: figureId,
          stroke_id: this._currentStrokeId,
          point,
        });
        this._lastEmitMs = timestampMs;
      }
    } else if (!pinchNow && this._isPinching) {
      events.push({
        type: 'stroke_end',
        timestamp_ms: timestampMs,
        figure_id: figureId,
        stroke_id: this._currentStrokeId,
      });
      this._isPinching = false;
      this._currentStrokeId = null;
    }

    if (palmNow) {
      if (this._openPalmSinceMs === null) {
        this._openPalmSinceMs = timestampMs;
        this._clearEmittedForSession = false;
      }
      const heldMs = timestampMs - this._openPalmSinceMs;
      if (!this._clearEmittedForSession && heldMs >= this._clearHoldMs) {
        events.push({
          type: 'figure_clear',
          timestamp_ms: timestampMs,
          figure_id: figureId,
        });
        this._clearEmittedForSession = true;
      }
    } else {
      this._openPalmSinceMs = null;
      this._clearEmittedForSession = false;
    }

    return events;
  }
}

export class RightHandFsm {
  constructor({
    pinchThreshold = 0.06,
    rotationGain = 4.0,
    zoomGain = 1.8,
  } = {}) {
    this._pinchThreshold = pinchThreshold;
    this._rotationGain = rotationGain;
    this._zoomGain = zoomGain;
    this._isPinching = false;
    this._baselinePinchDistance = 0.0;
    this._baselineScale = 1.0;
    this._currentScale = 1.0;
    this._prevFilteredX = null;
    this._filterX = new OneEuroFilter(0.5, 0.004, 1.0);
  }

  update(hand, timestampMs, figureId) {
    const events = [];
    if (!hand) {
      if (this._isPinching) this._baselineScale = this._currentScale;
      this._isPinching = false;
      this._prevFilteredX = null;
      return events;
    }

    const pinchNow = isPinch(hand, this._pinchThreshold);
    const palmNow = isOpenPalm(hand) && !pinchNow;

    if (pinchNow) {
      const d = pinchDistance(hand);
      if (!this._isPinching) {
        this._baselinePinchDistance = Math.max(d, 1e-6);
        this._baselineScale = this._currentScale;
        this._isPinching = true;
      }
      const ratio = d / Math.max(this._baselinePinchDistance, 1e-6);
      let target = this._baselineScale * Math.pow(ratio, this._zoomGain);
      target = Math.max(0.1, Math.min(8.0, target));
      this._currentScale = target;
      events.push({
        type: 'zoom_delta',
        timestamp_ms: timestampMs,
        figure_id: figureId,
        target_scale: target,
      });
      this._prevFilteredX = null;
    } else if (palmNow) {
      if (this._isPinching) {
        this._baselineScale = this._currentScale;
        this._isPinching = false;
      }
      const centerX = hand.points[PALM_BASE].x;
      const tSec = timestampMs / 1000;
      const filtered = this._filterX.filter(centerX, tSec);
      if (this._prevFilteredX !== null) {
        const delta = (filtered - this._prevFilteredX) * this._rotationGain;
        events.push({
          type: 'rotation_delta',
          timestamp_ms: timestampMs,
          figure_id: figureId,
          delta_yaw: delta,
        });
      }
      this._prevFilteredX = filtered;
    } else {
      if (this._isPinching) {
        this._baselineScale = this._currentScale;
        this._isPinching = false;
      }
      this._prevFilteredX = null;
    }

    return events;
  }

  get currentScale() {
    return this._currentScale;
  }
}
