import numpy as np, math
from PIL import Image, ImageDraw, ImageFilter, ImageFont
T='/tmp/b3d/tex/'; rng=np.random.default_rng(11)
F=lambda s,b=False: ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans%s.ttf'%('-Bold' if b else ''),s)
# ESD mat 2720x1320 (2 px/mm), blue-gray with faint grid, wear, logo
W,H=2720,1320
base=np.zeros((H,W,3),np.float32); base[...]=(36,74,108)
n=rng.normal(0,1,(H//8,W//8)); n=np.array(Image.fromarray(((n*30)+128).clip(0,255).astype(np.uint8)).resize((W,H),Image.BICUBIC)).astype(np.float32)/255-.5
base+=n[...,None]*14
fine=rng.normal(0,4,(H,W,1)); base+=fine
im=Image.fromarray(base.clip(0,255).astype(np.uint8)); d=ImageDraw.Draw(im)
for x in range(0,W,100): d.line((x,0,x,H),fill=(44,84,118),width=2)
for y in range(0,H,100): d.line((0,y,W,y),fill=(44,84,118),width=2)
# ESD symbol + text bottom-left corner
cx,cy=170,1150
d.ellipse((cx-70,cy-70,cx+70,cy+70),outline=(190,170,70),width=8)
d.polygon([(cx,cy-52),(cx+46,cy+30),(cx-46,cy+30)],outline=(190,170,70),width=7)
d.line((cx-20,cy+8,cx+5,cy-18),fill=(190,170,70),width=7)
d.text((cx+100,cy-28),'ESD PROTECTED WORK AREA',fill=(190,170,70),font=F(44,True))
d.text((cx+100,cy+26),'Connect wrist strap before handling parts',fill=(190,180,120),font=F(30))
# wear patches and scratches
im=im.convert('RGBA'); ov=Image.new('RGBA',(W,H),(0,0,0,0)); od=ImageDraw.Draw(ov)
for i in range(6):
    x=rng.integers(300,W-300); y=rng.integers(200,H-200); r=rng.integers(120,300)
    od.ellipse((x-r,y-r*.6,x+r,y+r*.6),fill=(255,255,255,5))
for i in range(140):
    x=rng.integers(0,W); y=rng.integers(0,H); L=rng.integers(20,160); a=rng.uniform(0,math.pi)
    od.line((x,y,x+L*math.cos(a),y+L*math.sin(a)),fill=(170,195,215,int(rng.integers(25,70))),width=1)
ov=ov.filter(ImageFilter.GaussianBlur(1.2)); im.alpha_composite(ov); im.convert('RGB').save(T+'esdmat.jpg',quality=92)
# benchtop laminate 4800x1800 (2px/mm for 2.4x0.9m): maple butcher-block strips
W,H=4800,1800
strips=[]; y=0; img=np.zeros((H,W,3),np.float32)
while y<H:
    h=min(int(rng.integers(70,110)),H-y); tone=rng.uniform(-.12,.12)
    col=np.array([118,84,54])*(1+tone)
    g=rng.normal(0,1,(max(1,h//6),W//40)); g=np.array(Image.fromarray(((g*40)+128).clip(0,255).astype(np.uint8)).resize((W,h),Image.BICUBIC)).astype(np.float32)/255-.5
    img[y:y+h]=col+g[...,None]*38
    img[y:y+2]*=.75; y+=h
img+=rng.normal(0,3,(H,W,1))
im=Image.fromarray(img.clip(0,255).astype(np.uint8)).convert('RGBA'); ov=Image.new('RGBA',(W,H),(0,0,0,0)); od=ImageDraw.Draw(ov)
for i in range(400):
    x=rng.integers(0,W); y=rng.integers(0,H); L=rng.integers(15,180); a=rng.uniform(0,math.pi)
    od.line((x,y,x+L*math.cos(a),y+L*math.sin(a)),fill=(230,200,160,int(rng.integers(20,60))),width=1)
for i in range(18):  # dark marks, pen, rings
    x=rng.integers(100,W-100); y=rng.integers(100,H-100)
    if rng.random()<.4: r=rng.integers(30,45); od.ellipse((x-r,y-r,x+r,y+r),outline=(60,35,20,40),width=5)
    else: od.line((x,y,x+rng.integers(-80,80),y+rng.integers(-20,20)),fill=(30,30,60,60),width=2)
ov=ov.filter(ImageFilter.GaussianBlur(.8)); im.alpha_composite(ov); im.convert('RGB').save(T+'bench.jpg',quality=90)
# stickers
def sticker(fn,size,lines,bg=(238,238,232),fg=(30,30,30),barcode=False):
    s=Image.new('RGB',size,bg); d=ImageDraw.Draw(s); y=10
    for t,sz,b in lines: d.text((14,y),t,fill=fg,font=F(sz,b)); y+=sz+8
    if barcode:
        x=14
        while x<size[0]-14:
            w=int(rng.integers(1,5)); d.rectangle((x,size[1]-60,x+w,size[1]-14),fill=fg); x+=w+int(rng.integers(1,4))
    s.save(T+fn)
sticker('asset.png',(420,200),[('TDM LAB  ASSET #0412',30,True),('Property of Room 114',22,False)],barcode=True)
sticker('psu.png',(500,300),[('650W 80 PLUS BRONZE',30,True),('AC INPUT 100-240V~ 10-5A 50/60Hz',20,False),('+12V 54A  +5V 20A  +3.3V 20A',20,False),('CAUTION: HAZARDOUS VOLTAGE INSIDE',20,True),('DO NOT REMOVE COVER',20,True)])
sticker('fanhub.png',(200,200),[('',10,False)],bg=(20,20,22))
fh=Image.open(T+'fanhub.png'); d=ImageDraw.Draw(fh); d.ellipse((4,4,196,196),fill=(28,28,30)); d.text((100,80),'12V',fill=(200,200,200),font=F(34,True),anchor='mm'); d.text((100,125),'0.25A',fill=(170,170,170),font=F(26),anchor='mm'); fh.save(T+'fanhub.png')
sticker('ssd.png',(500,180),[('SSD 1TB  SATA III',34,True),('S/N 2K4419TDM',22,False)],bg=(30,32,36),fg=(220,220,220))
sticker('ram.png',(600,120),[('DDR4 8GB 3200',40,True)],bg=(25,25,28),fg=(230,230,230))
print('ok')
