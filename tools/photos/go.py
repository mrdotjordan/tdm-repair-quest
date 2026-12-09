import sys, json, urllib.request, urllib.parse, re, time, os, io
from PIL import Image, ImageDraw
UA={'User-Agent':'ClaudeCode-asset-fetch/1.0 (https://claude.ai/code; low-volume educational use)'}
def get(url):
    for i in range(6):
        try: return urllib.request.urlopen(urllib.request.Request(url,headers=UA),timeout=60).read()
        except urllib.error.HTTPError as e:
            if e.code==429: time.sleep(10*(i+1)); continue
            raise
F='/tmp/cm/cands.json'; out=json.load(open(F)) if os.path.exists(F) else {}
for n,t in enumerate(sys.argv[1:],int(__import__('os').environ.get('OFF','0'))):
    if t not in out:
        p={'action':'query','generator':'search','gsrsearch':t+' filetype:bitmap','gsrnamespace':'6','gsrlimit':'10','prop':'imageinfo','iiprop':'url|size|extmetadata','format':'json'}
        d=json.loads(get('https://commons.wikimedia.org/w/api.php?'+urllib.parse.urlencode(p)))
        res=[]
        for pg in sorted(d.get('query',{}).get('pages',{}).values(),key=lambda x:x.get('index',0)):
            ii=pg['imageinfo'][0];m=ii.get('extmetadata',{})
            res.append({'title':pg['title'],'w':ii['width'],'h':ii['height'],'lic':m.get('LicenseShortName',{}).get('value','?'),'licurl':m.get('LicenseUrl',{}).get('value',''),'artist':re.sub('<[^>]+>','',m.get('Artist',{}).get('value','?')).strip(),'page':ii['descriptionurl']})
        out[t]=res; json.dump(out,open(F,'w'),indent=1)
    tiles=[]
    for i,r in enumerate(out[t]):
        try: im=Image.open(io.BytesIO(get('https://commons.wikimedia.org/w/thumb.php?'+urllib.parse.urlencode({'f':r['title'][5:],'w':'330'})))).convert('RGB')
        except Exception as e: im=Image.new('RGB',(10,10),'red')
        im.thumbnail((300,280)); tl=Image.new('RGB',(300,300),'white'); tl.paste(im,((300-im.width)//2,0)); ImageDraw.Draw(tl).text((4,284),f"{i} {r['lic']} {r['title'][5:40]}",fill='black'); tiles.append(tl); time.sleep(1.5)
    if not tiles: print('empty',t,flush=True); continue
    S=Image.new('RGB',(5*300,((len(tiles)+4)//5)*300),'#888')
    for i,tl in enumerate(tiles): S.paste(tl,((i%5)*300,(i//5)*300))
    S.save(f'/tmp/cm/sheet_{n:02d}.png'); print('done',n,t,flush=True)
