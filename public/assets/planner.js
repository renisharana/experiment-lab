const $=id=>document.getElementById(id),fmt=n=>n.toLocaleString('en-US');let last=null;

function read(){return {name:$('name').value,metric:$('metric').value,base:+$('base').value,sd:+$('sd').value,lift:+$('lift').value,traffic:+$('traffic').value,arms:+$('arms').value,alpha:+$('alpha').value/100,power:+$('power').value/100,correction:$('correction').value,rho:+$('rho').value,cycle:+$('cycle').value}}

function run(){try{const p=read(),r=Experiment.plan(p);last={p,r};
$('error').textContent='';
$('n').textContent=fmt(r.n);
$('total').textContent=fmt(r.total);
$('days').textContent=fmt(r.days);
$('decision').textContent=`Randomize eligible users equally across ${p.arms+1} arms. Target ${p.power*100}% power at a per-comparison alpha of ${(r.a*100).toFixed(3)}%. Do not stop early based on significance.`;const rows=[['Selected design',p],['Without CUPED',{...p,rho:0}],['90% power',{...p,power:.9}],['Half the detectable lift',{...p,lift:p.lift/2}]];
$('scenarios').replaceChildren();for(const [label,q] of rows){const z=Experiment.plan(q),tr=document.createElement('tr');for(const v of [label,fmt(z.n),fmt(z.days)]){const td=document.createElement('td');td.textContent=v;tr.append(td)}$('scenarios').append(tr)}$('warning').textContent=(p.correction==='none'&&p.arms>1?'Warning: unadjusted comparisons do not control family-wise false positives. ':'')+(r.sparse?'Warning: low expected event counts; normal approximation may be unreliable. ':'')+'Duration assumes stable eligible traffic and no repeated-user inflation.';draw(p,r)}catch(e){last=null;
$('error').textContent=e.message;for(const id of ['n','total','days'])$(id).textContent='—';
$('decision').textContent='Correct the inputs to generate a plan.';
$('chart').replaceChildren();
$('scenarios').replaceChildren();
$('curveText').textContent='';
$('warning').textContent=''}}

function draw(p,r){const x=n=>55+530*n/(r.n*2),y=v=>225-190*v;let s='';for(let i=0;i<=4;i++){let v=i/4;s+=`<path d="M55 ${y(v)}H585" stroke="#e1e5eb"/><text x="45" y="${y(v)+4}" text-anchor="end" font-size="11" fill="#596778">${v*100}%</text>`}for(let i=0;i<=4;i++){let n=r.n*i/2;s+=`<text x="${x(n)}" y="245" text-anchor="middle" font-size="11" fill="#596778">${Math.round(n).toLocaleString()}</text>`}let d='';for(let i=0;i<=100;i++){let n=Math.max(1,r.n*2*i/100);d+=`${i?'L':'M'}${x(n)} ${y(Experiment.achieved(p,n))} `}s+=`<path d="M55 ${y(p.power)}H585 M${x(r.n)} 35V225" stroke="#9ba9a5" stroke-dasharray="5 5"/><path d="${d}" fill="none" stroke="#247c66" stroke-width="3"/><circle cx="${x(r.n)}" cy="${y(Experiment.achieved(p,r.n))}" r="5" fill="#247c66"/><text x="320" y="265" text-anchor="middle" font-size="12" fill="#596778">Users per arm</text>`;
$('chart').innerHTML=s;
$('curveText').textContent=`At ${fmt(r.n)} users per arm, estimated power is ${(Experiment.achieved(p,r.n)*100).toFixed(1)}%.`}

$('metric').onchange=()=>{$('sdWrap').hidden=$('metric').value==='binary';
$('baseLabel').textContent=$('metric').value==='binary'?'Baseline conversion (%)':'Baseline mean (positive units)'};
$('calculate').onclick=run;
$('print').onclick=()=>window.print();
$('export').onclick=()=>{if(!last)return;const {p,r}=last;const escape=v=>'"'+String(v).replace(/"/g,'""')+'"';const name=/^[=+\-@\t\r]/.test(p.name)?"'"+p.name:p.name;let csv=[['field','value'],...Object.entries({...p,name,...r})].map(row=>row.map(escape).join(',')).join('\n');const url=URL.createObjectURL(new Blob([csv],{type:'text/csv'}));const a=document.createElement('a');a.href=url;a.download='experiment-plan.csv';a.click();URL.revokeObjectURL(url)};run();

const presets = {
  onboarding: ['Improve onboarding conversion', 'binary', 10, 10, 5000, 7, 14, 20],
  feed: ['Increase discovery-to-signup conversion', 'binary', 3.2, 2, 2000000, 14, 14, 20],
  revenue: ['Increase checkout revenue per eligible user', 'continuous', 24, 5, 3000, 7, 14, 45],
  creator: ['Improve first upload completion', 'binary', 8, 5, 350, 7, 28, 20]
};

function renderHorizon() {
  if (!last) return;
  const {p} = last;
  const days = Number($('horizon').value);
  const perArm = Math.floor(days * p.traffic / (p.arms + 1));
  $('dayLabel').textContent = days + (days === 1 ? ' day' : ' days');
  const estimate = perArm >= 2
    ? (Experiment.achieved(p, perArm) * 100).toFixed(1) + '% estimated power'
    : 'Too few users to estimate power';
  $('budgetPower').textContent = estimate + ' with ' + fmt(perArm) + ' users per arm.'
    + (days < p.cycle ? ' This falls short of the minimum observation window.' : '');
}

function refreshPlan() {
  run();
  const windowDays = Number($('budget').value);
  const validWindow = Number.isSafeInteger(windowDays) && windowDays >= 1 && windowDays <= 3650;
  if (!validWindow) {
    last = null;
    $('error').textContent = 'Enter a decision window between 1 and 3,650 whole days.';
    for (const id of ['n','total','days']) $(id).textContent = '—';
    for (const id of ['chart','scenarios','curveText','warning','decision']) $(id).replaceChildren();
  }
  $('export').disabled = $('print').disabled = $('horizon').disabled = !last;
  if (!last) {
    $('verdict').textContent = 'Check your inputs';
    for (const id of ['constraint','budgetPower','dayLabel']) $(id).textContent = '';
    return;
  }
  const {p,r} = last;
  p.decisionWindowDays = windowDays;
  const enrollment = Math.ceil(r.total / p.traffic);
  const gap = r.days - windowDays;
  $('verdict').textContent = gap > 0
    ? fmt(gap) + (gap === 1 ? ' day' : ' days') + ' beyond your window'
    : 'Fits your ' + fmt(windowDays) + '-day window';
  let reason = 'Enrollment needs ' + fmt(enrollment) + (enrollment === 1 ? ' day' : ' days') + ' at your current traffic. ';
  if (p.cycle > windowDays) reason += 'The minimum observation window alone exceeds your deadline.';
  else if (gap > 0) reason += 'To finish on time, enroll at least ' + fmt(Math.ceil(r.total / windowDays)) + ' eligible users per day, or revisit the detectable lift.';
  else if (p.cycle > enrollment) reason += 'The ' + p.cycle + '-day observation minimum sets the runtime.';
  else reason += 'Traffic sets the runtime.';
  $('constraint').textContent = reason;
  $('decision').textContent = 'With no true effect, each comparison has a ' + Number((r.a*100).toFixed(3)) + '% false-positive threshold. At the specified lift, target power is ' + Number((p.power*100).toFixed(2)) + '%. Evaluate once at the planned endpoint.';
  $('horizon').max = Math.max(60, windowDays);
  $('horizon').value = windowDays;
  renderHorizon();
}

const design = $('preset').closest('section');
$('preset').onchange = () => {
  const values = presets[$('preset').value];
  if (!values) return;
  ['name','metric','base','lift','traffic','cycle','budget','sd'].forEach((id,i) => { $(id).value = values[i]; });
  for (const [id,value] of Object.entries({arms:1,alpha:5,power:80,rho:0,correction:'bonf'})) $(id).value = value;
  $('metric').onchange();
  refreshPlan();
};
design.addEventListener('input', event => {
  if (event.target === $('preset')) return;
  $('preset').value = 'custom';
  refreshPlan();
});
$('calculate').onclick = refreshPlan;
$('horizon').oninput = renderHorizon;
refreshPlan();
