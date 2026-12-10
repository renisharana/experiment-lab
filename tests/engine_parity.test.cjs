// Checks that the web engine (web/engine.js) matches the Python engine on the README example.
const test = require("node:test");
const assert = require("node:assert");
const E = require("../web/engine.js");

test("README onboarding example", () => {
  const r = E.plan(E.DEFAULTS);
  assert.deepStrictEqual([r.n, r.total, r.days, r.enrollmentDays], [14751, 29502, 7, 6]);
});

test("continuous metric and CUPED", () => {
  assert.strictEqual(E.plan({...E.DEFAULTS, metric: "continuous", base: 24, lift: 5, traffic: 3000, sd: 45}).n, 22075);
  assert.strictEqual(E.plan({...E.DEFAULTS, rho: 0.5}).n, 11064);
});
