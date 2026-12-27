"use strict";
/* Offline search over every section of the book.
   Engine first (no page access, so test_search.js can check it), then the page. */
const BookSearch = (() => {
 /* Spelling variants share one form: haemoglobin = hemoglobin, oedema = edema,
    ionised = ionized, tumour = tumor, sulphate = sulfate, nephro = nefro; plurals too. */
 function fold(word){
  let w=word.normalize("NFKD").replace(/[\u0300-\u036f]/g,"").toLowerCase();
  if(!/^[a-z0-9]+$/.test(w)||w.length<4)return w;
  w=w.replace(/ae/g,"e").replace(/oe/g,"e").replace(/ph/g,"f").replace(/our(?=$|s$|ed$|ing$|al$|less$|able$)/,"or")
   .replace(/is(e|ed|es|ing|er|ers|ation|ations)$/,"iz$1").replace(/ys(e|ed|es|ing|er)$/,"yz$1").replace(/ll(ed|ing|er)$/,"l$1").replace(/tre$/,"ter");
  if(w.length>4&&!/etes$/.test(w)){if(/ies$/.test(w))w=w.slice(0,-3)+"y";else if(/(x|ch|sh|ss)es$/.test(w))w=w.slice(0,-2);else if(/[^siu]s$/.test(w))w=w.slice(0,-1);}
  return w;
 }
 const raw=s=>String(s).normalize("NFKC").match(/[\p{L}\p{M}\p{N}]+/gu)||[];
 const words=s=>raw(s).map(fold);
 const SMALL=new Set("a an and are as at be by do does for from how in is it of on or the to what when which with".split(" "));
 /* Short forms used in the notes. Each side finds the other. */
 const SAME=[["adh","vasopressin"],["ahf","heart failure"],["bp","blood pressure"],["bph","prostatic hyperplasia"],["ckd","chronic kidney disease"],["co2","carbon dioxide"],["copd","chronic obstructive pulmonary"],
  ["csf","cerebrospinal fluid"],["dm","diabetes mellitus"],["ecg","electrocardiogram"],["ekg","ecg"],["epinephrine","adrenaline"],["norepinephrine","noradrenaline"],["gerd","reflux"],["gfr","glomerular filtration"],
  ["gh","growth hormone"],["hcc","hepatocellular carcinoma"],["hpv","papillomavirus"],["htn","hypertension"],["ibd","inflammatory bowel"],["mi","myocardial infarction"],["pth","parathyroid hormone"],["ra","rheumatoid arthritis"],
  ["raas","renin angiotensin"],["rcc","renal cell carcinoma"],["tb","tuberculosis"],["tsh","thyrotropin"],["uti","urinary tract infection"],["paracetamol","acetaminophen"],["salbutamol","albuterol"],["frusemide","furosemide"]]
  .map(p=>p.map(words));
 /* Damerau-Levenshtein distance, abandoned once it exceeds max. */
 function distance(a,b,max){
  if(Math.abs(a.length-b.length)>max)return max+1;
  let two=[], prev=Array.from({length:b.length+1},(_,j)=>j);
  for(let i=1;i<=a.length;i++){const cur=[i];let low=i;
   for(let j=1;j<=b.length;j++){let v=Math.min(prev[j]+1,cur[j-1]+1,prev[j-1]+(a[i-1]===b[j-1]?0:1));
    if(i>1&&j>1&&a[i-1]===b[j-2]&&a[i-2]===b[j-1])v=Math.min(v,two[j-2]+1);
    cur[j]=v;if(v<low)low=v;}
   if(low>max)return max+1;two=prev;prev=cur;}
  return prev[b.length];
 }
 const FIELDS=[["title",12],["terms",5],["chapter",3],["text",1]];
 function build(data){
  const post=new Map(), shown=new Map(), docs=[];let total=0;
  data.forEach((d,id)=>{
   const field={title:d.title,terms:(d.terms||[]).join(" "),chapter:(d.headings||[]).join(" "),text:d.text||""}, tf=new Map();let length=0;
   for(const [name,weight] of FIELDS)for(const r of raw(field[name])){const w=fold(r);tf.set(w,(tf.get(w)||0)+weight);
    if(name==="text"){length++;const s=shown.get(w);if(!s)shown.set(w,r.toLowerCase());}else if(!shown.has(w))shown.set(w,r.toLowerCase());}
   for(const [w,n] of tf){let p=post.get(w);if(!p)post.set(w,p=[]);p.push([id,n]);}
   total+=length;
   docs.push({d,length,title:words(d.title),phrase:" "+words(field.title+" "+field.text).join(" ")+" "});
  });
  return {docs,post,shown,vocab:[...post.keys()],average:total/Math.max(1,docs.length)};
 }
 /* Words of the book for one query word, each with a weight. Misspellings are
    always tried, at a low weight, so a stray typo in the text cannot hide the
    correctly spelled word. */
 function expand(index,q,last){
  const t=fold(q), found=new Map(), n=index.docs.length;
  const add=(w,k)=>{if(k>(found.get(w)||0))found.set(w,k);};
  if(index.post.has(t))add(t,1);
  const common=(index.post.get(t)||[]).length;
  const max=t.length>=9?2:t.length>=4?1:0, isThai=/[\u0E00-\u0E7F]/.test(t);
  let best=max+1;const near=[];
  for(const w of index.vocab){
   if(w===t)continue;
   if(t.length>=(last?2:4)&&w.startsWith(t))add(w,.75*t.length/w.length+.15);
   else if((t.length>=5||isThai&&t.length>=2)&&w.includes(t))add(w,.35);
   else if(common<3&&max&&/^[a-z]/.test(t)){const d=distance(t,w,max);if(d<=max){near.push([w,d]);if(d<best)best=d;}}
  }
  let corrected=null;
  if(near.length){
   const top=near.filter(x=>x[1]===best).sort((a,b)=>(b[0][0]===t[0])-(a[0][0]===t[0])||index.post.get(b[0]).length-index.post.get(a[0]).length);
   if(!common&&![...found.values()].some(k=>k>.5))corrected=top[0][0];
   for(const [w,d] of near)add(w,(d===1?.5:.3)*(w[0]===t[0]?1:.6)*(w===corrected?1.6:1));
  }
  return {found,corrected,rare:Math.log(1+n/(1+common))};
 }
 function search(index,query,limit=200){
  let q=raw(query);const useful=q.filter(w=>!SMALL.has(w.toLowerCase()));if(useful.length)q=useful;
  const result={terms:q,hits:[],corrections:[],partial:false,marks:[]};if(!q.length)return result;
  const folded=q.map(fold), marks=new Set();
  const groups=q.map((w,i)=>({...expand(index,w,i===q.length-1),need:1}));
  groups.forEach((g,i)=>{if(g.corrected)result.corrections.push([q[i],index.shown.get(g.corrected)]);});
  /* A short form (or its full form) counts as the same thing. */
  const alias=[];
  for(const [a,b] of SAME)for(const [from,to] of [[a,b],[b,a]]){const at=folded.join(" ").split(" ");
   for(let i=0;i+from.length<=at.length;i++)if(from.every((w,k)=>at[i+k]===w))alias.push({at:i,n:from.length,to});}
  const score=new Map(), matched=new Map(), n=index.docs.length;
  groups.forEach((g,i)=>{const best=new Map();
   for(const [w,k] of g.found){const p=index.post.get(w), idf=Math.log(1+(n-p.length+.5)/(p.length+.5));marks.add(w);
    for(const [id,tf] of p){const len=index.docs[id].length, v=k*idf*tf*2.4/(tf+1.4*(.3+.7*len/index.average));if(v>(best.get(id)||0))best.set(id,v);}}
   for(const [id,v] of best){score.set(id,(score.get(id)||0)+v);let m=matched.get(id);if(!m)matched.set(id,m=new Set());m.add(i);}});
  for(const x of alias){const lists=x.to.map(w=>new Map(index.post.get(w)||[]));if(lists.some(l=>!l.size))continue;
   x.to.forEach(w=>marks.add(w));
   for(const [id,tf] of lists[0]){if(!lists.every(l=>l.has(id))||x.to.length>1&&!index.docs[id].phrase.includes(" "+x.to.join(" ")+" "))continue;
    let m=matched.get(id);if(!m)matched.set(id,m=new Set());
    const fresh=!m.has(x.at);for(let k=0;k<x.n;k++)m.add(x.at+k);
    score.set(id,(score.get(id)||0)+(fresh?3:.8)*tf*2.4/(tf+2));}}
  const target=result.corrections.length?groups.map((g,i)=>g.corrected||folded[i]):folded, phrase=target.join(" ");
  let hits=[];
  for(const [id,s] of score){const doc=index.docs[id], m=matched.get(id).size;let v=s*Math.pow(m/q.length,2);
   const inTitle=target.filter(w=>doc.title.includes(w)).length/target.length;
   v*=1+inTitle*.8;if(doc.title.filter(w=>!/\d/.test(w)).join(" ")===phrase)v*=1.8;
   if(q.length>1&&doc.phrase.includes(" "+phrase+" "))v*=1.6;
   hits.push({d:doc.d,score:v,all:m===q.length});}
  const full=hits.filter(h=>h.all);
  if(full.length)hits=full;else result.partial=hits.length>0;
  hits.sort((a,b)=>b.score-a.score);
  /* Drop the long tail of faint matches. */
  const floor=hits.length?hits[0].score*.04:0;
  result.total=hits.length;result.hits=hits.filter(h=>h.score>=floor).slice(0,limit);result.marks=marks;
  return result;
 }
 /* The part of the text with the most matching words, split into [text, marked] pieces. */
 function snippet(text,marks,size=240){
  const spots=[];for(const m of text.matchAll(/[\p{L}\p{M}\p{N}]+/gu))if(marks.has(fold(m[0])))spots.push([m.index,m[0].length]);
  let start=0,best=0;
  for(let i=0;i<spots.length;i++){const seen=new Set();for(let j=i;j<spots.length&&spots[j][0]<spots[i][0]+size-40;j++)seen.add(fold(text.substr(...spots[j])));if(seen.size>best){best=seen.size;start=spots[i][0];}}
  start=Math.max(0,start-50);if(start)start=text.indexOf(" ",start)+1;
  let end=Math.min(text.length,start+size);if(end<text.length)end=Math.max(start+1,text.lastIndexOf(" ",end));
  const out=[];let at=start;if(start)out.push(["\u2026 ",false]);
  for(const [i,l] of spots){if(i<at||i+l>end)continue;if(i>at)out.push([text.slice(at,i),false]);out.push([text.substr(i,l),true]);at=i+l;}
  out.push([text.slice(at,end)+(end<text.length?" \u2026":""),false]);
  return out;
 }
 return {build,search,snippet,fold};
})();

(() => {
 if(typeof document==="undefined")return;
 const form=document.getElementById("search-form"); if(!form)return;
 const input=document.getElementById("search-query"), status=document.getElementById("search-status"), results=document.getElementById("search-results");
 const PAGE=25;let index=null, timer=0, current=null, shown=0;
 const make=(tag,cls,text)=>{const e=document.createElement(tag);if(cls)e.className=cls;if(text)e.textContent=text;return e;};
 fetch("search-index.json").then(r=>{if(!r.ok)throw Error("index unavailable");return r.json();}).then(data=>{
  index=BookSearch.build(data);status.textContent="Ready to search "+data.length+" sections.";
  const q=new URLSearchParams(location.search).get("q");if(q&&!input.value)input.value=q;
  if(input.value.trim())run();
 }).catch(()=>{status.textContent="The search index could not be loaded. Return to the contents page.";});
 function more(){
  const next=current.hits.slice(shown,shown+PAGE);shown+=next.length;
  for(const {d} of next){
   const li=make("li","search-result"), h=make("h2"), a=make("a",null,d.title), p=make("p","snippet");
   const pieces=BookSearch.snippet(d.text||"",current.marks), hl=[...new Set(pieces.filter(x=>x[1]).map(x=>x[0].toLowerCase()))].slice(0,6);
   const [page,hash]=d.url.split("#");a.href=page+(hash&&hl.length?"?hl="+encodeURIComponent(hl.join(" ")):"")+(hash?"#"+hash:"");
   for(const [t,on] of pieces)p.append(make(on?"mark":"span",null,t));
   h.append(a);li.append(h);const where=(d.headings||[]).join(" \u00BB ");if(where&&where!==d.title)li.append(make("p","where",where));li.append(p);results.append(li);}
  if(shown<current.hits.length){const li=make("li"), b=make("button","tool","Show more results");b.type="button";b.addEventListener("click",()=>{li.remove();more();});li.append(b);results.append(li);}
 }
 function run(){
  const q=input.value.trim();history.replaceState(null,"",q?"?q="+encodeURIComponent(q):location.pathname);results.replaceChildren();
  if(!index)return;
  current=BookSearch.search(index,q);shown=0;
  if(!current.terms.length){status.textContent="Type a topic, term or phrase.";return;}
  let text=current.hits.length+(current.hits.length===1?" result":" results")+" for \u201C"+q+"\u201D";
  if(!current.hits.length)text="No close match for \u201C"+q+"\u201D. Try a different spelling, a shorter phrase, or a broader topic.";
  else if(current.corrections.length)text="No exact match for \u201C"+q+"\u201D; showing results with the closest wording: "+current.corrections.map(c=>"\u201C"+c[1]+"\u201D").join(", ")+".";
  if(current.partial)text+=". No single section contains all those words, so these results match only part of your search.";
  status.textContent=text.replace(/([^.])$/,"$1.");
  more();
 }
 form.addEventListener("submit",e=>{e.preventDefault();clearTimeout(timer);run();});
 input.addEventListener("input",()=>{clearTimeout(timer);timer=setTimeout(run,180);});
})();
if(typeof module!=="undefined")module.exports=BookSearch;
