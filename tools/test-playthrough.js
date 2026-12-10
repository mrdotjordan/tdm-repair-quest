/* Headless playthrough of the bench sim: training job, solo job with a safety stop, teacher evidence, preset A on a phone, keyboard and drag.
   node test-playthrough.js /path/to/index.html [screenshot dir]   (set CHROME=/path/to/chrome to use a system browser) */
let pw;try{pw=require('playwright')}catch(e){pw=require('playwright-core')}const {chromium}=pw;
const F='file://'+process.argv[2],OUT=process.argv[3]||'/tmp/tdm-shots/';require('fs').mkdirSync(OUT,{recursive:true});
(async()=>{const GL=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader'];const b=await chromium.launch(process.env.CHROME?{executablePath:process.env.CHROME,args:['--no-sandbox',...GL]}:{args:GL});const errs=[];
async function page(w,h){const p=await b.newPage({viewport:{width:w,height:h}});p.on('pageerror',e=>errs.push(e.message));p.on('console',m=>{if(m.type()==='error')errs.push(m.text())});await p.goto(F);await p.waitForTimeout(500);return p}
const act=async(p,a,v)=>{const s=v?`[data-act="${a}"][data-a="${v}"]`:`[data-act="${a}"]`;const el=p.locator(s).first();if(!(await el.count())){errs.push('MISSING '+s);return}await el.click({timeout:4000}).catch(e=>errs.push('CLICKFAIL '+s+' '+e.message.split('\n')[0]));await p.waitForTimeout(120)};
const fb=async p=>(await p.locator('.fb[role=status]').first().innerText({timeout:800}).catch(()=>'-'));
const verbT=async(p,txt)=>{const el=p.locator('[data-act="verb"]',{hasText:txt}).first();if(!(await el.count())){errs.push('NOVERB '+txt);return}await el.click();await p.waitForTimeout(120)};
const walk=async p=>{for(const l of await p.locator('.inspect label').all()){const t=await l.innerText();if(!/multimeter/i.test(t))await l.click()}await act(p,'verify')};
let p=await page(1400,950);
await p.screenshot({path:OUT+'board.png',fullPage:true});
await act(p,'switch');await act(p,'switch-to','TECH-022');
await p.screenshot({path:OUT+'shop.png'});await act(p,'wgo','desk');await act(p,'accept','bench-2');await act(p,'wgo','bench-2');await p.waitForTimeout(800);await p.screenshot({path:OUT+'bench2-3d.png'});await act(p,'work','bench-2');await p.screenshot({path:OUT+'brief.png'});await act(p,'start-work');
await act(p,'hold','hand');await act(p,'sel','drink');console.log('1',await fb(p));await p.screenshot({path:OUT+'carry.png'});
await act(p,'drop','break');console.log('2',await fb(p));
await act(p,'sel','cord');console.log('3',await fb(p));
await act(p,'sel','strap');await verbT(p,'wrist');await verbT(p,'Clip');console.log('4',await fb(p));
await act(p,'hold','flat');await act(p,'sel','screw-top');console.log('5',await fb(p));
await act(p,'hold','phillips2');await act(p,'sel','screw-top');await act(p,'sel','screw-bottom');console.log('6',await fb(p));
await act(p,'hold','hand');await act(p,'sel','tower');console.log('7',await fb(p));
await p.screenshot({path:OUT+'open.png'});
await act(p,'to-verify');await walk(p);console.log('8',(await p.locator('main h1').first().innerText()));
await p.screenshot({path:OUT+'debrief.png',fullPage:true});
await act(p,'go','board');await act(p,'wgo','desk');await act(p,'deliver','bench-2');console.log('delivered',await p.locator('#wpanel').innerText().then(x=>x.includes('back in the office')));await act(p,'go','town');await act(p,'site','library');await act(p,'accept','bench-3');await p.screenshot({path:OUT+'town.png'});await act(p,'site','shop');await act(p,'enter-shop');await act(p,'wgo','bench-3');await act(p,'work','bench-3');await act(p,'start-work');
// mistake: try opening plugged
await act(p,'hold','phillips2');await act(p,'sel','screw-top');await act(p,'sel','screw-bottom');await act(p,'hold','hand');await act(p,'sel','tower');console.log('9',await fb(p));
await act(p,'sel','cord');await act(p,'hold','cover');await act(p,'sel','floorcable');await act(p,'hold','vacuum');await act(p,'sel','vent');console.log('10',await fb(p));
await act(p,'hold','hand');await act(p,'sel','strap');await verbT(p,'wrist');await verbT(p,'Clip');await act(p,'sel','tower');console.log('11',await fb(p));
await p.screenshot({path:OUT+'solo-open.png'});
await act(p,'to-verify');await walk(p);
await p.fill('#d-te','Moved cable, unplugged, vacuumed vent.');await act(p,'document');console.log('12',(await p.locator('main h1').first().innerText()));
await act(p,'go','board');await p.focus('canvas.wcanvas');await p.keyboard.down('ArrowDown');await p.waitForTimeout(900);await p.keyboard.up('ArrowDown');await p.waitForTimeout(300);await p.screenshot({path:OUT+'walked.png'});await act(p,'go','teacher');await act(p,'tab','evidence');
const sel=p.locator('select[data-ch="tl"]');await sel.selectOption('TECH-022');await p.waitForTimeout(200);
for(const d of await p.locator('details.panel').all()){await d.locator('summary').click();}console.log((await p.locator('main').innerText()).split('\n').filter(l=>/(Met|Not met|Pending|Practicing)\s*\t?[^\n]*$/.test(l)&&/\t/.test(l)).join('\n'));
// preset A alt flow
const q=await page(390,844);await act(q,'wgo','desk');await act(q,'accept','bench-2');await act(q,'wgo','bench-2');await act(q,'work','bench-2');await act(q,'start-work');await q.screenshot({path:OUT+'phone-A.png',fullPage:true});
// keyboard: tab to a tool and press Enter
const k=await page(1400,950);await act(k,'go','teacher');await k.locator('select[data-ch="tl"]').selectOption('TECH-022');await k.waitForTimeout(150);await act(k,'preview','bench-4');await act(k,'start-work');await k.focus('[data-act="hold"][data-a="tag"]');await k.keyboard.press('Enter');await k.focus('g[data-a="strip"]');await k.keyboard.press('Enter');console.log('kb',await fb(k));
await k.locator('.scene svg').first().screenshot({path:OUT+'tagged.png'});
// drag
await act(k,'hold','look');const t=await k.locator('[data-act="hold"][data-a="hand"]').boundingBox();const c=await k.locator('g[data-a="cord"] .hit').boundingBox();
await k.mouse.move(t.x+20,t.y+20);await k.mouse.down();await k.mouse.move(t.x+80,t.y+120,{steps:5});
const cord=await k.evaluate(()=>{const g=document.querySelector('g[data-a="drink"] .hit');const r=g.getBoundingClientRect();return[r.x+r.width*0.5,r.y+r.height*0.5]});
await k.mouse.move(cord[0],cord[1],{steps:5});await k.mouse.up();await k.waitForTimeout(200);console.log('drag',await fb(k));
console.log('ERRS',JSON.stringify(errs));process.exitCode=errs.length?1:0;await b.close()})();
