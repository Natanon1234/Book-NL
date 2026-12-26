"use strict";
/* Shared Book NL navigation, theme and page-wayfinding behaviours.
   Resolve all site links from site.js itself so nested content URLs work. */
(() => {
 const script=document.currentScript;
 const siteBase=new URL("./",script&&script.src?script.src:location.href);
 const siteHref=href=>new URL(href,siteBase).href;
 const sitePath=href=>new URL(href,siteBase).pathname;
 const header=document.querySelector(".site-header"); if(!header)return;
 /* Apply the Thai fallback font and larger line box to real text blocks which
    contain Thai code points, without requiring authors to add HTML classes. */
 const thai = /[\u0E00-\u0E7F]/u;
 for (const node of document.querySelectorAll("p,li,td,th,dd,dt,blockquote,figcaption,caption,h1,h2,h3,h4,h5,h6,span")) {
  if (thai.test(node.textContent)) node.classList.add("thai-text");
 }
 const make=(tag,cls,text)=>{const e=document.createElement(tag);if(cls)e.className=cls;if(text)e.textContent=text;return e;};
 const link=(text,href)=>{const a=make("a",null,text);a.href=siteHref(href);return a;};
 const here=location.pathname;
 const menu=make("button","menu-button","\u2630 Menu"), drawer=make("nav","drawer");
 menu.type="button";menu.setAttribute("aria-expanded","false");menu.setAttribute("aria-controls","book-drawer");
 drawer.id="book-drawer";drawer.hidden=true;drawer.setAttribute("aria-label","All chapters");
 const top=make("p","drawer-top");top.append(link("Home","index.html"),link("Search","search.html"),link("Chapter PDFs","downloads.html"));
 const list=make("ul");
 for(const c of window.BOOK_NAV||[]){
  const li=make("li"), page=sitePath(c.u);
  if(c.s.length){const d=make("details"), s=make("summary");s.append(link(c.t,c.u));d.open=page===here;
   const inner=make("ul");for(const [t,u] of c.s){const x=make("li");x.append(link(t,u));inner.append(x);}d.append(s,inner);li.append(d);}
  else li.append(link(c.t,c.u));
  if(page===here)li.className="current";
  list.append(li);
 }
 drawer.append(top,list);
 const toggle=open=>{drawer.hidden=!open;menu.setAttribute("aria-expanded",String(open));};
 menu.addEventListener("click",()=>toggle(drawer.hidden));
 document.addEventListener("keydown",e=>{if(e.key==="Escape"&&!drawer.hidden){toggle(false);menu.focus();}});
 drawer.addEventListener("click",e=>{if(e.target.closest("a"))toggle(false);});
 const root=document.documentElement;
 const stored=(key)=>{try{return localStorage.getItem(key);}catch(e){return null;}};
 const store=(key,value)=>{try{localStorage.setItem(key,value);}catch(e){}};
 const theme=make("button","theme-button");theme.type="button";
 const paint=mode=>{root.dataset.theme=mode;theme.textContent=mode==="dark"?"\u2600 Light":"\u263E Dark";theme.setAttribute("aria-label","Switch to "+(mode==="dark"?"light":"dark")+" mode");};
 paint(stored("booknl-theme")==="dark"?"dark":"light");
 theme.addEventListener("click",()=>{const mode=root.dataset.theme==="dark"?"light":"dark";store("booknl-theme",mode);paint(mode);});
 /* Keep the choice when returning with the Back button or using another tab. */
 addEventListener("pageshow",()=>paint(stored("booknl-theme")==="dark"?"dark":"light"));
 addEventListener("storage",e=>{if(e.key==="booknl-theme")paint(e.newValue==="dark"?"dark":"light");});
 if(document.querySelector(".page-toc")){
  const toggleToc=make("button","toc-button");toggleToc.type="button";
  const show=hidden=>{if(hidden)root.dataset.toc="hidden";else delete root.dataset.toc;toggleToc.textContent=hidden?"Show contents":"Hide contents";toggleToc.setAttribute("aria-pressed",String(hidden));};
  show(stored("booknl-toc")==="hidden");
  toggleToc.addEventListener("click",()=>{const hidden=root.dataset.toc!=="hidden";store("booknl-toc",hidden?"hidden":"shown");show(hidden);});
  header.append(toggleToc);
 }
 header.prepend(menu);header.append(theme);document.body.append(drawer);
})();

/* Wayfinding: breadcrumb, menu filter, current section, back to top, arrow keys. */
(() => {
 const script=document.currentScript;
 const siteBase=new URL("./",script&&script.src?script.src:location.href);
 const siteHref=href=>new URL(href,siteBase).href;
 const sitePath=href=>new URL(href,siteBase).pathname;
 const header=document.querySelector(".site-header"), drawer=document.getElementById("book-drawer"); if(!header||!drawer)return;
 const make=(tag,cls,text)=>{const e=document.createElement(tag);if(cls)e.className=cls;if(text)e.textContent=text;return e;};
 const here=location.pathname;
 const height=()=>document.documentElement.style.setProperty("--header-h",header.offsetHeight+"px");
 height();addEventListener("resize",height);

 /* Breadcrumb: Home > chapter > section being read. */
 const chapter=(window.BOOK_NAV||[]).find(c=>sitePath(c.u)===here);
 let section=null;
 if(!document.body.classList.contains("home")){
  const crumbs=make("nav","crumbs");crumbs.setAttribute("aria-label","Breadcrumb");
  const home=make("a",null,"Home");home.href=(document.querySelector(".site-brand")?.getAttribute("href"))||"index.html";
  crumbs.append(home);
  if(chapter){const top=make("a",null,chapter.t);top.href=chapter.u;section=make("span","crumb-section");crumbs.append(make("span",null," \u203a "),top,section);}
  else crumbs.append(make("span",null," \u203a "+document.title.split(" \u2014 ")[0]));
  const menu=header.querySelector(".menu-button");menu.after(crumbs);height();
 }

 /* Type to filter the menu: chapters and sections. */
 const filter=make("input","drawer-filter");filter.type="search";filter.placeholder="Filter chapters and sections";
 filter.setAttribute("aria-label",filter.placeholder);
 const list=drawer.querySelector("ul"), empty=make("p","drawer-empty","Nothing matches.");empty.hidden=true;
 drawer.insertBefore(filter,list);drawer.append(empty);
 filter.addEventListener("input",()=>{const q=filter.value.trim().toLowerCase();let any=false;
  for(const li of list.children){const d=li.querySelector("details"), own=(d?d.querySelector("summary"):li).textContent.toLowerCase().includes(q);
   let inside=false;for(const x of li.querySelectorAll("li")){const m=!q||own||x.textContent.toLowerCase().includes(q);x.hidden=!m;if(m&&q&&!own)inside=true;}
   li.hidden=!!q&&!own&&!inside;if(!li.hidden)any=true;
   if(d)d.open=q?inside:li.classList.contains("current");}
  empty.hidden=any;});

 /* Mark the section being read, in the page contents and the breadcrumb. */
 const marks=[...document.querySelectorAll(".page-toc a[href^='#']")].map(a=>{
  const t=a.getAttribute("href").length>1&&document.getElementById(decodeURIComponent(a.getAttribute("href").slice(1)));
  return t?{a,t}:null;}).filter(Boolean);
 const up=make("button","to-top","\u2191 Top");up.type="button";up.hidden=true;
 up.addEventListener("click",()=>scrollTo({top:0}));document.body.append(up);
 let waiting=false;
 const update=()=>{waiting=false;up.hidden=scrollY<600;
  let now=null;for(const m of marks){if(m.t.getBoundingClientRect().top<=header.offsetHeight+40)now=m;else break;}
  for(const m of marks){if(m===now)m.a.setAttribute("aria-current","location");else m.a.removeAttribute("aria-current");}
  if(section)section.textContent=now&&!now.a.closest("li.lvl-chapter")?" \u203a "+now.a.textContent:"";};
 addEventListener("scroll",()=>{if(!waiting){waiting=true;requestAnimationFrame(update);}},{passive:true});update();

 /* Keys: m menu, / search, left and right arrows for previous and next chapter. */
 document.addEventListener("keydown",e=>{
  if(e.ctrlKey||e.metaKey||e.altKey||e.shiftKey&&e.key!=="/"||/^(INPUT|TEXTAREA|SELECT)$/.test(e.target.tagName))return;
  const go=rel=>{const a=document.querySelector(".pager a[rel="+rel+"]");if(a)location.href=a.getAttribute("href");};
  if(e.key==="ArrowLeft"&&scrollX===0&&!e.target.closest(".table-scroll,pre,mjx-container"))go("prev");
  else if(e.key==="ArrowRight"&&scrollX===0&&!e.target.closest(".table-scroll,pre,mjx-container"))go("next");
  else if(e.key==="m"){header.querySelector(".menu-button").click();if(!drawer.hidden)filter.focus();}
  else if(e.key==="/"){e.preventDefault();const s=document.querySelector("#search-query,.site-search input,.home-search input");
   if(s&&s.offsetParent)s.focus();else location.href=siteHref("search.html");}
 });
})();
