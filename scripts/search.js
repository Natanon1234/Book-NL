"use strict";
/* Ranked, typo-tolerant full-text search over every section and curated index term. */
(() => {
 const form=document.getElementById("search-form"); if(!form)return;
 const input=document.getElementById("search-query"), status=document.getElementById("search-status"), results=document.getElementById("search-results");
 let docs=[], vocab=new Map();
 /* One spelling for both sides, so that "anemia" finds "anaemia". */
 const fold=s=>s.replace(/ae|oe/g,"e").replace(/our/g,"or").replace(/([a-z])is(e|ed|es|ing|ation)(?![a-z])/g,"$1iz$2").replace(/tre(?![a-z])/g,"ter").replace(/bre(?![a-z])/g,"ber");
 const norm=s=>fold(String(s).toLocaleLowerCase().normalize("NFKC"));
 const words=s=>norm(s).match(/[\p{L}\p{M}\p{N}]+/gu)||[];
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
 /* Words of the book that match a query word, with a weight for each. */
 function expand(t){
  const found=new Map(), max=t.length>=8?2:t.length>=4?1:0;
  for(const w of vocab.keys()){
   if(w===t)found.set(w,1);
   else if(t.length>=3&&w.startsWith(t))found.set(w,.8);
   else if(t.length>=4&&w.includes(t))found.set(w,.5);
  }
  if(!found.size&&max)for(const w of vocab.keys()){const d=distance(t,w,max);if(d<=max)found.set(w,d===1?.4:.25);}
  return found;
 }
 fetch("search-index.json").then(r=>{if(!r.ok)throw Error("index unavailable");return r.json();}).then(data=>{
  docs=data.map(d=>{const counts=new Map();
   const add=(text,weight)=>{for(const w of words(text)){counts.set(w,(counts.get(w)||0)+weight);vocab.set(w,true);}};
   // Search the complete section body as well as headings and explicit index terms.
   // Stronger field weights keep exact key terms and headings above incidental prose.
   add(d.title,25);add((d.headings||[]).join(" "),6);add((d.terms||[]).join(" "),10);add(d.text||"",1);
   return {d,counts,phrase:norm([d.title,(d.headings||[]).join(" "),(d.terms||[]).join(" ")].join(" "))};});
  status.textContent="Ready to search "+docs.length+" sections.";
  const q=new URLSearchParams(location.search).get("q");if(q){input.value=q;run(q);}
 }).catch(()=>{status.textContent="The search index could not be loaded. Return to the contents page.";});
 /* Excerpt around the first matching word, with every match highlighted. */
 function mark(p,text,found){
  const set=new Set(found), parts=String(text).replace(/\s+/g," ").split(/([\p{L}\p{M}\p{N}]+)/u);
  const first=parts.findIndex((part,i)=>i%2&&set.has(norm(part)));
  const from=Math.max(0,first<0?0:first-30), shown=parts.slice(from,from+90);
  if(from)p.append("\u2026 ");
  shown.forEach((part,i)=>{if((from+i)%2&&set.has(norm(part))){const m=document.createElement("mark");m.textContent=part;p.append(m);}else if(part)p.append(part);});
  p.append("\u2026");
 }
 function run(q){
  const terms=words(q);results.replaceChildren();
  if(!terms.length){status.textContent="Enter one or more search terms.";return;}
  const sets=terms.map(expand), phrase=norm(q).trim();
  const ranked=[];
  for(const x of docs){let score=0, hit="", matched=0;
   for(const set of sets){let best=0;for(const [w,c] of x.counts){const k=set.get(w);if(k){const v=k*(Math.min(c,60));if(v>best){best=v;hit=hit||w;}}}
    if(best){matched++;score+=best;}}
   if(!matched||matched<Math.ceil(sets.length*.6))continue;
   score+=matched===sets.length?1000:0;
   if(terms.length>1&&x.phrase.includes(phrase))score+=40;
   ranked.push({d:x.d,score,words:sets.flatMap(set=>[...set.keys()])});}
  ranked.sort((a,b)=>b.score-a.score);
  const shown=ranked.slice(0,40);
  status.textContent=shown.length+" result(s) for “"+q+"”.";
  for(const item of shown){const li=document.createElement("li");li.className="search-result";const h=document.createElement("h2"),a=document.createElement("a");a.href=item.d.url;a.textContent=item.d.title;h.append(a);const w=document.createElement("p");w.className="where";w.textContent=(item.d.headings||[]).join(" ");const p=document.createElement("p");mark(p,item.d.text,item.words);li.append(h,w,p);results.append(li);}
  if(!shown.length)status.textContent+=" Try broader terms.";
 }
 /* Results update while typing. */
 let timer=null;
 input.addEventListener("input",()=>{if(timer)clearTimeout(timer);timer=setTimeout(()=>{if(docs.length&&input.value.trim().length>1)run(input.value.trim());},250);});
 form.addEventListener("submit",e=>{e.preventDefault();const q=input.value.trim();history.replaceState(null,"",q?"?q="+encodeURIComponent(q):location.pathname);run(q);});
})();
