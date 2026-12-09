import numpy as np
from PIL import Image, ImageFilter, ImageDraw
W,H=1600,1000; rng=np.random.default_rng(11)
def nz(scale,blur=0):
    n=rng.random((H//scale+2,W//scale+2)); im=Image.fromarray((n*255).astype(np.uint8)).resize((W,H),Image.BICUBIC)
    if blur: im=im.filter(ImageFilter.GaussianBlur(blur))
    return np.array(im)/255.
fine=nz(1)*0.6+nz(2)*0.4; low=nz(160,20)
lam=np.stack([196+10*fine+10*low,191+10*fine+10*low,180+10*fine+8*low],-1)
img=lam.copy()
fy=845
conc=nz(1)*0.35+nz(6)*0.3+nz(90,10)*0.35
img[fy:]=np.stack([118+34*conc,117+33*conc,113+31*conc],-1)[fy:]
img[fy-14:fy]=np.array([34,36,38])+nz(1)[fy-14:fy,:,None]*10   # black T-molding edge
img[fy-14:fy-11]+=30
img[fy:fy+40]*=np.linspace(0.45,1,40)[:,None,None]               # shadow under bench edge
img[fy+70:fy+84]=np.array([206,166,40])+nz(1)[fy+70:fy+84,:,None]*25   # walkway tape
mx0,my0,mx1,my1=125,70,1475,790
sp=nz(1)*0.55+nz(3)*0.25+nz(200,30)*0.2
mat=np.stack([64+18*sp,96+18*sp,108+18*sp],-1)
mask=Image.new('L',(W,H),0); ImageDraw.Draw(mask).rounded_rectangle((mx0,my0,mx1,my1),radius=22,fill=255)
m=np.array(mask)/255.; sh=np.array(mask.filter(ImageFilter.GaussianBlur(10)))/255.
img=img*(1-0.32*np.roll(np.roll(sh,8,0),4,1)[...,None]); img=img*(1-m[...,None])+mat*m[...,None]
edge=np.array(mask.filter(ImageFilter.FIND_EDGES).filter(ImageFilter.GaussianBlur(1)))/255.; img+=edge[...,None]*35
yy,xx=np.mgrid[0:H,0:W]; cx,cy=1430,742; r=np.hypot(xx-cx,yy-cy)
img[(r<17)&(r>=13)]=[30,34,38]; s=(r<13); sh2=np.clip(1.25-(xx-cx+yy-cy)/26,0.55,1.4)
img[s]=np.stack([196*sh2,200*sh2,204*sh2],-1)[s]
vig=1-0.22*(((xx-W*0.5)/(W*0.8))**2+((yy-H*0.32)/(H*0.95))**2); img*=vig[...,None]
Image.fromarray(np.clip(img,0,255).astype(np.uint8)).save('/mnt/project-files/tdm-repair-quest/assets/bench.webp','WEBP',quality=82,method=6)
print('ok')
