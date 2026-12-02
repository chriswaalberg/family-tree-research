/* ===== LIVE CORE: viewer/live-core.js, copied as is into index.html and live.html by tools/sync_core.py (edit it there, then run it).
   One engine for the viewer and the Workshop: data.json version 3 refers to people by id (refsToIndex turns ids into positions,
   refsToIds back), and a research thread's "layer" (the people it added, changed or removed, by id; relay/worker.js) is laid on
   the published tree by mergeLayers. A layer person whose change the published tree already has (the same or a later
   `gewijzigd`/`toegevoegd` stamp: the thread's work got published) leaves the tree's own person alone. Two threads that both made
   a new person with the same id keep two people (the second gets id~thread). d._lagen = {nieuw: ids new to the tree, door: {id: thread}}. */
function refsToIndex(d){const P=d.personen||d.people||[];if((d.versie||1)<3)return d;
  const ix=new Map(P.map((p,i)=>[String(p.id),i])),one=v=>v==null?-1:(ix.has(String(v))?ix.get(String(v)):-1);
  for(const p of P){p.f=one(p.f);p.m=one(p.m);for(const k of ["ch","sp"])if(p[k])p[k]=p[k].map(v=>ix.get(String(v))).filter(v=>v!=null);
    for(const w of p.woon_feiten||[])if(w.length>4&&w[4]!=null)w[4]=ix.has(String(w[4]))?ix.get(String(w[4])):null}
  for(const s of d.startpersonen||[])if(s&&typeof s==="object")s.persoon=one(s.persoon);
  const pv=d.startpersoon_per_weergave||{};for(const k in pv)pv[k]=one(pv[k]);
  d.versie=2;return d}
function refsToIds(d){const P=d.personen||d.people||[];if((d.versie||1)>=3)return d;
  const id=i=>(typeof i==="number"&&i>=0&&P[i]&&P[i].id!=null)?String(P[i].id):null;
  for(const p of P){for(const k of ["f","m"]){const v=id(p[k]);if(v)p[k]=v;else delete p[k]}
    for(const k of ["ch","sp"])if(p[k])p[k]=p[k].map(id).filter(Boolean);
    for(const w of p.woon_feiten||[])if(w.length>4&&w[4]!=null)w[4]=id(w[4])}
  if(Array.isArray(d.startpersonen))d.startpersonen=d.startpersonen.map(s=>typeof s==="number"?{persoon:id(s)}:(s&&typeof s==="object"?Object.assign(s,{persoon:id(s.persoon)}):s));
  const pv=d.startpersoon_per_weergave||{};for(const k in pv)pv[k]=id(pv[k]);
  d.versie=3;return d}
/* the last change to a person as a sortable string ("2026-11-23 14:35|000500003"; "" = none) */
function liveStamp(p){const a=p&&(p.gewijzigd||p.toegevoegd);return a?String(a[0]||"")+"|"+String(a[3]||0).padStart(9,"0"):""}
function mergeLayers(d,layers){refsToIds(d);const P=d.personen||(d.personen=[]),base=new Map(P.map(p=>[String(p.id),p])),claimed=new Map(),out=new Map(base),nieuw=[],door={};
  for(const L of [...(layers||[])].sort((a,b)=>(a.t||0)-(b.t||0))){const ly=L.layer||{},th=L.thread||"?",ren=new Map();
    for(const[k,p]of Object.entries(ly.people||{}))if(!base.has(k)){const c=claimed.get(k);if(c&&c.th!==th&&c.n!==p.n)ren.set(k,k+"~"+th);else claimed.set(k,{th,n:p.n})}
    const r=v=>v==null?v:(ren.get(String(v))||v);
    for(const[k,p0]of Object.entries(ly.people||{})){const b=base.get(k);
      if(b){const bs=liveStamp(b);if(bs&&liveStamp(p0)<=bs)continue}
      const p=JSON.parse(JSON.stringify(p0)),id=String(r(k));p.id=id;
      for(const x of ["f","m"])if(p[x]!=null)p[x]=r(p[x]);for(const x of ["ch","sp"])if(p[x])p[x]=p[x].map(r);
      for(const w of p.woon_feiten||[])if(w.length>4)w[4]=r(w[4]);p._thread=th;out.set(id,p);door[id]=th;if(!b&&!nieuw.includes(id))nieuw.push(id)}
    for(const k of ly.removed||[])out.delete(String(k));
    for(const key of ["coordinaten","plaatsen"])if(ly[key])d[key]=Object.assign(d[key]||{},ly[key])}
  d.personen=[...out.values()];d.versie=3;d._lagen={nieuw:nieuw.filter(id=>out.has(id)),door};return d}
/* ===== /LIVE CORE ===== */
