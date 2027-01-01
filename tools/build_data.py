#!/usr/bin/env python3
"""Turns the collected source files into data/*.js.
   usage: build_data.py <scratch dir with winners.json, bio.json, nat.json ...> <project dir>"""
import json,re,sys,os,hashlib,collections,unicodedata
S=sys.argv[1]; OUT=sys.argv[2]; HERE=os.path.dirname(os.path.abspath(__file__))
sys.path[:0]=[S,HERE]; os.chdir(S)
for _d in('comelec','wiki','img330'):
    if not os.path.isdir(_d): raise SystemExit('missing input folder: %s (unpack tools/raw.tar.gz and run from there)'%_d)
import zh
from names import norm
from winners import contests,nm,disp
from lguinfo import leaders
from triang import toks,sim
from wtable import plain,link
J=lambda p:json.load(open(p)); SRC=lambda p:J(HERE+'/src/'+p)
ASOF='2027-01-01'
B=J('bio.json'); N=J('nat.json'); CM=J('citymayors.json'); VG=J('vg.json'); W={int(k):v for k,v in J('winners.json').items()}
HS=J('house.json'); POPL=J('poplist.json'); PC={int(k):v for k,v in J('prov_comelec.json').items() if k.isdigit()}; II=J('imginfo.json'); FAM=J('fam.json'); BIRR=J('bir.json')
T={int(k):v for k,v in J('lgu_title.json').items()}; LW={int(k):v for k,v in J('lgu_wiki.json').items()}; G=J('psgc_geo.json'); M=J('comelec2psgc.json')
WD=J('wiki/wd_people.json'); WL=J('wiki/wd_labels.json'); ZS=J('zhs.json')
geo=open(OUT+'/data/geo.js').read(); geo=json.loads(geo[geo.index('(')+1:geo.rindex(')')]); MUN={int(k):v for k,v in geo['mun'].items()}; PRV={int(k):v for k,v in geo['prov'].items()}
CH=SRC('changes.json'); OFF=SRC('offices.json')
red={}
for c in('people','people2'):
    for a,v in J('wiki/%s.json'%c).items():
        if v: red[a]=v['title']
cur=J('wiki/lgu.json')
now={k:leaders(re.findall(r'\|\s*leader_(?:title|name)\d?\s*=.*',cur[t]['text'])) for k,t in T.items()}
old={}
for y in('2025','2022','2019'): old[y]={int(k):leaders(v['lead']) for k,v in J('wiki/old%s.json'%y).items() if v}
# ---------- chinese labels
def zlab(e):
    l=(e or {}).get('labels',{})
    for k in('zh-cn','zh-hans','zh'):
        if k in l: 
            v=ZS.get(l[k]['value'],l[k]['value']); v=re.sub(r'\s*[\(（].*?[\)）]','',v)
            return v if re.search('[\u4e00-\u9fff]',v) else None
LZ={}
for k,v in LW.items():
    z=ZS.get(v['zh'],v['zh']) if v['zh'] else None
    if z and re.search('[\u4e00-\u9fff]',z): LZ[k]=re.sub(r'\s*[\(（].*?[\)）]|市$','',z) if len(z)>2 else z
LZ[401028000]='圣托马斯'
tz=collections.defaultdict(set)
for k,z in LZ.items(): tz[T[k]].add(z); tz[T[k].split(',')[0]].add(z); tz[re.sub(r' City$','',T[k].split(',')[0])].add(z)
LGZ={a:list(s)[0] for a,s in tz.items() if len(s)==1}
# ---------- people
slug=lambda s:re.sub(r'-+','-',re.sub(r'[^a-z0-9]+','-',unicodedata.normalize('NFKD',s).encode('ascii','ignore').decode().lower())).strip('-')
def imgkey(f): return hashlib.md5(f.encode()).hexdigest()[:12]
def cleanimg(f):
    if not f: return None
    if re.search('BantayogWall|credentials to Nixon|Osmundo Rama with brother',f): return None     # a memorial wall; group photos where the crop may show someone else
    if f.strip().replace('_',' ').lower() in('3x4.svg','no image.svg','placeholder.svg'): return None     # empty frame used as a placeholder
    f=re.sub(r'^[Ii]mage1=','',re.sub(r'<!--.*','',f)).strip().replace('_',' '); f=f[:1].upper()+f[1:]
    k=imgkey(f); return (k,f) if II.get(f,{}).get('u') and os.path.exists('img330/%s.img'%k) else None
P={}; T2P={}; CRED={}
def credit(k,f):
    m=II[f]['m']; a=plain(re.sub('<[^>]+>','',m.get('Artist','')))[:90]; CRED[k]=[a,m.get('LicenseShortName',''),II[f]['pg']]
SEX={'Q6581097':'M','Q6581072':'F'}
def wdv(q,pr):
    o=[]
    for c in (WD.get(q) or {}).get('claims',{}).get(pr,[]):
        if c.get('rank')=='deprecated': continue
        v=c['mainsnak'].get('datavalue',{}).get('value'); o.append(v['id'] if isinstance(v,dict) and 'id' in v else v)
    return o
ISA=lambda q:[c['mainsnak'].get('datavalue',{}).get('value',{}).get('id') for c in (WD.get(q) or {}).get('claims',{}).get('P31',[])]
skipped=[]
NOTP={'Department of the Interior and Local Government',"Rizal's 2nd congressional district",'Centrist Democratic Party of the Philippines','Partido Demokratiko Pilipino–Lakas ng Bayan'}
for t in B:
    isa=ISA(B[t]['q'])
    if (isa and 'Q5' not in isa) or re.match(r'(Governor|Vice Governor|Mayor|Vice Mayor|Cabinet|List) of ',t): skipped.append(t); continue     # page is not about a person
    if t in NOTP or re.search(r'(PDP|district|Party|family|families)',t) or (B[t]['name'] and re.search('Partido|Department',B[t]['name'])): print('skip',t); continue
    i=slug(t)
    while i in P: i+='-2'
    P[i]={}; T2P[t]=i
pidof=lambda l:T2P.get(red.get(l,l)) if l else None
def rellist(v):
    o=[]
    for a,b in v:
        a=re.sub(r'\{\{.*|[\[\]{}|]+','',a).strip(' ,;'); a=re.sub(r'\s*\((?:politician|lawyer|actor|actress|singer|businessman)\)','',a)
        if not a or a.lower() in('blist','plainlist','ubl'): continue
        i=pidof(b) or pidof(a); o.append([a,i] if i else [a])
    return o
print('not a person:',len(skipped),skipped)
Q2P={B[t]['q']:i for t,i in T2P.items() if B[t]['q']}
VPFIX=('16th Vice President of the Philippines','2026-12-24')
for t,i in T2P.items():
    b=B[t]; r=P[i]; q=b['q']
    r['n']=re.sub(r'\s*\((?:politician|businessman|.*?)\)$','',t) if not b['name'] else re.sub(r'\s+',' ',b['name'])
    r['n']=re.sub(r'\s*[\u0600-\u06ff].*$','',r['n'])      # Arabic-script spelling after the name
    r['n']=re.sub(r'\s*\((?:[^()]*(?:politician|born|businessman|governor|mayor|lawyer)[^()]*)\)$','',r['n'])
    r['n']=re.sub(r'^(Hon|His Excellency|Her Excellency|The Honorable|Atty|Dr)\.?\s+','',r['n'])
    if len(r['n'])>46: r['n']=re.sub(r'\s*\(.*\)','',t)
    z=zlab(WD.get(q)); 
    if z: r['z']=z
    if b['full'] and norm(b['full'])!=norm(r['n']): r['f']=b['full']
    s=[SEX[x] for x in wdv(q,'P21') if x in SEX]
    if s: r['s']=s[0]
    if b['dob']: r['b']=b['dob']
    if b['dod']: r['d']=b['dod']
    if b['bp']: r['bp']=re.sub(r'\s+',' ',b['bp'])[:80]
    if b['party']: r['pa']=b['party'][0]
    if b['other']: r['op']=[re.sub(r'\s*\(\s*\)','',x) for x in b['other']]
    if b['edu']: r['ed']=b['edu']
    if b['prof']: r['pr']=b['prof']
    for a,k in(('spouse','sp'),('children','ch'),('parents','pt'),('rel','rl')):
        if b[a]: r[k]=rellist(b[a])
    of=[]
    for o in b['off']:
        if not o['o'] or len(o['o'])>190: continue
        st,en=o.get('s'),o.get('e')
        if st and en and en!='now' and en<st: en=None      # wrong "end" left over in the infobox
        if o['o']==VPFIX[0]: st=VPFIX[1]      # confirmed 23 Dec, sworn in 24 Dec
        e=[o['o'],st,en]; zz=zh.office(o['o'],LGZ)
        if zz: e.append(zz)
        of.append(e)
    if of: r['o']=of
    r['w']=t; r['ts']=b['ts']
    im=cleanimg(b['img']) 
    if not im:
        for f in wdv(q,'P18'):
            im=im or cleanimg(f)
    if im: r['i']=im[0]; credit(*im)
def newperson(name,**k):
    i=slug(name); 
    if i in P and norm(P[i]['n'])!=norm(name): i+='-x'
    P.setdefault(i,{'n':name}); 
    for a,b in k.items():
        if b: P[i].setdefault(a,b)
    return i
BYNAME=collections.defaultdict(list)
for i,r in P.items(): BYNAME[norm(r['n'])].append(i); BYNAME[norm(re.sub(r'\s*\(.*\)','',r.get('w','')))].append(i)
def post(i,code,unit=None,since=None,end=None,en=None,z=None,st=None):
    P[i].setdefault('c',[]).append([x for x in [code,unit,since,end,en,z,st]])
def iso(s):
    if not s: return None
    from ibox import pdate
    return pdate(s)
# ---------- national
NAT={}
def person_from(r,img=None):
    i=pidof(r.get('link')) 
    if not i: i=newperson(r['name'])
    im=cleanimg(img or r.get('img'))
    if im and 'i' not in P[i]: P[i]['i']=im[0]; credit(*im)
    return i
TR='2025-06-30'; TE='2028-06-30'
pb=pidof('Bongbong Marcos'); so=pidof('Tito Sotto'); sd=pidof('Sara Duterte')
post(pb,'PRES',None,'2022-06-30',TE,'President of the Philippines','菲律宾总统'); post(so,'VP',None,'2026-12-24',TE,'Vice President of the Philippines','菲律宾副总统')
NAT['top']=[pb,so]
LEAD={'Win Gatchalian':('Senate President','参议院议长','2026-06-17'),'Juan Miguel Zubiri':('Majority Leader','多数党领袖',None),'Alan Peter Cayetano':('Minority Leader','少数党领袖',None)}
SUSP={'Jinggoy Estrada':('Suspended for 90 days from 2026-10-12','2026-10-12 起停职 90 天'),'Rodante Marcoleta':('Suspended for 90 days from 2026-10-19','2026-10-19 起停职 90 天')}
NAT['senate']=[]
for r in N['senate']:
    if r['name']=='Tito Sotto': continue
    i=person_from(r); ld=LEAD.get(r['name'])
    if not any(k==r['name'] for k in LEAD) and False: pass
    post(i,'SEN',None,'2025-06-30' if r['end']=='2031' else '2022-06-30',r['end']+'-06-30','Senator','参议员',list(SUSP[r['name']]) if r['name'] in SUSP else None)
    if ld: post(i,'SENL',None,ld[2],None,ld[0],ld[1])
    NAT['senate'].append([i,r['party'],int(r['term']),int(r['end']),r['bloc'],[ld[0],ld[1]] if ld else 0])
NAT['senate'].append([None,'',0,2028 if False else 2031,'',0])
# ---------- house
DIST={}; raw=J('wiki/pages.json')['20th Congress of the Philippines']['text']
from wtable import tables
rt=[g for _,g in tables(raw)][3][1:]; assert len(rt)==len(N['house'])
for r,x in zip(N['house'],rt):
    e=re.search(r'\{\{[Ee]fn\s*\|(.*)\}\}\s*$',x[2][0],re.S); r['note']=plain(e[1]) if e else ''
    me=r['name'].split()[-1]
    r['gone']=bool(re.search(r'(resign|died|death|expel|dropped|remov|vacat|unseat|nullif|killed)',r['note'],re.I)) and not re.search(r'took office|to succeed|was proclaimed|succeeded',r['note'],re.I)
HL={'Bojie Dy':('Speaker of the House','众议院议长'),'Faustino Dy III':('Speaker of the House','众议院议长'),'Sandro Marcos':('Majority Leader','多数党领袖'),'Marcelino Libanan':('Minority Leader','少数党领袖')}
ORDN={1:'1st',2:'2nd',3:'3rd',4:'4th',5:'5th',6:'6th',7:'7th',8:'8th'}
DK={}
key=lambda r:(r['prov'],r['dist'],r['name'])
full={key(r):r for r in N['house']}
MIX=[]
for cn,h in HS.items():
    pv,ds=h['key']; n=re.sub(r'\D','',ds); rows=[full[key(r)] for r in h['rows']]; live=[r for r in rows if not r['gone']] or [None]
    r=live[-1]; k=slug(pv)+'-'+(n or '0'); pz=zh.PROV.get(pv) if pv in zh.PROV and not pv.endswith('City') else LGZ.get(pv) or LGZ.get(pv.replace(' City',''))
    d=DIST[k]={'n':pv+(' '+ORDN[int(n)] if n else ''),'z':(pz or pv)+('第%s选区'%n if n else '单一选区'),'lg':sorted(set(h['lgus'])),'win':[disp(h['win'][0],h['win'][1]),h['win'][2],h['win'][3],h['win'][4]]}
    for g in d['lg']: DK.setdefault(g,[]).append(k)
    if r:
        i=person_from(r); d['p']=i; d['pa']=r['party']; d['t']=int(r['term'] or 0); 
        P[i].setdefault('pa',r['party']); hl=HL.get(r['name'])
        lastel= TR if len(rows)==1 else None
        post(i,'REP',k,TR if r['term']!='0' else iso(r['note']),TE,d['n']+' District Representative' if n else pv+' Representative','众议员（%s）'%d['z'])
        if hl: post(i,'REPL',None,None,None,hl[0],hl[1])
    prev=[x for x in rows if x is not r]
    if prev: d['pv']=[[x['name'],x['note']] for x in prev]
    if r and r['note']: d['nt']=r['note']
NAT['pl']=[]
for r in N['house']:
    if r['prov']!='Party-list' or r['gone']: continue
    i=person_from(r); pn=r['party'].split('|'); hl=HL.get(r['name']); pa=pn[-1] if len(pn[0])<4 else pn[0]
    post(i,'REP',None,TR,TE,pn[0]+' Party-list Representative','政党名单众议员（%s）'%pn[0]); P[i].setdefault('pa',pn[0])
    if hl: post(i,'REPL',None,None,None,hl[0],hl[1])
    NAT['pl'].append([i,pn[0],pn[-1] if len(pn)>1 else '',int(r['term'] or 0),r['bloc']])
# ---------- cabinet / agencies / court
CZ=SRC('national.json')
NAT['cab']=[]; NAT['agy']=[]
for k,dst in(('cab','cab'),('agency','agy')):
    for r in N[k]:
        if r['office']=='Marcos Jr. Cabinet': continue
        fix=CZ['fix'].get(r['ac'] or r['office'])
        if fix: r=dict(r,**fix)
        r['name']=re.sub(r'^Dr\.\s+','',r['name']); z=CZ['zh'].get(r['ac'] or r['office'],''); i=person_from(r); ac=r['ac']
        post(i,'CAB' if dst=='cab' else 'AGY',None,iso(r['since']),None,r['office'],z)
        NAT[dst].append([i,r['office'],z,iso(r['since']),ac])
for r in CZ['more']:
    i=pidof(r.get('link')) or newperson(r['name']); post(i,'AGY',None,r.get('since'),None,r['office'],r['z'],r.get('st')); NAT['agy'].append([i,r['office'],r['z'],r.get('since'),r['ac'],r.get('src'),r['grp']])
NAT['sc']=[]
for r in N['sc']:
    if r['name']=='vacant': NAT['sc'].append([None]); continue
    i=person_from(r); ch=r['pos']=='Chief Justice'; post(i,'SC',None,iso(r['app']),iso(r['ret']),r['pos']+' of the Supreme Court','首席大法官' if ch else '最高法院资深大法官' if 'Senior' in r['pos'] else '最高法院大法官')
    NAT['sc'].append([i,r['pos'],iso(r['app']),iso(r['ret']),r['by'].strip('|')])
# ---------- provinces
PROV={}; provn={norm(v['n']):k for k,v in PRV.items()}
bdv=collections.defaultdict(lambda:[0,0])
for code,p in M.items():
    o=contests(code)
    if not o or not o.get('MAYOR'): continue
    for k in o:
        if 'PANLALAWIGAN' in k:
            for x in o[k]: bdv[x['n']][0]+=x['valid']; bdv[x['n']][1]+=o['MAYOR'][0]['valid']
def prk(n): return 203100000 if norm(n)=='isabela' else provn.get(norm(n))
for k,v in PRV.items():
    d=PROV[k]={'n':zh.UNIT[k][0] if k in zh.UNIT else v['n'],'z':zh.UNIT[k][1] if k in zh.UNIT else zh.PROV[v['n']]}
    if k in zh.UNIT: d['np']=1
    lg=[g for g,m in MUN.items() if m['p']==k]; d['pop']=sum(POPL.get(str(g),[0])[0] for g in lg); d['km']=round(sum(POPL.get(str(g),[0,0])[1] for g in lg)); d['ds']=sorted({x for g in lg for x in DK.get(g,[])})
SUF=re.compile(r'\b(Jr|Sr|II|III|IV|V)\b\.?')
def same(a,b):
    """same person? surname + a given name must match; Jr/Sr/II and middle initials must not conflict"""
    if not a or not b: return False
    sa,sb=SUF.findall(a),SUF.findall(b)
    if sa and sb and sa[-1]!=sb[-1]: return False
    if not sim(a,b) and not sim(b,a): return False
    ia,ib=[set(re.findall(r'\b([A-Z])\.',re.sub(r'(?:Jr|Sr)\.','',x))) for x in(a,b)]
    if ia and ib and not ia&ib: return False
    A,Bb=toks(a),toks(b); import difflib
    return len([1 for x in A for y in Bb if x==y or (min(len(x),len(y))>4 and difflib.SequenceMatcher(None,x,y).ratio()>=.88)])>=2
for key2,lst,code,lab in(('gov',N['gov'],'GOV',('Governor of %s','%s省长')),('vg',VG,'VG',('Vice Governor of %s','%s副省长'))):
    for r in lst:
        k=prk(r['prov']); c=PC.get(k,{}).get(key2); i=person_from(r); pr=[x.strip() for x in r['prior'].split(';') if x.strip()]
        if pr: P[i].setdefault('pj',pr)
        b=re.search(r'(\d{4})\|(\d+)\|(\d+)',r.get('born','') or '')
        if b: P[i].setdefault('b','%s-%02d-%02d'%(b[1],int(b[2]),int(b[3])))
        P[i].setdefault('pa',r['party']); s=iso(r['since']) or iso(re.sub(r'\|','-',r['since'])); tm=int(re.sub(r'\D','',r['term']) or 0)
        e={'p':i,'pa':r['party'],'t':tm,'s':s}
        if c:
            a=c[0]['c'][0]; x=nm(a[0]); e['w']=[disp(x[0],x[1]),x[2],a[1],a[2]]; e['ok']=int(sim(x[0],r['name']) or bool(toks(x[1])&toks(r['name'])))
            if len(c[0]['c'])>1: y=c[0]['c'][1]; z2=nm(y[0]); e['r']=[disp(z2[0],z2[1]),z2[2],y[1],y[2]]
        PROV[k][key2]=e; post(i,code,k,s,TE,lab[0]%PROV[k]['n'],lab[1]%PROV[k]['z'])
# portraits & birth dates for vice governors
from people1 import person
for r in tables(J('wiki/people.json')['List of current Philippine vice governors']['text'])[0][1][1:]:
    nm1=person(r[2][0]); i=pidof(nm1[1]) or slug(nm1[0]); m=re.search(r'(?:File|Image):([^|\]]+)',r[1][0]); im=cleanimg(m[1]) if m else None
    if i in P:
        if im and 'i' not in P[i]: P[i]['i']=im[0]; credit(*im)
        b=re.search(r'(\d{4})\|(\d+)\|(\d+)',r[6][0])
        if b: P[i].setdefault('b','%s-%02d-%02d'%(b[1],int(b[2]),int(b[3])))
# predecessors of governors from the infobox
for k,v in PROV.items():
    for a in('gov','vg'):
        if a in v:
            b=B.get(P[v[a]['p']].get('w'))
            for o in (b or {}).get('off',[]):
                if re.search('Governor of',o['o']) and ('Vice' in o['o'])==(a=='vg') and o.get('p') and (o.get('s') or '')[:4]==(v[a]['s'] or '')[:4]: v[a]['pv']=[o['p'][0]]+([pidof(o['p'][1])] if pidof(o['p'][1]) else []); break
for k,c in PC.items():
    bd=[]
    for x in c.get('bd') or []:
        a,b=bdv.get(x['n'],(0,0)); n=round(a/b) if b else 0
        dn=x['n'].split(' - ')[-1].replace(' PROVDIST','').title() if ' - ' in x['n'] else ''
        bd.append([dn,n,[[disp(*nm(q[0])[:2]),nm(q[0])[2],q[1]] for q in x['c'][:n]]])
    PROV[k]['bd']=bd
# ---------- cities and municipalities
LG={}; cmk={}
for c,v in CM.items():
    for k,t in T.items():
        if norm(t.split(',')[0])==norm(c) and not(c=='San Juan' and PRV[MUN[k]['p']]['r']!=1300000000) and (G and True):
            if MUN[k]['n'].startswith('City') or MUN[k]['n'].endswith('City') or c=='Pateros': cmk.setdefault(k,v)
TWO={'Carlo Invinzor B. Clado disputed Juan Ariel A. Argañosa Jr. acting':'Carlo Invinzor B. Clado / Juan Ariel A. Argañosa Jr.','Conchita Toribio Delos Reyes Romeo C. Bigay Jr.':'Conchita Toribio Delos Reyes / Romeo C. Bigay Jr.','Elizabeth E. Mandin Esteban N. Angilan Jr.':'Elizabeth E. Mandin / Esteban N. Angilan Jr.','Eugeniano E. Ibarra Fernando C. Camacho Jr.':'Eugeniano E. Ibarra / Fernando C. Camacho Jr.','Restituto Q. Suarez III Asuncion B. Ybañez':'Restituto Q. Suarez III / Asuncion B. Ybañez','Dionisio Neil A. Balite Aristotle C. Cometa':'Dionisio Neil A. Balite / Aristotle C. Cometa','Julio F. Parayno III Franco del Prado':'Julio F. Parayno III / Franco del Prado','Jimmy D. Parayno Warren Andrada':'Jimmy D. Parayno / Warren Andrada','Miguel A. Silva, Jr. Manolito Garces':'Miguel A. Silva, Jr. / Manolito Garces'}
def tidy(n):
    n=re.sub(r'\s*\|.*','',n).strip(); n=TWO.get(n,n)
    return n.title().replace(' Iii',' III').replace(' Ii',' II') if n.isupper() else n
def hist(k,r,names):
    out=[]; run=True; cnt=1
    for y,lab in(('2025','2022–2025'),('2022','2019–2022'),('2019','2016–2019')):
        x=old[y].get(k,{}).get(r)
        if not x: run=False; continue
        sm=any(same(n,x[0]) for n in names if n); 
        if sm and run: cnt+=1
        else: run=False
        out.append([lab,tidy(x[0])]+([1] if sm else []))
    return out,cnt
LZ.update({int(a):b for a,b in (x.split('=') for x in '631000000=怡朗市|1908703000=哥打巴托市|1804515000=卡万卡兰|1804502000=巴戈|304926000=圣何塞|1804606000=巴亚万|1403213000=塔布克|1804510000=希马迈兰|1206511000=塔库朗|501716000=伊里加|803708000=拜拜|402104000=卡莫纳|1600301000=巴尤甘|1804528000=塔利赛|1804611000=吉胡尔安|1804509000=埃斯卡兰特|603035000=帕西|1804531000=维多利亚斯|702211000=博戈|304917000=穆尼奥斯|1804621000=坦海|1600203000=卡巴巴兰|1004215000=坦古布|1804516000=拉卡洛塔|1804608000=坎拉翁|1004307000=萨尔瓦多|304919000=帕拉延|990101000=伊莎贝拉|402120000=丹萨|402118000=西朗|401017000=马尔瓦尔'.split('|'))})      # city names with no Chinese label on Wikidata
stat=collections.Counter()
for k,t in T.items():
    w=W.get(k) or {}; nw=now[k]; e=LG[k]={'n':t.split(',')[0]}; cc=CH.get(str(k),{}); cmv=cmk.get(k,{})
    if k in LZ: e['z']=LZ[k]
    pp=POPL.get(str(k))          # 2024 census and registered land area; Wikidata rows were shifted in Maguindanao
    if pp: e['pop']=pp[0]; e['km']=round(pp[1],1) if pp[1]<100 else round(pp[1])
    if MUN[k]['n'].startswith('City') or 'City' in MUN[k]['n']: e['ct']=1
    if k in DK: e['ds']=DK[k]
    for r,a,code in(('mayor','m','MAY'),('vice','v','VM')):
        x=w.get(r); wn=nw.get(r); w5=old['2025'].get(k,{}).get(r); d={}; names=[]
        if x:
            sur,giv,pa,vo,pc=x[0]; bal=disp(sur,giv); d=dict(n=bal,p=pa,v=vo,c=pc); names=[bal]; st='off'
            if wn and sim(sur,wn[0]):
                fresh=not w5 or norm(w5[0])!=norm(wn[0]); g=toks(giv); rest=toks(wn[0])
                if same(bal,wn[0]) or (fresh and not(w5 and sim(sur,w5[0]))): d['n']=wn[0]; d['b']=bal; names.append(wn[0]); st='x2'
                elif fresh: st='x2s'
                else: st='x1s'
            elif wn: st='stale'
            d['st']=st
        elif wn: d=dict(n=wn[0],st='wiki'); names=[wn[0]]
        else: continue
        c2=cmv.get(r); pid=None
        if c2 and (not x or sim(x[0][0],c2['name']) or toks(c2['name'])&toks(x[0][1])): 
            pid=pidof(c2['link']) or newperson(c2['name']); im=cleanimg(c2['img']); d['b']=d['n'] if not d.get('b') else d['b']; d['n']=c2['name']; d['st']='x3'; names.append(c2['name'])
            if im and 'i' not in P[pid]: P[pid]['i']=im[0]; credit(*im)
            if c2['dob']: y=c2['dob'].split('|'); P[pid].setdefault('b','%s-%02d-%02d'%(y[0],int(y[1]),int(y[2])))
            pj=[q.strip() for q in c2['prior'].split(';') if q.strip()]
            if pj: P[pid].setdefault('pj',pj)
            tm=re.sub(r'\D','',c2['term']); 
            if tm: d['t']=int(tm)
        elif wn and wn[1] and pidof(wn[1]) and sim(wn[0].split()[-1],P[pidof(wn[1])]['n']) and (not x or sim(x[0][0],wn[0])) and d.get('n')==wn[0]: pid=pidof(wn[1])
        h,cnt=hist(k,r,names); 
        if h: d['h']=h
        if cnt>3 and 't' not in d: d['tq']=1          # four terms in a row is not legal: the record must be stale somewhere
        elif 't' not in d and cnt>1: d['t']=cnt
        elif h and 't' in d:                            # term number known from the city table: align the marks with it
            for i,y in enumerate(h): h[i]=y[:2]+([1] if i<d['t']-1 and (len(y)>2 or any(sim(n.split()[-1],y[1]) for n in names)) else [])
        elif h and h[0][0]=='2022–2025':
            sn=[x[0][0]] if x else [names[0].split()[-1]]
            if any(sim(q,h[0][1]) for q in sn): d['ts']=1  # same surname as the previous holder, identity not established
            else: d['t']=1
        ch=cc.get(a); since=TR
        if ch and not ch.get('keep'):
            d={'n':ch['n'],'st':'chg','cs':ch['s'],'s':ch['d'],'el':dict({q:d[q] for q in('p','v','c') if q in d},n=names[0]),'h':[['2025',names[0]]]+[y[:2]+([1] if same(ch['n'],y[1]) else []) for y in d.get('h',[])]}
            if 'why' in ch: d['y']=ch['why']
            if 'src' in ch: d['sr']=ch['src']
            pid=pidof(ch.get('pid')) or (newperson(ch['pid']) if ch.get('pid') else None); since=ch['d']
        elif ch: d['y']=ch['note']; d['sr']=ch.get('src') or 0
        if pid:
            d['id']=pid; P[pid].setdefault('pa',d.get('p','')); city='ct' in e; nz=e.get('z',e['n'])
            post(pid,code,k,since,TE,('Vice Mayor of ' if a=='v' else 'Mayor of ')+e['n'],nz+('副' if a=='v' else '')+('市长' if city else '镇长'))
        e[a]=d; stat[a,d['st']]+=1
    if w.get('run'): q=w['run'][0]; e['ru']=[disp(q[0],q[1]),q[2],q[3],q[4]]
    co=[]
    for cn,s,ls in w.get('council',[]): 
        dn=cn.split(' - ')[-1] if re.search(r'COUNCILOR|DIST',cn.split(' - ')[-1]) else ''
        co.append([dn.title().replace('Councilor District','').strip(),[[disp(q[0],q[1]),q[2]] for q in ls]])
    if co and any(c[1] for c in co): e['co']=co
print(stat)
# Santo Tomas: official city portraits; Edna Sanchez was mayor 2013-2022
LG[401028000]['m']['h']=[['2022–2025','Arth Jhun A. Marasigan',1],['2019–2022','Edna Sanchez'],['2016–2019','Edna Sanchez']]
LG[401028000]['v'].update(t=2,h=[['2022–2025','Catherine J. Perez',1],['2019–2022','Armenius O. Silva'],['2016–2019','Armenius Silva']])
LG[401028000]['v'].pop('ts',None)
ST={'m':'st-official-photo-atty-arth-jhun-aguilar-marasigan','v':'st-official-photo-hon-catherine-jaurigue-perez'}
sx=LG[401028000]; sx['m']['n']='Arth Jhun Aguilar Marasigan'; sx['v']['n']='Catherine Jaurigue-Perez'
for a in ST: 
    i=newperson(sx[a]['n']); P[i]['i']=ST[a]; sx[a]['id']=i; P[i]['pa']='NP'; sx[a]['st']='x3'
    post(i,'MAY' if a=='m' else 'VM',401028000,'2022-06-30' if a=='m' else TR,TE,('Mayor' if a=='m' else 'Vice Mayor')+' of Santo Tomas','圣托马斯'+('市长' if a=='m' else '副市长'))
P[slug('Arth Jhun Aguilar Marasigan')].update({'s':'M','b':'1978-02-26','pr':['Lawyer'],'x':[['Birth date is from a 2022 candidate profile on serbisyo.ph, not an official record','出生日期来自 serbisyo.ph 候选人资料，非官方记录']],'o':[['Mayor of Santo Tomas, Batangas','2022-06-30','now','圣托马斯市长']]})
P[slug('Catherine Jaurigue-Perez')].update({'s':'F'})
SM=CZ['stc']
for g in sx['co'][0][1]:
    for a,f in SM.items():
        if sim(g[0].split()[-1],a) or norm(a.split()[-1]) in norm(g[0]): g[0]=a; g.append('st-'+f); break
for k,c in CRED.items(): pass
for f in list(ST.values())+['st-'+x for x in SM.values()]+[x['im'] for x in OFF['401028000']['ex']]: CRED[f]=['City Government of Sto. Tomas','Official city portrait','https://cityofstotomas.gov.ph/']
json.dump({'P':P,'LG':{str(k):v for k,v in LG.items()},'PROV':{str(k):v for k,v in PROV.items()},'DIST':DIST,'NAT':NAT,'CRED':CRED,'T2P':T2P,'Q2P':Q2P},open('stage1.json','w'),ensure_ascii=False)
print(len(P),sum('i' in p for p in P.values()),sum('c' in p for p in P.values()),len(NAT['pl']),len(DIST),{a:len(NAT[a]) for a in NAT})
