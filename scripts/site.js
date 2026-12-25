"use strict";
/* Menu drawer (two levels) and light/dark switch, shared by every page. */
(() => {
 const header=document.querySelector(".site-header"); if(!header)return;
 const make=(tag,cls,text)=>{const e=document.createElement(tag);if(cls)e.className=cls;if(text)e.textContent=text;return e;};
 const link=(text,href)=>{const a=make("a",null,text);a.href=href;return a;};
 const here=location.pathname.split("/").pop()||"index.html";
 const menu=make("button","menu-button","\u2630 Menu"), drawer=make("nav","drawer");
 menu.type="button";menu.setAttribute("aria-expanded","false");menu.setAttribute("aria-controls","book-drawer");
 drawer.id="book-drawer";drawer.hidden=true;drawer.setAttribute("aria-label","All chapters");
 const top=make("p","drawer-top");top.append(link("Home","index.html"),link("Search","search.html"),link("Chapter PDFs","downloads.html"));
 const list=make("ul");
 for(const c of window.BOOK_NAV||[]){
  const li=make("li"), page=c.u.split("#")[0];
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
 drawer.addEventListener("click",e=>{if(e.target.tagName==="A")toggle(false);});
 const theme=make("button","theme-button","\u25D0 Theme");theme.type="button";theme.setAttribute("aria-label","Switch between light and dark mode");
 theme.addEventListener("click",()=>{const r=document.documentElement;
  const dark=r.dataset.theme?r.dataset.theme==="dark":matchMedia("(prefers-color-scheme: dark)").matches;
  r.dataset.theme=dark?"light":"dark";try{localStorage.setItem("booknl-theme",r.dataset.theme);}catch(e){}});
 header.prepend(menu);header.append(theme);document.body.append(drawer);
})();
