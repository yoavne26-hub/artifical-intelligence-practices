"use strict";

(() => {
const get = id => document.getElementById(id);
const methodNames = {hill:'Hill climbing',anneal:'Simulated annealing',beam:'Local beam',genetic:'Genetic algorithm'};
const unit = {hill:'Step',anneal:'Proposal',beam:'Round',genetic:'Generation'};
const example = ['Washington County, UT','Hudspeth County, TX','Fairfield County, CT'];
const presets = {
  national:[4,42,'BBRRBBBRRR',['San Diego County, CA','King County, WA','Miami-Dade County, FL','Cook County, IL',
    'Harris County, TX','Maricopa County, AZ','Denver County, CO','Suffolk County, MA','Fulton County, GA','Philadelphia County, PA']],
  example:[2,7,'BBR',example],
  scarce:[1,7,'BBR',example],
  difficult:[4,342601,'BBRBBRRBBR',['Pope County, MN','King County, WA','Foster County, ND','Cross County, AR',
    'Mason County, KY','Cooper County, MO','Bannock County, ID','Pennington County, SD','Sanilac County, MI','Gray County, TX']],
  southwest:[3,16,'BBBBBBBB',[...example.slice(0,2),'Apache County, AZ','Kane County, UT','San Juan County, UT',
    'Otero County, NM','Lincoln County, NM','McKinley County, NM']],
  islands:[4,83,'RBBRRB',['Hawaii County, HI','Denali Borough, AK','Anchorage Municipality, AK',
    'Boulder County, CO','Denver County, CO','Adams County, CO']]
};
function shortName(n) { return n.replace(/ (County|Borough|Parish|Municipio|Census Area|Municipality), /,', '); }
const lookup = new Map();
for (const county of Lab.names) {
  lookup.set(county.toLowerCase(),county);
  lookup.set(shortName(county).toLowerCase(),county);
}
const node = (tag,text,cls) => {
  const n=document.createElement(tag); n.textContent=text;
  if (cls) n.className=cls;
  return n;
};
function icon(button,id) {
  const ns='http://www.w3.org/2000/svg';
  let svg=button.querySelector('svg');
  if (!svg) {
    svg=document.createElementNS(ns,'svg'); svg.setAttribute('class','icon');
    svg.setAttribute('aria-hidden','true');
    svg.append(document.createElementNS(ns,'use')); button.prepend(svg);
  }
  svg.firstChild.setAttribute('href','#i-'+id);
}
document.querySelectorAll('[data-icon]').forEach(b=>icon(b,b.dataset.icon));
const countyMap=createMap(get('map'),shortName);
const frameIndex={hill:0,anneal:0,beam:0,genetic:0};
let simulation, method='anneal', timer=null, routesView=false, inspect=null;
const currentFrames=()=>simulation.runs[method];
const position=()=>frameIndex[method];
const last=()=>currentFrames().length-1;
const nextAccepted=()=>currentFrames().findIndex((f,i)=>i>position()&&f.kind==='accept');
const rows=()=>[...get('locations').children];
const plural=(n,word)=>n+' '+word+(n===1?'':'s');

function partyButton(b,party) {
  b.className='party '+party; b.textContent=party[0]; b.dataset.party=party;
  b.title=party+' · Click to change party';
  b.setAttribute('aria-label',party+' party. Switch to '+(party==='Red'?'Blue':'Red'));
}
function addRow(name='',party='Blue') {
  const row=get('location-template').content.firstElementChild.cloneNode(true);
  const input=row.querySelector('input'), toggle=row.querySelector('.party'), remove=row.querySelector('.remove');
  input.value=shortName(name);input.title=name;partyButton(toggle,party);icon(remove,'close');
  input.onfocus=()=>input.select();
  input.oninput=()=>{input.setCustomValidity('');input.title='';edited();};
  input.onchange=()=>{
    const full=lookup.get(input.value.trim().toLowerCase());
    if (full) { input.value=shortName(full);input.title=full; }
  };
  toggle.onclick=()=>{partyButton(toggle,toggle.dataset.party==='Blue'?'Red':'Blue');edited();};
  remove.onclick=()=>{row.remove();edited();};
  get('locations').append(row);
  return input;
}
function updateInputs() {
  const list=rows();
  list.forEach((row,i)=>{
    row.querySelector('input').setAttribute('aria-label','County '+(i+1));
    const b=row.querySelector('.remove');
    b.disabled=list.length<=1; b.setAttribute('aria-label','Remove county '+(i+1));
  });
  get('count').textContent=list.length+' / 10';
  get('add').disabled=list.length>=10;
  get('less').disabled=Number(get('slots').value)<=1;
  get('more').disabled=Number(get('slots').value)>=5;
}
function edited(custom=true) {
  pause();
  if (custom) get('preset').value='custom';
  updateInputs();
  get('edit-status').hidden=false;
  get('edit-status').textContent='Run search to apply your changes.';
}
function applyPreset(key) {
  const [hubs,seed,colors,names]=presets[key];
  get('preset').value=key;get('slots').value=hubs;get('seed').value=seed;
  get('locations').replaceChildren();
  names.forEach((n,i)=>addRow(n,colors[i]==='B'?'Blue':'Red'));
  updateInputs();
  run();
}
function run() {
  pause();
  if (!get('form').reportValidity()) return;
  const entries=[];
  for (const row of rows()) {
    const input=row.querySelector('input'), text=input.value.trim().toLowerCase();
    const full=lookup.get(text);
    if (!full) {
      input.setCustomValidity('Choose a county from the list, including its state.');
      input.reportValidity();
      return;
    }
    entries.push([full,row.querySelector('.party').dataset.party]);
  }
  try {
    const result=Lab.scenario(entries,Number(get('slots').value),Number(get('seed').value));
    simulation=result;
    get('edit-status').hidden=true;
    Object.keys(frameIndex).forEach(id=>frameIndex[id]=0);
    inspect=null; countyMap.reset(); drawCurve(); render();
  } catch (error) {
    get('edit-status').textContent=error.message;get('edit-status').hidden=false;
  }
}

function showRoutes(list,state) {
  const root=get('routes');
  const opened=new Set([...root.querySelectorAll('details[open]')].map(x=>Number(x.dataset.index)));
  const scroll=root.scrollTop;
  root.replaceChildren();
  for (const h of [...state,null]) {
    const group=list.filter(r=>r.hub===h);
    if (h===null && !group.length) continue;
    const section=node('article','');
    const heading=h===null?'Unassigned':Lab.party(h)+' hub · '+Lab.name(h);
    section.append(node('h3',heading,h===null?'none':Lab.party(h)));
    for (const route of group) {
      const details=node('details',''), summary=node('summary',Lab.name(route.start)+' · '+Lab.party(route.start));
      details.dataset.index=route.i; details.open=opened.has(route.i);
      const moves=route.path.length-1;
      summary.append(node('span',moves<0?'No hub':moves+' move'+(moves===1?'':'s')));
      const body=moves<0?'No reachable hub of this party in the placement.':route.path.join(' → ');
      details.append(summary,node('p',body));section.append(details);
    }
    if (!group.length) section.append(node('p','No requests assigned.'));
    root.append(section);
  }
  root.scrollTop=scroll;
}
function drawCurve() {
  const data=currentFrames().map(f=>f.cost), low=simulation.optimal, high=Math.max(low+1,...data);
  const path=data.map((value,i)=>(i?'L':'M')+(1000*i/Math.max(1,last()))+','+(45-39*(value-low)/(high-low))).join(' ');
  const svg=get('curve');
  svg.innerHTML='<path d="'+path+' L1000,50 L0,50 Z" fill="#efeafb"/>'+
    '<path d="'+path+'" fill="none" stroke="#957cda" stroke-width="1.6" vector-effect="non-scaling-stroke"/>'+
    '<path id="cursor" d="M0,0V50" stroke="#6543bf" stroke-width="2" vector-effect="non-scaling-stroke"/>';
  get('scrub').title='Travel cost over the full run. Drag to inspect a step.';
}
function describe(f,atEnd) {
  const box=get('event');
  box.replaceChildren();
  let tag, message, extra;
  const temp = v=>'T = '+v.toFixed(3);
  if (f.kind==='start') {
    tag='Initial placement';
    if (method==='anneal') {
      message='Start with one hub per served group, then favor distant counties.';
      extra=temp(f.temp);
    } else if (method==='hill') message='Move to the cheapest neighbor until no move improves the cost.';
    else if (method==='beam') message='The best of three starting placements is shown.';
    else message='The cheapest of ten initial placements is shown.';
  } else if (method==='anneal') {
    tag=f.kind==='accept'?'Accepted':'Rejected';
    const changesParty=Lab.party(f.from)!==Lab.party(f.to);
    const label=h=>(changesParty?Lab.party(h)+' ':'')+shortName(Lab.name(h));
    message=label(f.from)+' → '+label(f.to)+' · Δ '+(f.delta>0?'+':'')+f.delta;
    const pct=f.prob>0&&f.prob<.0001?'<0.01%':Number((f.prob*100).toFixed(2))+'%';
    extra=temp(f.temp)+' · P(accept) '+pct;
  } else if (method==='hill') {
    tag=f.kind==='restart'?'Restart '+f.attempt+' of 5':f.kind==='improve'?'Improved':'Best climb';
    message=f.kind==='restart'?'A new random placement starts the next climb.':
      f.kind==='improve'?'Checked '+plural(f.count,'neighbor')+' and saved '+plural(-f.delta,'move')+'.':
      'The best result came from '+(f.attempt?'restart '+f.attempt:'the initial climb')+'.';
  } else if (method==='beam') {
    tag='Three beams';
    message=f.count<3?'Repeated placements to fill three beams from '+plural(f.count,'successor')+'.':
      'Kept the three cheapest placements from '+f.count+' distinct successors.';
    extra=f.stale+' / 10 rounds without improvement';
  } else {
    tag='Generation '+position();
    const count=f.parents.filter(p=>p.mutated).length;
    message=count+' of 10 children mutated. The children replace the previous generation.';
    extra=f.stale+' / 30 without improvement';
  }
  if (!last()) {tag='Complete';message='No legal move remains.';extra='';}
  if (atEnd && last()) {
    tag=f.cost===simulation.optimal?'Optimal result':'Final result';
    const gap=f.cost-simulation.optimal;
    if (method==='anneal') message=position()+' proposals · '+f.accepted+' accepted · '+(position()-f.accepted)+' rejected.';
    if (method==='beam') message='Cheapest placement in the final beam after '+plural(position(),'round')+'.';
    if (method==='genetic') message='Best member of the final generation after '+position()+' generations.';
    extra=gap?gap+' above the optimum':'Matches the exact minimum';
  }
  if (inspect!==null && f.pool) {
    tag='Placement '+(inspect+1);
    const parents=f.parents?.[inspect];
    message='Cost '+simulation.cost(f.pool[inspect])+(parents?' · Parent costs '+parents.a+' and '+parents.b+(parents.mutated?' · Mutated':' · No mutation'):' · Inspecting this placement on the map.');
    extra='Select again to return';
  }
  box.append(node('strong',tag,atEnd?'':f.kind),node('span',message));
  if (extra) box.append(node('small',extra));
  const pool=get('pool');
  pool.replaceChildren();pool.hidden=!f.pool;
  if (f.pool) {
    pool.append(node('span',method==='hill'?'Climb costs':method==='beam'?'Beam costs':'Individual costs'));
    f.pool.forEach((s,i)=>{
      const cost=simulation.cost(s), button=node('button',cost);
      button.title='Show placement '+(i+1)+' with cost '+cost;
      button.setAttribute('aria-label',button.title);
      button.setAttribute('aria-pressed',inspect!==null?i===inspect:s===f.state && i===f.pool.indexOf(f.state));
      button.onclick=()=>{pause();inspect=inspect===i?null:i;render();get('pool').children[i+1].focus({preventScroll:true});};
      pool.append(button);
    });
  }
}
function render() {
  const f=currentFrames()[position()], end=position()===last();
  const state=inspect!==null&&f.pool?f.pool[inspect]:f.state;
  get('cost').textContent=simulation.cost(state);
  get('best').textContent=f.best;
  get('optimal').textContent=simulation.optimal;
  get('served').textContent=simulation.served+'/'+simulation.starts.length;
  get('unserved').hidden=simulation.served===simulation.starts.length;
  const list=simulation.routes(state);
  const move = !end && (f.kind==='accept'||f.kind==='reject'||f.kind==='improve') ? f : null;
  if (routesView) showRoutes(list,state); else countyMap.update(state,list,move);
  get('map').setAttribute('aria-label',plural(state.length,'hub')+'. '+simulation.served+' of '+simulation.starts.length+' served. Cost '+simulation.cost(state)+'. Select Routes for paths.');
  get('step').textContent=unit[method]+' '+position()+' / '+last();
  get('slider').max=last();get('slider').value=position();
  get('slider').setAttribute('aria-valuetext',get('step').textContent+' · cost '+f.cost);
  const fraction=position()/Math.max(1,last());
  get('slider').style.setProperty('--percent',100*fraction+'%');
  get('cursor').setAttribute('transform','translate('+(fraction*1000)+',0)');
  get('prev').disabled=position()===0;
  get('next').disabled=end;
  get('accepted').hidden=method!=='anneal';
  get('accepted').disabled=nextAccepted()<0;
  get('play').disabled=get('slider').disabled=!last();
  get('finish').textContent=end?'Back to start':'Jump to result';
  get('finish').disabled=!last();
  describe(f,end);
}
function pause() {
  clearInterval(timer);timer=null;
  icon(get('play'),'play');
  get('play').setAttribute('aria-label','Play'); get('play').title='Play (space)';
}
function seek(i) {
  inspect=null;
  frameIndex[method]=Math.max(0,Math.min(i,last()));
  if (position()===last()) pause();
  render();
}
function play() {
  if (timer!==null) { pause(); return; }
  if (position()===last()) seek(0);
  if (!last()) return;
  icon(get('play'),'pause');get('play').title='Pause (space)';
  get('play').setAttribute('aria-label','Pause');
  timer=setInterval(()=>seek(position()+1),(method==='anneal'?370:1100)/Number(get('speed').value));
}
function changeMethod(next,final=false) {
  pause();method=next;inspect=null;
  for (const b of get('methods').children) b.setAttribute('aria-pressed',b.dataset.method===method);
  if (final) frameIndex[method]=last();
  drawCurve();render();
}
function view(routes) {
  routesView=routes;
  get('mapView').setAttribute('aria-pressed',!routes);get('routeView').setAttribute('aria-pressed',routes);
  get('mapArea').hidden=routes;get('routes').hidden=!routes;get('names').hidden=routes;
  render();
}

function dialog(title) {
  pause();
  const details=get('details');details.replaceChildren();get('dialog-title').textContent=title;
  get('overlay').setAttribute('aria-labelledby','dialog-title');
  get('overlay').showModal();
  return details;
}
function compare() {
  const content=dialog('Compare methods');
  content.append(node('p',plural(simulation.starts.length,'start')+' · '+plural(simulation.target,'hub')+' · Seed '+simulation.seed+
    ' · Optimal cost '+simulation.optimal));
  const head=node('div','','result key');
  for (const label of ['Method','Final cost','Gap']) head.append(node('span',label));
  content.append(head);
  for (const [id,frames] of Object.entries(simulation.runs).sort((a,b)=>a[1].at(-1).cost-b[1].at(-1).cost)) {
    const cost=frames.at(-1).cost, gap=cost-simulation.optimal;
    const row=node('button','','result');
    row.append(node('span',methodNames[id]),node('span',cost),node('span',gap?'+'+gap:'Optimal',gap?'':'match'));
    row.onclick=()=>{get('overlay').close();changeMethod(id,true);};
    content.append(row);
  }
  content.append(node('p','All four methods serve '+simulation.served+' of '+plural(simulation.starts.length,'request')+'. Select a method to inspect its final placement.'));
}
function randomize() {
  const content=dialog('Random counties');
  const form=node('form',''), how=node('select','');
  how.id='mode';how.setAttribute('aria-label','How to add counties');
  how.append(new Option('Replace current list','replace'),new Option('Add to current list','append'));
  const room=10-rows().length;
  how.lastChild.disabled=room===0;
  const mode=node('label','List action','field');mode.append(how);
  const field=node('label','Number of counties','field'), amount=node('input','');
  amount.id='amount';amount.type='number';amount.min='1';amount.max='10';amount.value=String(rows().length);amount.required=true;
  field.append(amount);
  how.onchange=()=>{amount.max=how.value==='append'?room:10;amount.value=how.value==='append'?room:rows().length;};
  const submit=node('button','Use random counties','primary');
  form.append(mode,field,node('p','Draw distinct counties with map coordinates. Change a party by selecting its B or R button.'),submit);
  form.onsubmit=e=>{
    e.preventDefault();
    if (how.value==='replace') get('locations').replaceChildren();
    const used=new Set(rows().map(r=>lookup.get(r.querySelector('input').value.trim().toLowerCase())));
    const choices=Lab.names.filter(n=>atlas.points[n] && !used.has(n));
    for (let j=0; j<Number(amount.value); ++j) {
      const [n]=choices.splice(Math.floor(Math.random()*choices.length),1);
      addRow(n,Math.random()<.5?'Blue':'Red');
    }
    get('overlay').close();edited();run();
  };
  content.append(form);
  amount.focus();amount.select();
}
get('help').onclick=()=>{
  const content=dialog('How it works');
  for (const [title,desc] of [
    ['Goal','Serve as many starts as possible, then minimize total county changes. Each route leads to the closest reachable hub of the same party.'],
    ['Scenario','Edit up to ten starts and five hubs. Click B or R to switch parties. Use the same seed to repeat a run.'],
    [methodNames[method],{
      hill:'Each climb picks the best improving move. Six starts give one initial climb and five restarts. The cheapest climb wins.',
      anneal:'A random move that lowers or preserves cost is accepted. For an increase Δ, acceptance is exp(−Δ/T). Temperature falls from 1 to 0.01 over 200 proposals. The current state is returned.',
      beam:'Pool successors from three placements and keep the three cheapest. Select a beam cost to inspect that placement. The result is the cheapest member of the final beam.',
      genetic:'Ten placements compete for selection. Each child combines two parents and has a 15% mutation chance. Select an individual cost to inspect its hubs and parent costs.'
    }[method]],
    ['Replay','The graph plots cost across the run. Drag along it to seek. Space toggles playback. Left and right arrows step through the run. Compare methods shows the final costs against an exact partition search.'],
    ['Map','Diamonds mark hubs and circles mark starts. A hub can also be a start. Solid lines show routes. A dashed arrow shows a proposed hub move. Green means accepted and amber means rejected. Use Routes for exact paths, including places outside the map.']
  ]) {content.append(node('h3',title),node('p',desc));}
};
get('sources').onclick=()=>{
  const c=dialog('Map credits');
  c.append(node('p','Boundaries are simplified for display. Lines follow the shortest paths from the course adjacency file. Alaska, Hawaii, Puerto Rico and the Virgin Islands use insets when needed. Some territories lack map coordinates.'));
  for (const [name,url] of [
    ['Vega Datasets · US Atlas','https://vega.github.io/vega-datasets/datasets/us_10m/'],
    ['County centers','https://github.com/btskinner/spatial'],
    ['County identifiers','https://github.com/kjhealy/fips-codes'],
    ['Additional county codes','https://github.com/fitnr/addfips']]) {
    const link=node('a',name);link.href=url;link.target='_blank';link.rel='noopener noreferrer';const line=node('p','');line.append(link);c.append(line);
  }
};
get('close').onclick=()=>get('overlay').close();
get('compare').onclick=compare;
get('random').onclick=randomize;
get('reset').onclick=()=>applyPreset('national');
get('reroll').onclick=()=>{get('seed').value=Math.floor(Math.random()*1000000);edited(false);};
get('preset').onchange=e=>applyPreset(e.target.value);
get('slots').oninput=()=>edited();get('seed').oninput=()=>edited(false);
get('less').onclick=()=>{get('slots').stepDown();edited();};
get('more').onclick=()=>{get('slots').stepUp();edited();};
get('add').onclick=()=>{const input=addRow();edited();input.focus();};
get('form').onsubmit=e=>{e.preventDefault();run();};
get('slider').oninput=e=>{pause();seek(Number(e.target.value));};
get('next').onclick=()=>{pause();seek(position()+1);};
get('accepted').onclick=()=>{pause();const i=nextAccepted();if(i>=0)seek(i);};
get('prev').onclick=()=>{pause();seek(position()-1);};
get('play').onclick=play;
get('finish').onclick=()=>{pause();seek(position()===last()?0:last());};
get('speed').onchange=()=>{if(timer!==null){pause();play();}};
get('routeView').onclick=()=>view(true);get('mapView').onclick=()=>view(false);
for (const b of get('methods').children) b.onclick=()=>changeMethod(b.dataset.method);
document.addEventListener('keydown',e=>{
  if (get('overlay').open || e.target.closest('input,select,textarea,summary') || e.altKey||e.ctrlKey||e.metaKey) return;
  if (e.code==='Space' && !e.target.closest('button')) {e.preventDefault();play();}
  if (e.key==='ArrowLeft'||e.key==='ArrowRight') {e.preventDefault();pause();seek(position()+(e.key==='ArrowLeft'?-1:1));}
});
document.addEventListener('visibilitychange',()=>{if (document.hidden) pause();});
get('counties').replaceChildren(...Lab.names.map(n=>new Option('',n)));
applyPreset('national');
})();
