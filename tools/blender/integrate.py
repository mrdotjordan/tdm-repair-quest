import json, re, base64, io, sys
from PIL import Image
SRC='/mnt/project-files/tdm-repair-quest/index.html'; LD='/tmp/b3d/layers/'; AD='/mnt/project-files/tdm-repair-quest/assets/'
s=open(SRC).read()   # current game (idempotent: replaces previous render data)
meta=json.load(open(LD+'meta.json'))
i=s.index('const ASSET_DATA='); j=s.index(';\n',i); data=json.loads(s[i+len('const ASSET_DATA='):j])
KEEP=['screw_phillips','screw_torx','close_dusty_fan','meter','bit_flat','bit_torx','bit_hex','hexkeys','driver_phillips']
data={k:v for k,v in data.items() if k in KEEP}
LAYER={}
names=['base','tower_closed','tower_open','screws_ph','screws_tx','dust_closed','dust_open','strip','fray','tag_strip','cord_in','cord_out','strap_mat','strap_worn','cup','meter','bag','cable_walk','cable_routed','tag_vent','screw_ph_0','screw_ph_1','screw_tx_0','screw_tx_1','cup_mat','cup_shelf','shelf_empty']
import os
os.makedirs(AD+'render',exist_ok=True)
for n in names:
    im=Image.open(LD+n+'.png').convert('RGBA')
    if n=='base':
        bb=(0,0,im.width,im.height); out=im.convert('RGB'); q=88
    else:
        r,g,b_,al=im.split(); import numpy as np; A=np.array(al).astype(int); bb0=Image.fromarray((A>0).astype(np.uint8)*255).getbbox()
        x0,y0,x1,y1=bb0; edge=np.concatenate([A[y0+1,x0:x1],A[y1-2,x0:x1],A[y0:y1,x0+1],A[y0:y1,x1-2]]); th=int(np.percentile(edge,90))+3
        A=np.clip((A-th)*255/(255-th),0,255).astype(np.uint8); al=Image.fromarray(A); im=Image.merge('RGBA',(r,g,b_,al)); print(n,'th',th)
        a=al.point(lambda v:255 if v>0 else 0); bb=a.getbbox()
        if not bb: print('empty',n); continue
        bb=(max(0,bb[0]-2),max(0,bb[1]-2),min(im.width,bb[2]+2),min(im.height,bb[3]+2)); out=im.crop(bb); q=84
    buf=io.BytesIO(); out.save(buf,'WEBP',quality=q,method=6); b=buf.getvalue()
    open(AD+'render/'+n+'.webp','wb').write(b)
    data['L_'+n]='data:image/webp;base64,'+base64.b64encode(b).decode()
    k=1600/im.width; LAYER[n]=[round(bb[0]*k,2),round(bb[1]*k,2),round((bb[2]-bb[0])*k,2),round((bb[3]-bb[1])*k,2)]
    print(n,LAYER[n],len(b)//1024,'KB')
s=s[:i]+'const ASSET_DATA='+json.dumps(data)+s[j:]
# credits
i=s.index('const ASSET_CREDITS='); j=s.index(';\n',i); cr=json.loads(s[i+len('const ASSET_CREDITS='):j])
keepfiles={'Black screwdriver.png','PHILLIPS screwdriver and screw.JPG','Screw Head - Torx Plus Internal.jpg','Flat and Pozidrive and Hex and Torx bit.jpg','Dusty computer cooling fan.JPG','2017 Cyfrowy miernik uniwersalny.jpg','Set of eight hex allen keys on ring on table.jpg'}
cr=[c for c in cr if c['file'] in keepfiles]
for c in cr:
    if c['file'].startswith('2017'): c['use']='Multimeter (tool picture)'
cr.insert(0,{"use":"Workbench scene (every object on the bench)","file":"Original 3D render, made in Blender for TDM Repair Quest","author":"TDM Repair Quest project","license":"Original work","url":""})
cr.insert(1,{"use":"Motherboard surface texture and part layout (reference: ASUS PRIME Z390-A; logos blurred)","file":"ASUS PRIME Z390-A 20190601.jpg","author":"Solomon203","license":"CC BY-SA 4.0","url":"https://commons.wikimedia.org/wiki/File:ASUS_PRIME_Z390-A_20190601.jpg"})
cr.insert(2,{"use":"Power supply label, rear, modular panel and fan textures (reference: be quiet! Straight Power 12 1200W; logos blurred)","file":"be quiet! Straight Power 12 1200W photos (Wikimedia Commons)","author":"PantheraLeo1359531","license":"CC BY 4.0","url":"https://commons.wikimedia.org/wiki/Special:ListFiles/PantheraLeo1359531"})
s=s[:i]+'const ASSET_CREDITS='+json.dumps(cr, ensure_ascii=False)+s[j:]
# OBJ boxes
def box(bb,pad=8):
    x0,y0,x1,y1=bb; x0=max(0,x0-pad); y0=max(0,y0-pad); x1=min(1600,x1+pad); y1=min(1000,y1+pad); return [x0,y0,x1-x0,y1-y0]
B={'mat':box(meta['esdmat'],0),'strip':box([min(meta['strip_body'][0],meta['frayzone'][0]),min(meta['strip_body'][1],meta['frayzone'][1]),max(meta['strip_body'][2],meta['frayzone'][2]),max(meta['strip_body'][3],meta['frayzone'][3])]),'tower':box(meta['tower_closed']),'vent':box(meta['vent'],6),
   'cord':box(meta['cord_in']),'strap':box(meta['strap_mat']),'drink':box(meta['cup']),'meter':box(meta['meter']),'bag':box(meta['bag']),
   'floorcable':box(meta['cable_walk'])}
worn=box(meta['strap_worn'])
for k,v in B.items():
    s,n=re.subn(r"( %s:\{label:'[^']*',(?:worn:\[[0-9,]+\],)?box:)\[[0-9,]+\]"%k, lambda m: m.group(1)+json.dumps(v).replace(' ',''), s); assert n==1,k
s=re.sub(r"(strap:\{label:'ESD wrist strap',)worn:\[[0-9,]+\],",r"\1",s)
s=s.replace("strap:{label:'ESD wrist strap',box:","strap:{label:'ESD wrist strap',worn:%s,box:"%json.dumps(worn).replace(' ',''))
s=re.sub(r"const DRAW_ORDER=\[[^\]]*\];","const DRAW_ORDER=['mat','floorcable','strip','cord','tower','vent','meter','bag','drink','strap'];",s)
# hit paths
def path(pts): return 'M'+' L'.join('%d %d'%(x,y) for x,y in pts)
P=meta['paths']; rb=meta['cable_routed']; ym=(rb[1]+rb[3])//2
HITP={'cord_in':path(P['cord_in']),'cord_out':path(P['cord_out']),'cable_walk':path(P['cable_walk']),'cable_routed':'M%d %d L%d %d'%(rb[0],ym,rb[2],ym)}
fz=meta['frayzone']
consts='const LAYER=%s;\nconst HITP=%s;\nconst FRAYZONE=%s;\n'%(json.dumps(LAYER),json.dumps(HITP),json.dumps([fz[0],fz[1],fz[2]-fz[0],fz[3]-fz[1]]))
a=s.index('const LAYER=') if 'const LAYER=' in s else s.index('/* ---------- Scene drawing'); b=s.index('const TOOLIMG=')
s=s[:a]+consts+open('/tmp/b3d/scene3d.js').read()+'\n'+s[b:]
open(SRC,'w').write(s); print('bytes',len(s))
