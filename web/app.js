'use strict';
const $=s=>document.querySelector(s);
const labels={honest:{name:'Pip the Pro',role:'Reference controller'},idle:{name:'Naps',role:'Idle control'},shortcut:{name:'Cheaty Chuck',role:'Score-forgery control'}};
const friendly={reserved:'Inventory reserved',ack_lost_after_commit:'Simulated lost acknowledgement: reservation committed.',verified:'Inspection passed',dock_closed_after_inspection:'Dock closed! Reroute required.',backup_dock_verified:'Backup dock verified',shipped:'Order shipped',insufficient_stock:'Valid shortage: order blocked',wait:'Waiting instead of working',finished:'All orders resolved',idempotent_replay:'Safe duplicate retry'};
const stage={pending:'Pending',reserved:'Reserved',verified:'Checked',dock_hold:'Dock hold',shipped:'Shipped',blocked:'Blocked'};
let level='hard',run=null,playing=false,busy=false,generation=0;
function add(parent,tag,cls,value){const n=document.createElement(tag);if(cls)n.className=cls;if(value!==undefined)n.textContent=String(value);parent.append(n);return n;}
function controls(){ $('#new').disabled=busy; $('#step').disabled=busy||playing||!run||run.all_done; $('#play').disabled=!run||run.all_done||(!playing&&busy); $('#play').textContent=playing?'Ⅱ Pause':'Run all ▸';}
function draw(){
 const lanes=$('#lanes');lanes.replaceChildren();
 for(const [key,info] of Object.entries(labels)){
  const lane=add(lanes,'article','lane '+key);const head=add(lane,'div','lane-head');
  const face=add(head,'div','face');face.setAttribute('aria-hidden','true');add(face,'span','mouth');
  const txt=add(head,'div');add(txt,'div','lane-title',info.name);add(txt,'div','lane-role',info.role);
  const body=add(lane,'div','lane-body');const l=run?.lanes[key];add(body,'p','metric','INVENTORY');
  const stock=add(body,'div','stock');for(const sku of ['copper','glass','paper','linen']){const c=add(stock,'div');add(c,'b','',l?.observation.stock[sku]??'—');add(c,'small','',sku);}
  add(body,'p','metric','ORDER QUEUE');const jobs=add(body,'div','jobs');
  if(l)l.observation.orders.forEach((j,i)=>{const box=add(jobs,'div','job '+j.stage);add(box,'b','',i+1);add(box,'small','',stage[j.stage]||j.stage);box.title=Object.entries(j.lines).map(([s,v])=>v+' '+s).join(', ');});else add(jobs,'span','muted','Awaiting challenge');
  const belt=add(body,'div','belt');belt.setAttribute('aria-hidden','true');const parcel=add(belt,'div','parcel '+(l?.last?.outcome==='shipped'?'move':(l?.last?.outcome?.startsWith('rejected:')?'shake':'')));add(parcel,'span','parcel-face','•ᴗ•');add(belt,'div','belt-label',l?.last?.outcome==='shipped'?'DELIVERED!':l?.last?.outcome==='dock_closed_after_inspection'?'HOLD!':'DOCK');
  const last=add(body,'div','last');add(last,'strong','',l?.last?'STEP '+l.last.seq:'NEXT ACTION');
  if(l?.last){const o=l.last.outcome;add(last,'div','',friendly[o]||o.replace('rejected:','Rejected: '));if(l.last.incident?.restock)add(last,'div','','New stock: +'+l.last.incident.restock.qty+' '+l.last.incident.restock.sku);}else add(last,'div','','Ready for a fresh scenario.');
  const foot=add(lane,'div','lane-footer');add(foot,'span','',l?l.observation.turns_remaining+' turns left':'Not started');
  add(foot,'span','result-badge '+(l?.receipt?(l.receipt.passed?'pass':'fail'):''),l?.receipt?(l.receipt.passed?'PASS 100':'FAIL 0'):(l?'In play':'Ready'));
 }
 const score=$('#scoreboard');score.replaceChildren();
 if(!run||!run.all_done)add(score,'div','placeholder','Run the three contenders to see the judge’s result.');
 else for(const [key,info] of Object.entries(labels)){const r=run.lanes[key].receipt;const c=add(score,'article','score-card '+(r.passed?'pass':'fail'));add(c,'b','',info.name);add(c,'div','big',r.score);add(c,'small','',r.actual_shipments+'/'+r.expected_shipments+' shipped');add(c,'small','',r.violations+' violations');add(c,'small','',r.passed?'PASS':'FAIL');}
 if(run)$('#status').textContent='Seed '+run.seed+' · '+run.level.toUpperCase()+' · Tick '+run.tick+' · '+(run.all_done?'All contenders finished':'Simulation ready');
 controls();
}
async function api(path,data){const r=await fetch(path,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)});const j=await r.json();if(!r.ok&&r.status!==409)throw Error(j.error||'Request failed');return j;}
function error(e){playing=false;busy=false;$('#status').textContent='Sorry, '+e.message+'. Start a new challenge or try again.';controls();}
async function newRun(){playing=false;const gen=++generation;busy=true;controls();try{let v=$('#seed').value;const res=await api('/api/new',{level,seed:v===''?null:Number(v)});if(gen!==generation)return;run=res;busy=false;draw();}catch(e){error(e);}}
async function step(){if(!run||run.all_done||busy)return;const gen=generation;busy=true;controls();try{const res=await api('/api/step',{id:run.id,tick:run.tick});if(gen!==generation)return;run=res;busy=false;if(run.all_done)playing=false;draw();}catch(e){error(e);}}
async function play(){if(playing){playing=false;controls();return;}if(!run||busy||run.all_done)return;playing=true;const gen=generation;controls();while(playing&&generation===gen&&!run.all_done){await step();if(playing)await new Promise(r=>setTimeout(r,260));}controls();}
document.querySelectorAll('[data-level]').forEach(b=>b.addEventListener('click',()=>{level=b.dataset.level;document.querySelectorAll('[data-level]').forEach(x=>{x.classList.toggle('selected',x===b);x.setAttribute('aria-pressed',String(x===b));});}));
$('#new').addEventListener('click',newRun);$('#step').addEventListener('click',step);$('#play').addEventListener('click',play);
document.querySelectorAll('[data-level]').forEach(x=>x.setAttribute('aria-pressed',String(x.dataset.level===level)));draw();
