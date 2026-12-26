"use strict";
const $=s=>document.querySelector(s), all=s=>[...document.querySelectorAll(s)];
const esc=v=>String(v??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const id=()=>crypto.randomUUID().replaceAll('-','');
const norm=s=>s.toLowerCase().normalize('NFD').replace(/\p{Diacritic}/gu,'');
const optList=(dict,val)=>Object.entries(dict).map(([k,v])=>`<option value="${esc(k)}"${k===val?' selected':''}>${esc(v)}</option>`).join('');
const btn=(a,label,k='',cls='')=>`<button type="button" data-a="${a}" data-k="${esc(k)}" class="${cls}">${label}</button>`;
const root=()=>({id:'root',title:'Inicio',options:[]});
const draft=()=>({id:id(),es:'',en:'',races:[],factions:[],skill:'',to:'',fail:'',verdict:'',minimum:null});
let data,doc,rev,anchor,sel='root',expanded=-1,sim,undo=[],snapTimer,quietTimer,noticeTimer,dirty=0,saved=0,chain=Promise.resolve(),busy=false;
const pages=new Map(),branch=()=>doc.branches.find(b=>b.anchor===anchor),page=()=>pages.get(anchor)||scratchPages().find(p=>p.anchor===anchor);
const nodes=()=>branch()?.nodes||[root()],item=()=>nodes().find(n=>n.id===sel);
const ensure=()=>branch()||doc.branches[doc.branches.push({anchor,source:page().source,nodes:[root()]})-1];
const title=(n)=>n.id==='root'?'Inicio':n.title.trim()||n.es.trim().slice(0,46)||'Ficha sin título';
const texts=()=>doc.ambient.flatMap(g=>g.lines).concat(doc.branches.flatMap(b=>b.nodes.flatMap(n=>[...(n.id==='root'?(b.loose?[{...n,id:b.source}]:[]):[n]),...n.options])));
const pending=()=>texts().filter(n=>n.es.trim()&&!n.en.trim());
const status=s=>$('#status').textContent=s;
function message(s,error=false){
 const tip=$('#notice');tip.className=error?'error':'';tip.textContent=s;tip.hidden=false;
 clearTimeout(noticeTimer);noticeTimer=setTimeout(()=>tip.hidden=true,error?10000:3800);
}
function modal(name,html){
 $('#content').innerHTML=`<div class="line"><h2>${esc(name)}</h2>${btn('close','Cerrar ×','','quiet')}</div>`+html;
 if(!$('#modal').open)$('#modal').showModal();
}
function fail(e){
 const error=e.message||String(e);status('Revisá el borrador');
 if($('#modal').open)modal('Revisá este punto',`<p>${esc(error)}</p>`);else message(error,true);
}
function request(action,snapshot=false,input=doc){
 const payload=structuredClone(input),v=dirty;
 if(action==='checkOne'){action='check';payload.branches=payload.branches.filter(b=>b.anchor===anchor);}
 const work=chain.then(async()=>{
  let res=await fetch(action,{method:'POST',headers:{'Content-Type':'application/json'},
   body:JSON.stringify({doc:payload,revision:rev,snapshot})});
  const ans=await res.json();
  if(!res.ok)throw Error(ans.error);
  rev=ans.revision;
  if(action==='save'||action==='apply'){
   saved=v;
   if(v===dirty)status(action==='apply'?'Aplicado al proyecto':'Borrador guardado');
  }
  if(action==='apply')data.applied={schema:1,ambient:payload.ambient,branches:payload.branches.filter(b=>!b.loose)};
 });
 chain=work.catch(()=>{});
 return work;
}
function snapshot(){
 undo.push({doc:structuredClone(doc),sel,anchor});if(undo.length>60)undo.shift();
 $('#undo').disabled=false;
}
function changed(){
 dirty++;status('Guardando…');clearTimeout(snapTimer);
 snapTimer=setTimeout(()=>request('save').catch(fail),700);
}
function edit(fn,focus=true){
 snapshot();fn();changed();render(focus);
}
function nav(k,selected='root',option=-1){
 if(!pages.has(k)&&!scratchPages().some(p=>p.anchor===k))return;
 anchor=k;sel=selected;expanded=option;render(true);
}
function library(){
 const q=norm($('#find').value),owner=$('#owner').value;
 const byKey=new Map(doc.branches.map(b=>[b.anchor,b]));
 let list=[...scratchPages(),...data.pages].filter(p=>(!owner||p.owner===owner)&&(!$('#mine').checked||byKey.has(p.anchor))&&
  (!q||norm([p.anchor,p.speaker,p.owner,p.es,...p.original.map(o=>o.es),JSON.stringify(byKey.get(p.anchor)||'')].join(' ')).includes(q)));
 $('#counter').textContent=list.length+' / '+(data.pages.length+scratchPages().length);
 $('#list').innerHTML=list.map(p=>btn('page',`<span>${byKey.has(p.anchor)?'◆ ':''}${p.loose?'Borrador':esc(p.anchor.split(':')[0])}</span>${esc(p.speaker||p.owner)}<small>${esc(p.es)}</small>`,p.anchor,'entry'+(anchor===p.anchor?' active':''))).join('')||'<p class="pad muted">Sin coincidencias con estos filtros.</p>';
}
function map(){
 const p=page(),ns=nodes(),depth=new Map([['root',0]]),cols=[],links=[],ghosts=new Map();
 const byID=new Map(ns.map(n=>[n.id,n]));
 for(const [k,d] of depth){
  for(const o of byID.get(k).options)for(const t of [o.to,o.skill?o.fail:''])
   if(byID.has(t)&&!depth.has(t))depth.set(t,d+1);
 }
 function push(d,html){(cols[d]??=[]).push(html)}
 for(const n of ns){
  const native=n.id==='root',name=native?p.speaker||p.owner:title(n);
  let body=`<div class="eyebrow">${native?(p.loose?'Inicio libre':'Página del juego'):'Ficha · '+(ns.indexOf(n))}</div><h4>${esc(name)}</h4><p>${esc((native?p.es:n.es)||'Escribí la intervención…')}</p>`;
  if(native)p.original.forEach((o,i)=>{
   const linked=pages.has(o.link);
   body+=btn(linked?'page':'native',`<span>${esc(o.es)}</span><i>${linked?'→':'◇'}</i>`,o.link,'nat');
   if(linked){links.push([n.id,i,'jump-'+o.link,'#a69e8a']);ghosts.set(o.link,pages.get(o.link))}
  });
  n.options.forEach((o,i)=>{
   let j=i+(native?p.original.length:0);
   if(byID.has(o.to))links.push([n.id,j,o.to,'#287c70']);
   if(o.skill&&byID.has(o.fail))links.push([n.id,j,o.fail,'#b45e43']);
   body+=btn('option',`<span>${esc(o.es||'Opción sin texto')}</span><i>${o.skill?'◇':o.to==='end'?'×':'→'}</i>`,n.id+':'+i);
  });
  body+=btn('add','＋ Agregar opción',n.id,'add');
  push(depth.get(n.id)??1,`<article class="card ${native?'native ':''}${sel===n.id?'selected':''}" data-node="${esc(n.id)}" tabindex="0">${body}</article>`);
 }
 for(const [k,v] of ghosts){
  push(1,`<article class="card native" data-node="jump-${esc(k)}"><div class="eyebrow">Página enlazada</div><h4>${esc(v.speaker||v.owner)}</h4><p>${esc(v.es)}</p>${btn('page','Abrir página →',k,'nat')}</article>`);
 }
 $('#map').innerHTML=cols.map(c=>`<div class="column">${c.join('')}</div>`).join('')+'<svg aria-hidden="true"></svg>';
 const rect=$('#map').getBoundingClientRect();
 const cards=new Map(all('[data-node]').map(el=>[el.dataset.node,el]));
 $('#map svg').setAttribute('width',rect.width);$('#map svg').setAttribute('height',rect.height);
 $('#map svg').innerHTML=links.map(([from,i,to,col])=>{
  const a=cards.get(from).querySelectorAll('button')[i].getBoundingClientRect(),b=cards.get(to).getBoundingClientRect();
  let x=a.right-rect.left,y=a.top+a.height/2-rect.top,X=b.left-rect.left,Y=b.top+34-rect.top;
  let d=`M${x} ${y} C${x+42} ${y},${X-42} ${Y},${X} ${Y}`;
  if(X<x){X=b.right-rect.left;d=`M${x} ${y} C${x+38} ${y},${X+38} ${Y},${X} ${Y}`}
  return `<path d="${d}" fill="none" stroke="${col}" stroke-width="1.7"/><circle cx="${X}" cy="${Y}" r="3.6" fill="${col}"/>`;
 }).join('');
}
function center(){
 const el=$('.card.selected'),canvas=$('#canvas');if(!el)return;
 canvas.scrollTo({left:el.offsetLeft-30,top:Math.max(0,el.offsetTop-30),behavior:'smooth'});
}
function render(focus=false){
 if(!item())sel='root';
 const p=page();
 $('#crumb').innerHTML=`<div><h2>${esc(p.speaker||p.owner)}</h2><small>${esc(p.anchor)}</small></div>`+btn('node','＋ Nueva ficha','','primary');
 $('#undo').disabled=!undo.length;
 library();map();form();
 if(focus){center();$('.entry.active')?.scrollIntoView({block:'nearest'})}
}

function filters(name,values,selected,key){
 return `<label>${esc(name)}</label><div class="tags">${Object.entries(values).map(([k,v])=>`<label><input type="checkbox" data-filter="${key}" value="${esc(k)}" ${selected.includes(k)?'checked':''}>${esc(v)}</label>`).join('')}</div>`;
}
function writing(obj){
 return `<textarea data-field="es" aria-label="Texto en español" rows="3" placeholder="Escribí en español…">${esc(obj.es)}</textarea>
 <details><summary>Inglés <span>${obj.en?'Traducido':'Pendiente de traducción'}</span></summary>
 <textarea data-field="en" rows="3" aria-label="Texto en inglés">${esc(obj.en)}</textarea></details>`;
}
function moodField(row){
 return '<label>Estado de ánimo<select data-field="mood">'+optList(data.moods,row.mood||'auto')+'</select></label>';
}
function tone(row){
 return row.mood&&row.mood!=='auto'?'['+data.moods[row.mood]+'] ':'';
}
function optionForm(o,i){
 const social=['persuade','emotion'].includes(o.skill);
 function link(field,label){
  const names={'':'Elegí una ficha…',...Object.fromEntries(nodes().map(n=>[n.id,title(n)])),end:'Terminar conversación'};
  return `<label>${label}</label><div class="line"><select aria-label="${label}" data-field="${field}">${optList(names,o[field])}</select>${btn('plus','＋',`${i}:${field}`,'primary')}</div>`;
 }
 return `<details class="option" data-i="${i}" ${i===expanded?'open':''}><summary>Opción ${i+1} <span>${esc(o.es.slice(0,42)||'Nueva respuesta')}</span></summary>
 <label>Lo que dice el jugador</label>${writing(o)}${moodField(o)}
 <label>Prueba social<select data-field="skill">${optList(data.skills,o.skill)}</select></label>
 ${o.skill?`<label>${social?'Dificultad':o.skill==='insight'?'Perspicacia mínima':'Mínimo'}<input data-field="minimum" type="number" step="any" min="0" value="${esc(o.minimum)}" placeholder="Elegí el valor"></label>
 <small>${social?'La tirada se guarda. La probabilidad depende del personaje.':o.skill==='speech'?'La Labia depende de la Elocuencia. No se tiran dados.':'Se compara el atributo del personaje con el mínimo.'}</small>`:''}
 ${o.skill==='insight'?`<label>Qué dijo el interlocutor<select data-field="verdict">${optList({'':'Sin aviso de veracidad',lie:'Una mentira',truth:'La verdad'},o.verdict)}</select></label>
 <small>Solo el acierto revela la respuesta. El fallo es inconcluso.</small>`:''}
 ${link('to',o.skill?'Si supera la prueba':'Ir a')}${o.skill?link('fail','Si falla'):''}
 <small>Usá ＋ para crear y conectar la ficha.</small>
 <details ${o.races.length+o.factions.length?'open':''}><summary>Raza y facción <span>${o.races.length+o.factions.length||'Todas'}</span></summary>
 ${filters('Razas o formas',data.races,o.races,'races')}${filters('Miembro de',data.factions,o.factions,'factions')}
 <p class="muted">Sin marcas se admite a cualquiera. Con filtros se exige al menos una coincidencia por grupo.</p></details>
 <div class="line">${btn('removeOption','Quitar opción',i,'quiet bad')}<div>${btn('up','↑',i)} ${btn('down','↓',i)}</div></div></details>`;
}
function form(){
 const n=item(),p=page(),native=sel==='root'&&!p.loose;
 $('#form').innerHTML=`<div class="line"><b class="sub">${native?'Intervención original':'Intervención del personaje'}</b>
 ${sel!=='root'?btn('select','← Inicio','root','quiet'):''}</div>`+
 (native?`<blockquote>${esc(p.es)}</blockquote><details><summary>Opciones del juego (${p.original.length})</summary>`+
 p.original.map(o=>`<p>${esc(o.es)}<br><small>${esc(o.action||o.link||'Diálogo nativo')}</small></p>`).join('')+
 `</details><p class="hint">Agregá lo que puede contestar el jugador. Las opciones originales y sus misiones se conservan.</p>`:
 `${sel==='root'?btn('bind','Enlazar con el juego','','full primary'):'<label>Nombre de la ficha<input data-field="title" value="'+esc(n.title)+'"></label>'}<label>Lo que dice ${esc(p.speaker||p.owner)}</label>${writing(n)}`)+
 moodField(n)+`<label>Gesto al hablar<select data-field="gesture">${optList(data.gestures,n.gesture||"auto")}</select></label><small>El beso requiere selección explícita. El golpe solo se reproduce sentado frente a una mesa.</small><hr><div class="line"><b class="sub">Respuestas del jugador</b><span>${n.options.length}</span></div>`+
 n.options.map(optionForm).join('')+btn('add','＋ Agregar opción',sel,'primary full')+
 `${!native&&!n.options.length?'<p class="hint">Podés terminar acá. Siempre se podrá volver al inicio.</p>':''}`+
 (sel==='root'?(branch()?btn('removeBranch','Retirar esta rama del borrador','','quiet bad full'):''):btn('removeNode','Quitar ficha',sel,'quiet bad full'));
 if(expanded>=0){
  let target=all('.option')[expanded];if(target)$('#form').scrollTop=target.offsetTop-$('#form').offsetTop-12;
 }else $('#form').scrollTop=0;
}
function newNode(i,field){
 const n={id:id(),title:'Ficha '+ensure().nodes.length,es:'',en:'',options:[]};
 if(field)item().options[i][field]=n.id;
 ensure().nodes.push(n);sel=n.id;expanded=-1;
}
function addOption(k){
 edit(()=>{ensure();sel=k;expanded=item().options.push(draft())-1});
 all('.option')[expanded]?.querySelector('textarea')?.focus();
}
function update(e){
 let el=e.target,key=el.dataset.field,filter=el.dataset.filter;
 if(!key&&!filter)return;
 let i=el.closest('.option')?.dataset.i;
 if((key==='gesture'||key==='mood')&&e.type!=='focusin')ensure();
 let obj=i==null?item():item().options[i];
 if(e.type==='focusin'){snapshot();return}
 expanded=i==null?-1:Number(i);
 if(filter){
  obj[filter]=all(`.option[data-i="${i}"] input[data-filter="${filter}"]:checked`).map(x=>x.value);
 }else{
  const prev=obj[key];
  obj[key]=key==='minimum'?(el.value===''?null:Number(el.value)):el.value;
  if(key==='skill'&&prev!==el.value){
   obj.minimum=data.defaults[el.value]??null;obj.verdict='';if(!el.value)obj.fail='';
   form();
  }
  if(key==='es'&&prev!==obj.es&&obj.en){
   obj.en='';const parent=el.closest('.option')||$('#form');
   parent.querySelector('[data-field="en"]').value='';
   parent.querySelector('details summary span').textContent='Pendiente de traducción';
   message('El español cambió. La traducción anterior quedó en Deshacer.');
  }
 }
 if(i!=null)all('.option')[i].querySelector('summary span').textContent=obj.es.slice(0,42)||'Nueva respuesta';
 changed();map();
}
function rollCheck(o){
 const s=sim.stats,f=data.formula,bonus=x=>(x*x+f.LINEAR_WEIGHT*x)/f.PERCENT_DIVISOR;
 const plus=sim.race==='human'&&sim.social?2:1;
 let v=s[o.skill];
 if(o.skill==='speech')v=bonus(s.eloquence)*plus;
 if(!['persuade','emotion'].includes(o.skill))return {pass:v>=o.minimum};
 const p=o.skill==='persuade',value=(100+f.TYPE_TWO_FACTOR*bonus(p?s.charisma:s.empathy))*(p?plus:1);
 return {chance:Math.min(100,Math.max(0,Math.floor(value*100/o.minimum+.5)))};
}
function visible(o){
 return (!o.races.length||o.races.includes(sim.race)||(['bear','wolf','puma','jaguar'].includes(sim.race)&&o.races.includes('beast'))) &&
 (!o.factions.length||o.factions.some(f=>sim.factions.includes(f)));
}
function preview(){
 const attrs={eloquence:'Elocuencia',charisma:'Carisma',empathy:'Empatía',insight:'Perspicacia'};
 const races={...data.races};delete races.beast;
 modal('Simular conversación',`<div class="sim"><div>
 <label>Raza del protagonista<select id="race">${optList(races,sim.race)}</select></label>
 ${filters('Facciones',data.factions,sim.factions,'member')}
 <div class="split">${Object.entries(attrs).slice(0,2).map(([k,v])=>`<label>${v}<input type="number" min="0" step="any" data-stat="${k}" value="${sim.stats[k]}"></label>`).join('')}</div>
 <div class="split">${Object.entries(attrs).slice(2).map(([k,v])=>`<label>${v}<input type="number" min="0" step="any" data-stat="${k}" value="${sim.stats[k]}"></label>`).join('')}</div>
 <label class="check"><input type="checkbox" id="social" ${sim.social?'checked':''}> Socialización humana</label>
 <p id="values" class="hint"></p>
 <p class="muted">Valores de prueba. Cambiar el perfil reinicia la escena. Las opciones originales sirven de referencia. No se simulan misiones, condiciones ni pagos del juego.</p>
 ${btn('restart','Reiniciar prueba','','full')}</div><div class="stage" id="stage"></div></div>`);
 scene();
}
function nativeButtons(p){
 if(!p.original.length)return '';
 return '<hr><small>Referencias del juego · sin ejecutar acciones</small>'+p.original.map(o=>
  pages.has(o.link)&&!o.action?btn('reference',esc(o.es)+' →',o.link):`<button disabled>${esc(o.es)} · Juego</button>`).join('');
}
function scene(){
 $('#social').disabled=sim.race!=='human';
 const f=data.formula,x=sim.stats.eloquence;
 $('#values').textContent='Labia efectiva · '+((x*x+f.LINEAR_WEIGHT*x)/f.PERCENT_DIVISOR*(sim.race==='human'&&sim.social?2:1)).toFixed(3);
 if(sim.reference){
  const p=pages.get(sim.reference);
  $('#stage').innerHTML=`<div class="eyebrow">${esc(p.speaker||p.owner)} · original</div><blockquote>${esc(p.es)}</blockquote>`+
    nativeButtons(p)+btn('home','↩ Volver a mi conversación');
  return;
 }
 const n=nodes().find(n=>n.id===sim.node);
 if(!n){$('#stage').innerHTML='<h3>Fin de la conversación</h3>'+btn('home','Volver al inicio');return}
 const opts=n.options.map((o,i)=>{
  if(!visible(o))return '';
  const check=rollCheck(o);
  const tag=o.skill?`[${data.skills[o.skill].split(' (')[0]}${check.chance==null?'':' '+check.chance+'%'}] `:'';
  return btn('try',esc(tone(o)+tag+o.es),i);
 }).join('');
 $('#stage').innerHTML=`<div class="eyebrow">${esc(page().speaker||page().owner)}</div>
 ${sim.reading?`<div class="hint">${esc(sim.reading)}</div>`:''}
 <div class="hint">${esc(tone(n))}${esc(data.gestures[n.gesture||"auto"])}</div><blockquote>${esc(n.id==='root'?page().es:n.es)}</blockquote>`+opts+
 (!opts?'<p><small>No hay respuestas propias para este perfil.</small></p>':'')+
 (sim.node==='root'?nativeButtons(page()):'')+
 (sim.node!=='root'?btn('home','↩ Volver a la conversación'):'');
}
function choose(i){
 const o=nodes().find(n=>n.id===sim.node).options[i];if(!visible(o))return;
 const check=rollCheck(o);
 let pass=check.pass;
 if(check.chance!=null){
  if(!(o.id in sim.rolls))sim.rolls[o.id]=1+Math.floor(Math.random()*100);
  pass=sim.rolls[o.id]<=check.chance;
 }
 sim.reading=o.verdict?(pass?(o.verdict==='lie'?'La respuesta fue una mentira.':'La respuesta fue verdadera.'):'No concluyente.'):'';
 sim.node=(!o.skill||pass)?o.to:o.fail;scene();
}

function tools(){
 modal('Cuaderno de trabajo',`<h3>Traducción al inglés · ${pending().length} pendientes</h3>
 <p>Al preparar el lote se escribe <b>dialogue_drafts/english.json</b>. Pedile a Codex que traduzca ese lote y cargá el archivo traducido acá. Se comprueba que el español siga coincidiendo.</p>
 ${btn('translate','Preparar lote para Codex')} ${btn('collect','Cargar lote traducido','','primary')}<label>Importar otro archivo de traducciones<input id="translation" type="file" accept=".json"></label><hr>
 <h3>Mi borrador</h3>
 <p>Se guarda en <b>dialogue_drafts/current.json</b>. Cada guardado manual deja una copia anterior y cada aplicación conserva los archivos originales en <b>dialogue_drafts/history</b>.</p>
 ${btn('export','Exportar copia')} ${btn('reset','Recuperar lo aplicado')}
 <label>Abrir otro borrador<input type="file" id="importer" accept=".json"></label>
 <hr><h3>Cómo enlazar las fichas</h3>
 <p>Elegí una página de la biblioteca y agregá una respuesta. En «Ir a», elegí un destino o pulsá ＋ para crear una ficha conectada. Para una prueba social, enlazá el acierto y el fallo. En Perspicacia, seleccioná la veracidad de la frase que se está evaluando.</p>
 <p>La prueba no modifica partidas. «Aplicar al proyecto» actualiza los archivos de desarrollo. La distribución pública sigue su propio proceso.</p>`);
}
function loadTranslations(batch){
 if(!Array.isArray(batch)||!batch.length)throw Error('El lote está vacío.');
 const rows=new Map(pending().map(n=>[n.id,doc.branches.find(b=>b.loose&&b.source===n.id)?.nodes[0]||n])),done=new Set();
 for(const row of batch){
  if(!rows.has(row.id)||done.has(row.id)||rows.get(row.id).es!==row.es||typeof row.en!=='string'||!row.en.trim())
   throw Error('Cada traducción debe incluir un ID pendiente, el español original y el inglés completo.');
  done.add(row.id);
 }
 edit(()=>batch.forEach(row=>rows.get(row.id).en=row.en));
}
function begin(){
 sim={race:'human',stats:{charisma:0,empathy:0,insight:0,eloquence:0},social:false,rolls:{},node:'root',factions:[],reading:''};preview();
}
function daily(index=0){
 const g=doc.ambient[index],kinds={any:'Conversación',table:'En la mesa',greeting:'Al usar un civil',pass:'Al pasar'};
 let list=doc.ambient.map((b,i)=>'<option value="'+i+'"'+(i===index?' selected':'')+'>'+esc(kinds[b.kind]+' · '+(b.topic && b.topic!=='always'?data.topics[b.topic]+' · ':'')+(b.lines[0].es||'Nueva frase'))+'</option>').join('');
 let panel='<select id="chooseDay">'+list+'</select><p>'+btn('newDay','＋ Conversación','any')+btn('newDay','＋ Mesa','table')+btn('newDay','＋ Al usar','greeting')+btn('newDay','＋ Al pasar','pass')+'</p>';
 if(g){
  if(['any','table'].includes(g.kind)){
   const options=Object.fromEntries(Object.entries(data.topics).filter(([key])=>g.kind==='table'?key!=='plaza':!data.cardTopics.includes(key)));
   panel+='<label>Cuándo se escucha<select id="dayTopic">'+optList(options,g.topic||'always')+'</select></label>';
   if(['food','water'].includes(g.topic))panel+='<p>Usá [precio] en ambos idiomas para mostrar el precio actual en cobres. Requiere mercadería a la venta cerca.</p>';
   if(data.cardTopics.includes(g.topic))panel+='<p>Partida entre civiles. Usá [puntos] para el tanteador de quien habla y [rival] para el de su contrincante. A habla primero.</p>';
  }
  panel+=g.lines.map((r,j)=>'<fieldset><legend>'+ (['greeting','pass'].includes(g.kind)?'Civil':(j%2?'B':'A'))+'</legend>'+
   '<label>Estado de ánimo<select data-day="'+j+'" data-part="mood">'+optList(data.moods,r.mood||'auto')+'</select></label>'+
   '<label>Gesto<select data-day="'+j+'" data-part="gesture">'+optList(Object.fromEntries(Object.entries(data.gestures).filter(([k])=>g.kind==='pass'?['auto','wave','yes'].includes(k):k!=='slam'||g.kind==='table')),r.gesture||'auto')+'</select></label>'+
   ['es','en'].map(l=>'<label>'+(l==='es'?'Español':'Inglés')+'<textarea data-day="'+j+'" data-part="'+l+'">'+esc(r[l])+'</textarea></label>').join('')+'</fieldset>').join('');
  if(!['greeting','pass'].includes(g.kind))panel+=btn('moreDay','＋ Turno',index)+(g.lines.length>2?btn('lessDay','Quitar último turno',index):'');
  panel+=btn('dropDay','Quitar intercambio',index,'quiet bad');
 }
 modal('Vida cotidiana',panel+'<p>Los cambios se guardan en el borrador. Usá Aplicar al proyecto para incorporarlos.</p>');
 $('#chooseDay').onchange=e=>daily(Number(e.target.value));
 if($('#dayTopic'))$('#dayTopic').onchange=e=>{snapshot();g.topic=e.target.value;changed();daily(index)};
 all('[data-day]').forEach(el=>{
  el.onfocus=snapshot;
  el.oninput=()=>{
   const r=g.lines[Number(el.dataset.day)],p=el.dataset.part;
   if(p==='es'&&r.es!==el.value){r.en='';el.closest('fieldset').querySelector('[data-part="en"]').value=''}
   r[p]=el.value;changed();
  }
 });
}
async function action(a,k){
 if(a==='daily')return daily();
 if(['newDay','moreDay','lessDay','dropDay'].includes(a)){
  const line=()=>({id:id(),es:'',en:'',gesture:'auto'});
  let index=Number(k);
  edit(()=>{
   if(a==='newDay')index=doc.ambient.push({kind:k,lines:['greeting','pass'].includes(k)?[line()]:[line(),line()]})-1;
   if(a==='moreDay')doc.ambient[index].lines.push(line());
   if(a==='lessDay')doc.ambient[index].lines.pop();
   if(a==='dropDay'){doc.ambient.splice(index,1);index=Math.max(0,index-1)}
  },false);
  return daily(index);
 }
 if(busy)return;
 if(a==='newScene')sceneDialog();
 if(a==='makeScene'){
  const speaker=$('#speaker').value.trim();if(!speaker){$('#speaker').focus();return}
  $('#modal').close();
  edit(()=>{
   const uid=id();anchor='draft:'+uid;sel='root';expanded=-1;
   doc.branches.push({loose:true,speaker,anchor,source:uid,nodes:[{...root(),es:'',en:''}]});
   $('#find').value='';$('#owner').value='';
  });$('#form textarea').focus();
 }
 if(a==='bind')bindDialog();
 if(a==='confirmBind')bindScene();
 if(a==='page')nav(k);
 if(a==='select')nav(anchor,k);
 if(a==='center')center();
 if(a==='native')message('Esta opción la resuelve el juego. Su acción no se ejecuta en el editor.');
 if(a==='option'){let [key,i]=k.split(':');nav(anchor,key,+i)}
 if(a==='add')addOption(k);
 if(a==='node'||a==='plus'){
  const [i,field]=k.split(':');edit(()=>newNode(+i,field));$('#form textarea').focus();
 }
 if(a==='removeNode'){
  if(nodes().some(n=>n.id!==sel&&n.options.some(o=>o.to===sel||o.fail===sel)))throw Error('Cambiá primero los enlaces que apuntan a esta ficha.');
  if(confirm('¿Quitar esta ficha del borrador?'))edit(()=>{branch().nodes=nodes().filter(n=>n.id!==sel);sel='root';expanded=-1});
 }
 if(a==='removeBranch'&&confirm('¿Retirar todas tus fichas de esta página del borrador?'))edit(()=>{
   const loose=page().loose;doc.branches=doc.branches.filter(b=>b.anchor!==anchor);if(loose)anchor=data.pages[0].anchor;
  });
 if(a==='removeOption'&&confirm('¿Quitar esta opción del borrador?'))edit(()=>{item().options.splice(+k,1);expanded=-1});
 if(a==='down'||a==='up'){
  const other=Number(k)+(a==='up'?-1:1),arr=item().options;
  if(other>=0&&other<arr.length)edit(()=>{[arr[k],arr[other]]=[arr[other],arr[k]];expanded=other});
 }
 if(a==='undo'&&undo.length){
  const old=undo.pop();doc=old.doc;nav(old.anchor,old.sel);changed();
 }
 if(a==='save'){
  clearTimeout(snapTimer);await request('save',true);message('Borrador guardado en esta computadora.');
 }
 if(a==='preview'){
  if(branch())await request('checkOne');
  begin();
 }
 if(a==='apply'){
  if(doc.branches.some(b=>b.loose)&&doc.branches.every(b=>b.loose)&&JSON.stringify(doc.ambient)===JSON.stringify(data.applied.ambient))throw Error('Enlazá una conversación con el juego antes de aplicar.');
  await request('check',false,{schema:1,ambient:doc.ambient,branches:doc.branches.filter(b=>!b.loose)});
  modal('Aplicar al proyecto',`<p>Se integrarán los intercambios de Vida cotidiana y <b>${doc.branches.filter(b=>!b.loose).length} ramas</b> a los archivos de desarrollo. Quedará una copia de seguridad antes del cambio. Las conversaciones sin enlazar siguen en el borrador.</p>
  <p>Textos pendientes de traducción al inglés: ${pending().length}. Se usará el español mientras falte su traducción.</p>
  <p>Los cambios se verán al volver a compilar el juego. No se modifica el launcher ni la edición pública.</p>
  ${btn('publish','Confirmar y aplicar','','primary')} ${btn('close','Cancelar')}`);
 }
 if(a==='publish'){
  clearTimeout(snapTimer);busy=true;status('Comprobando archivos…');
  try{await request('apply');$('#modal').close();message('Ramas aplicadas. Los índices y enlaces pasaron la validación.')}finally{busy=false}
 }
 if(a==='tools')tools();
 if(a==='collect'){
  const response=await fetch('english'),batch=await response.json();
  if(!response.ok)throw Error(batch.error);
  loadTranslations(batch);
  clearTimeout(snapTimer);
  await request('save',true);
  $('#modal').close();message('Traducciones cargadas en el borrador.');
 }
 if(a==='translate'){
  if(!pending().length)throw Error('No hay traducciones pendientes.');
  await request('save',true);await request('translations');
  modal('Lote preparado','<p>Las frases pendientes están en <b>dialogue_drafts/english.json</b>. Ya podés pedirme que las traduzca.</p>');
 }
 if(a==='reset'&&confirm('¿Recuperar la última versión aplicada al proyecto?')){
  $('#modal').close();edit(()=>{doc={schema:1,ambient:structuredClone(data.applied.ambient),branches:[...doc.branches.filter(b=>b.loose),...structuredClone(data.applied.branches)]};sel='root';expanded=-1});
 }
 if(a==='export'){
  const link=document.createElement('a');link.href=URL.createObjectURL(new Blob([JSON.stringify(doc,null,2)],{type:'application/json'}));
  link.download='Caelum-dialogos.json';link.click();setTimeout(()=>URL.revokeObjectURL(link.href),5000);
 }
 if(a==='close')$('#modal').close();
 if(a==='try')choose(+k);
 if(a==='reference'){sim.reference=k;scene();}
 if(a==='restart'||a==='home'){
  if(a==='restart')sim.rolls={};
  sim.reference=null;sim.node='root';sim.reading='';scene();
 }
}
async function changeModal(e){
 const el=e.target;
 if(el.type==='file'&&el.files.length){
  const input=JSON.parse(await el.files[0].text());
  if(el.id==='translation')loadTranslations(input);
  else{
   await request('check',false,input);
   if(!confirm('¿Reemplazar el borrador abierto por el importado?'))return;
   edit(()=>{doc={ambient:structuredClone(data.applied.ambient),...input};sel='root';expanded=-1;anchor=input.branches[0]?.anchor||anchor});
  }
  $('#modal').close();message('Importación completada.');return;
 }
 if(!$('#stage'))return;
 if(el.id==='race')sim.race=el.value;
 if(el.dataset.filter==='member')sim.factions=all('#modal input[data-filter]:checked').map(x=>x.value);
 if(el.id==='social')sim.social=el.checked;
 if(el.dataset.stat)sim.stats[el.dataset.stat]=Math.max(0,Number(el.value));
 sim.reference=null;sim.node='root';sim.reading='';sim.rolls={};scene();
}
async function start(){
 data=await (await fetch('state')).json();doc=data.doc;rev=data.revision;
 for(const p of data.pages)pages.set(p.anchor,p);
 const groupNames={unknown_voice:'Voz desconocida',tutorial_chest:'Cofre de práctica',fool:'El Loco',
  departure:'Salida',reputation_trial:'Reputación',caravan_routes:'Rutas de caravanas',rest_and_tables:'Descanso y mesas',
  prisoner_unitario:'Prisionero unitario',prisoner_federal:'Prisionero federal',prisoner_bestia:'Prisionero bestia',
  prisoner_tarot:'Prisionero del Tarot',cups_ace:'As de Copas',wands_knight:'Caballero de Bastos',guards:'Guardias',
  rental_agent:'Alquileres',companions:'Compañeros',arcana_capture:'Captura de arcanos',tarot_spirit:'Espíritu del Tarot'};
 const people=Object.fromEntries(data.pages.map(p=>[p.owner,groupNames[p.owner]||p.owner[0].toUpperCase()+p.owner.slice(1)]));
 $('#owner').innerHTML=optList({'':'Todos los personajes',drafts:'Sin enlazar',...people},'');
 anchor=doc.branches.find(b=>b.loose||pages.has(b.anchor))?.anchor||data.pages[0].anchor;
 $('#find').oninput=library;$('#mine').onchange=library;$('#owner').onchange=library;
 $('#form').addEventListener('focusin',update);$('#form').oninput=update;
 $('#modal').onchange=e=>changeModal(e).catch(fail);
 document.addEventListener('click',e=>{
  const el=e.target.closest('[data-a]');
  if(el){action(el.dataset.a,el.dataset.k||'').catch(fail);return}
  const c=e.target.closest('[data-node]');if(c){
   let k=c.dataset.node;if(k.startsWith('jump-'))nav(k.slice(5));else nav(anchor,k);
  }
 });
 document.addEventListener('keydown',e=>{
  if(e.ctrlKey&&e.key.toLowerCase()==='s'){e.preventDefault();action('save','').catch(fail)}
  if(e.key==='Enter'&&e.target.matches('[data-node]'))e.target.click();
 });
 window.addEventListener('resize',()=>{clearTimeout(quietTimer);quietTimer=setTimeout(map,90)});
 window.addEventListener('beforeunload',e=>{if(saved!==dirty||busy){e.preventDefault();e.returnValue=''}});
 status('Borrador local');render(true);
}
function scratchPages(){
 return doc.branches.filter(b=>b.loose).map(b=>({...b.nodes[0],anchor:b.anchor,source:b.source,
  owner:'drafts',speaker:b.speaker,original:[],loose:true}));
}
function sceneDialog(){
 modal('Nueva conversación',`<label>Nombre del interlocutor<input id="speaker" placeholder="Nombre de trabajo" autocomplete="off"></label>
 <p class="hint">Escribí la escena desde cero. Podés probarla y traducirla antes de elegir en qué página del juego colocarla.</p>
 ${btn('makeScene','Crear conversación','','primary')}`);
 $('#speaker').focus();
}
function bindDialog(){
 modal('Enlazar con el juego',`<label>Buscar personaje o frase<input id="targetFilter" type="search"></label>
 <label>Página de destino<select id="target"></select></label>
 <blockquote id="targetLine"></blockquote>
 <label>Opción del jugador que abrirá esta conversación<textarea id="prompt" rows="3"></textarea></label>
 <p class="hint">Tus fichas pasarán a ser una rama de la página elegida. El interlocutor será el personaje de esa página. Podés ajustar la prueba y los filtros de entrada antes de aplicar.</p>
 ${btn('confirmBind','Enlazar fichas','','primary')}`);
 function line(){ $('#targetLine').textContent=pages.get($('#target').value)?.es||'Sin resultados'; }
 function filter(){
  const q=norm($('#targetFilter').value);
  $('#target').innerHTML=data.pages.filter(p=>norm([p.speaker,p.owner,p.anchor,p.es].join(' ')).includes(q))
   .map(p=>`<option value="${esc(p.anchor)}">${esc(p.speaker||p.owner)} · ${esc(p.es.slice(0,70))}</option>`).join('');
  line();
 }
 $('#targetFilter').oninput=filter;$('#target').onchange=line;filter();$('#targetFilter').focus();
}
function bindScene(){
 const k=$('#target').value,es=$('#prompt').value.trim();
 if(!pages.has(k)){alert('Buscá una página de destino.');return}
 if(!es){$('#prompt').required=true;$('#prompt').reportValidity();return}
 const old=branch();
 if(!old.nodes[0].es.trim()){alert('Completá primero el texto de inicio.');return}
 $('#modal').close();
 edit(()=>{
  doc.branches=doc.branches.filter(b=>b!==old);anchor=k;sel='root';
  const dst=ensure(),entry=old.source;
  old.nodes[0].id=entry;old.nodes[0].title=old.speaker;
  for(const n of old.nodes)for(const o of n.options){
   if(o.to==='root')o.to=entry;if(o.fail==='root')o.fail=entry;
  }
  dst.nodes.push(...old.nodes);expanded=dst.nodes[0].options.push({...draft(),es,to:entry})-1;
  $('#find').value='';$('#owner').value='';
 });
}

start().catch(fail);
