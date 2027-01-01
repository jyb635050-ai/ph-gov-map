#!/usr/bin/env python3
"""把 faeldon/philippines-json-maps（PSGC 2026Q3，MIT）的 TopoJSON 压成网页用的紧凑格式。
用法: build_geo.py <topojson 根目录> <输出 data 目录>"""
import json,glob,sys,os,math,re
SRC,OUT=sys.argv[1],sys.argv[2]
def load(f,q):
    d=json.load(open(f)); s,t=d['transform']['scale'],d['transform']['translate']; A=[]
    for a in d['arcs']:
        x=y=0; o=[]
        for dx,dy in a:
            x+=dx;y+=dy; p=(round((x*s[0]+t[0])*q),round((y*s[1]+t[1])*q))
            if not o or o[-1]!=p: o.append(p)
        if len(o)==1: o.append(o[0])
        A.append(o)
    return A,list(d['objects'].values())[0]['geometries']
def enc(a):
    o=[a[0][0],a[0][1]]
    for p,q in zip(a,a[1:]): o+=[q[0]-p[0],q[1]-p[1]]
    return o
def polys(g): return [] if not g.get('type') else [g['arcs']] if g['type']=='Polygon' else g['arcs']
def ring(A,r):
    o=[]
    for i in r:
        a=A[i] if i>=0 else A[~i][::-1]; o+=a if not o else a[1:]
    return o
def area(r): return sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(r,r[1:]))/2
def inside(x,y,rs):
    c=False
    for r in rs:
        for (x1,y1),(x2,y2) in zip(r,r[1:]):
            if (y1>y)!=(y2>y) and x<(x2-x1)*(y-y1)/(y2-y1)+x1: c=not c
    return c
def dist(x,y,rs):
    m=1e18
    for r in rs:
        for (x1,y1),(x2,y2) in zip(r,r[1:]):
            dx,dy=x2-x1,y2-y1; L=dx*dx+dy*dy; t=0 if L==0 else max(0,min(1,((x-x1)*dx+(y-y1)*dy)/L)); m=min(m,(x-x1-t*dx)**2+(y-y1-t*dy)**2)
    return m
def label(ps):
    """最大一块里离边界最远的点，近似"""
    ps=sorted(ps,key=lambda rs:-abs(area(rs[0])))
    if not ps: return None
    r=ps[0][0]; A2=area(r)
    if A2:  # 多数区域质心就在内部，直接用；只有弯月形的才做网格搜索
        cx=sum((a[0]+b[0])*(a[0]*b[1]-b[0]*a[1]) for a,b in zip(r,r[1:]))/(6*A2); cy=sum((a[1]+b[1])*(a[0]*b[1]-b[0]*a[1]) for a,b in zip(r,r[1:]))/(6*A2)
        if inside(cx,cy,ps[0]): return [round(cx),round(cy)]
    rs=ps[0]; st=max(1,len(rs[0])//60); rs=[r[::st]+[r[0]] if len(r)>70 else r for r in rs]
    X=[p[0] for p in rs[0]];Y=[p[1] for p in rs[0]]; x0,x1,y0,y1=min(X),max(X),min(Y),max(Y); best=(-1,(x0+x1)/2,(y0+y1)/2)
    for k in range(2):
        n=9; c=best if k else None; w=(x1-x0)/(n**k if k else 1); h=(y1-y0)/(n**k if k else 1); cx,cy=(best[1],best[2]) if k else ((x0+x1)/2,(y0+y1)/2)
        for i in range(n):
            for j in range(n):
                x=cx+w*((i+.5)/n-.5)*(2 if k else 1); y=cy+h*((j+.5)/n-.5)*(2 if k else 1)
                if inside(x,y,rs):
                    d=dist(x,y,rs)
                    if d>best[0]: best=(d,x,y)
    return [round(best[1]),round(best[2])]
Q2=1e5
def bgy(f):
    A,G=load(f,Q2); k=G[0]['properties']['adm3_psgc']; o=[]; 
    for g in G:
        p=g['properties']
        if p.get('geo_level')!='Bgy': continue
        R=[[ring(A,r) for r in poly] for poly in polys(g)]; o.append([p['adm4_psgc']%1000,p['adm4_en'],polys(g),label(R)])
    s='PHG.bgy('+json.dumps({'id':k,'q':Q2,'arcs':[enc(a) for a in A],'b':o},separators=(',',':'),ensure_ascii=False)+')'; open(f'{OUT}/bgy/{k}.js','w').write(s); return len(s)
def main():
    Q=1e4; arcs=[]; mun={}; prov={}; 
    for f in sorted(glob.glob(SRC+'/provdists/medres/*.json')):
        A,G=load(f,Q); base=len(arcs); use={}
        for g in G:
            p=g['properties']; ps=polys(g)
            for poly in ps:
                for r in poly:
                    for i in r: use[i if i>=0 else ~i]=use.get(i if i>=0 else ~i,0)+1
            R=[[ring(A,r) for r in poly] for poly in ps]
            mun[p['adm3_psgc']]={'n':p['adm3_en'],'p':p['adm2_psgc'],'a':[[[ (i+base if i>=0 else ~(~i+base)) for i in r] for r in poly] for poly in ps],'c':label(R),'km':p['area_km2']}
            prov.setdefault(p['adm2_psgc'],{'r':p['adm1_psgc'],'e':[]})
        # 只被用到一次的弧就是省界；首尾相接拼成环
        ext=[i for i,c in use.items() if c==1]; ends={}
        left=set(ext); rings=[]
        for i in ext: ends.setdefault(A[i][0],[]).append(i); ends.setdefault(A[i][-1],[]).append(~i)
        while left:
            i=left.pop(); r=[i]; s=A[i][0]; e=A[i][-1]
            while e!=s:
                nx=[j for j in ends.get(e,[]) if (j if j>=0 else ~j) in left]
                if not nx: break
                j=nx[0]; left.discard(j if j>=0 else ~j); r.append(j); e=A[j][-1] if j>=0 else A[~j][0]
            rings.append(r)
        pid=G[0]['properties']['adm2_psgc']; rr=[(r,ring(A,r)) for r in rings]; rr=[x for x in rr if len(x[1])>3]
        rr.sort(key=lambda x:-abs(area(x[1]))); outs=[]
        for r,c in rr:
            host=next((o for o in outs if abs(area(o[1]))>abs(area(c)) and inside(c[0][0]+.01,c[0][1]+.01,[o[1]]) and inside(c[len(c)//2][0]+.01,c[len(c)//2][1]-.01,[o[1]])),None)
            if host: host[2].append(r)
            else: outs.append((r,c,[]))
        prov[pid]['a']=[[[ (i+base if i>=0 else ~(~i+base)) for i in r] for r in [o[0]]+o[2]] for o in outs]; prov[pid]['c']=label([[o[1]] for o in outs]); prov[pid].pop('e',None)
        arcs+=[enc(a) for a in A]
    for f in glob.glob(SRC+'/regions/medres/*.json'):
        for g in list(json.load(open(f))['objects'].values())[0]['geometries']:
            p=g['properties']; prov[p['adm2_psgc']].update(n=p['adm2_en'],km=p['area_km2'])
    open(OUT+'/geo.js','w').write('PHG.geo('+json.dumps({'q':Q,'arcs':arcs,'mun':mun,'prov':prov},separators=(',',':'),ensure_ascii=False)+')')
    from multiprocessing import Pool
    with Pool(max(2,(os.cpu_count() or 4)-3)) as P: z=P.map(bgy,glob.glob(SRC+'/municities/medres/*.json'),chunksize=16)
    print(len(mun),len(prov),len(arcs),os.path.getsize(OUT+'/geo.js')/1e6,'bgy',len(z),sum(z)/1e6)
if __name__=='__main__': main()
