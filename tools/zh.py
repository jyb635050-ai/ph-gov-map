"""Chinese names for places, parties and office titles (rules + tables)."""
import re
PROV=dict(x.split('=') for x in """Bukidnon=布基农|Camiguin=卡米金|Lanao del Norte=北拉瑙|Misamis Occidental=西米萨米斯|Misamis Oriental=东米萨米斯|Ilocos Norte=北伊罗戈|Ilocos Sur=南伊罗戈|La Union=拉乌尼翁|Pangasinan=邦阿西楠|Davao del Norte=北达沃|Davao del Sur=南达沃|Davao Oriental=东达沃|Davao de Oro=金达沃|Davao Occidental=西达沃|Cotabato=哥打巴托|South Cotabato=南哥打巴托|Sultan Kudarat=苏丹库达拉|Sarangani=萨兰加尼|Abra=阿布拉|Benguet=本格特|Ifugao=伊富高|Kalinga=卡林阿|Mountain Province=高山省|Apayao=阿巴尧|Agusan del Norte=北阿古桑|Agusan del Sur=南阿古桑|Surigao del Norte=北苏里高|Surigao del Sur=南苏里高|Dinagat Islands=迪纳加特群岛|Marinduque=马林杜克|Occidental Mindoro=西民都洛|Oriental Mindoro=东民都洛|Palawan=巴拉望|Romblon=朗布隆|Negros Occidental=西内格罗斯|Negros Oriental=东内格罗斯|Siquijor=锡基霍尔|Basilan=巴西兰|Lanao del Sur=南拉瑙|Tawi-Tawi=塔威塔威|Maguindanao del Norte=北马京达瑙|Maguindanao del Sur=南马京达瑙|Maguindanao=马京达瑙|Batanes=巴坦内斯|Cagayan=卡加延|Isabela=伊莎贝拉|Nueva Vizcaya=新比斯开|Quirino=季里诺|Bataan=巴丹|Bulacan=布拉干|Nueva Ecija=新怡诗夏|Pampanga=邦板牙|Tarlac=打拉|Zambales=三描礼士|Aurora=奥罗拉|Batangas=八打雁|Cavite=甲米地|Laguna=内湖|Quezon=奎松|Rizal=黎刹|Albay=阿尔拜|Camarines Norte=北甘马粦|Camarines Sur=南甘马粦|Catanduanes=卡坦端内斯|Masbate=马斯巴特|Sorsogon=索索贡|Aklan=阿克兰|Antique=安蒂克|Capiz=卡皮斯|Iloilo=怡朗|Guimaras=吉马拉斯|Bohol=薄荷|Cebu=宿务|Eastern Samar=东萨马|Leyte=莱特|Northern Samar=北萨马|Samar=萨马|Southern Leyte=南莱特|Biliran=比利兰|Sulu=苏禄|Zamboanga del Norte=北三宝颜|Zamboanga del Sur=南三宝颜|Zamboanga Sibugay=三宝颜锡布格|Compostela Valley=康波斯特拉谷""".split('|'))
UNIT={1303900000:('Manila','马尼拉'),1307400000:('Metro Manila – Eastern district','大马尼拉东区'),1307500000:('Metro Manila – Northern district','大马尼拉北区'),1307600000:('Metro Manila – Southern district','大马尼拉南区'),1999900000:('BARMM Special Geographic Area','邦萨摩洛特别地理区'),990100000:('Isabela City (Basilan)','伊莎贝拉市（巴西兰）')}
REG={100000000:('Region I','Ilocos Region','伊罗戈大区'),200000000:('Region II','Cagayan Valley','卡加延河谷大区'),300000000:('Region III','Central Luzon','中央吕宋大区'),400000000:('Region IV-A','CALABARZON','甲拉巴松大区'),500000000:('Region V','Bicol Region','比科尔大区'),600000000:('Region VI','Western Visayas','西维萨亚斯大区'),700000000:('Region VII','Central Visayas','中维萨亚斯大区'),800000000:('Region VIII','Eastern Visayas','东维萨亚斯大区'),900000000:('Region IX','Zamboanga Peninsula','三宝颜半岛大区'),1000000000:('Region X','Northern Mindanao','北棉兰老大区'),1100000000:('Region XI','Davao Region','达沃大区'),1200000000:('Region XII','SOCCSKSARGEN','中棉兰老大区'),1300000000:('NCR','Metro Manila','大马尼拉（国家首都区）'),1400000000:('CAR','Cordillera','科迪勒拉行政区'),1600000000:('Region XIII','Caraga','卡拉加大区'),1700000000:('MIMAROPA','Southwestern Tagalog','民马罗巴大区'),1800000000:('NIR','Negros Island Region','内格罗斯岛大区'),1900000000:('BARMM','Bangsamoro','邦萨摩洛自治区')}
DEPT={'Foreign Affairs':'外交','Finance':'财政','National Defense':'国防','Justice':'司法','the Interior and Local Government':'内政与地方政府','Interior and Local Government':'内政与地方政府','the Interior':'内政','Agriculture':'农业','Trade and Industry':'贸工','Labor and Employment':'劳工与就业','Labor':'劳工','Health':'卫生','Human Settlements and Urban Development':'住房与城市发展','Transportation':'交通','Transportation and Communications':'交通通讯','Energy':'能源','Education':'教育','Education, Culture and Sports':'教育文化体育','Environment and Natural Resources':'环境与自然资源','Budget and Management':'预算与管理','Science and Technology':'科技','Agrarian Reform':'土地改革','Tourism':'旅游','Social Welfare and Development':'社会福利与发展','Public Works and Highways':'公共工程与公路','Information and Communications Technology':'信息与通信技术','Migrant Workers':'移民劳工','Economy, Planning and Development':'经济规划与发展','Socioeconomic Planning':'社会经济规划'}
ORG={'House of Representatives of the Philippines':'众议院','House of Representatives':'众议院','Senate of the Philippines':'参议院','Senate':'参议院','Supreme Court of the Philippines':'最高法院','Supreme Court':'最高法院','Philippines':'菲律宾','Court of Appeals of the Philippines':'上诉法院','Court of Appeals':'上诉法院','Sandiganbayan':'反贪法院','Commission on Elections':'选举委员会 COMELEC','Philippine National Police':'国家警察 PNP','Bureau of Internal Revenue':'国税局 BIR','Bureau of Customs':'海关 BOC','Metropolitan Manila Development Authority':'大马尼拉发展署 MMDA','Subic Bay Metropolitan Authority':'苏比克湾管理局 SBMA','Armed Forces of the Philippines':'菲律宾武装部队','National Bureau of Investigation':'国家调查局 NBI','National Youth Commission':'全国青年委员会','Commission on Audit':'审计委员会 COA','Civil Service Commission':'公务员委员会 CSC','Commission on Human Rights':'人权委员会','Technical Education and Skills Development Authority':'技能发展署 TESDA'}
COM=dict(x.split('=') for x in '''Finance=财政|Blue Ribbon=蓝带（反贪调查）|Justice and Human Rights=司法与人权|Justice=司法|Youth=青年|Accounts=账目|Tourism=旅游|Science and Technology=科技|Cultural Communities=文化社群|Foreign Relations=外交|Foreign Affairs=外交|Foreign Affairs and Migration=外交与移民|Ways and Means=筹款（税收）|Public Works=公共工程|Public Works and Highways=公共工程与公路|Public Services=公共服务|Health=卫生|Health and Demography=卫生与人口|Education=教育|Basic Education=基础教育|Higher Education=高等教育|Energy=能源|Agriculture=农业|Agriculture and Food=农业与粮食|Agriculture, Food and Agrarian Reform=农业、粮食与土改|National Defense and Security=国防与安全|National Defense=国防|Public Order and Dangerous Drugs=公共秩序与危险药物|Local Government=地方政府|Labor=劳工|Labor and Employment=劳工与就业|Trade and Industry=贸工|Economic Affairs=经济事务|Economic Enterprises=经济企业|Electoral Reforms=选举改革|Electoral Reforms and People's Participation=选举改革与民众参与|Environment=环境|Environment and Natural Resources=环境与自然资源|Climate Change=气候变化|Sports=体育|Women=妇女|Rules=规则|Ethics and Privileges=道德与特权|Games and Amusement=博彩与娱乐|Banks=银行|Banks, Financial Institutions and Currencies=银行与货币|Constitutional Amendments=修宪|Urban Planning=城市规划|Urban Planning, Housing and Resettlement=城市规划与住房|Civil Service=公务员|Appropriations=拨款|Transportation=交通|Social Justice=社会公正|Migrant Workers=移民劳工|Cooperatives=合作社|Peace, Unification and Reconciliation=和平与和解|Trade, Commerce, and Entrepreneurship=贸易、商业与创业|Trade, Commerce and Entrepreneurship=贸易、商业与创业|Legislative Franchises=立法特许'''.split('|'))
ORDW={'first':'1','second':'2','third':'3','fourth':'4','fifth':'5','sixth':'6','seventh':'7','eighth':'8'}
def place(p,lgu):
    p=p.strip().rstrip('.'); q=re.sub(r'\s*\(.*?\)','',p)
    if q in PROV and q not in('Quezon City',): return PROV[q]
    return lgu.get(q) or lgu.get(re.sub(r' City$','',q)) or q
def office(o,lgu):
    """English office title -> Chinese, or None when no rule fits"""
    t=re.sub(r'\s+',' ',o).strip().replace('’',"'").replace('–','-')
    nums=re.match(r"^((?:\d+(?:st|nd|rd|th)(?:\s*(?:,|and|&|-)\s*)*)+)\s+",t); n=''
    if nums:
        ns=re.findall(r'\d+',nums[1]); n='（第'+'、'.join(ns)+'任）'; t=t[nums.end():]
    t=re.sub(r'^(?:The |Acting |OIC )',lambda m:'' ,t) if t.startswith('The ') else t
    act='代理' if re.match(r'(Acting|Officer-in-Charge|OIC)\b',t) else ''; t=re.sub(r'^(Acting|Officer-in-Charge|OIC)\s+(of\s+)?','',t)
    L=lambda p:place(p,lgu)
    hm=re.match(r"(?:Member|Representative) of (?:the )?(?:Philippine )?(?:House of Representatives|(?:Interim |Regular )?Batasang Pambansa|National Assembly|Congress)\b(?:,? of the (?:Philippines|Second Philippine Republic))?(?: (?:for|from) (?:the )?(.+))?$",t,re.I)
    if hm:
        p=(hm[1] or '').strip()
        if not p: return '众议员'
        m=re.match(r"(.+?)(?:'s|') (\d+)(?:st|nd|rd|th)? (?:congressional |legislative )?district",p,re.I) or re.match(r"(.+?) (\d+)(?:st|nd|rd|th) (?:congressional |legislative )?district",p,re.I)
        if m: return '众议员（%s第%s选区）'%(L(m[1]),m[2])
        m=re.match(r"(\d+)(?:st|nd|rd|th) district",p,re.I)
        if m: return '众议员（第%s选区）'%m[1]
        m=re.match(r"(.+?)(?:'s|')? (?:at-large|lone)(?: congressional| legislative)?(?: district)?$",p,re.I)
        if m: return '众议员（%s单一选区）'%L(m[1])
        q=re.sub(r' \(?Party-?[Ll]ist\)?.*$','',p)
        if re.search(r'party-?list',p,re.I): return '众议员（%s，政党名单）'%q
        if q in PROV or q in lgu or re.sub(' City$','',q) in lgu: return '众议员（%s）'%L(q)
        q=[L(x) for x in re.split(r'\s*[-–]\s*',q)]; return '众议员（%s）'%'—'.join(q) if all(re.search('[\u4e00-\u9fff]',x) for x in q) else '众议员'
    if re.match(r'Member of the (Philippine )?House of Representatives',t): return '众议员'
    m=re.match(r"Member of the (.+?) (?:Provincial Board|Sangguniang Panlalawigan)(?: (?:from|for) the (\d+)\w+ [Dd]istrict| from the (\w+) district)?",t) or re.match(r"Member of the Sangguniang Panlalawigan of (.+?)(?: from the (\d+)\w+ district)?$",t)
    if m: 
        d=m.lastindex and m.lastindex>1 and m[2]; return '%s省议员%s'%(L(m[1]),'（第%s选区）'%d if d else '')
    m=re.match(r"Member of the (.+?) (?:City Council|Sangguniang Panlungsod|Municipal Council)(?:.*?(\d+)\w+ (?:councilor )?[Dd]istrict)?",t) or re.match(r"(?:City )?Councilor of (.+?)(?: from the (\d+)\w+ district)?$",t) or re.match(r"Member of the Sangguniang (?:Panlungsod|Bayan) of (.+?)()$",t)
    if m: return '%s市议员%s'%(L(m[1]),'（第%s选区）'%m[2] if m.lastindex>1 and m[2] else '')
    for en,zh in (('Vice Governor','副省长'),('Governor','省长'),('Vice Mayor','副市长'),('Mayor','市长'),('Municipal President','市长（旧制）')):
        m=re.match(en+r' of (?:the )?(.+)$',t)
        if m:
            p=m[1]
            if en=='Governor' and re.search('Metro|Bangsamoro|Autonomous|Bangko|Development',p): break
            return act+L(re.sub(r'^City of ','',p))+zh+n
    if re.match(r'President of the Philippines|President$',t): return '菲律宾总统'+n
    if re.match(r'Vice[- ]President of the Philippines|Vice President$',t): return '菲律宾副总统'+n
    if re.match(r'Prime Minister',t): return '菲律宾总理'+n
    if re.match(r'(Senator of|Senator$|Member of the Senate)',t): return '参议员'
    if re.match(r'President pro tempore of the Senate|Senate President pro tempore',t): return '参议院临时议长'+n
    if re.match(r'(President of the Senate|Senate President)',t): return '参议院议长'+n
    if re.match(r'Speaker of the House|Speaker of the Philippine House',t): return '众议院议长'+n
    m=re.match(r'(Senior )?Deputy Speaker of the',t)
    if m: return ('第一' if m[1] else '')+'众议院副议长'
    for en,zh in (('Senate Majority','参议院多数党领袖'),('Senate Minority','参议院少数党领袖'),('House Majority','众议院多数党领袖'),('House Minority','众议院少数党领袖'),('Majority Floor Leader of the House','众议院多数党领袖'),('Minority Floor Leader of the House','众议院少数党领袖'),('Majority Leader of the House','众议院多数党领袖'),('Minority Leader of the House','众议院少数党领袖'),('House Deputy Minority','众议院少数党副领袖'),('House Deputy Majority','众议院多数党副领袖'),('Senior House Deputy Minority','众议院少数党资深副领袖'),('Senate Deputy Minority','参议院少数党副领袖'),('Senate Deputy Majority','参议院多数党副领袖')):
        if t.startswith(en): return zh
    m=re.match(r"Chair(?:man|person|woman)? of the (Senate|House) (.+?) Committee",t)
    if m: return ('参议院' if m[1]=='Senate' else '众议院')+COM[m[2]]+'委员会主席' if m[2] in COM else None
    m=re.match(r"(Secretary|Undersecretary|Assistant Secretary|Minister) (?:of|for)(?: the Department of)? (.+)$",t)
    if m:
        d=m[2]; d2=DEPT.get(d) or DEPT.get(re.sub(r'^the ','',d)) or DEPT.get(re.sub(r' of the Philippines$','',d))
        if d2: return act+d2+{'Secretary':'部长','Minister':'部长','Undersecretary':'副部长','Assistant Secretary':'助理部长'}[m[1]]+n
    if re.match(r'Executive Secretary',t): return '总统府执行秘书'+n
    if re.match(r'Cabinet Secretary',t): return '内阁秘书'+n
    if re.match(r'Solicitor General',t): return '总检察长'+n
    if re.match(r'Ombudsman',t): return '监察专员'+n
    if re.match(r'(First Lady)',t): return '第一夫人'
    if re.match(r'(First Gentleman)',t): return '第一先生'
    if re.match(r'(Chief Justice) of',t): return '首席大法官'+n
    if re.match(r'(Senior )?Associate Justice of the (Supreme|Philippine Supreme)',t): return ('资深' if t.startswith('Senior') else '')+'大法官'+n
    if re.match(r'(Presiding )?Justice of the Court of Appeals|Associate Justice of the Court of Appeals',t): return '上诉法院法官'
    if re.match(r'Associate Justice of the Sandiganbayan',t): return '反贪法院法官'
    m=re.match(r'(Barangay Captain|Barangay Chairman|Punong Barangay) of (.+)$',t)
    if m: return '%s村长'%L(re.sub(r'^Barangay ','',m[2]))
    m=re.match(r"(Chair(?:man|person|woman)?(?: and (?:CEO|Administrator))?|Commissioner|Director[- ]General|Administrator|Chief|Director|General Manager|Governor|President|Head) of (?:the )?(.+)$",t)
    if m:
        o2=ORG.get(m[2]) or ORG.get(re.sub(r' of the Philippines$| \(Philippines\)$','',m[2]))
        r={'Chair':'主席','Chai':'主席','Comm':'局长/委员','Dire':'局长','Admi':'署长','Chie':'总监','Gene':'总经理','Gove':'行长','Pres':'主席','Head':'负责人'}[m[1][:4]]
        if o2: return act+o2+(' 总监' if m[1]=='Chief' else ' '+r)+n
        if m[1]=='Governor' and 'Bangko' in m[2]: return '央行行长'+n
    return None
