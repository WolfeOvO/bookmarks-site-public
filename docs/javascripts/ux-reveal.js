/* 储物间正文出现动画。只增强语义块；不替换主题组件。 */
(function () {
 'use strict';
 if (window.__uxMotion) return;
 var doc=document, media=matchMedia('(prefers-reduced-motion: reduce)');
 var root=null, observer=null, mutations=null, scans=new Map(), scanTimer=0, safetyTimer=0;
 var SELECTOR='h1,h2,h3,h4,h5,h6,p,ul>li,ol>li,summary,blockquote,figure,hr,pre,details,.admonition,.md-typeset__table,table>thead>tr,table>tbody>tr,.grid.cards>ul>li,.grid>.card,.catalog-entry,.proxy-card,.md-tags>.md-tag,img';
 function reduced(){
  var chosen=false;try {chosen=localStorage.getItem('ore-reduce-motion')==='1';}catch(_){}
  return media.matches||chosen;
 }
 function visible(el){
  if(el.hidden||el.closest('[hidden],[aria-hidden="true"],[popover]'))return false;
  var closed=el.closest('details:not([open])');
  if(closed&&el!==closed&&!(el.tagName==='SUMMARY'&&el.parentNode===closed))return false;
  return !!el.getClientRects().length&&getComputedStyle(el).visibility!=='hidden';
 }
 function semantic(el){
  if(el.closest('.md-nav,.md-footer,.dl-opts,dialog,.tabbed-labels'))return false;
  if(el.tagName==='IMG'&&el.closest('.md-button'))return false;
  if(el.tagName==='P'&&el.closest('li,summary'))return false;
  if(el.tagName==='P'&&!el.textContent.trim()&&!el.querySelector('img'))return false;
  return true;
 }
 function enter(el,index){
  if(!visible(el))return;
  el.style.setProperty('--ux-pop-delay',Math.min(index,7)*42+'ms');
  el.classList.add('ux-pop-in','ux-animating');
  if(observer)observer.unobserve(el);
 }
 function releaseVisible(){
  if(!root)return;
  var index=0;
  root.querySelectorAll('.ux-pop:not(.ux-pop-in)').forEach(function(el){
   var r=el.getBoundingClientRect();if(r.bottom>44&&r.top<innerHeight&&visible(el))enter(el,index++);
  });
 }
 function scheduleSafety(){clearTimeout(safetyTimer);safetyTimer=setTimeout(releaseVisible,1100);}
 function connectRoot(){
  var next=doc.querySelector('.md-content__inner');if(!next)return false;
  if(next===root&&observer)return true;
  if(observer)observer.disconnect();if(mutations)mutations.disconnect();root=next;
  observer=new IntersectionObserver(function(entries){
   var incoming=entries.filter(function(e){return e.isIntersecting&&!e.target.classList.contains('ux-pop-in');});
   incoming.sort(function(a,b){return a.target.compareDocumentPosition(b.target)&2?1:-1;});
   incoming.forEach(function(e,i){enter(e.target,i);});
  },{rootMargin:'0px 0px 24px 0px',threshold:0});
  mutations=new MutationObserver(function(records){records.forEach(function(rec){
   if(rec.type==='attributes')queue(rec.target,false);
   else rec.addedNodes.forEach(function(el){if(el.nodeType===1)queue(el,false);});
  });});
  mutations.observe(root,{childList:true,subtree:true,attributes:true,attributeFilter:['open','hidden']});return true;
 }
 function scan(scope,replay){
  if(reduced()||!('IntersectionObserver'in window)||!connectRoot())return;
  scope=scope&&root.contains(scope)?scope:root;
  var elements=[];if(scope.matches&&scope.matches(SELECTOR))elements.push(scope);
  scope.querySelectorAll(SELECTOR).forEach(function(el){elements.push(el);});
  // Complete layout reads before writing any class, including replays.
  elements=elements.filter(function(el){return semantic(el)&&visible(el);});
  elements.forEach(function(el){
   if(replay)el.classList.remove('ux-pop-in','ux-animating');
   if(el.classList.contains('ux-pop-in'))return;
   el.classList.add('ux-pop');observer.observe(el);
  });scheduleSafety();
 }
 function queue(scope,replay){
  if(reduced())return;
  scans.set(scope||doc,!!replay||scans.get(scope||doc)===true);if(scanTimer)return;
  scanTimer=setTimeout(function(){scanTimer=0;var work=Array.from(scans.entries());scans.clear();
   work.forEach(function(e){scan(e[0]===doc?null:e[0],e[1]);});},45);
 }
 function preference(){
  doc.body.classList.toggle('ux-motion-disabled',reduced());
  if(reduced()){
   if(observer)observer.disconnect();
   doc.querySelectorAll('.ux-pop').forEach(function(el){el.classList.add('ux-pop-in');el.classList.remove('ux-animating');});
  }else queue(null,false);
 }
 function init(){
  preference();scan();
  window.addEventListener('scroll',scheduleSafety,{passive:true});
  window.addEventListener('resize',function(){queue(null,false);},{passive:true});
  doc.addEventListener('animationend',function(e){if(e.animationName==='uxSemanticPop'||e.animationName==='uxTableFade')e.target.classList.remove('ux-animating');},true);
  doc.addEventListener('toggle',function(e){if(e.target.tagName==='DETAILS'&&e.target.open)queue(e.target,true);},true);
  doc.addEventListener('change',function(e){if(!e.target.matches('.tabbed-set > input'))return;
   setTimeout(function(){var content=e.target.parentElement.querySelector(':scope > .tabbed-content');if(content)queue(content,true);},35);},true);
  if(media.addEventListener)media.addEventListener('change',preference);
  if(window.document$&&typeof window.document$.subscribe==='function')window.document$.subscribe(function(){queue(null,false);});
  setTimeout(function(){queue(null,false);},1400);
  window.__uxMotion={version:4,scan:function(){queue(null,false);}};
 }
 if(doc.readyState==='loading')doc.addEventListener('DOMContentLoaded',init,{once:true});else init();
})();
