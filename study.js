'use strict';
const $ = selector => document.querySelector(selector);
const data = window.MS_DATA;
const run = $('#run'), pos = $('#pos');
let current, rule, scope;

function classify(group, limit) {
  const counts = new Map();
  const key = (d, side) => `${group === 'all' ? '*' : d[group]}:${side}:${d[side]}`;
  for (const d of data) for (const s of ['old','new']) {
    const k = key(d,s);
    counts.set(k, (counts.get(k) || 0) + 1);
  }
  return data.map(d => {
    const a = counts.get(key(d,'old')), b = counts.get(key(d,'new'));
    const before = a <= limit, after = b <= limit;
    return {...d, a, b, before, after,
      state:before ? (after ? 'both' : 'left') : (after ? 'entered' : 'off')};
  });
}

const primary = classify('run', 1);
const count = (rows,key) => rows.filter(d => d[key]).length;
// One strand per connection. Within each decision category keep acquisition order.
function draw() {
  const left = primary.filter(d=>d.before), off = primary.filter(d=>!d.before);
  const paths = [];
  for (const list of [off, left]) list.forEach((d,i)=>{
    const changed = d.before;
    const t = i/(list.length-1);
    const start = changed ? 3 + i*.61 : 187 + i*.61;
    const end = changed ? 86 + i*.61 : 187 + i*.61;
    const bend = 272;
    const stroke = changed ? `hsl(${218+12*t} 77% ${36+19*t}%)` : '#708995';
    paths.push(`<path d="M2 ${start} C${bend} ${start},${bend-8} ${end},598 ${end}" stroke="${stroke}" stroke-width="${changed ? .54 : .32}"/>`);
  });
  $('#flow').innerHTML=`<g fill="none">${paths.join('')}</g>
    <path d="M495 3H600" stroke="#8b9ca6" stroke-dasharray="3 5" stroke-width="1.5"/>
    <path d="M2 3V102" stroke="#194bbd" stroke-width="4"/>
    <path d="M2 187V282M598 86V282" stroke="#627b86" stroke-width="4"/>`;
}

for (const name of new Set(data.map(d=>d.run))) {
  run.add(new Option(name,name));
  const subset = primary.filter(d=>d.run===name);
  const tr = $('tbody').insertRow();
  for (const cell of [name,subset[0].batch,count(subset,'before'),count(subset,'after')])
    tr.insertCell().textContent=cell;
}
const states = {left:'Leaves review', off:'Stays off the list', both:'Stays in review', entered:'Enters review'};
for(let i=1;i<=16;i++){
  pos.add(new Option(i,i));
  const button = document.createElement('button');
  button.onclick = () => {pos.value = i; inspect()};
  $('.choices').append(button);
}
function inspect(){
  const rows = current.filter(d=>d.run===run.value);
  const d = rows[+pos.value-1];
  rows.forEach((item,i)=>{
    const button = $('.choices').children[i];
    button.className = item.state;
    button.setAttribute('aria-pressed',item===d);
    button.setAttribute('aria-label',`Connection ${item.pos}: ${states[item.state]}`);
    button.innerHTML = `${item.pos}<b>${({left:'−',both:'=',off:'·',entered:'+'})[item.state]}</b>`;
  });
  const alt = current.find(item=>item.state!==d.state && item.run===d.run)
    || current.find(item=>item.state!==d.state);
  $('#other').disabled = !alt;
  $('#other').onclick = () => {
    run.value = alt.run;
    pos.value = alt.pos;
    inspect();
  };
  const within = scope==='run' ? `run ${d.run} (16 connections)` :
    scope==='batch' ? `batch ${d.batch} (80 connections)` : 'all 320 connections';
  $('#which').textContent=`${d.run} / ${d.pos} — ${states[d.state]}`;
  $('#versions').innerHTML = [['4.6.4', d.old, d.a, d.before], ['4.6.9',d.new,d.b,d.after]].map(
    ([version,label,n,flag])=>`<div><b>TShark ${version}</b><code>${label}</code>${n} ${n===1?'occurrence':'occurrences'} · <strong>${flag?'Review':'Off list'}</strong></div>`).join('');
  $('#why').textContent=`Within ${within}, the old label appears ${d.a} ${d.a===1?'time':'times'} and the new one ${d.b} times. ${
    d.state==='left'?'Only the old count meets':d.state==='both'?'Both counts meet':'Neither count meets'
  } the rule of ${rule===1?'exactly one appearance':`at most ${rule} appearances`}. The fingerprint changed${d.before===d.after?', but the review decision did not':' and so did the decision'}.`;
}

function update(){
  scope=$('input[name=group]:checked').value;
  rule=Number($('input[name=limit]:checked').value);
  current=classify(scope,rule);
  const basic=scope==='run' && rule===1;
  const a=count(current,'before'), b=count(current,'after');
  const changed=current.filter(d=>d.before!==d.after).length;
  $('#status').textContent=(basic?'Study rule':'Exploratory analysis')+' · For review out of 320';
  document.querySelectorAll('.bar').forEach((bar,i)=>{
    const n=i?b:a;
    bar.querySelector('i').style.width=n/data.length*100+'%';
    bar.querySelector('b').textContent=n;
  });
  $('#out').textContent=`All 320 fingerprints changed. ${changed} review decisions changed; ${320-changed} stayed the same.`;
  $('#groupNote').textContent=({
    run:'20 groups of 16. Each run starts a fresh browser session. Counts reset at the start of every run.',
    batch:'4 groups of 80. Each batch combines five browser sessions. Both group size and the number of sessions change, so we cannot isolate a size effect.',
    all:'One group of 320. A fingerprint can now recur across 20 browser sessions. Both group size and session count change, not just the size.'
  })[scope];
  inspect();
}
function set(group,limit){
  $(`input[name=group][value="${group}"]`).checked=true;
  $(`input[name=limit][value="${limit}"]`).checked=true;
  update();
}
document.querySelectorAll('input').forEach(r=>r.onchange=update);
run.onchange=pos.onchange=inspect;
$('#reset').onclick=()=>set('run',1);
const modal=$('dialog');
$('#predict').onclick=()=>{
  $('#answer').textContent='';
  $('#apply').hidden=true;
  for(const btn of $('#answers').children) btn.removeAttribute('aria-pressed');
  modal.showModal();
};
for(const btn of $('#answers').children) btn.onclick=()=>{
  for(const option of $('#answers').children) option.setAttribute('aria-pressed',option===btn);
  const result=count(classify('all',1),'before');
  $('#answer').textContent=(+btn.textContent===result?'Correct. ':'The answer is '+result+'. ')+
    'A label seen once in one run can show up in another. Combining sessions leaves only two singletons. This was an exploratory check.';
  $('#apply').hidden=false;
};
$('#apply').onclick=()=>{modal.close();set('all',1);$('input[value=all]').focus()};
draw();
update();
