/* Evidence review is independent of personal game progression. */
(()=>{
'use strict';
const KEY='vch-location-review-reports-v1';
const labels={confirmed:'Confirmed In-Game',cross_referenced:'Cross-Referenced',conflicting:'Conflicting Coordinates',needs_verification:'Needs Verification',reported_incorrect:'Reported Incorrect'};
const status=r=>{const v=r.verificationReview?.status;if(Object.hasOwn(labels,v))return v;const refs=r.sourceComparisons||[r.comparison].filter(Boolean);if(refs.some(c=>Number.isFinite(c.distance)&&c.distance>50))return 'conflicting';if(!r.communityCandidate&&refs.some(c=>['Name','Reviewed Alias'].includes(c.matchMethod)&&Number.isFinite(c.distance)&&c.distance>=0&&c.distance<=15))return 'cross_referenced';return 'needs_verification';};
const read=()=>{try{const r=JSON.parse(localStorage.getItem(KEY)||'{}');return r&&typeof r==='object'&&!Array.isArray(r)?r:{};}catch{return {};}};
const reportLabels={found:'Found at Listed Position',missing:'Not Found / Missing',incorrect:'Incorrect Position',access:'Access Details',duplicate:'Possible Duplicate'};
const currentReport=(pin,reports)=>{const r=reports?.[pin.key];return r&&Object.hasOwn(reportLabels,r.kind)&&Array.isArray(r.coordinates)&&r.coordinates[0]===pin.x&&r.coordinates[1]===pin.y?r:null;};
const identityLabels={claimed:'Same-name candidate already matched elsewhere',ambiguous:'Several similar nearby pins',near_named:'Nearby same-name candidate',near_only:'Nearby records with no matching name',distant_name:'Same name at a different location',legacy:'Legacy source report',reviewed_alias:'Reviewed operation alias',unmatched:'No corresponding primary record'};
// Index source excerpts, not inferred requirements. A sentence mentioning a tool
// or floor remains verbatim so optional items and negative conditions stay clear.
const guidePatterns=[
 ['Vertical position',/\b(?:roof(?:top)?s?|balcon(?:y|ies)|(?:ground|first|second|third|fourth|fifth|sixth|seventh|eighth|ninth|top|upper|lower|\d+(?:st|nd|rd|th))[- ]floor|upstairs|downstairs|upper deck|lower deck|top deck|basement|above the cockpit)\b/i],
 ['Water / underground',/\b(?:underwater|half[- ]submerged|submerged|seabed|sunken|under the water|under the boat|under the ship|div(?:e|ing) (?:down|route|into|under|past)|cave(?:s)?|tunnel(?:s)?|ravine)\b/i],
 ['Access / approach',/\b(?:entrance|enter(?:ing)? (?:from|through|via|the building)|access (?:from|via|through)|ladder(?:s)?|stair(?:s|case|way)?|climb|drop down|take the lift|elevator|break in|jump (?:onto|over)|reach (?:the|it) by|swim (?:to|through)|follow the (?:path|route|road))\b/i],
 ['Equipment / interaction',/\b(?:cut[- ]off tool|lockpick(?:ing)?|scuba (?:gear|diving)|diving gear|bolt cutters?|crowbar|WAiNK|grappling hook|metal detector|open (?:it|the container) with|(?:requires?|need(?:s|ed)?) (?:a |the )?(?:boat|helicopter|key|tool|mask))\b/i],
 ['Timing / availability',/\b(?:chapter\s*\d+|after (?:completing|finishing|unlocking)|before (?:completing|starting)|only (?:at night|during the day|available|open|accessible|with)|between \d{1,2}[:.]\d{2}|at night|during daylight|daytime only|night[- ]time only|ultimate edition|deluxe edition|mission (?:required|complete|completion))\b/i],
 ['Exact hiding spot',/\b(?:inside (?:the|a|an)|beneath|underneath|behind (?:the|a|an)|next to|beside|between (?:the|two)|on top of|in (?:the|a) (?:corner|container|crate|box|locker|cabinet|drawer|toilet)|back (?:left|right) corner|far end)\b/i]
];
const guidanceExcerpts=r=>{
 const sources=[{text:r.questNote,label:'Quest notes'},{text:r.note,label:r.communityCandidate?'Community report':'Primary source'},{text:r.siteGuide?.itemNote,label:'Site item guidance'},{text:r.siteGuide?.access,label:'Site access guidance'}];
 const refs=[...(Array.isArray(r.sourceComparisons)?r.sourceComparisons:[]),r.comparison].filter(Boolean);
 for(const c of refs)if(Number.isFinite(c.distance)&&c.distance>=0&&c.distance<=35&&['Name','Reviewed Alias'].includes(c.matchMethod))sources.push({text:c.description,label:'Matched source · '+c.distance+' m offset'});
 const groups=new Map();
 for(const source of sources){if(typeof source.text!=='string'||!source.text.trim())continue;for(const raw of source.text.split(/(?<=[.!?])\s+(?=[A-Z0-9])|\n+/)){const value=raw.trim();if(!value)continue;for(const [label,pattern] of guidePatterns){if(!pattern.test(value))continue;const list=groups.get(label)||[];if(list.length<3&&!list.some(v=>v.text.toLowerCase()===value.toLowerCase()))list.push({text:value,source:source.label});groups.set(label,list);}}}
 return guidePatterns.flatMap(([label])=>groups.has(label)?[{label,excerpts:groups.get(label)}]:[]);
};
const identityKind=r=>r.identityReview?.kind||'';
const duplicateCandidate=r=>['claimed','ambiguous','near_named','reviewed_alias'].includes(identityKind(r));
const matches=(pin,mode,reports)=>{const local=currentReport(pin,reports);switch(mode){case 'duplicate_review':return duplicateCandidate(pin);case 'disputed':return ['conflicting','reported_incorrect'].includes(status(pin));case 'supported':return ['confirmed','cross_referenced'].includes(status(pin));case 'unchecked':return !local;case 'my_checks':return !!local;case 'my_missing':return !!local&&['missing','incorrect','duplicate'].includes(local.kind);default:return true;}};
const save=(pin,report)=>{if(!Object.hasOwn(reportLabels,report.kind)||typeof report.note!=='string'||!report.note.trim()||report.note.length>2000||typeof report.evidence!=='string'||report.evidence.length>1000)throw Error('Invalid evidence report');const r=read();r[pin.key]={key:pin.key,name:pin.name,category:pin.category,coordinates:[pin.x,pin.y],reportedAt:new Date().toISOString(),kind:report.kind,note:report.note,evidence:report.evidence};localStorage.setItem(KEY,JSON.stringify(r));window.dispatchEvent(new Event('vch:evidence-saved'));return r[pin.key];};
window.VCHAtlasVerification=Object.freeze({status,labels,read,save,reportLabels,currentReport,matches,identityLabels,duplicateCandidate,guidanceExcerpts});
const root=document.getElementById('verification-dashboard');if(!root)return;
const $=id=>document.getElementById(id),make=(tag,txt,cls)=>{const e=document.createElement(tag);if(txt!==undefined)e.textContent=txt;if(cls)e.className=cls;return e;};
const fmt=n=>Number(n).toLocaleString('en-AU'),order=['confirmed','cross_referenced','conflicting','needs_verification','reported_incorrect'];
let rows=[],selected=null,page=0;
const mapLink=r=>'./guide-collectible-map.html?pin='+encodeURIComponent(r.key);
function summary(){
 const counts=Object.fromEntries(order.map(k=>[k,0]));for(const r of rows)counts[status(r)]++;
 const cards=$('verification-stats');cards.replaceChildren(...order.map(k=>{const c=make('div',undefined,'verify-stat');c.dataset.status=k;c.append(make('small',labels[k]),make('strong',fmt(counts[k])),make('span',rows.length?(counts[k]/rows.length*100).toFixed(1)+'% of map records':'0%'));return c;}));
 const table=$('verification-category-body'),cats=new Map();
 for(const r of rows){const id=r.comparisonCategory||r.category;let c=cats.get(id);if(!c){c={id,name:r.categoryName.replace(/\s*\(Community Reports\)$/,''),total:0,counts:Object.fromEntries(order.map(k=>[k,0]))};cats.set(id,c);}c.total++;c.counts[status(r)]++;}
 const frag=document.createDocumentFragment();for(const c of [...cats.values()].sort((a,b)=>a.name.localeCompare(b.name))){const tr=make('tr'),td=make('td'),b=make('button',c.name,'verify-category-link');b.type='button';b.onclick=()=>{$('verification-category').value=c.id;page=0;render();$('verification-results').scrollIntoView({block:'start'});};td.append(b);tr.append(td,make('td',fmt(c.total)),...order.map(k=>make('td',fmt(c.counts[k]))));frag.append(tr);}table.replaceChildren(frag);
 $('verification-category').replaceChildren(new Option('All Categories',''),...[...cats.values()].sort((a,b)=>a.name.localeCompare(b.name)).map(c=>new Option(c.name,c.id)));
}
function choose(r){selected=r;$('verification-selected').textContent=r.name+' · '+r.x+', '+r.y;$('verification-report-form').hidden=false;const old=read()[r.key];$('verification-report-kind').value=old?.kind||'incorrect';$('verification-report-note').value=old?.note||'';$('verification-report-evidence').value=old?.evidence||'';$('verification-report-status').textContent=old?'Saved evidence; private account sync when signed in.':'This report does not change the published verification status.';}
function render(){
 const term=$('verification-search').value.trim().toLowerCase(),filter=$('verification-filter').value,cat=$('verification-category').value,local=$('verification-local-only').checked,reports=read();
 const all=rows.filter(r=>(!filter||(filter==='duplicate_review'?duplicateCandidate(r):status(r)===filter))&&(!cat||(r.comparisonCategory||r.category)===cat)&&(!local||Object.hasOwn(reports,r.key))&&(!term||[r.name,r.key,r.categoryName,r.area,r.near,r.note,r.comparison?.description].join(' ').toLowerCase().includes(term)));
 if(filter==='conflicting'||filter==='reported_incorrect')all.sort((a,b)=>(b.verificationReview?.maxDisagreement||0)-(a.verificationReview?.maxDisagreement||0)||a.key.localeCompare(b.key));
 const max=Math.max(1,Math.ceil(all.length/25));page=Math.min(page,max-1);
 $('verification-page').textContent=fmt(all.length)+' Records · Page '+(page+1)+' of '+max;$('verification-prev').disabled=page===0;$('verification-next').disabled=page+1>=max;$('verification-report-count').textContent=Object.keys(reports).length+' personal evidence reports';
 const list=$('verification-results'),frag=document.createDocumentFragment();
 for(const r of all.slice(page*25,(page+1)*25)){const c=make('article',undefined,'verify-record'),head=make('div',undefined,'verify-record-head'),name=make('strong',r.name),badge=make('span',labels[status(r)],'verify-label');badge.dataset.status=status(r);head.append(name,badge);c.append(head,make('p',r.categoryName+' · '+(r.area||r.near||'Area Not Specified')),make('small','Game coordinates: '+r.x+', '+r.y+' · '+(r.source||'Source unspecified')));
 if(r.verificationReview?.maxDisagreement!==null&&Number.isFinite(r.verificationReview?.maxDisagreement))c.append(make('p','Maximum matched source difference: '+r.verificationReview.maxDisagreement+' m'));
 if(reports[r.key]){const current=currentReport(r,reports);c.append(make('small',current?'My local check: '+reportLabels[current.kind]:'My local check: coordinates changed — recheck before relying on it.'));}
 if(identityKind(r)){c.append(make('p',identityLabels[identityKind(r)]||'Identity review pending'));for(const v of r.identityReview.candidates||[]){const a=make('a',v.name+' · '+v.distance+' m'+(v.nameMatch?' · Name match':' · Nearby reference'),'guide-btn');a.href='./guide-collectible-map.html?pin='+encodeURIComponent(v.key);c.append(a);}if(duplicateCandidate(r))c.append(make('small','Possible duplicate only; separate markers and progress retained.'));}else if(r.possibleDuplicate)c.append(make('small','Possible alternate or duplicate — needs identity review.'));
 if(r.edition)c.append(make('p','Edition: '+r.edition));
 if(r.note)c.append(make('p',r.note));
 if(r.comparison?.description&&r.comparison.description!==r.note)c.append(make('p','Second source: '+r.comparison.description));
 if(r.verificationReview?.reviewedAt)c.append(make('small','Reviewed '+r.verificationReview.reviewedAt+' · '+r.verificationReview.note));
 if(r.verificationReview?.staleEvidence)c.append(make('p','Previous evidence no longer matches the current coordinates.'));
 const actions=make('div',undefined,'verify-actions'),map=make('a','Open Map Pin','guide-btn');map.href=mapLink(r);const report=make('button',reports[r.key]?'Edit My Report':'Record Evidence','guide-btn');report.type='button';report.onclick=()=>{choose(r);$('verification-report-form').scrollIntoView({block:'start'});};actions.append(map,report);
 const ref=make('a','Source Reference','guide-btn');ref.href=r.communityCandidate&&r.sourceId?'https://gta6.fbritoferreira.com/l/'+encodeURIComponent(r.sourceId)+'/':'https://gta6help.com/map/?place='+encodeURIComponent(r.key);ref.target='_blank';ref.rel='noopener noreferrer';if(r.communityCandidate||['gtavimap','gtadb','gta6help'].includes(r.source))actions.append(ref);
 const ev=r.verificationReview?.evidenceUrl;if(typeof ev==='string'&&ev.startsWith('https://')){const a=make('a','Reviewed Evidence','guide-btn');a.href=ev;a.target='_blank';a.rel='noopener noreferrer';actions.append(a);}c.append(actions);frag.append(c);}
 if(!all.length)frag.append(make('p','No Matching Records'));list.replaceChildren(frag);
}
for(const id of ['verification-search','verification-filter','verification-category','verification-local-only'])$(id).addEventListener(id==='verification-search'?'input':'change',()=>{page=0;render();});
$('verification-prev').onclick=()=>{page--;render();};$('verification-next').onclick=()=>{page++;render();};
$('verification-report-form').onsubmit=e=>{e.preventDefault();if(!selected)return;const note=$('verification-report-note').value.trim(),evidence=$('verification-report-evidence').value.trim();if(!note){$('verification-report-status').textContent='Add your observations before saving.';return;}try{save(selected,{kind:$('verification-report-kind').value,note,evidence});$('verification-report-status').textContent='Evidence report saved in this browser; account sync when signed in. Export it for review; public verification has not changed.';render();}catch{$('verification-report-status').textContent='Unable to save local report.';}};
$('verification-report-close').onclick=()=>{$('verification-report-form').hidden=true;selected=null;};
$('verification-export').onclick=()=>{const reports=Object.values(read()),blob=new Blob([JSON.stringify({schema:1,app:'Vice City Hub',reports},null,2)],{type:'application/json'}),u=URL.createObjectURL(blob),a=make('a');a.href=u;a.download='vice-city-hub-location-reports.json';a.click();setTimeout(()=>URL.revokeObjectURL(u),1000);};
async function load(){try{rows=await window.VCHMapProgress.load();if(!Array.isArray(rows)||!rows.length)throw Error('Empty map');summary();const params=new URLSearchParams(location.search),filter=params.get('status');if(Object.hasOwn(labels,filter)||filter==='duplicate_review')$('verification-filter').value=filter;if(params.get('local')==='1')$('verification-local-only').checked=true;const pin=params.get('pin');if(pin){const r=rows.find(r=>r.key===pin);if(r){$('verification-search').value=r.key;choose(r);}}render();$('verification-load').textContent=fmt(rows.length)+' map records classified. Source agreement is not in-game confirmation.';$('verification-retry').hidden=true;}catch{$('verification-load').textContent='Map data unavailable. Try again; local reports are preserved.';$('verification-retry').hidden=false;}}
window.addEventListener('storage',e=>{if(e.key!==KEY||!rows.length)return;render();if(selected&&!$('verification-report-form').hidden)$('verification-report-status').textContent='Reports changed on this device. Your open draft is preserved; reopen the report to load the latest saved version.';});
$('verification-retry').onclick=load;load();
})();
