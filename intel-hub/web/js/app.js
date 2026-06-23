/* IntelPulse · 脉讯 — 三大分类体系：行业动态 / 竞对变化 / 品牌动态 */

// ============================================================
// 分类映射
// ============================================================

// 品牌 → 小分类
const BRAND_CAT = {
  1:"家电",2:"家电",3:"家电",4:"家电",5:"家电",6:"家电",7:"家电",8:"家电",9:"家电",
  10:"家电",11:"家电",12:"家电",13:"家电",14:"家电",15:"家电",16:"家电",17:"家电",
  18:"家电",19:"家电",20:"家电",44:"家电",45:"家电",46:"家电",47:"家电",48:"家电",
  49:"家电",50:"家电",64:"家电",65:"家电",
  33:"家居",34:"家居",35:"家居",57:"家居",58:"家居",59:"家居",42:"家居",43:"家居",63:"家居",
  26:"家具",27:"家具",28:"家具",29:"家具",30:"家具",31:"家具",32:"家具",54:"家具",55:"家具",56:"家具",
  21:"建材",22:"建材",23:"建材",24:"建材",25:"建材",36:"建材",37:"建材",38:"建材",39:"建材",
  40:"建材",41:"建材",51:"建材",52:"建材",53:"建材",60:"建材",61:"建材",62:"建材",
  66:"家电",67:"家电",68:"家电",69:"家电",70:"家电",  // 奥克斯/松下/美菱/康佳/西门子
  71:"建材",  // 公牛
  72:"家居",73:"家居",74:"家居",75:"家居",76:"家居",77:"家居",78:"家居",  // 亚朵/洁丽雅/康巴赫/南极人/富光/Zippo/妙洁
  79:"家具",80:"家具",  // 源氏木语/西昊
};

// 竞对平台关键词
const COMPETITOR_KW = {
  "天猫&淘宝": ["淘宝","天猫","淘特","阿里妈妈"],
  "抖音快手": ["抖音","快手","巨量","千川"],
  "小红书": ["小红书","RED"],
  "拼多多": ["拼多多","Temu"],
};

// 品类关键词
const INDUSTRY_KW = {
  "家电": ["家电","电器","冰箱","洗衣机","空调","电视","热水器","净水器","烟机","灶具",
           "洗碗机","集成灶","电饭煲","破壁机","空气炸锅","豆浆机","咖啡机","吸尘器","扫地机","洗地机"],
  "家居": ["家居","家纺","四件套","被子","枕头","收纳","毛巾","拖把","香薰","日用","晾衣架"],
  "家具": ["家具","沙发","床垫","衣柜","橱柜","全屋定制","办公椅","餐桌","茶几","整装"],
  "建材": ["建材","马桶","花洒","龙头","淋浴房","浴室柜","卫浴","瓷砖","地板","涂料","门窗","灯饰","电子锁"],
};

const MAIN_META = {
  "行业动态": { icon:"📊", order:1 },
  "竞对变化": { icon:"⚔️", order:2 },
  "品牌动态": { icon:"🏷️", order:3 },
};
const SUB_ORDER = {
  "行业动态": ["家电","家居","家具","建材"],
  "竞对变化": ["天猫&淘宝","抖音快手","小红书","拼多多"],
  "品牌动态": ["家电","家居","家具","建材"],
};

const BRAND_NAMES = {
  1:"美的",2:"九阳",3:"苏泊尔",4:"小熊",5:"摩飞",6:"海尔",7:"格力",8:"海信",9:"TCL",
  10:"长虹",11:"创维",12:"方太",13:"老板",14:"华帝",16:"戴森",17:"科沃斯",18:"石头",
  19:"追觅",20:"云鲸",21:"箭牌",22:"九牧",23:"恒洁",24:"科勒",25:"TOTO",
  26:"欧派",27:"索菲亚",29:"顾家",30:"芝华仕",31:"林氏木业",32:"全友",
  33:"罗莱",34:"水星",35:"富安娜",36:"双立人",37:"康宁",38:"爱仕达",
  40:"凯迪仕",41:"德施曼",42:"欧普",43:"雷士",44:"飞利浦",
  45:"万和",47:"AO史密斯",48:"美诺",49:"博世",64:"小米",65:"华为",
  66:"奥克斯",67:"松下",68:"美菱",69:"康佳",70:"西门子家电",
  71:"公牛",72:"亚朵星球",73:"洁丽雅",74:"康巴赫",75:"南极人",
  76:"富光",77:"Zippo",78:"妙洁",79:"源氏木语",80:"西昊",
};

// ============================================================
// 分类逻辑
// ============================================================
function classify(a) {
  const t = (a.title||"").toLowerCase();
  // 1) 有品牌 → 品牌动态
  if (a.brand_id && BRAND_CAT[a.brand_id]) return { main:"品牌动态", sub:BRAND_CAT[a.brand_id] };
  // 2) 竞对
  for (const [plat,kws] of Object.entries(COMPETITOR_KW)) {
    if (kws.some(k=>t.includes(k.toLowerCase()))) return { main:"竞对变化", sub:plat };
  }
  // 3) 品类 → 行业动态
  for (const [cat,kws] of Object.entries(INDUSTRY_KW)) {
    if (kws.some(k=>t.includes(k.toLowerCase()))) return { main:"行业动态", sub:cat };
  }
  return { main:"行业动态", sub:"家电" };
}

// 分组 + 组内按 P0→P1→P2 排序
function groupAndSort(alerts) {
  const groups = {};
  for (const a of alerts) {
    const {main,sub} = classify(a);
    const key = `${main} › ${sub}`;
    if (!groups[key]) groups[key] = {main,sub,items:[]};
    groups[key].items.push(a);
  }
  const pOrder = {P0:0,P1:1,P2:2,P3:3};
  for (const k of Object.keys(groups)) {
    groups[k].items.sort((a,b)=>pOrder[a.priority]-pOrder[b.priority]||(b.score||0)-(a.score||0));
  }
  // 大分类 order → 小分类 order
  return Object.entries(groups).sort((a,b)=>{
    const oa=MAIN_META[a[1].main]?.order||99, ob=MAIN_META[b[1].main]?.order||99;
    if (oa!==ob) return oa-ob;
    const sa=SUB_ORDER[a[1].main]?.indexOf(a[1].sub)??99, sb=SUB_ORDER[b[1].main]?.indexOf(b[1].sub)??99;
    return sa-sb;
  });
}

// ============================================================
// 收藏
// ============================================================
function getFavorites() {
  try { return JSON.parse(localStorage.getItem("intel_favs")||"[]"); } catch { return []; }
}
function toggleFav(id, e) {
  e.stopPropagation();
  let favs = getFavorites();
  const idx = favs.indexOf(id);
  if (idx>=0) favs.splice(idx,1); else favs.push(id);
  localStorage.setItem("intel_favs", JSON.stringify(favs));
  renderCards();
}

// ============================================================
// 搜索关键词提取
// ============================================================
function extractKeywords(a) {
  const t = ((a.title||"")+(a.summary||"")).toLowerCase();
  const found = [];
  for (const kw of ["召回","降价","新品","IPO","上市","融资","收购","直播","618","双11","出海","封店","降权","刷单","差评","投诉","曝光","补贴","首发","联名","爆款","扩产","裁员","亏损"]) {
    if (t.includes(kw)) found.push(kw);
  }
  return found.slice(0,2);
}

// ============================================================
// 京东解读
// ============================================================
function jdInterpret(a) {
  const cat = a.category||"", title = (a.title||"").toLowerCase(), brand = BRAND_NAMES[a.brand_id]||"";
  const subj = brand||"行业";
  if (cat==="风险预警") {
    if (title.includes("召回")) return `${subj}召回，京东需核查在售库存并及时下架`;
    if (title.includes("质量")||title.includes("投诉")) return `${subj}质量舆情，建议关注退货和差评数据`;
    if (title.includes("下架")||title.includes("封店")) return `平台处罚风险，京东需关注${subj}店铺合规`;
    if (title.includes("涨价")||title.includes("缺货")) return `${subj}供应波动，京东采销需评估备货策略`;
    return `风险预警，建议关注${subj}后续发展及供应链影响`;
  }
  if (cat==="竞品动作") {
    if (title.includes("新品")||title.includes("首发")) return `${subj}新品动向，京东可争取首发资源抢占先机`;
    if (title.includes("降价")||title.includes("促销")) return `${subj}价格动态，京东需评估是否需要跟进`;
    if (title.includes("IPO")||title.includes("上市")) return `${subj}资本动作，关注营销预算和渠道合作机会`;
    if (title.includes("融资")) return `${subj}获资本加持，预计加大市场投入`;
    if (title.includes("合作")||title.includes("签约")) return `渠道合作动态，关注是否影响现有供货体系`;
    return `${subj}竞品动态，关注对京东品类竞争格局的影响`;
  }
  if (cat==="增长机会") {
    if (title.includes("618")||title.includes("双11")) return `大促机会，京东可联动${subj}争取独家优惠`;
    if (title.includes("补贴")||title.includes("以旧换新")) return `政策红利，京东${subj}品类可加大推广`;
    return `增长机会，京东可评估${subj}品类拓展可行性`;
  }
  if (cat==="政策法规") {
    if (title.includes("补贴")||title.includes("以旧换新")) return `政策利好，京东可加大${subj}品类推广`;
    if (title.includes("标准")||title.includes("能效")) return `新标准出台，京东需确保在售${subj}商品合规`;
    return `政策变化，京东需评估对${subj}品类的具体影响`;
  }
  return `${subj}行业动态，建议京东采销保持关注`;
}

// ============================================================
// 状态
// ============================================================
let allAlerts = [], activeMain = "", activeSub = "", searchKeyword = "";

document.addEventListener("DOMContentLoaded", ()=>{ loadAll(); loadSourceStatus(); setInterval(loadSourceStatus,60000); });
async function loadAll() { await Promise.all([loadAlerts()]); renderAll(); }

async function loadAlerts() {
  const params = new URLSearchParams();
  params.set("status","pending"); params.set("page_size","100");
  if (searchKeyword) params.set("keyword", searchKeyword);
  const data = await api(`/alerts?${params.toString()}`);
  allAlerts = (data&&data.items) ? data.items : [];
}

async function loadSourceStatus() {
  const d = await api("/sources/status");
  if (!d) return;
  document.getElementById("status-dot").className = "dot "+d.status;
  document.getElementById("status-text").textContent = `${d.active_sources||"?"}信源 · ${d.failing_sources||"?"}异常`;
}

// ============================================================
// 渲染
// ============================================================
function renderAll() { renderAiSummary(); renderNav(); renderCards(); }

function renderAiSummary() {
  const el = document.getElementById("ai-text");
  if (allAlerts.length===0) { el.innerHTML="当前无待处理预警，系统运行正常。"; return; }
  const p0=allAlerts.filter(a=>a.priority==="P0"), p1=allAlerts.filter(a=>a.priority==="P1");
  const cats={}; for (const a of allAlerts) { const {main}=classify(a); cats[main]=(cats[main]||0)+1; }
  const topC=Object.entries(cats).sort((a,b)=>b[1]-a[1]).map(([k,v])=>`${k} ${v}条`).join(" · ");
  const bf={}; for (const a of allAlerts) { if (a.brand_id&&BRAND_NAMES[a.brand_id]) bf[BRAND_NAMES[a.brand_id]]=(bf[BRAND_NAMES[a.brand_id]]||0)+1; }
  const topB=Object.entries(bf).sort((a,b)=>b[1]-a[1]).slice(0,4).map(([k,v])=>`${k}×${v}`).join(" ");
  let s=`共 <b>${allAlerts.length}</b> 条待处理`;
  if (p0.length) s+=`，<span class="hl">${p0.length}条P0紧急</span>`;
  if (p1.length) s+=`，<span class="hl2">${p1.length}条P1需关注</span>`;
  s+=`。${topC}`;
  if (topB) s+=`。高频品牌：${topB}`;
  s+="。";
  el.innerHTML=s;
}

function renderNav() {
  const cats={};
  for (const a of allAlerts) { const {main,sub}=classify(a); const k=`${main} › ${sub}`; cats[k]=(cats[k]||0)+1; }
  // 大分类 chips
  let html="";
  for (const [main,meta] of Object.entries(MAIN_META)) {
    const total = Object.entries(cats).filter(([k])=>k.startsWith(main)).reduce((s,[,n])=>s+n,0);
    const active = activeMain===main && !activeSub;
    html+=`<span class="cat-chip ${active?'active':''}" onclick="filterMain('${main}')">${meta.icon} ${main} <span class="count">${total}</span></span>`;
  }
  // 如果有选中的大分类，显示小分类
  if (activeMain) {
    html+='<span style="color:var(--text3);margin:0 2px;">▸</span>';
    for (const sub of (SUB_ORDER[activeMain]||[])) {
      const k=`${activeMain} › ${sub}`;
      const n = cats[k]||0;
      const active = activeSub===sub;
      html+=`<span class="cat-chip ${active?'active':''}" onclick="filterSub('${sub}')">${sub} <span class="count">${n}</span></span>`;
    }
  }
  document.getElementById("category-nav").innerHTML=html;
}

function filterMain(m) { activeMain=(activeMain===m?"":m); activeSub=""; renderAll(); }
function filterSub(s) { activeSub=(activeSub===s?"":s); renderAll(); }

function renderCards() {
  const favs=getFavorites();
  const groups=groupAndSort(allAlerts.filter(a=>{
    if (activeMain) { const {main,sub}=classify(a); if (main!==activeMain) return false; if (activeSub&&sub!==activeSub) return false; }
    return true;
  }));

  const container=document.getElementById("card-container");
  if (!groups.length) { container.innerHTML='<div class="loading-text">暂无匹配情报</div>'; return; }

  let html="";
  for (const [key,grp] of groups) {
    html+=`<div class="cat-header">${MAIN_META[grp.main]?.icon||""} ${key} <span class="count">${grp.items.length}</span></div>`;
    for (const a of grp.items) {
      const p=a.priority||"P3", cat2=a.category||"行业动态", brand=BRAND_NAMES[a.brand_id]||"";
      const kws=extractKeywords(a), isRisk=cat2==="风险预警", isChance=cat2==="增长机会";
      const score=a.score||0, sc=score>=60?"high":score>=40?"mid":"";
      const starred=favs.includes(a.id);
      const {sub}=classify(a);
      const hintClass=isRisk?"alert":isChance?"oppty":"";
      const hintText=isRisk&&p==="P0"?"预警":isRisk?"需关注":isChance?"机会":"";
      const jd=jdInterpret(a);
      const source=a.source_name||"";

      let tags=`<span class="tag tag-cat">${sub}</span>`;
      if (brand) tags+=`<span class="tag tag-brand">${brand}</span>`;
      if (p==="P0") tags+=`<span class="tag tag-p0">P0</span>`;
      else if (p==="P1") tags+=`<span class="tag tag-p1">P1</span>`;
      if (kws.length) tags+=kws.map(k=>`<span class="tag tag-kw">${k}</span>`).join("");

      html+=`
      <div class="card" onclick="window.open('${esc(a.article_url)}')">
        <span class="star ${starred?'on':''}" onclick="toggleFav(${a.id},event)">${starred?'★':'☆'}</span>
        <div class="card-tags">${tags}</div>
        ${hintText?`<div class="card-hint ${hintClass}">${hintText}${hintText==='机会'?' 可能对'+(brand||'行业')+'产生增长机会':''}</div>`:''}
        <div class="card-title">${esc(a.title)}</div>
        <div class="card-jd">解读：${esc(jd)}</div>
        <div class="card-foot">
          <span>${timeAgo(a.created_at)}</span>
          ${source?`<span class="card-source">${esc(source)}</span>`:''}
          <span class="score ${sc}">评分：${score}分</span>
        </div>
      </div>`;
    }
  }
  container.innerHTML=html;
}

// ============================================================
// 搜索
// ============================================================
function doSearch() {
  searchKeyword=document.getElementById("search-input").value.trim();
  activeMain=""; activeSub="";
  loadAll();
}

// ============================================================
// 工具
// ============================================================
function esc(s) { if(!s)return""; const d=document.createElement("div"); d.textContent=s; return d.innerHTML; }
function timeAgo(d) {
  if(!d)return""; const diff=Math.floor((Date.now()-new Date(d).getTime())/1000);
  if(diff<60)return"刚刚"; if(diff<3600)return`${Math.floor(diff/60)}m前`;
  if(diff<86400)return`${Math.floor(diff/3600)}h前`;
  return`${Math.floor(diff/86400)}d前`;
}
