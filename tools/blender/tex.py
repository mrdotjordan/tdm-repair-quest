import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
T='/tmp/b3d/tex/'; rng=np.random.default_rng(7)
F=lambda s,b=False: ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans%s.ttf'%('-Bold' if b else ''),s)
# PCB 1220x976 (ATX 305x244mm, 4px/mm)  x along 305 (tower y), y along 244
W,H=1220,976; im=Image.new('RGB',(W,H),(22,32,30)); d=ImageDraw.Draw(im)
n=(rng.random((H//4,W//4))*14).astype(np.uint8); im=Image.fromarray((np.array(im)+np.array(Image.fromarray(n).resize((W,H)))[...,None]).clip(0,255).astype(np.uint8)); d=ImageDraw.Draw(im)
for i in range(420):
    x=rng.integers(0,W);y=rng.integers(0,H);L=rng.integers(30,260)
    if rng.random()<.5: d.line((x,y,x+L,y),fill=(30,48,44),width=2)
    else: d.line((x,y,x,y+L),fill=(30,48,44),width=2)
# heatsinks VRM
d.rectangle((300,40,700,120),fill=(60,62,66)); d.rectangle((120,150,200,520),fill=(60,62,66))
for k in range(300,700,10): d.line((k,40,k,120),fill=(40,42,45),width=3)
# chipset
d.rectangle((760,640,900,780),fill=(55,57,60)); d.text((775,700),'B660',fill=(170,170,170),font=F(30,True))
# PCIe slots
for yy in (620,760,860): d.rectangle((150,yy,1000,yy+26),fill=(14,14,14)); d.rectangle((150,yy+8,1000,yy+18),fill=(40,40,40))
# 24 pin, sata
d.rectangle((1150,250,1205,560),fill=(18,18,18))
for i in range(4): d.rectangle((1150-i*0,700+i*45,1205,735+i*45),fill=(15,15,15))
# M.2 slot
d.rectangle((420,520,1000,580),fill=(70,72,76)); d.text((440,530),'M.2',fill=(190,190,190),font=F(26))
# caps
for i in range(30):
    x=rng.integers(200,1100);y=rng.integers(140,600);d.ellipse((x,y,x+22,y+22),fill=(30,30,32),outline=(120,120,120))
# I/O shroud
d.rectangle((0,120,100,560),fill=(45,47,50))
# screw holes
for x,y in [(40,40),(40,930),(600,40),(1180,40),(600,930),(1180,930),(600,500)]: d.ellipse((x-18,y-18,x+18,y+18),fill=(180,170,110)); d.ellipse((x-9,y-9,x+9,y+9),fill=(30,30,30))
d.text((780,880),'ATX',fill=(200,205,200),font=F(28,True))
im.save(T+'pcb.png')
# LCD 400x170
lcd=Image.new('RGB',(400,170),(158,170,150)); d=ImageDraw.Draw(lcd)
d.text((40,20),'0.00',fill=(30,34,30),font=F(110,True)); d.text((320,110),'V~',fill=(30,34,30),font=F(36,True))
lcd=lcd.filter(ImageFilter.GaussianBlur(.8)); lcd.save(T+'lcd.png')
# meter face 600x900 (dial labels)
mf=Image.new('RGB',(600,900),(38,40,44)); d=ImageDraw.Draw(mf)
labs=['OFF','V~','V⎓','mV','Ω','•)))','A','mA','µA']
import math
for i,l in enumerate(labs):
    a=math.radians(-150+i*(300/(len(labs)-1)))
    x=300+215*math.sin(a); y=560-215*math.cos(a)
    d.text((x,y),l,fill=(235,235,235),font=F(30,True),anchor='mm')
d.text((300,880),'',fill=(255,255,255))
for i,(x,l) in enumerate([(90,'10A'),(230,'mA µA'),(370,'COM'),(510,'VΩ')]): d.text((x,815),l,fill=(230,230,230),font=F(26,True),anchor='mm')
mf.save(T+'meterface.png')
# ESD bag print 600x800
bg=Image.new('RGBA',(600,800),(0,0,0,0)); d=ImageDraw.Draw(bg)
d.rectangle((0,0,600,46),fill=(230,230,230,90))
d.polygon([(300,250),(420,460),(180,460)],outline=(255,200,40,255),width=10)
d.ellipse((265,330,335,420),outline=(255,200,40,255),width=8)
d.text((300,520),'ATTENTION',fill=(255,200,40,255),font=F(44,True),anchor='mm')
d.text((300,575),'OBSERVE PRECAUTIONS',fill=(255,200,40,230),font=F(28,True),anchor='mm')
d.text((300,612),'ELECTROSTATIC SENSITIVE',fill=(255,200,40,230),font=F(28,True),anchor='mm')
d.text((300,649),'DEVICES',fill=(255,200,40,230),font=F(28,True),anchor='mm')
bg.save(T+'bagprint.png')
# grille: hex perforation alpha (1=metal) 512x512 tile
g=Image.new('L',(512,512),255); d=ImageDraw.Draw(g); r=13; sx=32; sy=28
for j in range(-1,20):
    for i in range(-1,18):
        x=i*sx+(sx/2 if j%2 else 0); y=j*sy; d.ellipse((x-r,y-r,x+r,y+r),fill=0)
g.save(T+'grille.png')
# tags
def tag(txt,fn,bgc,fg):
    t=Image.new('RGB',(520,260),bgc); d=ImageDraw.Draw(t); d.rectangle((8,8,511,251),outline=fg,width=6)
    d.ellipse((30,110,70,150),fill=(30,30,30)); 
    for k,line in enumerate(txt.split('\n')): d.text((290,95+k*80),line,fill=fg,font=F(62,True),anchor='mm')
    t.save(T+fn)
tag('DO NOT USE\nDAMAGED','tag_dnu.png',(244,191,40),(40,30,0))
tag('CLEAN DUST\nBEFORE USE','tag_dust.png',(245,244,238),(20,44,60))
# strip label
sl=Image.new('RGB',(200,60),(230,230,226)); ImageDraw.Draw(sl).text((100,30),'15A 125V',fill=(90,90,90),font=F(28,True),anchor='mm'); sl.save(T+'striplabel.png')
print('ok')
