"use strict";
(() => {
 const form=document.getElementById("search-form"); if(!form)return;
 const input=document.getElementById("search-query"), status=document.getElementById("search-status"), results=document.getElementById("search-results");
 let docs=[];
 const norm=s=>String(s).toLocaleLowerCase().normalize("NFKC");
 fetch("search-index.json").then(r=>{if(!r.ok)throw Error("index unavailable");return r.json();}).then(data=>{
  docs=data;status.textContent="Ready to search "+docs.length+" sections.";
  const q=new URLSearchParams(location.search).get("q");if(q){input.value=q;run(q);}
 }).catch(()=>{status.textContent="The search index could not be loaded. Return to the contents page.";});
 function run(q){
  const terms=norm(q).split(/\s+/).filter(Boolean);results.replaceChildren();
  if(!terms.length){status.textContent="Enter one or more search terms.";return;}
  const ranked=docs.map(d=>{const title=norm(d.title),heads=norm((d.headings||[]).join(" ")),body=norm(d.text);let score=0;
   for(const t of terms){const s0=score;if(title.includes(t))score+=12;if(heads.includes(t))score+=3;let i=0,n=0;while((i=body.indexOf(t,i))!==-1&&n<30){score++;n++;i+=t.length;}if(score===s0)return {d,score:0};}
   return {d,score};
  }).filter(x=>x.score>0).sort((a,b)=>b.score-a.score).slice(0,40);
  status.textContent=ranked.length+" result(s) for “"+q+"”.";
  for(const item of ranked){const li=document.createElement("li");li.className="search-result";const h=document.createElement("h2"),a=document.createElement("a");a.href=item.d.url;a.textContent=item.d.title;h.append(a);const w=document.createElement("p");w.className="where";w.textContent=(item.d.headings||[]).join(" ");const p=document.createElement("p");const pos=Math.max(0,norm(item.d.text).indexOf(terms[0]));p.textContent=item.d.text.slice(Math.max(0,pos-100),pos+220).replace(/\s+/g," ")+"…";li.append(h,w,p);results.append(li);}
  if(!ranked.length)status.textContent+=" Try broader terms.";
 }
 form.addEventListener("submit",e=>{e.preventDefault();const q=input.value.trim();history.replaceState(null,"",q?"?q="+encodeURIComponent(q):location.pathname);run(q);});
})();