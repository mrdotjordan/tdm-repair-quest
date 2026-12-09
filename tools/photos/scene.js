/* ---------- Scene drawing: photo workbench, top-down, assets embedded locally ---------- */
const ASSET={};for(const[k,u]of Object.entries(ASSET_DATA)){try{const b=atob(u.split(',')[1]);const a=new Uint8Array(b.length);for(let i=0;i<b.length;i++)a[i]=b.charCodeAt(i);ASSET[k]=URL.createObjectURL(new Blob([a],{type:'image/webp'}))}catch(e){ASSET[k]=u}}
const CORD_IN='M548 612 C420 680 250 640 128 572',CORD_OUT='M548 612 C470 680 380 700 302 690',CABLE_WALK='M70 930 C250 880 420 990 640 925 S900 900 1000 945',CABLE_ROUTED='M40 866 L1100 866';
const IMG=(k,x,y,w,h,ex='')=>`<image href="${ASSET[k]}" x="${x}" y="${y}" width="${w}" height="${h}" preserveAspectRatio="xMidYMid meet" ${ex}/>`;
const cable=(d,dark,mid,hi,w)=>`<g filter="url(#ds2)"><path d="${d}" stroke="${dark}" stroke-width="${w+4}" fill="none" stroke-linecap="round"/><path d="${d}" stroke="${mid}" stroke-width="${w}" fill="none" stroke-linecap="round"/><path d="${d}" stroke="${hi}" stroke-width="2" fill="none" opacity=".55" transform="translate(0 -2)"/></g>`;
function boxOf(id,b){return id==='strap'&&b.strapOn?[1300,690,210,230]:OBJ[id].box}
function drawObj(id,c,b){const plugged=b.cord==='plugged';
 switch(id){
 case'mat':return'';
 case'strip':{let s=`<g filter="url(#ds2)">${IMG('strip',4,140,124,575)}</g>`;
  if(b.strip==='frayed')s+=`<g><rect x="84" y="384" width="18" height="24" rx="4" fill="#1b1b1b"/><path d="M87 386 q-4 10 -2 20 M91 386 q1 10 -1 20 M95 386 q3 10 2 20 M99 386 q5 9 4 20" stroke="#c9843a" stroke-width="1.6" fill="none"/><path d="M90 386 q-1 10 1 20" stroke="#e9e6df" stroke-width="2.4" fill="none"/><path d="M96 386 q2 10 0 20" stroke="#3d7a3d" stroke-width="2.2" fill="none"/></g>`;
  if(b.stripTagged)s+=`<g filter="url(#ds2)"><path d="M118 478 L150 462" stroke="#444" stroke-width="2"/><rect x="146" y="444" width="78" height="38" rx="4" fill="#F4BF62" stroke="#7a5a10" stroke-width="2"/><text x="185" y="468" font-size="13" font-weight="700" text-anchor="middle" fill="#3a2a00" font-family="Segoe UI,Arial,sans-serif">DO NOT USE</text></g>`;return s}
 case'tower':{let s=`<g filter="url(#ds)">${IMG(b.panelOpen?'tower_open':'tower_closed',520,130,600,568)}</g>`;
  if(!b.panelOpen){const k=c.state.screws==='torx'?'screw_torx':'screw_phillips';s+=IMG(k,525,169,22,22)+IMG(k,528,663,22,22)}return s}
 case'vent':{let s=b.vent==='dusty'?IMG('tower_dust',520,130,600,568,'opacity=".8"'):'';if(b.ventPlan)s+=`<g filter="url(#ds2)"><rect x="1128" y="160" width="86" height="36" rx="4" fill="#F7F5EE" stroke="#142C3C" stroke-width="2"/><text x="1171" y="183" font-size="13" font-weight="700" text-anchor="middle" fill="#142C3C" font-family="Segoe UI,Arial,sans-serif">CLEAN DUST</text></g>`;return s}
 case'cord':return plugged?cable(CORD_IN,'#050505','#141414','#5a5a5a',11)+`<g filter="url(#ds2)"><rect x="90" y="550" width="38" height="44" rx="7" fill="url(#plugG)"/><rect x="95" y="555" width="28" height="7" rx="3" fill="#4a4a4a" opacity=".7"/></g>`
  :cable(CORD_OUT,'#050505','#141414','#5a5a5a',11)+`<g transform="rotate(-14 286 690)" filter="url(#ds2)"><rect x="244" y="679" width="22" height="6" rx="1" fill="#d5d9dc"/><rect x="244" y="696" width="22" height="6" rx="1" fill="#d5d9dc"/><rect x="250" y="688" width="16" height="5" rx="2.5" fill="#b8bec3"/><rect x="264" y="670" width="42" height="40" rx="7" fill="url(#plugG)"/></g>`;
 case'meter':return`<g filter="url(#ds2)">${IMG('meter',1200,380,240,176)}</g>`;
 case'bag':return`<g filter="url(#ds2)">${IMG('bag',1205,360,220,207)}</g>`;
 case'drink':return b.drinkPresent?`<g filter="url(#ds)">${IMG('cup',1180,150,120,154)}</g>`:`<ellipse cx="1240" cy="285" rx="44" ry="14" fill="#000" opacity=".06"/>`;
 case'strap':return b.strapOn?`<g filter="url(#ds2)" transform="translate(1430 742) rotate(256) translate(-154 -152)">${IMG('strap',0,0,330,160)}</g>`:`<g filter="url(#ds2)">${IMG('strap',170,600,330,160)}</g>`;
 case'floorcable':return b.cableInWalk?cable(CABLE_WALK,'#8a6a0c','#e0b933','#fbe9a0',10)+IMG('rj45',985,905,120,67,'transform="rotate(12 1040 940)" filter="url(#ds2)"')
  :`<rect x="30" y="856" width="1090" height="22" rx="3" fill="#8d9096" stroke="#6a6d72"/><rect x="30" y="856" width="1090" height="5" fill="#b4b7bc"/>`;
 }return''}
function sceneBg(){return`<defs><filter id="ds" x="-10%" y="-10%" width="130%" height="130%"><feDropShadow dx="6" dy="10" stdDeviation="9" flood-color="#000" flood-opacity=".45"/></filter><filter id="ds2" x="-20%" y="-20%" width="140%" height="140%"><feDropShadow dx="3" dy="5" stdDeviation="4" flood-color="#000" flood-opacity=".4"/></filter><linearGradient id="plugG" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#3a3a3a"/><stop offset=".5" stop-color="#151515"/><stop offset="1" stop-color="#050505"/></linearGradient></defs>${IMG('bench',0,0,1600,1000)}`}
function objState(id){const b=M.b;if(M.alt)return M.alt.pick===id?'Chosen':'';const cl=b.classified[id];if(id==='strap'&&b.strapOn)return'Worn and clipped';if(id==='tower'&&b.panelOpen)return'Side panel off';if(b.fixed[id])return'Fixed';return cl==='hazard'?'Reported as hazard':cl==='safe'?'Marked safe':'Not checked'}
function scene(){const c=M.c,b=M.b,act=activeObjs(c,M.s);let s=`<svg viewBox="0 0 1600 1000" role="group" aria-label="Workbench seen from above. Each object is a button. The same objects are listed below the picture.">${sceneBg()}`;
 const order=['mat',...DRAW_ORDER.filter(x=>x!=='mat')];
 for(const id of order){if(!c.objects.includes(id))continue;const o=OBJ[id],[x,y,w,h]=boxOf(id,b);const on=act.includes(id);
  if(!on&&!M.alt){s+=`<g aria-hidden="true">${drawObj(id,c,b)}</g>`;continue}
  const sel=M.sel===id;const p=id==='cord'?(b.cord==='plugged'?CORD_IN:CORD_OUT):id==='floorcable'?(b.cableInWalk?CABLE_WALK:CABLE_ROUTED):null;
  const hit=p?`<path d="${p}" stroke="transparent" stroke-width="40" fill="none" class="hit" pointer-events="stroke"/>`:`<rect class="hit" x="${x}" y="${y}" width="${w}" height="${h}" rx="10" fill="transparent" stroke="none"/>`;
  s+=`<g class="obj${on?'':' dim'}" ${on?`tabindex="0" role="button" data-act="sel" data-a="${id}" aria-label="${esc(o.label)}. ${esc(objState(id))}"`:'aria-hidden="true"'}>${drawObj(id,c,b)}${hit}${sel?`<rect x="${x-6}" y="${y-6}" width="${w+12}" height="${h+12}" rx="12" fill="none" stroke="#142C3C" stroke-width="10"/><rect x="${x-6}" y="${y-6}" width="${w+12}" height="${h+12}" rx="12" fill="none" stroke="#F4BF62" stroke-width="6"/>`:''}</g>`}
 return s+'</svg>'}
const thumb=(id,cls='')=>{const[x,y,w,h]=boxOf(id,M.b);const pad=Math.max(w,h)*.08;return`<svg class="${cls}" viewBox="${x-pad} ${y-pad} ${w+2*pad} ${h+2*pad}" aria-hidden="true" preserveAspectRatio="xMidYMid meet">${sceneBg()}${id==='vent'?drawObj('tower',M.c,M.b):''}${drawObj(id,M.c,M.b)}</svg>`};
function closeup(id){const b=M.b,c=M.c;const fig=(img,cap)=>`<figure class="close"><img src="${ASSET[img]}" alt="${esc(cap)}"><figcaption>${esc(cap)}</figcaption></figure>`;
 if(id==='tower'&&!b.panelOpen)return thumb(id,'pic')+fig(c.state.screws==='torx'?'screw_torx':'screw_phillips','Close-up: one of the two side-panel screws');
 if(id==='vent'&&b.vent==='dusty')return thumb(id,'pic')+fig('close_dusty_fan','Close-up: the front intake fan behind the grille');
 if(id==='strip'&&b.strip==='frayed')return`<svg class="pic" viewBox="40 340 110 110" aria-label="Close-up of the power strip cord">${sceneBg()}${drawObj('strip',c,b)}</svg>`;
 return thumb(id,'pic')}
const TOOLIMG={phillips2:'driver_phillips',flat:'bit_flat',torx:'bit_torx',hex:'hexkeys',multimeter:'meter'};
