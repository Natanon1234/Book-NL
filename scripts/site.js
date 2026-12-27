"use strict";
/* Shared Book NL behaviours: menu, light/dark mode, contents column, location
   trail and keyboard shortcuts. inject_site_nav.py writes BOOK_NAV above this
   code and an inline script in each <head> that applies the saved choices
   before the page is drawn. Links are resolved from site.js itself, so pages in
   subfolders work too. */
(() => {
 const script=document.currentScript, root=document.documentElement;
 const base=new URL("./",script&&script.src?script.src:location.href);
 const href=h=>new URL(h,base).href, path=h=>new URL(h,base).pathname;
 const header=document.querySelector(".site-header"); if(!header)return;
 const $=(s,e=document)=>e.querySelector(s), $$=(s,e=document)=>[...e.querySelectorAll(s)];
 const make=(tag,cls,text)=>{const e=document.createElement(tag);if(cls)e.className=cls;if(text)e.textContent=text;return e;};
 const link=(text,to)=>{const a=make("a",null,text);a.href=href(to);return a;};
 const button=(cls,text,label)=>{const b=make("button","tool "+cls,text);b.type="button";if(label)b.setAttribute("aria-label",label);return b;};
 const save=(key,value)=>{try{localStorage.setItem(key,value);}catch(e){/* private mode: the choice lasts for this page */}};
 const byId=hash=>hash.length>1?document.getElementById(decodeURIComponent(hash.slice(1))):null;
 root.classList.add("has-script");

 /* Thai text gets its own font and more line space without markup by authors. */
 const thai=/[\u0E00-\u0E7F]/u;
 for(const e of $$("p,li,td,th,dd,dt,blockquote,figcaption,caption,h1,h2,h3,h4,h5,h6,span"))if(thai.test(e.textContent))e.classList.add("thai-text");

 /* The menu is built recursively from the current LaTeX table of contents.
    New chapters and heading levels therefore need no hand-maintained JS list. */
 const menu=button("menu-button","\u2630","Menu of all chapters"), drawer=make("nav","drawer");
 menu.title="Menu (m)";menu.setAttribute("aria-expanded","false");menu.setAttribute("aria-controls","book-drawer");
 drawer.id="book-drawer";drawer.hidden=true;drawer.setAttribute("aria-label","All chapters");
 const top=make("p","drawer-top");top.append(link("Home","index.html"),link("Search","search.html"),link("Whole book (PDF)","Book-NL.pdf"),link("Chapter PDFs","downloads.html"));
 const filter=make("input","drawer-filter");filter.type="search";filter.placeholder="Find a chapter or section";filter.setAttribute("aria-label",filter.placeholder);
 const list=make("ul"), empty=make("p","drawer-empty","No chapter or section has that name.");empty.hidden=true;

 function makeMenuItem(node){
  const children=(node.children||[]).map(makeMenuItem);
  const target=node.link===false?null:new URL(node.u,base);
  const samePage=!!target&&target.pathname===location.pathname;
  const current=samePage&&(
   target.hash===location.hash||
   (!location.hash&&(node.level==="part"||node.level==="chapter"))
  );
  const hasCurrent=current||children.some(child=>child.hasCurrent);
  const li=make("li"), a=node.link===false?make("span",null,node.t):link(node.t,node.u);
  let details=null;
  if(children.length){
   details=make("details");
   const summary=make("summary"), inner=make("ul");
   summary.append(a);
   for(const child of children)inner.append(child.element);
   details.open=hasCurrent||node.level==="part";
   details.append(summary,inner);
   li.append(details);
  }else li.append(a);
  if(hasCurrent)li.className="current";
  return {element:li,node,children,details,current,hasCurrent};
 }
 const menuItems=(window.BOOK_NAV||[]).map(makeMenuItem);
 for(const item of menuItems)list.append(item.element);
 const toggle=open=>{drawer.hidden=!open;menu.setAttribute("aria-expanded",String(open));if(open){const c=$(".current",drawer);if(c)c.scrollIntoView({block:"center"});}};
 menu.addEventListener("click",()=>toggle(drawer.hidden));
 drawer.addEventListener("click",e=>{if(e.target.closest("a"))toggle(false);});
 document.addEventListener("click",e=>{if(!drawer.hidden&&!drawer.contains(e.target)&&!menu.contains(e.target))toggle(false);});

 function filterMenuItem(item,q,forceShow=false){
  const own=item.node.t.toLowerCase().includes(q);
  const showChildren=forceShow||!q||own;
  let childMatch=false;
  for(const child of item.children){
   if(filterMenuItem(child,q,showChildren))childMatch=true;
  }
  const visible=!q||forceShow||own||childMatch;
  item.element.hidden=!visible;
  if(item.details)item.details.open=q?(!own&&childMatch):item.hasCurrent||item.node.level==="part";
  return visible;
 }
 filter.addEventListener("input",()=>{
  const q=filter.value.trim().toLowerCase();
  const any=menuItems.map(item=>filterMenuItem(item,q)).some(Boolean);
  empty.hidden=any;
 });
 drawer.append(top,filter,list,empty);
 /* Light and dark mode: follows the device until the reader chooses, then the
    choice is kept for every page and every open tab. */
 const system=matchMedia("(prefers-color-scheme: dark)"), theme=button("theme-button");
 const isDark=()=>root.dataset.theme?root.dataset.theme==="dark":system.matches;
 const showTheme=()=>{const d=isDark();theme.textContent=d?"\u2600 Light":"\u263E Dark";theme.setAttribute("aria-label","Switch to "+(d?"light":"dark")+" mode");};
 theme.addEventListener("click",()=>{root.dataset.theme=isDark()?"light":"dark";save("booknl-theme",root.dataset.theme);showTheme();});
 if(system.addEventListener)system.addEventListener("change",showTheme);

 /* Contents column: hide it to give the text the full width. */
 const contents=$(".page-toc"), column=contents?button("toc-button"):null;
 const showColumn=()=>{if(!column)return;const off=root.dataset.toc==="hidden";column.textContent=off?"\u00AB Contents":"Hide contents \u00BB";column.setAttribute("aria-expanded",String(!off));};
 if(column)column.addEventListener("click",()=>{
  /* Keep the reader's place while the text is laid out again. */
  const line=header.offsetHeight+10, at=$$("main h1,main h2,main h3,main h4,main p,main li,main table,main figure").find(e=>e.getBoundingClientRect().bottom>line);
  const before=at?at.getBoundingClientRect().top:0;
  root.dataset.toc=root.dataset.toc==="hidden"?"shown":"hidden";save("booknl-toc",root.dataset.toc);showColumn();
  if(at&&scrollY>0)scrollBy(0,at.getBoundingClientRect().top-before);update();});
 addEventListener("storage",e=>{
  if(e.key==="booknl-theme"&&e.newValue){root.dataset.theme=e.newValue;showTheme();}
  if(e.key==="booknl-toc"&&e.newValue){root.dataset.toc=e.newValue;showColumn();}});
 header.prepend(menu);header.append(theme);if(column)header.append(column);document.body.append(drawer);
 showTheme();showColumn();
 const height=()=>root.style.setProperty("--header-h",header.offsetHeight+"px");height();addEventListener("resize",height);

 /* Location trail: Book NL > appendix > chapter come with the page; the section
    and subsection being read are added here and follow the scrolling. */
 const crumbs=$(".crumbs ol"), chain=[];
 const marks=$$(".page-toc a[href^='#']").map(a=>({a,t:byId(a.getAttribute("href")),li:a.closest("li")})).filter(m=>m.t);
 const up=button("to-top","\u2191 Top","Back to the top");up.hidden=true;up.addEventListener("click",()=>scrollTo({top:0}));document.body.append(up);
 let last=null, waiting=false;
 function update(){
  waiting=false;up.hidden=scrollY<600;
  let now=null;const line=header.offsetHeight+40;for(const m of marks){if(m.t.getBoundingClientRect().top<=line)now=m;else break;}
  if(now===last)return;last=now;
  for(const m of marks)if(m===now)m.a.setAttribute("aria-current","location");else m.a.removeAttribute("aria-current");
  while(chain.length)chain.pop().remove();
  if(!now||!crumbs)return;
  const trail=[now], parentClass={
   "lvl-subparagraph":"lvl-paragraph",
   "lvl-paragraph":"lvl-subsubsection",
   "lvl-subsubsection":"lvl-subsection",
   "lvl-subsection":"lvl-section",
   "lvl-section":"lvl-chapter"
  };
  let parent=parentClass[now.li.className], before=marks.indexOf(now)-1;
  while(parent){
   while(before>=0&&marks[before].li.className!==parent)before--;
   if(before<0)break;
   const ancestor=marks[before];trail.unshift(ancestor);
   parent=parentClass[ancestor.li.className];before--;
  }
  for(const m of trail){if(m.li.className==="lvl-chapter")continue;
   const item=make("li",m===now?null:"short");
   const a=make("a",null,m===now?m.a.textContent:(m.a.querySelector(".sectionnumber")||m.a).textContent.trim());
   a.href=m.a.getAttribute("href");
   if(m===now)a.setAttribute("aria-current","location");
   item.append(a);crumbs.append(item);chain.push(item);}
  /* Keep the marked line in view inside a long contents column. */
  const box=now.a.closest("details");
  if(box&&box.scrollHeight>box.clientHeight){const r=now.a.getBoundingClientRect(), b=box.getBoundingClientRect();
   if(r.top<b.top+40||r.bottom>b.bottom-40)box.scrollTop+=r.top-b.top-b.height/2;}
 }
 addEventListener("scroll",()=>{if(!waiting){waiting=true;requestAnimationFrame(update);}},{passive:true});update();

 /* Arriving from a search result: mark the words that matched in that section. */
 const wanted=new URLSearchParams(location.search).get("hl");
 if(wanted&&byId(location.hash)){
  const parts=wanted.split(" ").filter(w=>w.length>1).map(w=>w.replace(/[.*+?^${}()|[\]\\]/g,"\\$&"));
  if(parts.length){
   const word=new RegExp("("+parts.join("|")+")","giu"), start=byId(location.hash);
   const heads=$$("main h1[id],main h2[id],main h3[id],main h4[id]"), end=heads[heads.indexOf(start)+1];
   const walk=document.createTreeWalker($("main"),NodeFilter.SHOW_TEXT), nodes=[];let n;
   while((n=walk.nextNode())){
    if(end&&!(end.compareDocumentPosition(n)&Node.DOCUMENT_POSITION_PRECEDING))break;
    if(start.compareDocumentPosition(n)&(Node.DOCUMENT_POSITION_FOLLOWING|Node.DOCUMENT_POSITION_CONTAINED_BY)&&!/\\[([]/.test(n.data)&&!n.parentElement.closest("script,style,mjx-container"))nodes.push(n);}
   for(const t of nodes){const bits=t.data.split(word);if(bits.length<2)continue;
    const f=document.createDocumentFragment();bits.forEach((b,i)=>{if(b)f.append(i%2?make("mark",null,b):b);});t.replaceWith(f);}
  }
 }

 /* Keys: m menu, / search, c contents column, d dark mode, arrows change chapter. */
 document.addEventListener("keydown",e=>{
  if(e.key==="Escape"&&!drawer.hidden){toggle(false);menu.focus();return;}
  if(e.ctrlKey||e.metaKey||e.altKey||/^(INPUT|TEXTAREA|SELECT)$/.test(e.target.tagName))return;
  const go=rel=>{const a=$(".pager a[rel="+rel+"]");if(a&&scrollX===0&&!e.target.closest(".table-scroll,pre,mjx-container,table"))location.href=a.href;};
  if(e.key==="ArrowLeft")go("prev");else if(e.key==="ArrowRight")go("next");
  else if(e.key==="m"){toggle(drawer.hidden);if(!drawer.hidden)filter.focus();e.preventDefault();}
  else if(e.key==="c"&&column)column.click();
  else if(e.key==="d")theme.click();
  else if(e.key==="/"){e.preventDefault();const s=$$("#search-query,.site-search input,.home-search input").find(x=>x.offsetParent);if(s)s.focus();else location.href=href("search.html");}
 });
})();
