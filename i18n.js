/* text, names, parties, small helpers shared by map.js and app.js */
(function () {
  const S = {
    tabMap: ['地图', 'Map'], tabGov: ['国家机构', 'Government'], tabFam: ['家族与财团', 'Families'],
    search: ['搜索', 'Search'], lang: ['Switch to English', '切换到中文'], theme: ['切换深浅色', 'Switch light or dark'], close: ['关闭', 'Close'],
    zin: ['放大', 'Zoom in'], zout: ['缩小', 'Zoom out'], zhome: ['全国视图', 'Whole country'],
    cParty: ['党派', 'Party'], cFamily: ['家族', 'Family'], cTerm: ['任期', 'Term'],
    ph: ['菲律宾', 'Philippines'], phs: ['共和国 · 18 个大区 · 82 个省', 'Republic · 18 regions · 82 provinces'],
    top: ['国家领导人', 'National leaders'], regions: ['大区', 'Regions'], recent: ['常看地区', 'Recent places'],
    nextNat: ['下次全国与地方选举', 'Next national and local election'], nextBgy: ['下次村级选举', 'Next barangay election'],
    provs: ['省份', 'Provinces'], units: ['辖区', 'Areas'], lgus: ['市与镇', 'Cities and towns'], bgys: ['村（Barangay）', 'Barangays'],
    gov: ['省长', 'Governor'], vg: ['副省长', 'Vice governor'], mayC: ['市长', 'Mayor'], mayT: ['镇长', 'Mayor'], vmC: ['副市长', 'Vice mayor'], vmT: ['副镇长', 'Vice mayor'],
    rep: ['众议员', 'House representative'], board: ['省议会', 'Provincial board'], council: ['市议会', 'City council'], councilT: ['镇议会', 'Town council'], exoff: ['当然议员', 'Ex-officio members'],
    offices: ['政府部门与园区', 'Agencies and industrial parks'], officesR: ['大区部门', 'Regional offices'], officesP: ['省级部门', 'Provincial offices'],
    votes: ['票', 'votes'], runner: ['第二名', 'Runner-up'], term: ['本届任期', 'Current term'], ends: ['届满', 'ends'], left: ['剩余', 'left'],
    termN: ['连续第 {0} 届', 'Term {0} in a row'], first: ['首届', 'First term'], lim: ['已满三届，2028 年不能再连任同职', 'Third term in a row: cannot run for this post in 2028'], can: ['2028 年还可连任', 'May run again in 2028'],
    termTs: ['前任与现任同姓，是否同一人或亲属未核实', 'The previous holder has the same surname; same person or relative not verified'], termTq: ['历史记录与“最多连任三届”的法律冲突，任期次数未确定', 'Past records conflict with the three-term limit, so the term count is not determined'],
    hist: ['历任', 'Past holders'], now: ['现任', 'Now'], pop: ['人口', 'Population'], area: ['面积', 'Area'], dist: ['国会选区', 'House district'], km: ['平方公里', 'km²'],
    chain: ['从这里到总统府', 'From here to the Palace'], captain: ['村长', 'Barangay captain'], noCap: ['菲律宾没有公开的全国村长名册，这个村的现任村长没有查到可靠来源。', 'There is no public nationwide list of barangay captains. No reliable source was found for this one.'],
    capAs: ['村长名单截至 {0}', 'Captains as of {0}'], find: ['筛选…', 'Filter…'], all: ['全部', 'All'], more: ['显示全部 {0} 个', 'Show all {0}'],
    ballot: ['选票上的名字', 'Name on the ballot'], elected: ['2025 年当选', 'Elected in 2025'], changed: ['选后变动', 'Changed since the election'],
    vOk: ['官方计票与百科一致', 'Official count, confirmed by a second source'], vOff: ['COMELEC 官方计票', 'COMELEC official count'], vWiki: ['仅维基百科', 'Wikipedia only'], vChg: ['选后变动，已核实', 'Changed after election, verified'], vAct: ['代理', 'Acting'], vChk: ['选后变动，仅维基百科', 'Changed after election, Wikipedia only'],
    src: ['来源', 'Sources'], asof: ['截至 {0}', 'as of {0}'], older: ['资料较旧', 'older source'], conflict: ['来源有冲突', 'sources conflict'], noname: ['负责人姓名未查到', 'Name of the head not found'],
    born: ['出生', 'Born'], age: ['{0} 岁', 'age {0}'], died: ['去世', 'Died'], sex: ['性别', 'Sex'], M: ['男', 'Male'], F: ['女', 'Female'], bp: ['出生地', 'Birthplace'], full: ['全名', 'Full name'], party: ['党派', 'Party'], oparty: ['曾属党派', 'Former parties'], edu: ['学历', 'Education'], prof: ['职业', 'Profession'],
    career: ['任职经历', 'Offices held'], family: ['家庭关系', 'Family'], sp: ['配偶', 'Spouse'], ch: ['子女', 'Children'], pt: ['父母', 'Parents'], sb: ['兄弟姐妹', 'Siblings'], rl: ['其他亲属', 'Relatives'], clan: ['政治家族', 'Political family'], group: ['财团', 'Business group'],
    showMap: ['在地图上看', 'Show on map'], openFam: ['查看家族', 'Open family'], present: ['至今', 'present'], photo: ['照片', 'Photo'], noBio: ['没有更多公开履历。以上为官方计票数据和历届记录。', 'No further public biography was found. The facts above come from the official count and past records.'],
    exec: ['总统与内阁', 'Executive'], senate: ['参议院', 'Senate'], house: ['众议院', 'House'], court: ['最高法院', 'Supreme Court'], bodies: ['独立机构', 'Agencies'],
    cabinet: ['内阁与总统府', 'Cabinet and Palace'], seats: ['席', 'seats'], vacant: ['空缺', 'Vacant'], maj: ['多数派', 'Majority'], min: ['少数派', 'Minority'], until: ['任期至 {0}', 'until {0}'], since: ['{0} 就任', 'since {0}'], retire: ['{0} 退休', 'retires {0}'], appBy: ['{0} 任命', 'appointed by {0}'],
    g_econ: ['税务、贸易与金融', 'Tax, trade and finance'], g_law: ['执法与消防', 'Law enforcement and fire'], g_con: ['宪法委员会', 'Constitutional commissions'], g_soc: ['社会保障', 'Social insurance'], g_env: ['环境与水域', 'Environment'], g_oth: ['其他总统府直属机构', 'Other agencies under the President'],
    houseNote: ['254 个选区议员和 64 个政党名单议员。颜色表示党派。', '254 district and 64 party-list members. Colour shows party.'], pl: ['政党名单', 'Party-list'],
    fams: ['政治家族', 'Political families'], tyc: ['财团', 'Business groups'], famNote: ['按家族成员目前担任的公职排序。职位来自已核实的现任名单。', 'Ranked by posts family members hold today, taken from the verified list of current officials.'],
    tycNote: ['2026 年福布斯菲律宾富豪榜（股价截至 2026-07-17）及主要控股公司。', 'Forbes Philippines 2026 list (values at 17 July 2026) and major holding companies.'],
    posts: ['现任公职', 'Current posts'], noPosts: ['目前没有查到成员担任公职', 'No current post found'], members: ['成员', 'Members'], rels: ['与其他家族的关系', 'Ties to other families'], comps: ['旗下公司', 'Companies'], ties: ['与政府和其他集团的关系', 'Ties to government and other groups'], sites: ['主要据点', 'Key sites'], leads: ['掌门人', 'Leaders'], founder: ['创始人', 'Founder'],
    bn: ['净资产约 {0} 亿美元，第 {1} 名', 'about US${0} billion, no. {1}'], k_fam: ['亲属关系', 'Kinship'], k_riv: ['对立', 'Rivals'], k_ally: ['政商往来', 'Close ties'], k_biz: ['商业持股', 'Shareholding'], k_node: ['政治家族（越大现任公职越重）', 'Political family (larger = more current posts)'], k_g: ['财团', 'Business group'],
    noRes: ['没有找到。可以试试英文名、姓氏或市镇名。', 'Nothing found. Try a surname, a town or an office.'], qph: ['搜人名、市镇、部门、家族、公司', 'Search people, places, offices, families, companies'], ppl: ['人物', 'People'], places: ['地区', 'Places'], offs: ['部门负责人', 'Office heads'],
    l_famy: ['来自有记录的政治家族', 'From a documented political family'], l_famn: ['未见家族记录', 'None on record'], l_oth: ['其他', 'Other'], l_t1: ['第 1 届', '1st term'], l_t2: ['第 2 届', '2nd term'], l_t3: ['第 3 届（不能再连任）', '3rd term (must step down)'], l_tx: ['未确定', 'Not determined'],
    wikiBio: ['履历整理自维基百科（CC BY-SA 4.0）', 'Biography compiled from Wikipedia (CC BY-SA 4.0)'], pgNote: ['公职人员信息截至 2027-01-01。', 'Office-holders as of 1 January 2027.'],
    s_PFP: ['联邦党 PFP', 'PFP'], s_LAKAS: ['力量党 Lakas', 'Lakas–CMD'], s_NP: ['国民党 NP', 'Nacionalista'], s_NPC: ['人民联盟 NPC', 'NPC'], s_NUP: ['团结党 NUP', 'NUP'], s_PDPLBN: ['民主党 PDP', 'PDP'], s_LP: ['自由党 LP', 'Liberal'],
    lvl9: ['总统', 'President'], back: ['返回', 'Back'], councilN: ['{0} 名', '{0} members'], seatOf: ['第 {0} 选区', 'District {0}'], lone: ['', ''], nobody: ['暂缺', 'Not available'], loading: ['读取中…', 'Loading…'], appr: ['候任/无来源日期', '']
  };
  const P = PHG, d = P.d; let L = P.lang;
  const esc = s => String(s == null ? '' : s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  P.esc = esc;
  P.setLang = l => { P.lang = L = l; document.documentElement.lang = l === 'zh' ? 'zh-CN' : 'en'; try { localStorage.setItem('phg-lang', l) } catch (e) { } };
  const t = P.t = (k, ...a) => { const v = S[k]; let s = v ? v[L === 'zh' ? 0 : 1] : k; a.forEach((x, i) => s = s.replace('{' + i + '}', x)); return s };
  const zh = () => L === 'zh';
  P.two = a => !a ? '' : zh() ? a[1] || a[0] : a[0];
  P.num = n => n == null ? '' : Number(n).toLocaleString('en-US');
  /* unit types: nation '', r region, p province, l lgu, b barangay */
  P.R = id => d.org.reg[id]; P.V = id => d.org.prov[id]; P.G = id => d.geo.mun[id]; P.L = id => d.lgu[id]; P.D = id => (d.lgud || {})[id] || {};
  P.isCity = id => !!(P.L(id) || {}).ct;
  P.nameR = id => { const r = P.R(id); return zh() ? r.z : r.n }; P.subR = id => { const r = P.R(id); return zh() ? r.c + ' · ' + r.n : r.c };
  P.nameV = id => { const v = P.V(id); return zh() ? v.z : v.n };
  P.nameL = id => { const l = P.L(id); return zh() && l.z ? l.z + (l.ct && !/市$/.test(l.z) ? '市' : '') : l.n };
  P.subL = id => zh() && P.L(id).z ? P.L(id).n : '';
  const mon = (y, m) => zh() ? y + ' 年 ' + (+m) + ' 月' : ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'][m - 1] + ' ' + y;
  P.date = s => { if (!s) return ''; const a = String(s).split('-'); if (a.length < 2 || !(+a[1] >= 1 && +a[1] <= 12)) return zh() ? a[0] + ' 年' : a[0]; return a[2] ? (zh() ? a[0] + ' 年 ' + (+a[1]) + ' 月 ' + (+a[2]) + ' 日' : (+a[2]) + ' ' + mon(a[0], a[1])) : mon(a[0], a[1]) };
  P.party = c => { const p = d.org.party[c]; return p ? (zh() ? p[1] : p[0]) : c || '' };
  P.psh = c => S['s_' + c] ? t('s_' + c) : c === 'IND' ? P.party(c) : c || '';
  P.pcol = c => (d.org.party[c] || [])[2] || '#a3aab5';
  P.pshort = c => c ? `<span class="party" style="--c:${P.pcol(c)}">${esc(P.psh(c))}</span>` : '';
  P.ptag = c => c ? `<span class="party" style="--c:${P.pcol(c)}">${esc(P.party(c))}</span>` : '';
  P.person = id => d.people[id];
  P.pname = id => { const p = d.people[id]; return p ? p.n : id };
  P.zname = id => { const p = d.people[id]; return p && zh() && p.z ? p.z : '' };
  P.inits = n => { const w = n.replace(/["“”].*?["“”]/g, '').replace(/\b(Jr|Sr|II|III|IV|Ma|Atty|Dr)\b\.?/g, '').split(/[\s\-]+/).filter(x => /^[A-Za-zÀ-ÿ]/.test(x) && !/^[A-Z]\.$/.test(x)); return ((w[0] || '?')[0] + (w.length > 1 ? w[w.length - 1][0] : '')).toUpperCase() };
  P.img = id => { const p = d.people[id]; return p && p.i ? p.i : null };
  P.av = (id, n, im) => { const i = im || (id && P.img(id)); n = n || (id ? P.pname(id) : ''); return `<span class="av">${i ? `<img src="img/s/${i}.webp" alt="" loading="lazy" decoding="async" onerror="this.replaceWith('${esc(P.inits(n)).replace(/'/g, '')}')">` : esc(P.inits(n))}</span>` };
  /* mayor / vice as one shape, whatever we know */
  P.local = (id, k) => { const l = P.L(id); if (!l || !l[k]) return null; const a = l[k]; return Object.assign({ n: a[0], p: a[1], id: a[2] || null, k, u: id, ref: a[2] || k + id }, P.D(id)[k] || {}) };
  P.age = b => { if (!b || b.length < 10) return null; const a = b.split('-').map(Number), n = new Date(); let y = n.getFullYear() - a[0]; if (n.getMonth() + 1 < a[1] || (n.getMonth() + 1 === a[1] && n.getDate() < a[2])) y--; return y };
  P.icon = {
    police: '<path d="M12 3l7 3v5c0 5-3 8-7 10-4-2-7-5-7-10V6z"/><path d="M9.5 12l2 2 3.5-4"/>', fire: '<path d="M12 3c1 4 6 5.500 6 11a6 6 0 0 1-12 0c0-2.500 1.500-4 2.500-5 .3 1.500 1 2.300 2 2.500C10 8 10.500 5 12 3z"/>', tax: '<path d="M6 3h12v18l-3-2-3 2-3-2-3 2z"/><path d="M9 8h6M9 12h6"/>',
    zone: '<path d="M3 20V10l6 4v-4l6 4V4h5v16z"/><path d="M7 17h1M12 17h1M16.500 17h1"/>', park: '<path d="M4 20V8l7-4v16M11 20V10l9 3v7M3 20h18"/><path d="M7 10v1M7 14v1M15 15v1"/>', trade: '<path d="M4 9l1.500-5h13L20 9M4 9v11h16V9M4 9h16M9 20v-6h6v6"/>', labor: '<path d="M4 17a8 8 0 0 1 16 0M3 17h18v2.500H3zM10 9V6h4v3"/>',
    interior: '<path d="M4 20h16M5 20V10M9.700 20V10M14.300 20V10M19 20V10M3 10l9-6 9 6z"/>', customs: '<path d="M3 15l2 5h14l2-5zM6 15V9h12v6M12 9V4"/>', env: '<path d="M5 19C5 9 11 5 20 5c0 9-4 14-12 14M5 20c2-5 5-8 9-10"/>', drrm: '<path d="M12 4l9 16H3z"/><path d="M12 10v4M12 17v.1"/>'
  };
  P.applyText = () => { document.querySelectorAll('[data-t]').forEach(e => e.textContent = t(e.dataset.t)); document.querySelectorAll('[data-ta]').forEach(e => { e.title = t(e.dataset.ta); e.setAttribute('aria-label', t(e.dataset.ta)) }); document.getElementById('blang').textContent = zh() ? 'EN' : '中'; document.getElementById('qi').placeholder = t('qph'); document.title = zh() ? '菲律宾政府关系图' : 'Who Holds Office in the Philippines' };
})();
