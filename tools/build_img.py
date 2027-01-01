#!/usr/bin/env python3
"""portraits: crop around the face, write img/*.webp, img/s/*.webp, data/faces.js, data/cred.js   usage: build_img.py <scratch> <project>"""
import json,os,sys,glob,base64,io,subprocess,math
from PIL import Image,ImageOps
S,OUT=sys.argv[1:3]; os.chdir(S); os.makedirs(OUT+'/img/s',exist_ok=True)
D=json.load(open('stage1.json')); CR=D['CRED']; src={}
for k in CR:
    p='img330/%s.img'%k if not k.startswith('st-') else None
    if k.startswith('st-'):
        h=[x for x in glob.glob('imgst/*') if os.path.basename(x).startswith(k[3:])]; p=h[0] if h else None
    if p and os.path.exists(p): src[k]=p
BX=json.load(open('facebox.json')) if os.path.exists('facebox.json') else {}
todo=[p for p in src.values() if os.path.basename(p) not in BX]
if todo:
    ps=[]; n=4; step=math.ceil(len(todo)/n)
    for i in range(0,len(todo),step):
        f='facelist%d.txt'%i; open(f,'w').write('\n'.join(os.path.abspath(p) for p in todo[i:i+step])); ps.append(subprocess.Popen(['osascript','-l','JavaScript','faces.js.jxa',os.path.abspath(f)],stdout=subprocess.PIPE,text=True))
    for p in ps: BX.update(json.loads(p.communicate()[0]))
    json.dump(BX,open('facebox.json','w'))
noface=[]; multi=[]
def crop(k,p):
    im=ImageOps.exif_transpose(Image.open(p))
    if im.mode in('RGBA','LA','P'): im=im.convert('RGBA'); bg=Image.new('RGBA',im.size,(236,239,243,255)); bg.alpha_composite(im); im=bg
    im=im.convert('RGB'); W,H=im.size; b=BX.get(os.path.basename(p)) or []
    if b:
        x,y,w,h=max(b,key=lambda q:q[2]*q[3]); cx=(x+w/2)*W; cy=(1-y-h/2)*H; s=max(w*W,h*H)*2.15; cy+=s*.055
        if len(b)>1: multi.append(k)
    else: noface.append(k); s=min(W,H); cx=W/2; cy=s/2 if H>W else H/2
    s=min(s,W,H); l=min(max(0,cx-s/2),W-s); t=min(max(0,cy-s/2),H-s); return im.crop((round(l),round(t),round(l+s),round(t+s)))
for f in glob.glob(OUT+'/img/*.webp')+glob.glob(OUT+'/img/s/*.webp'):      # drop portraits no longer used
    if os.path.basename(f)[:-5] not in src and len(src)>250: os.remove(f)   # never clear the folder when the originals are missing
size=0
for k,p in src.items():
    a,b=OUT+'/img/%s.webp'%k,OUT+'/img/s/%s.webp'%k
    try: c=crop(k,p)
    except Exception as e: print('bad image',k,p,e); continue
    c.resize((min(360,max(200,c.width)),)*2,Image.LANCZOS).save(a,'WEBP',quality=82,method=4); c.resize((120,120),Image.LANCZOS).save(b,'WEBP',quality=80,method=4); size+=os.path.getsize(a)+os.path.getsize(b)
P=D['P']; F={}
for i,r in P.items():
    if r.get('i') in src and any(c[0] in('GOV','MAY') for c in r.get('c',[])):
        im=Image.open(OUT+'/img/%s.webp'%r['i']).resize((76,76),Image.LANCZOS); bf=io.BytesIO(); im.save(bf,'WEBP',quality=76,method=6); F[i]=base64.b64encode(bf.getvalue()).decode()
open(OUT+'/data/faces.js','w').write('PHG.faces(%s);'%json.dumps(F,separators=(',',':'))); open(OUT+'/data/cred.js','w').write('PHG.cred(%s);'%json.dumps({k:v for k,v in CR.items() if k in src},ensure_ascii=False,separators=(',',':')))
print('portraits',len(src),'of',len(CR),'| no face found',len(noface),noface[:30],'| several faces',len(multi),'|',size//1024,'KB | map faces',len(F),os.path.getsize(OUT+'/data/faces.js')//1024,'KB')
json.dump(noface,open('noface.json','w'))
