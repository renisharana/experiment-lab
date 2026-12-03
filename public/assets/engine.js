(function(root){'use strict';

function cdf(x){const z=Math.abs(x),t=1/(1+.2316419*z),d=.3989422804014327*Math.exp(-z*z/2),p=1-d*t*(.31938153+t*(-.356563782+t*(1.781477937+t*(-1.821255978+t*1.330274429))));return x>=0?p:1-p}

function inv(p){let lo=-10,hi=10;for(let i=0;i<65;i++){let m=(lo+hi)/2;if(cdf(m)<p)lo=m;else hi=m}return (lo+hi)/2}

function terms(p){for(const k of ['base','lift','traffic','arms','alpha','power','rho','cycle'])if(!Number.isFinite(p[k]))throw Error('Enter finite numeric values.');if(p.base<=0||p.lift<=0||p.traffic<1||!Number.isInteger(p.traffic)||!Number.isInteger(p.arms)||p.arms<1||p.arms>20||p.alpha<.0001||p.alpha>=.5||p.power<=.5||p.power>=.9999||p.rho<0||p.rho>.95||!Number.isInteger(p.cycle)||p.cycle<1)throw Error('Use positive baseline/lift, whole-number traffic/arms/window, alpha 0.01–49.99%, power above 50% and below 99.99%, and correlation 0–0.95.');let a=p.alpha/(p.correction==='bonf'?p.arms:1),factor=1-p.rho*p.rho,b=p.base,d=b*p.lift/100,v0,v1,q;if(p.metric==='binary'){b/=100;d/=100;q=b+d;if(b>=1||q>=1)throw Error('Baseline and target conversion must be below 100%.');let m=(b+q)/2;v0=2*m*(1-m);v1=b*(1-b)+q*(1-q)}else{if(!Number.isFinite(p.sd)||p.sd<=0)throw Error('Standard deviation must be positive.');v0=v1=2*p.sd*p.sd}return {a,d,v0:v0*factor,v1:v1*factor,z:inv(1-a/2),b,q}}

function plan(p){let t=terms(p),n=Math.max(2,Math.ceil(((t.z*Math.sqrt(t.v0)+inv(p.power)*Math.sqrt(t.v1))/t.d)**2)),total=n*(p.arms+1);if(!Number.isSafeInteger(total))throw Error('Required sample exceeds supported range.');return {n,total,days:Math.max(p.cycle,Math.ceil(total/p.traffic)),a:t.a,sparse:p.metric==='binary'&&Math.min(n*t.b,n*(1-t.b),n*t.q,n*(1-t.q))<10}}

function achieved(p,n){let t=terms(p),m=t.d*Math.sqrt(n),s=Math.sqrt(t.v1),c=t.z*Math.sqrt(t.v0);return cdf((m-c)/s)+cdf((-m-c)/s)}

const api={cdf,inv,plan,achieved};if(typeof module!=='undefined')module.exports=api;else root.Experiment=api})(globalThis);
