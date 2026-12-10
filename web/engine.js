// Statistical engine for Experiment Lab, ported from experiment_lab/engine.py.
// Fixed-horizon, two-sided tests with equal allocation and independent users.
(function (root) {
  "use strict";

  // Standard normal CDF via a high-precision erfc (W. J. Cody's rational approximations).
  function erfc(x) {
    const ax = Math.abs(x);
    let r;
    if (ax < 0.5) {
      const t = x * x;
      const p = [3.16112374387056560e00, 1.13864154151050156e02, 3.77485237685302021e02, 3.20937758913846947e03, 1.85777706184603153e-1];
      const q = [2.36012909523441209e01, 2.44024637934444173e02, 1.28261652607737228e03, 2.84423683343917062e03];
      const num = (((p[4] * t + p[0]) * t + p[1]) * t + p[2]) * t + p[3];
      const den = (((t + q[0]) * t + q[1]) * t + q[2]) * t + q[3];
      return 1 - x * num / den;
    } else if (ax < 4) {
      const p = [5.64188496988670089e-1, 8.88314979438837594e00, 6.61191906371416295e01, 2.98635138197400131e02, 8.81952221241769090e02, 1.71204761263407058e03, 2.05107837782607147e03, 1.23033935479799725e03, 2.15311535474403846e-8];
      const q = [1.57449261107098347e01, 1.17693950891312499e02, 5.37181101862009858e02, 1.62138957456669019e03, 3.29079923573345963e03, 4.36261909014324716e03, 3.43936767414372164e03, 1.23033935480374942e03];
      let num = p[8] * ax, den = ax;
      for (let i = 0; i < 7; i++) { num = (num + p[i]) * ax; den = (den + q[i]) * ax; }
      r = (num + p[7]) / (den + q[7]);
    } else {
      const p = [3.05326634961232344e-1, 3.60344899949804439e-1, 1.25781726111229246e-1, 1.60837851487422766e-2, 6.58749161529837803e-4, 1.63153871373020978e-2];
      const q = [2.56852019228982242e00, 1.87295284992346725e00, 5.27905102951428412e-1, 6.05183413124413191e-2, 2.33520497626869185e-3];
      const z = 1 / (ax * ax);
      let num = p[5] * z, den = z;
      for (let i = 0; i < 4; i++) { num = (num + p[i]) * z; den = (den + q[i]) * z; }
      r = z * (num + p[4]) / (den + q[4]);
      r = (0.56418958354775628695 - r) / ax;
    }
    const xsq = Math.trunc(ax * 16) / 16, del = (ax - xsq) * (ax + xsq);
    r = Math.exp(-xsq * xsq) * Math.exp(-del) * r;
    return x < 0 ? 2 - r : r;
  }
  const cdf = x => 0.5 * erfc(-x / Math.SQRT2);

  // Inverse normal CDF: Acklam's approximation, then two Newton steps.
  function ppf(p) {
    if (!(p > 0 && p < 1)) throw new Error("p must be in (0, 1)");
    const a = [-3.969683028665376e01, 2.209460984245205e02, -2.759285104469687e02, 1.383577518672690e02, -3.066479806614716e01, 2.506628277459239e00];
    const b = [-5.447609879822406e01, 1.615858368580409e02, -1.556989798598866e02, 6.680131188771972e01, -1.328068155288572e01];
    const c = [-7.784894002430293e-03, -3.223964580411365e-01, -2.400758277161838e00, -2.549732539343734e00, 4.374664141464968e00, 2.938163982698783e00];
    const d = [7.784695709041462e-03, 3.224671290700398e-01, 2.445134137142996e00, 3.754408661907416e00];
    let x;
    if (p < 0.02425) {
      const q = Math.sqrt(-2 * Math.log(p));
      x = (((((c[0] * q + c[1]) * q + c[2]) * q + c[3]) * q + c[4]) * q + c[5]) / ((((d[0] * q + d[1]) * q + d[2]) * q + d[3]) * q + 1);
    } else if (p > 1 - 0.02425) {
      const q = Math.sqrt(-2 * Math.log(1 - p));
      x = -(((((c[0] * q + c[1]) * q + c[2]) * q + c[3]) * q + c[4]) * q + c[5]) / ((((d[0] * q + d[1]) * q + d[2]) * q + d[3]) * q + 1);
    } else {
      const q = p - 0.5, r = q * q;
      x = (((((a[0] * r + a[1]) * r + a[2]) * r + a[3]) * r + a[4]) * r + a[5]) * q / (((((b[0] * r + b[1]) * r + b[2]) * r + b[3]) * r + b[4]) * r + 1);
    }
    for (let i = 0; i < 2; i++) {
      const e = cdf(x) - p, u = e * Math.sqrt(2 * Math.PI) * Math.exp(x * x / 2);
      x = x - u / (1 + x * u / 2);
    }
    return x;
  }

  class PlanError extends Error {}

  const DEFAULTS = {metric: "binary", base: 10, lift: 10, traffic: 5000, arms: 1, alpha: 0.05, power: 0.8,
    correction: "bonf", rho: 0, cycle: 7, sd: 20};

  function validate(p) {
    for (const k of ["base", "lift", "alpha", "power", "rho", "sd"]) if (!Number.isFinite(p[k])) throw new PlanError("Enter finite numeric values.");
    const int = v => Number.isInteger(v);
    const checks = [
      [p.base > 0, "Baseline must be above zero."],
      [p.lift > 0, "Lift to detect must be above zero."],
      [int(p.traffic) && p.traffic >= 1, "Eligible users per day must be a whole number of at least 1."],
      [int(p.arms) && p.arms >= 1 && p.arms <= 20, "Treatment arms must be a whole number from 1 to 20."],
      [p.alpha >= 0.0001 && p.alpha < 0.5, "Significance level must be between 0.01% and 49.99%."],
      [p.power > 0.5 && p.power < 0.9999, "Power must be above 50% and below 99.99%."],
      [p.rho >= 0 && p.rho <= 0.95, "CUPED correlation must be between 0 and 0.95."],
      [int(p.cycle) && p.cycle >= 1, "Minimum run must be at least 1 day."],
    ];
    for (const [ok, msg] of checks) if (!ok) throw new PlanError(msg);
  }

  function terms(p) {
    validate(p);
    const alpha = p.alpha / (p.correction === "bonf" ? p.arms : 1);
    const shrink = 1 - p.rho ** 2;
    let p0 = 0, p1 = 0, delta, v0, v1;
    if (p.metric === "binary") {
      p0 = p.base / 100; delta = p0 * p.lift / 100; p1 = p0 + delta;
      if (p0 >= 1 || p1 >= 1) throw new PlanError("Baseline and target conversion must be below 100%.");
      const pooled = (p0 + p1) / 2;
      v0 = 2 * pooled * (1 - pooled); v1 = p0 * (1 - p0) + p1 * (1 - p1);
    } else {
      if (!(p.sd > 0)) throw new PlanError("Standard deviation must be positive.");
      delta = p.base * p.lift / 100; v0 = v1 = 2 * p.sd ** 2;
    }
    return {alpha, delta, v0: v0 * shrink, v1: v1 * shrink, zAlpha: ppf(1 - alpha / 2), p0, p1};
  }

  function plan(p) {
    const t = terms(p), zPower = ppf(p.power);
    const n = Math.max(2, Math.ceil(((t.zAlpha * Math.sqrt(t.v0) + zPower * Math.sqrt(t.v1)) / t.delta) ** 2));
    const total = n * (p.arms + 1), enrollment = Math.ceil(total / p.traffic);
    const sparse = p.metric === "binary" && Math.min(n * t.p0, n * (1 - t.p0), n * t.p1, n * (1 - t.p1)) < 10;
    return {n, total, days: Math.max(p.cycle, enrollment), enrollmentDays: enrollment, alphaPerComparison: t.alpha, sparse};
  }

  function achievedPower(p, n) {
    const t = terms(p), signal = t.delta * Math.sqrt(n), sd1 = Math.sqrt(t.v1), crit = t.zAlpha * Math.sqrt(t.v0);
    return cdf((signal - crit) / sd1) + cdf((-signal - crit) / sd1);
  }

  function windowCheck(p, r, w) {
    const gap = r.days - w, s = (x, u) => `${x.toLocaleString("en-US")} ${u}${x !== 1 ? "s" : ""}`;
    const verdict = gap > 0 ? `${s(gap, "day")} past your deadline` : `Fits your ${w.toLocaleString("en-US")}-day deadline`;
    let reason = `Enrollment needs ${s(r.enrollmentDays, "day")} at your current traffic. `;
    if (p.cycle > w) reason += "The minimum run alone is longer than your deadline.";
    else if (gap > 0) reason += `To finish on time, enroll at least ${Math.ceil(r.total / w).toLocaleString("en-US")} eligible users per day, or revisit the detectable lift.`;
    else if (p.cycle > r.enrollmentDays) reason += `The ${p.cycle}-day minimum run sets the runtime.`;
    else reason += "Traffic, not the minimum run, sets the runtime.";
    return {verdict, reason, fits: gap <= 0};
  }

  const api = {DEFAULTS, PlanError, plan, achievedPower, windowCheck, cdf, ppf};
  if (typeof module !== "undefined" && module.exports) module.exports = api; else root.Engine = api;
})(this);
