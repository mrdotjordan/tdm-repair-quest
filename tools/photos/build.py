import numpy as np, subprocess
from PIL import Image, ImageFilter, ImageDraw, ImageEnhance
A='/mnt/project-files/tdm-repair-quest/assets/'; C='/tmp/art/cut/'; S='/tmp/art/src/'
def save(im,name,maxw,q=80):
    im=im.copy(); 
    if im.width>maxw: im=im.resize((maxw,round(im.height*maxw/im.width)),Image.LANCZOS)
    im.save(A+name+'.webp','WEBP',quality=q,method=6); print(name,im.size)
def blur_region(im,box,r=10):
    reg=im.crop(box).filter(ImageFilter.GaussianBlur(r)); im.paste(reg,box[:2],reg if im.mode=='RGBA' else None); return im
def cutout(src,box=None):
    im=Image.open(src).convert('RGB')
    if box: im=im.crop(box)
    im.save('/tmp/art/_tmp.png'); subprocess.run(['python3','-I','/tmp/cm/cut.py','/tmp/art/_tmp.png','/tmp/art/_cut.png'],check=True,capture_output=True)
    return Image.open('/tmp/art/_cut.png')
rng=np.random.default_rng(3)
# tower open / closed
t=Image.open(C+'towerOpen.png'); t=t.crop((0,20,t.width,t.height))
save(t,'tower_open',720)
W,H=t.size; panel=Image.new('RGBA',(W,H),(0,0,0,0))
pw=np.zeros((H,W,4),np.uint8)
x0,y0,x1,y1=18,50,948,890
n=rng.normal(0,1,(H,W)); n=np.array(Image.fromarray(((n*20)+128).clip(0,255).astype(np.uint8)).resize((W//1,H//1)).filter(ImageFilter.BoxBlur(0)))/255.
brushed=np.array(Image.fromarray((rng.random((H,W//6))*255).astype(np.uint8)).resize((W,H),Image.BICUBIC))/255.
yy,xx=np.mgrid[0:H,0:W]; grad=0.9+0.18*(1-(yy/H))+0.05*(xx/W)
base=np.stack([34+10*brushed,37+10*brushed,41+10*brushed],-1)*grad[...,None]
mask=Image.new('L',(W,H),0); ImageDraw.Draw(mask).rounded_rectangle((x0,y0,x1,y1),radius=10,fill=255)
m=np.array(mask)
pw[...,:3]=base.clip(0,255); pw[...,3]=m
panel=Image.fromarray(pw,'RGBA')
d=ImageDraw.Draw(panel)
d.rounded_rectangle((x0,y0,x1,y1),radius=10,outline=(92,98,106,255),width=3)
d.rounded_rectangle((x0+60,y0+70,x1-90,y1-70),radius=8,outline=(26,28,31,140),width=4)  # stamped recess
d.line((x0+62,y1-68,x1-88,y1-68),fill=(70,75,82,160),width=2)
# soft reflection streak
refl=Image.new('L',(W,H),0); ImageDraw.Draw(refl).polygon([(x0+200,y0),(x0+330,y0),(x0+80,y1),(x0-40,y1)],fill=28); refl=refl.filter(ImageFilter.GaussianBlur(30))
panel=Image.composite(Image.new('RGBA',(W,H),(255,255,255,255)),panel,Image.fromarray((np.array(refl)*(m>0)).astype(np.uint8)))
pa=np.array(panel); pa[...,3]=m; panel=Image.fromarray(pa,'RGBA')
closed=t.copy(); closed.alpha_composite(panel)
save(closed,'tower_closed',720)
# dust overlay for front edge (right strip of case x 930..991)
dust=np.zeros((H,W,4),np.uint8); dn=np.array(Image.fromarray((rng.random((H//3,W//3))*255).astype(np.uint8)).resize((W,H),Image.BICUBIC).filter(ImageFilter.GaussianBlur(2)))/255.
region=(xx>928)&(yy>60)&(yy<880)
a=((dn>0.42)*(dn-0.42)*900).clip(0,235); a[~region]=0
dust[...,0]=168;dust[...,1]=160;dust[...,2]=146;dust[...,3]=a.astype(np.uint8)
save(Image.fromarray(dust,'RGBA').filter(ImageFilter.GaussianBlur(1.2)),'tower_dust',720)
# screw heads (circular crops)
def circ(src,cx,cy,r,name,size=220):
    im=Image.open(src).convert('RGB').crop((cx-r,cy-r,cx+r,cy+r)).resize((size,size),Image.LANCZOS).convert('RGBA')
    mk=Image.new('L',(size,size),0); ImageDraw.Draw(mk).ellipse((2,2,size-2,size-2),fill=255); im.putalpha(mk.filter(ImageFilter.GaussianBlur(1))); save(im,name,size,85)
circ(S+'phillipsClose.img',349,505,165,'screw_phillips')
circ(S+'torxHead.img',430,253,190,'screw_torx')
# close-up photos (rectangular)
fc=Image.open(S+'dustyFan.img').convert('RGB'); save(fc,'close_dusty_fan',640,78)
f2=Image.open(S+'dustyFan2.img').convert('RGB'); f2=blur_region(f2,(220,30,660,170),14); save(f2,'close_dusty_fan2',640,78)
# strap, strip, cup, meter, plug, rj45
save(Image.open(C+'strap.png'),'strap',700)
st=Image.open(C+'strip.png'); st=blur_region(st,(225,875,345,950),8); save(st,'strip',300)
cup=Image.open(C+'cup.png'); cup=blur_region(cup,(195,630,420,775),12); save(cup,'cup',300)
save(Image.open(C+'meter.png'),'meter',460)
cord=Image.open(C+'cord.png'); save(cord.crop((440,500,870,1160)),'plug',260)
save(cord,'cord_coil',420)
rj=Image.open(C+'rj45.png'); save(rj.crop((0,300,820,760)),'rj45',300)
# tool icons from bits photo
for name,box in [('bit_flat',(0,0,700,380)),('bit_hex',(660,0,1280,380)),('bit_torx',(640,290,1280,720)),('bit_pz',(0,320,650,720))]:
    save(cutout(S+'bits.img',box),name,360)
save(Image.open(C+'screwdriver.png'),'driver_phillips',520)
