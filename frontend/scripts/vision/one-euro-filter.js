export class OneEuroFilter {
  constructor(minCutoff = 2.5, beta = 0.02, dCutoff = 1.0) {
    this._minCutoff = minCutoff;
    this._beta = beta;
    this._dCutoff = dCutoff;
    this._xPrev = null;
    this._dxPrev = 0.0;
    this._tPrev = null;
  }

  static _alpha(cutoff, dt) {
    const tau = 1.0 / (2.0 * Math.PI * cutoff);
    return 1.0 / (1.0 + tau / dt);
  }

  filter(x, t) {
    if (this._tPrev === null || this._xPrev === null) {
      this._tPrev = t;
      this._xPrev = x;
      return x;
    }
    let dt = t - this._tPrev;
    if (dt <= 0.0) dt = 1e-6;
    const dx = (x - this._xPrev) / dt;
    const aD = OneEuroFilter._alpha(this._dCutoff, dt);
    const dxHat = aD * dx + (1.0 - aD) * this._dxPrev;
    const cutoff = this._minCutoff + this._beta * Math.abs(dxHat);
    const a = OneEuroFilter._alpha(cutoff, dt);
    const xHat = a * x + (1.0 - a) * this._xPrev;
    this._xPrev = xHat;
    this._dxPrev = dxHat;
    this._tPrev = t;
    return xHat;
  }
}
