#!/usr/bin/env python3
"""stage1.json + tools/src -> data/*.js   usage: build_out.py <scratch> <project>"""
import json,re,sys,os,math,random,collections,unicodedata
S=sys.argv[1]; OUT=sys.argv[2]; HERE=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[S,HERE]; os.chdir(S)
import zh
from names import norm
from triang import toks,sim
J=lambda p:json.load(open(p)); SRC=lambda p:J(HERE+'/src/'+p)
D=J('stage1.json'); P=D['P']; LG=D['LG']; PV=D['PROV']; DS=D['DIST']; NAT=D['NAT']; T2P=D['T2P']; BIR=J('bir.json')
OFF=SRC('offices.json'); OFF.pop('401014000',None) if not OFF.get('401014000',{}).get('items') else 0
BG=SRC('barangay.json'); GR=SRC('groups.json'); PA=SRC('parties.json'); TI=SRC('ties.json')
geo=open(OUT+'/data/geo.js').read(); geo=json.loads(geo[geo.index('(')+1:geo.rindex(')')]); PRV=geo['prov']; MUN=geo['mun']
red={}
for c in('people','people2'):
    for a,v in J('wiki/%s.json'%c).items():
        if v: red[a]=v['title']
pidof=lambda l:T2P.get(red.get(l,l)) if l else None
def w(name,fn,obj):
    s='PHG.%s(%s);'%(fn,json.dumps(obj,ensure_ascii=False,separators=(',',':'))); open(OUT+'/data/'+name,'w').write(s); print(name,len(s.encode())//1024,'KB')
# ---- party codes
PN={'pfp':'PFP','partido federal ng pilipinas':'PFP','lakas':'LAKAS','lakas–cmd':'LAKAS','lakas-cmd':'LAKAS','nacionalista':'NP','npc':'NPC','nationalist people\'s coalition':'NPC','nup':'NUP','national unity':'NUP','liberal':'LP','ldp':'LDP','laban ng demokratikong pilipino':'LDP','pdp–laban':'PDPLBN','pdp-laban':'PDPLBN','pdp':'PDPLBN','pdp laban':'PDPLBN','partido demokratiko pilipino':'PDPLBN','aksyon':'AKSYON','independent':'IND','ubjp':'UBJP','kanp':'KANP','hnp':'HNP','akbayan':'AKBYN','pmp':'PMP','kbl':'KBL','reporma':'PDR','hugpong':'HNP','hugpong ng pagbabago':'HNP','nacionalista party':'NP','liberal party':'LP','hugpong sa tawong lungsod':'HTL','una':'UNA','prp':'PRP','one cebu':'1CEBU','1-cebu':'1CEBU','bileg':'BILEG'}
def pcode(x):
    if not x: return ''
    a=re.sub(r'\s*\(.*','',x).strip(); return PN.get(a.lower(),a)
for r in P.values():
    if r.get('pa'):
        full=r['pa']; r['pa']=pcode(full); m=re.search(r'\((.*?)\)',full)
        if m and re.search(r'\d{4}',m[1]): r['ps']=m[1]
for v in PV.values():
    for a in('gov','vg'):
        if a in v: v[a]['pa']=pcode(v[a]['pa'])
for d in DS.values():
    if 'pa' in d: d['pa']=pcode(d['pa'])
for r in NAT['senate']: r[1]=pcode(r[1])
# ---- families
FAM=J('fam.json'); F=[]; ids=set(); pf=collections.defaultdict(list)
LGN=collections.defaultdict(list)
for k,v in LG.items(): LGN[norm(re.sub(' City$','',v['n']))].append(k)
LEVEL={'PRES':9,'VP':8,'SENL':7,'SEN':6,'REPL':6,'CAB':6,'SC':6,'GOV':5,'REP':4,'AGY':4,'VG':3,'MAY':2,'VM':1}
mk=collections.Counter(f['n'] for f in FAM)
def find_local(n,text):
    """a member without own page who is said to be mayor/vice now -> confirm with the current list"""
    for m in re.finditer(r'(vice mayor|mayor)[,\s]+(?:of )?([A-ZÑ][\w\u00c0-\u024f .\'-]+?)[,\s]*\((?:\d{4}[–-]\d{4}[;,] ?)*(\d{4})[–-]present',text,re.I):
        for k in LGN.get(norm(re.sub(' City$','',m[2])),[]):
            e=LG[k].get('v' if 'vice' in m[1].lower() else 'm')
            if e and (sim(n.split()[-1],e['n']) or sim(e['n'].split()[-1],n)) and len(toks(n)&toks(e['n']))>=2: return ['VM' if 'vice' in m[1].lower() else 'MAY',int(k)]
for f in FAM:
    i=re.sub(r'[^a-z0-9]+','-',unicodedata.normalize('NFKD',f['n'].lower()).encode('ascii','ignore').decode()).strip('-'); b=i; n=2
    while i in ids: i='%s-%d'%(b,n); n+=1
    ids.add(i); mem=[]; cur=[]; unit=set()
    for d,nm,l,rel,o in f['m']:
        p=pidof(l); row=[d,nm,p or 0,rel,re.sub(r'^g ; ','',o)]
        if p:
            if i not in pf[p]: pf[p].append(i)
            for c in P[p].get('c',[]):
                if c[0] in('SENL','REPL'): continue
                cur.append([p,c[0],c[1]])
        else:
            x=find_local(nm,o)
            if x: cur.append([nm]+x); row.append(x)
        mem.append(row)
    z=TI['zh'].get(f['n']); F.append({'id':i,'n':f['n'],'z':z,'pl':f['pl'],'m':mem,'cur':cur,'s':sum(LEVEL[c[1]] for c in cur)})
for p,l in pf.items(): P[p]['fm']=l
byid={f['id']:f for f in F}; big={}
for f in sorted(F,key=lambda f:-len(f['m'])): big.setdefault(norm(f['n']),f['id'])
E={}
def edge(a,b,k,en,z):
    if a==b or not a or not b: return
    key=(min(a,b),max(a,b)); e=E.setdefault(key,[]); 
    if [k,en,z] not in e and len(e)<6: e.append([k,en,z])
for p,l in pf.items():
    for x in range(len(l)):
        for y in range(x+1,len(l)): edge(l[x],l[y],'fam','%s belongs to both families'%P[p]['n'],'%s 同属两个家族'%P[p]['n'])
done=set()
for p,r in P.items():
    for k,en,z in(('sp','%s is married to %s','%s 与 %s 是夫妻'),('ch','%s is a parent of %s','%s 是 %s 的父母'),('pt','%s is a child of %s','%s 是 %s 的子女')):
        for x in r.get(k,[]):
            if len(x)>1 and x[1] in P and x[1]!=p:
                q=x[1]; 
                if k=='pt': t=(q,p,'ch')
                elif k=='ch': t=(p,q,'ch')
                else: t=(min(p,q),max(p,q),'sp')
                if t in done: continue
                done.add(t)
                for a in pf.get(p,[]):
                    for b in pf.get(q,[]):
                        if b not in pf[p] and a not in pf[q]: edge(a,b,'fam',en%(r['n'],P[q]['n']),z%(r['n'],P[q]['n']))
    for x in r.get('rl',[]):
        m=re.match(r'(.+?) (?:family|clan)\b',x[0])
        if m and norm(m[1]) in big:
            b=big[norm(m[1])]
            for a in pf.get(p,[]):
                if b not in pf[p]: edge(a,b,'fam','%s is listed with the %s family'%(r['n'],byid[b]['n']),'%s 的资料列有 %s 家族亲属关系'%(r['n'],byid[b]['n']))
for a,b,k,en,z in TI['ties']: edge(big[norm(a)],big[norm(b)],k,en,z)
# relations recorded in Wikidata (spouse, child, parent, sibling, relative)
WD=J('wiki/wd_people.json'); Q2P=D['Q2P']; nw=0
def claims(q,pr):
    for c in WD.get(q,{}).get('claims',{}).get(pr,[]):
        v=c['mainsnak'].get('datavalue',{}).get('value')
        if c.get('rank')!='deprecated' and isinstance(v,dict) and v.get('id') in Q2P: yield Q2P[v['id']]
for q,p in Q2P.items():
    if p not in P: continue
    for pr,k,en,z in(('P26','sp','%s is married to %s','%s 与 %s 是夫妻'),('P40','ch','%s is a parent of %s','%s 是 %s 的父母'),('P22','pt','%s is a child of %s','%s 是 %s 的子女'),('P25','pt','%s is a child of %s','%s 是 %s 的子女'),('P3373','sb','%s is a sibling of %s','%s 与 %s 是兄弟姐妹'),('P1038','rl','%s is a relative of %s','%s 与 %s 是亲属')):
        for x in claims(q,pr):
            if x==p or x not in P: continue
            if not any(len(y)>1 and y[1]==x for kk in('sp','ch','pt','sb','rl') for y in P[p].get(kk,[])): P[p].setdefault(k,[]).append([P[x]['n'],x]); nw+=1
            for a in pf.get(p,[]):
                for b in pf.get(x,[]):
                    if b not in pf[p] and a not in pf[x] and (min(a,b),max(a,b)) not in E: edge(a,b,'fam',en%(P[p]['n'],P[x]['n']),z%(P[p]['n'],P[x]['n']))
print('wikidata relations added',nw,'edges',len(E))
# ---- tycoon groups
tt={v:k for k,v in J('lgu_title.json').items()}
gfix=lambda i:i if i.endswith('-g') else i+'-g'          # keep group ids apart from family ids (Tan, Uy, Co ...)
GI={g['id'] for g in GR}; TI['gties']=[[gfix(a),gfix(b) if b in GI else b]+r for a,b,*r in TI['gties']]
for g in GR: g['id']=gfix(g['id'])
assert not {g['id'] for g in GR}&ids
for g in GR:
    g['lead']=[pidof(x) for x in g['lead'] if pidof(x)]
    for p in g['lead']: P[p]['gp']=g['id']
    if g.get('found') and pidof(g['found']): g['fo']=pidof(g['found']); P[g['fo']]['gp']=g['id']
    g['at']=[[int(tt[a]),b,c] for a,b,c in g['at']]; g.pop('found',None)
    if g.get('fam'): g['fam']=big[norm(g['fam'])]
GE=[]
for a,b,k,en,z in TI['gties']:
    GE.append([a,b if b in {g['id'] for g in GR} else big[norm(b)],k,en,z])
# ---- face shown for each family: highest current post, members carrying the family name first
for f in F:
    f['cur'].sort(key=lambda c:-LEVEL[c[1]]); nn=norm(f['n'])
    parts=[norm(x) for x in re.split(r'[-–/]',f['n']) if len(x)>1]
    ok=lambda p:any(q in norm(P[p]['n']) for q in parts)
    c=[(0 if ok(x[0]) else 1,-LEVEL[x[1]],x[0]) for x in f['cur'] if x[0] in P and P[x[0]].get('i')]
    m=[(2 if ok(x[2]) else 3,-len(P[x[2]].get('o',[])),x[2]) for x in f['m'] if x[2] and P[x[2]].get('i')]
    a=sorted(c)+sorted(m)
    if a: f['fc']=a[0][2]
# ---- layout of the relation graph
nodes=sorted({x for k in E for x in k}|{f['id'] for f in F if f['s']>=10}|{x for e in GE for x in e[:2]}|{g['id'] for g in GR})
links=[(a,b) for a,b in E]+[(e[0],e[1]) for e in GE]
gid={g['id']:g for g in GR}
def size(i): return 20 if i in gid else 9+2.6*math.sqrt(byid[i]['s'])
random.seed(7); pos={}; R0=lambda n:0 if n in gid else byid[n]['s']
adj=collections.defaultdict(set)
for a,b in links: adj[a].add(b); adj[b].add(a)
comp=[]; seen=set()
for n in nodes:
    if n in seen: continue
    st=[n]; c=[]; seen.add(n)
    while st:
        q=st.pop(); c.append(q)
        for y in adj[q]:
            if y not in seen: seen.add(y); st.append(y)
    comp.append(c)
comp.sort(key=len,reverse=True); core=comp[0]; print('graph',len(nodes),'nodes',len(links),'links; comps',[len(c) for c in comp][:12])
CX=lambda n:430 if n in gid else -170          # business groups sit on the right, families on the left
for S0 in([n for n in nodes if n not in gid],[n for n in nodes if n in gid]):
    for i,n in enumerate(sorted(S0,key=lambda n:(-len(adj[n]),-R0(n)))): a=i*2.399963; r=46*math.sqrt(i+.3); pos[n]=[CX(n)+r*math.cos(a),r*math.sin(a)]
R={n:size(n) for n in nodes}
for it in range(700):
    t=max(.02,1-it/620)*14; f={n:[0,0] for n in nodes}
    for i,a in enumerate(nodes):
        ax,ay=pos[a]
        for b in nodes[i+1:]:
            dx=ax-pos[b][0]; dy=ay-pos[b][1]; d=math.hypot(dx,dy) or .1; mn=R[a]+R[b]+42
            k=2600/(d*d)+(max(0,mn-d)*.9); k=min(k,40); fx=dx/d*k; fy=dy/d*k; f[a][0]+=fx; f[a][1]+=fy; f[b][0]-=fx; f[b][1]-=fy
        f[a][0]-=(ax-CX(a))*(.05 if a in gid else .02); f[a][1]-=ay*(.022 if a in gid else .03)
    for a,b in links:
        dx=pos[a][0]-pos[b][0]; dy=pos[a][1]-pos[b][1]; d=math.hypot(dx,dy) or .1; k=(d-(R[a]+R[b]+46))*.09; f[a][0]-=dx/d*k; f[a][1]-=dy/d*k; f[b][0]+=dx/d*k; f[b][1]+=dy/d*k
    for n in nodes:
        m=math.hypot(*f[n]) or 1; s=min(m,t)/m; pos[n][0]+=f[n][0]*s; pos[n][1]+=f[n][1]*s
ov=sum(1 for i,a in enumerate(nodes) for b in nodes[i+1:] if math.hypot(pos[a][0]-pos[b][0],pos[a][1]-pos[b][1])<R[a]+R[b]+6)
xs=[p[0] for p in pos.values()]; ys=[p[1] for p in pos.values()]; print('overlaps',ov,'box',round(max(xs)-min(xs)),round(max(ys)-min(ys)))
for f in F:
    if f['id'] in pos: f['x'],f['y']=[round(v) for v in pos[f['id']]]
    if not f['z']: f.pop('z')
for g in GR: g['x'],g['y']=[round(v) for v in pos[g['id']]]
# ---- regions: provinces, police, tax
RG={k:{'c':v[0],'n':v[1],'z':v[2],'p':[int(p) for p,x in PRV.items() if x['r']==k]} for k,v in zh.REG.items()}
from wtable import tables,plain
pg=J('wiki/pages.json')['Philippine National Police']; tb=tables(pg['text']); RK=[1300000000,1400000000,100000000,200000000,300000000,400000000,1700000000,500000000,600000000,1800000000,700000000,800000000,900000000,1000000000,1100000000,1200000000,1600000000,1900000000]
SP=['Philippine National Police, Wikipedia','https://en.wikipedia.org/wiki/Philippine_National_Police']; SB=['BIR Weekender Briefs 2026','https://www.bir.gov.ph/weekender-briefs']
def rank(s): m=re.match(r'(P[A-Z]{3,5}|PCol|PLtCol)\s+(.+)',s); return (m[1],m[2]) if m else ('',s)
O={k:dict(v) for k,v in OFF.items()}
def add(k,it):
    o=O.setdefault(str(k),{}); l=o.setdefault('items',[])
    if it['k'] in('police','tax') and any(x['k']==it['k'] and x['n'] and sim(x['n'].split()[-1].replace('.',''),it['n'] or '') for x in l): return
    l.append(it)
chk=[]
for k,r in zip(RK,tb[0][1][1:]):
    rk,n=rank(plain(r[4][0])); nm=plain(r[1][0]); have=[x for x in O.get(str(k),{}).get('items',[]) if x['k']=='police']; chk.append((nm,n,[x['n'] for x in have]))
    if not have: add(k,{'k':'police','o':['Regional Director, '+nm,'警察大区总监 · '+re.sub(r'^.*\((.*)\).*',r'\1',nm)],'n':n,'r':rk,'as':pg['ts'][:7],'src':SP})
print(chk[5])
for r in tb[1][1][1:]:
    rk,n=rank(plain(r[4][0])); nm=plain(r[1][0]); add(1300000000,{'k':'police','o':['District Director, '+nm,'警察分区总监 · '+re.sub(r'^.*\((.*)\).*',r'\1',nm)],'n':n,'r':rk,'as':pg['ts'][:7],'d':[plain(r[2][0]),plain(r[2][0])],'src':SP})
def cln(s): s=re.sub(r' And Asst\..*','',s); return re.sub(r'\b(Jr|Sr)$',r'\1.',s)
RRM={'11':600000000,'9A':400000000,'7A':1300000000,'4':300000000,'10':500000000,'19':1100000000,'9B':400000000,'12':1800000000,'16':1000000000,'5':1300000000,'6':1300000000,'13':700000000,'7B':1300000000}
mon=lambda wk:'2026-%02d'%min(12,int((wk-1)*7/30.4)+1)
for c,v in BIR['rr'].items():
    add(RRM[c],{'k':'tax','o':['Regional Director, BIR Revenue Region %s – %s'%(c,v['n']),'税务局 BIR 第%s税务大区（%s）主任'%(c,v['n'])],'n':cln(v['p']),'as':mon(v['w']),'d':['Assistant: '+cln(v['a']),'副主任：'+cln(v['a'])] if v['a'] else None,'src':SB})
NCRC={'Intramuros':'Manila','Paco':'Manila','Quiapo':'Manila','Tondo/San Nicolas':'Manila','Sta.Cruz':'Manila','Novaliches':'Quezon City','North Quezon City':'Quezon City','South Quezon City':'Quezon City','East Makati':'Makati','West Makati City':'Makati','North Makati City':'Makati','South Makati City':'Makati','Cebu City North':'Cebu City','Cebu City South':'Cebu City','East Davao City':'Davao City','West Davao City':'Davao City','Subic Bay Freeport Zone':'Olongapo','Malabon City and Navotas City':'Malabon|Navotas','North Rizal and Marikina City':'@Rizal|Marikina','General Santos City and Sarangani':'General Santos|@Sarangani','Cotabato Province and BARMM SGA':'@Cotabato'}
un=[]
pn=sorted([(x['n'],p) for p,x in PRV.items()],key=lambda x:-len(x[0])); byname=collections.defaultdict(list)
for k,v in LG.items(): byname[re.sub(' City$','',v['n'])].append(k)
for c,v in BIR['rdo'].items():
    nm=re.sub(r' Revenue officers.*','',v['n']); nm={'East Makati':'East Makati'}.get(nm,nm); it={'k':'tax','o':['Revenue District Officer, BIR RD %s – %s'%(c,nm),'税务局 BIR 第%s税区（%s）主任'%(c,nm)],'n':cln(v['p']),'as':mon(v['w']),'d':['Assistant: '+cln(v['a']),'副主任：'+cln(v['a'])] if v['a'] else None,'src':SB}
    tg=[]
    for a in NCRC.get(nm,nm).split('|'):
        if a[0]=='@': tg.append([p for n,p in pn if n==a[1:]][0]); continue
        a2=re.sub(' City$','',a); h=[k for k in byname.get(a2,[]) if (nm in NCRC or nm.endswith('City')) and 'ct' in LG[k] or a2=='Pateros']
        if h: h=[k for k in h if PRV[str(MUN[k]['p'])]['r']==1300000000] or h; tg+=h[:1]; continue
        rest=a
        for n,p in pn:
            if re.search(r'\b'+re.escape(n)+r'\b',rest): tg.append('203100000' if n=='Isabela' else p); rest=rest.replace(n,' ')
    if not tg: un.append((c,nm))
    if c=='59': tg=[x for x in tg]
    for t in set(tg): add(t,dict(it))
print('RDO without area',un)
for o in O.values():
    for it in o.get('items',[]):
        for k in [k for k,v in it.items() if v is None and k!='n']: del it[k]
        if it.get('pid'):
            i=pidof(it['pid']); it.pop('pid'); 
            if i: it['pid']=i
        if it['k']=='tax' and it.get('src') and 'bir.gov.ph' in it['src'][1]: it['src']=SB
        if it.get('src') and it['src'][1]=='https://www.peza.gov.ph/': it['src'][1]='https://www.peza.gov.ph/telephone-directory'
# ---- write
core={}; det={}
for k,v in LG.items():
    c=core[k]={a:v[a] for a in('n','z','pop','km','ct') if a in v}; d=det[k]={a:v[a] for a in('ds','ru','co') if a in v}
    for a in 'mv':
        if a in v: c[a]=[v[a]['n'],v[a].get('p') or '',v[a].get('id') or 0]; d[a]={q:x for q,x in v[a].items() if q not in('n','p','id')}
keep={i for i,r in P.items() if r.get('c') or r.get('fm') or r.get('gp') or r.get('o')}
for i in list(P): 
    r=P[i]
    if r.get('w')==r['n']: r['w']=1
w('people.js','people',P); w('lgu.js','lgu',core); w('lgud.js','lgud',det)
w('org.js','org',{'asof':'2027-01-01','reg':RG,'prov':PV,'dist':DS,'nat':NAT,'off':O,'bgy':BG,'party':PA})
w('fam.js','fam',{'f':F,'e':[[a,b,x] for (a,b),x in E.items()],'g':GR,'ge':GE})
json.dump({'F':F,'E':[[a,b,x] for (a,b),x in E.items()],'PF':pf},open('stage2.json','w'),ensure_ascii=False)
pc=collections.Counter(r.get('pa') for r in P.values() if r.get('c')); print([p for p in pc if p and p not in PA][:60])
print(sorted([(f['s'],len(f['cur']),f['id']) for f in F],reverse=True)[:40])
