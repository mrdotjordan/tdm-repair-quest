const {chromium}=require('playwright-core');
const F='file://'+process.argv[2], OUT='/tmp/b3d/shots/';require('fs').mkdirSync(OUT,{recursive:true});
(async()=>{const b=await chromium.launch({executablePath:'/usr/bin/google-chrome',args:['--no-sandbox']});
const errs=[];
async function page(w,h){const p=await b.newPage({viewport:{width:w,height:h}});p.on('pageerror',e=>errs.push(e.message));p.on('console',m=>{if(m.type()==='error')errs.push(m.text())});await p.goto(F);await p.waitForTimeout(600);return p}
const act=async(p,a,v)=>{const s=v?`[data-act="${a}"][data-a="${v}"]`:`[data-act="${a}"]`;const el=p.locator(s).first();if(!(await el.count())){errs.push('MISSING '+s);return}await el.click({timeout:4000}).catch(e=>errs.push('CLICKFAIL '+s));await p.waitForTimeout(150)};
const pickLabel=async(p,txt)=>{const l=p.locator('label',{hasText:txt}).first();if(!(await l.count())){errs.push('NOLABEL '+txt);return}await l.click();await p.waitForTimeout(120)};
const shotScene=async(p,n)=>{const s=p.locator('.scene svg, svg[viewBox="0 0 1600 1000"]').first();await s.screenshot({path:OUT+n+'.png'})};
// Preset D learner, practice bench-2
let p=await page(1280,900);
await act(p,'switch');await act(p,'switch-to','TECH-022');await act(p,'open-mission');await act(p,'stage','prepare');await act(p,'stage','learn');await act(p,'start-practice');
await shotScene(p,'D-start');
await act(p,'sel','drink');await act(p,'classify','hazard');await pickLabel(p,'Move the drink to the break area');await act(p,'fix');
await act(p,'sel','cord');await act(p,'classify','hazard');await pickLabel(p,'Unplug the power cord from the power strip');await act(p,'fix');
for(const o of ['strip','mat','bag','tower']){await act(p,'sel',o);if(await p.locator('[data-act="classify"]').count())await act(p,'classify','safe')}
await act(p,'sel','strap');if(await p.locator('[data-act="classify"]').count())await act(p,'classify','safe');await act(p,'strap');
await shotScene(p,'D-safe');
await act(p,'sel','tower');await pickLabel(p,'Phillips #2');await act(p,'open');
await shotScene(p,'D-open');await p.screenshot({path:OUT+'D-open-full.png'});
console.log('fb:',(await p.locator('main').innerText()).match(/side panel is off[^\n]*/i)?.[0]);
// teacher previews of check benches
for(const c of ['bench-3','bench-4']){const q=await page(1280,900);await act(q,'go','teacher');await act(q,'preview',c);await shotScene(q,c);
 if(c==='bench-4'){await act(q,'sel','strip');await q.screenshot({path:OUT+'bench-4-strip.png'})}
 if(c==='bench-3'){await act(q,'sel','vent');await q.screenshot({path:OUT+'bench-3-vent.png'})}
 await q.close()}
// phone width, preset A
const m=await page(390,844);await act(m,'open-mission');await act(m,'stage','prepare');await act(m,'stage','learn');await act(m,'start-practice');await m.screenshot({path:OUT+'phone-A.png',fullPage:true});
console.log('ERRS',JSON.stringify(errs));await b.close()})();
