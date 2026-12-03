const assert=require('node:assert/strict'),E=require('../public/assets/engine');
const p={metric:'binary',base:10,lift:10,traffic:5000,arms:1,alpha:.05,power:.8,correction:'bonf',rho:0,cycle:7,sd:20};
const r=E.plan(p);
assert.ok(r.n>=14700&&r.n<=14800);
assert.ok(E.achieved(p,r.n)>=.79999);
assert.ok(E.plan({...p,rho:.5}).n<=Math.ceil(r.n*.75));
assert.ok(E.plan({...p,arms:3}).n>r.n);
assert.ok(E.plan({...p,power:.9}).n>r.n);
assert.ok(E.plan({...p,lift:5}).n>r.n);
assert.equal(r.total,r.n*2);
assert.equal(r.days,7);
assert.throws(()=>E.plan({...p,base:99}));
assert.throws(()=>E.plan({...p,traffic:0}));
assert.throws(()=>E.plan({...p,rho:1}));
assert.ok(Math.abs(E.inv(.975)-1.95996)<.0001);
const c={...p,metric:'continuous',base:100,sd:20};
assert.equal(E.plan(c).n,63);

