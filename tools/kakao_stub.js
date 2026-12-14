(() => {
function LatLng(a,b){this.a=a;this.b=b} LatLng.prototype.getLat=function(){return this.a}; LatLng.prototype.getLng=function(){return this.b};
function B(){this.p=[]} B.prototype.extend=function(x){this.p.push(x)};
const mpp=(l)=>0.25*Math.pow(2,l-1), kpx=(l)=>111000/mpp(l);
function M(el,o){this.el=el;this.c=o.center;this.lv=o.level||5;this.ovs=[];this.lines=[];
 el.style.background='repeating-linear-gradient(0deg,transparent 0 47px,rgba(120,140,120,.18) 47px 48px),repeating-linear-gradient(90deg,transparent 0 47px,rgba(120,140,120,.18) 47px 48px),#E9EFE6';
 this.svg=document.createElementNS('http://www.w3.org/2000/svg','svg');this.svg.setAttribute('style','position:absolute;inset:0;width:100%;height:100%;pointer-events:none;z-index:2');el.append(this.svg);window.__map=this}
M.prototype.px=function(p){const w=this.el.clientWidth,h=this.el.clientHeight,k=kpx(this.lv);return [w/2+(p.b-this.c.b)*k*Math.cos(this.c.a*Math.PI/180), h/2-(p.a-this.c.a)*k]};
M.prototype.draw=function(){this.ovs.forEach(o=>o.place());this.lines.forEach(l=>l.draw());(this.polys||[]).forEach(g=>g.draw())};
M.prototype.setCenter=function(c){this.c=c;this.draw()};M.prototype.panTo=function(c){this.c=c;this.draw()};
M.prototype.setLevel=function(l){this.lv=l;this.draw()};M.prototype.getLevel=function(){return this.lv};
M.prototype.relayout=function(){this.draw()};M.prototype.addControl=function(){};
M.prototype.setBounds=function(b,pt=0,pr=0,pb=0,pl=0){if(!b.p.length)return;const la=b.p.map(p=>p.a),ln=b.p.map(p=>p.b);
 const bc=new LatLng((Math.min(...la)+Math.max(...la))/2,(Math.min(...ln)+Math.max(...ln))/2);
 const w=this.el.clientWidth-pl-pr,h=this.el.clientHeight-pt-pb,cs=Math.cos(bc.a*Math.PI/180);let l=1;
 for(;l<14;l++){const k=kpx(l);if((Math.max(...ln)-Math.min(...ln))*k*cs<=w&&(Math.max(...la)-Math.min(...la))*k<=h)break;}
 const k=kpx(l),dx=(pl-pr)/2,dy=(pt-pb)/2;this.c=new LatLng(bc.a+dy/k,bc.b-dx/(k*cs));
 this.lv=l;this.draw()};
function O(o){Object.assign(this,o)}
O.prototype.setMap=function(m){if(m){this.m=m;this.content.style.position='absolute';this.content.style.zIndex=String(10+(this.zIndex||0));m.el.append(this.content);m.ovs.push(this);this.place()}else{this.content.remove();if(this.m)this.m.ovs=this.m.ovs.filter(x=>x!==this);this.m=null}};
O.prototype.place=function(){if(!this.m)return;const [x,y]=this.m.px(this.position);this.content.style.left=x+'px';this.content.style.top=y+'px';this.content.style.transform=`translate(${-100*(this.xAnchor??.5)}%,${-100*(this.yAnchor??1)}%)`};
O.prototype.setPosition=function(p){this.position=p;this.place()};
function PL(o){this.o=o;this.el=document.createElementNS('http://www.w3.org/2000/svg','polyline');this.el.setAttribute('fill','none');
 this.el.setAttribute('stroke',o.strokeColor||'#f00');this.el.setAttribute('stroke-width',o.strokeWeight||3);
 if(o.map)this.setMap(o.map)}
PL.prototype.setMap=function(m){if(m){this.m=m;m.svg.append(this.el);m.lines.push(this);this.draw()}else{this.el.remove();if(this.m)this.m.lines=this.m.lines.filter(x=>x!==this);this.m=null}};
PL.prototype.setPath=function(p){this.o.path=p;this.draw()};
PL.prototype.draw=function(){if(!this.m)return;this.el.setAttribute('points',(this.o.path||[]).map(p=>this.m.px(p).join(',')).join(' '))};
function PG(o){this.o=Object.assign({},o);this.el=document.createElementNS('http://www.w3.org/2000/svg','polygon');this.sty();window.__polys=(window.__polys||0)+1;if(o.map)this.setMap(o.map)}
PG.prototype.sty=function(){const o=this.o;this.el.setAttribute('fill',o.fillColor||'#f00');this.el.setAttribute('fill-opacity',o.fillOpacity??.5);this.el.setAttribute('stroke',o.strokeColor||'#f00');this.el.setAttribute('stroke-width',o.strokeWeight||1);this.el.setAttribute('stroke-opacity',o.strokeOpacity??1);if(o.strokeStyle&&o.strokeStyle!=='solid')this.el.setAttribute('stroke-dasharray','4 3');this.el.dataset.z=o.zIndex||0};
PG.prototype.setOptions=function(x){Object.assign(this.o,x);this.sty()};
PG.prototype.setMap=function(m){if(m){this.m=m;const sib=[...m.svg.children].find(c=>c.tagName==='polyline');m.svg.insertBefore(this.el,sib||null);(m.polys=m.polys||[]).push(this);this.draw()}else{this.el.remove();if(this.m)this.m.polys=this.m.polys.filter(x=>x!==this);this.m=null;window.__polys--}};
PG.prototype.draw=function(){if(!this.m)return;this.el.setAttribute('points',(this.o.path||[]).map(p=>this.m.px(p).join(',')).join(' '))};
function GC(){} GC.prototype.coord2RegionCode=function(x,y,cb){setTimeout(()=>cb([{region_type:'H',region_3depth_name:'시험'+(Math.round(x*1000)%7+1)+'동'}],'OK'),20)};
const ALL=[{place_name:'우리아파트',road_address_name:'서울 (시험)',x:'127.0686',y:'37.6372'},{place_name:'회사건물 당산',road_address_name:'서울 (시험)',x:'126.8961',y:'37.5340'},{place_name:'식자재마트',road_address_name:'서울 (시험)',x:'126.8990',y:'37.5360'}];
function P(){} P.prototype.keywordSearch=function(q,cb,opt){let r=ALL.filter(p=>p.place_name.replace(/\s/g,'').includes(q.replace(/\s|아파트$/g,'').slice(-6)));setTimeout(()=>cb(r,r.length?'OK':'ZERO_RESULT'),20)};
window.kakao={maps:{load:cb=>setTimeout(cb,5),LatLng,LatLngBounds:B,Map:M,CustomOverlay:O,Polyline:PL,Polygon:PG,event:{addListener(){}},services:{Places:P,Geocoder:GC,Status:{OK:'OK'}}}};
})();
