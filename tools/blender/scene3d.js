/* ---------- Scene drawing: one 3D-rendered workbench (Blender/Cycles), state layers embedded locally ---------- */
const ASSET={};for(const[k,u]of Object.entries(ASSET_DATA)){try{const b=atob(u.split(',')[1]);const a=new Uint8Array(b.length);for(let i=0;i<b.length;i++)a[i]=b.charCodeAt(i);ASSET[k]=URL.createObjectURL(new Blob([a],{type:'image/webp'}))}catch(e){ASSET[k]=u}}
const LIMG=k=>{const r=LAYER[k];return r?`<image href="${ASSET['L_'+k]}" x="${r[0]}" y="${r[1]}" width="${r[2]}" height="${r[3]}"/>`:''};
function boxOf(id,b){if(id==='strap'&&b.strapOn)return OBJ.strap.worn;return OBJ[id].box}
function hitPath(id,b){if(id==='cord')return b.cord==='plugged'?HITP.cord_in:HITP.cord_out;if(id==='floorcable')return b.cableInWalk?HITP.cable_walk:HITP.cable_routed;return null}
function drawObj(id,c,b){
 switch(id){
 case'mat':return'';
 case'strip':return LIMG('strip')+(b.strip==='frayed'?LIMG('fray'):'')+(b.stripTagged?LIMG('tag_strip'):'');
 case'tower':return LIMG(b.panelOpen?'tower_open':'tower_closed')+(b.panelOpen?'':LIMG(c.state.screws==='torx'?'screws_tx':'screws_ph'));
 case'vent':return(b.vent==='dusty'?LIMG(b.panelOpen?'dust_open':'dust_closed'):'')+(b.ventPlan?LIMG('tag_vent'):'');
 case'cord':return LIMG(b.cord==='plugged'?'cord_in':'cord_out');
 case'meter':return LIMG('meter');
 case'bag':return LIMG('bag');
 case'drink':return b.drinkPresent?LIMG('cup'):'';
 case'strap':return LIMG(b.strapOn?'strap_worn':'strap_mat');
 case'floorcable':return LIMG(b.cableInWalk?'cable_walk':'cable_routed');
 }return''}
function sceneBg(){return LIMG('base')}
function objState(id){const b=M.b;if(M.alt)return M.alt.pick===id?'Chosen':'';const cl=b.classified[id];if(id==='strap'&&b.strapOn)return'Worn and clipped';if(id==='tower'&&b.panelOpen)return'Side panel off';if(b.fixed[id])return'Fixed';return cl==='hazard'?'Reported as hazard':cl==='safe'?'Marked safe':'Not checked'}
function scene(){const c=M.c,b=M.b,act=activeObjs(c,M.s);let s=`<svg viewBox="0 0 1600 1000" role="group" aria-label="Workbench seen from above. Each object is a button. The same objects are listed below the picture.">${sceneBg()}`;
 const order=['mat',...DRAW_ORDER.filter(x=>x!=='mat')];
 for(const id of order){if(!c.objects.includes(id))continue;const o=OBJ[id],[x,y,w,h]=boxOf(id,b);const on=act.includes(id);
  if(!on&&!M.alt){s+=`<g aria-hidden="true">${drawObj(id,c,b)}</g>`;continue}
  const sel=M.sel===id;const p=hitPath(id,b);
  const hit=p?`<path d="${p}" stroke="transparent" stroke-width="44" fill="none" class="hit" pointer-events="stroke"/>`:`<rect class="hit" x="${x}" y="${y}" width="${w}" height="${h}" rx="10" fill="transparent" stroke="none"/>`;
  s+=`<g class="obj${on?'':' dim'}" ${on?`tabindex="0" role="button" data-act="sel" data-a="${id}" aria-label="${esc(o.label)}. ${esc(objState(id))}"`:'aria-hidden="true"'}>${drawObj(id,c,b)}${hit}${sel?`<g pointer-events="none"><rect x="${x-6}" y="${y-6}" width="${w+12}" height="${h+12}" rx="12" fill="none" stroke="#142C3C" stroke-width="10"/><rect x="${x-6}" y="${y-6}" width="${w+12}" height="${h+12}" rx="12" fill="none" stroke="#F4BF62" stroke-width="6"/></g>`:''}</g>`}
 return s+'</svg>'}
const thumb=(id,cls='')=>{const[x,y,w,h]=boxOf(id,M.b);const pad=Math.max(w,h)*.08;return`<svg class="${cls}" viewBox="${x-pad} ${y-pad} ${w+2*pad} ${h+2*pad}" aria-hidden="true" preserveAspectRatio="xMidYMid meet">${sceneBg()}${id==='vent'?drawObj('tower',M.c,M.b):''}${id==='cord'&&M.b.cord==='plugged'?drawObj('strip',M.c,M.b):''}${drawObj(id,M.c,M.b)}</svg>`};
function closeup(id){const b=M.b,c=M.c;const fig=(img,cap)=>`<figure class="close"><img src="${ASSET[img]}" alt="${esc(cap)}"><figcaption>${esc(cap)}</figcaption></figure>`;
 if(id==='tower'&&!b.panelOpen)return thumb(id,'pic')+fig(c.state.screws==='torx'?'screw_torx':'screw_phillips','Close-up: one of the two side-panel screws');
 if(id==='vent'&&b.vent==='dusty')return thumb(id,'pic')+fig('close_dusty_fan','Close-up: the front intake fan behind the grille');
 if(id==='strip'&&b.strip==='frayed'){const[x,y,w,h]=FRAYZONE;const s=Math.max(w,h)*2.6,cx=x+w/2,cy=y+h/2;return thumb(id,'pic')+`<svg class="pic" viewBox="${cx-s/2} ${cy-s/2} ${s} ${s}" aria-label="Close-up of the power strip cord near the strip">${sceneBg()}${drawObj('strip',c,b)}</svg>`}
 return thumb(id,'pic')}
