# usage: cut.py in.jpg out.png [model]  -> RGBA cutout, cropped to content
import sys, numpy as np, onnxruntime as ort
from PIL import Image, ImageFilter
src,dst=sys.argv[1],sys.argv[2]; model=sys.argv[3] if len(sys.argv)>3 else 'isnet'
im=Image.open(src).convert('RGB')
if model=='isnet': size,mean,std,path=1024,(0.485,0.456,0.406),(1,1,1),'/tmp/models/isnet.onnx'
else: size,mean,std,path=320,(0.485,0.456,0.406),(0.229,0.224,0.225),'/tmp/models/u2net.onnx'
s=ort.InferenceSession(path,providers=['CPUExecutionProvider'])
x=np.array(im.resize((size,size),Image.LANCZOS)).astype(np.float32)/max(np.array(im).max(),1)
x=(x-np.array(mean))/np.array(std); x=x.transpose(2,0,1)[None].astype(np.float32)
p=s.run(None,{s.get_inputs()[0].name:x})[0][:,0]
p=(p-p.min())/(p.max()-p.min()); m=Image.fromarray((p[0]*255).astype(np.uint8)).resize(im.size,Image.LANCZOS)
m=m.point(lambda v: 0 if v<40 else 255 if v>215 else int((v-40)*255/175))
out=im.convert('RGBA'); out.putalpha(m)
bb=m.point(lambda v:255 if v>20 else 0).getbbox()
if bb: out=out.crop((max(bb[0]-4,0),max(bb[1]-4,0),min(bb[2]+4,im.width),min(bb[3]+4,im.height)))
out.save(dst); print(dst,out.size)
