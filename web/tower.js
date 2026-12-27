{
/* Хэмжээ бүгд метрээр. Өөрчлөхөд загвар өөрөө дахин бодогдоно. */
const B=/*DATA*/;
const $=s=>document.querySelector(s),T=THREE,mm=v=>v.toFixed(2).replace('.',','),n0=v=>Math.round(v).toLocaleString('en').replace(',',' ');
const calm=matchMedia('(prefers-reduced-motion:reduce)').matches;
const Y=i=>i===0?B.base:B.base+B.first+(i-1)*B.storey,H=i=>i===0?B.first:B.storey,TOP=Y(B.floors),PAR=B.cad&&B.floors<4?.6:1.2;
const CAD=B.cad||null,LV=i=>CAD.levels[CAD.seq[i]],GA=i=>CAD?LV(i).area:B.w*B.d,allArea=Array.from({length:B.floors},(_,i)=>GA(i)).reduce((a,b)=>a+b,0);
let level=-1,apt=-1,hot=null,night=false,dims=false,near=false,yardView=false,ready=false,R;
try{R=new T.WebGLRenderer({antialias:true,powerPreference:'high-performance'})}catch(e){}
const scene=new T.Scene(),cam=new T.PerspectiveCamera(34,1,.5,2500),floors=[],hit=[];
let ctl,dirty=2,tweens=[],flight=null;const need=(n=2)=>{dirty=Math.max(dirty,n)};
let seed=11;const rnd=()=>(seed=(seed*16807)%2147483647)/2147483647;

/* ---------- материал ---------- */
const PAL={plaster:[B.wall||0xe9e3d6,B.accent||0x9b8468],brick:[B.wall||0xa35f45,B.accent||0xd9d2c4],glass:[0xe9ebea,0x9a5b22]}[B.facade];
const std=(c,r=.7,m=0,o={})=>new T.MeshStandardMaterial({color:c,roughness:r,metalness:m,...o});
const M={glass:std(0x7fa3b5,.04,.85,{transparent:true,opacity:.74}),span:std(0x43606e,.1,.8),frame:std(0x2a3034,.4,.5),fin:std(0xe9ebea,.45,.25),wall:std(PAL[0],.92),acc:std(PAL[1],.85),bal:std(0xa9c4cd,.05,.4,{transparent:true,opacity:.38,side:T.DoubleSide}),win:std(0x4b626d,.05,.75),slab:std(0xdcdad4,.9),floor:std(0xd2cdc3,.75),
 conc:std(0xc2beb6,.9),core:std(0xa8a49c,.9),bronze:std(B.facade==='glass'?0x9a5b22:PAL[1],.5,.25),stone:std(0x6e6a64,.85),door:std(0x9cc0cf,.05,.5,{transparent:true,opacity:.45}),lift:std(0xb9bdbf,.3,.85),step:std(0x8f8b84,.85),
 pave:std(0xc9c5bd,.95),lawn:std(0x869a6c,1),road:std(0x55585b,.95),line:std(0xf2f2ee,.8),leaf:std(0x5f7d4e,1),leaf2:std(0x748f5c,1),bark:std(0x6b4f38,1),roof:std(0x8b8d8d,.95),ppl:std(0x3a4247,.9)};
if(B.facade==='brick')M.wall.onBeforeCompile=h=>{h.vertexShader=h.vertexShader.replace('#include <common>','#include <common>\nvarying vec3 wp;varying vec3 wn;').replace('#include <begin_vertex>','#include <begin_vertex>\nvec4 q4=vec4(position,1.);\n#ifdef USE_INSTANCING\nq4=instanceMatrix*q4;\n#endif\nwp=(modelMatrix*q4).xyz;wn=normal;');
 h.fragmentShader=h.fragmentShader.replace('#include <common>','#include <common>\nvarying vec3 wp;varying vec3 wn;').replace('#include <color_fragment>','#include <color_fragment>\nif(abs(wn.y)<.5){vec2 u=vec2(abs(wn.x)>.5?wp.z:wp.x,wp.y)/vec2(.26,.077);float rw=floor(u.y);u.x+=mod(rw,2.)*.5;vec2 f=fract(u),e=fwidth(u);float far=clamp(1.3-max(e.x,e.y)*1.6,0.,1.),m=max(1.-smoothstep(.0,.05+e.x,f.x),1.-smoothstep(.0,.13+e.y,f.y))*far,k=fract(sin(dot(floor(u),vec2(12.9,78.2)))*43758.5);diffuseColor.rgb*=mix(1.,.82+.36*k,far);diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.62,.58,.52),m*.75);}')};
const earth=new T.MeshBasicMaterial({color:0xa9b89a,toneMapped:false});
const lit=new T.MeshBasicMaterial({toneMapped:false}),lamp=new T.MeshBasicMaterial({color:0xfff0d2});
const cube=new T.BoxGeometry(1,1,1);
const box=(g,m,x,y,z,w,h,d,o={})=>{const b=new T.Mesh(cube,m);b.position.set(x,y+h/2,z);b.scale.set(w,h,d);b.castShadow=o.cast!==false;b.receiveShadow=o.recv!==false;g.add(b);return b};
/* олон ижил хайрцаг: [x,y(доод),z,w,h,d] */
function many(g,m,list,o={}){if(!list.length)return;const I=new T.InstancedMesh(o.geo||cube,m,list.length),q=new T.Object3D();list.forEach((l,i)=>{q.position.set(l[0],l[1]+(o.geo?0:l[4]/2),l[2]);q.scale.set(l[3],l[4],l[5]);q.rotation.y=l[6]||0;q.updateMatrix();I.setMatrixAt(i,q.matrix)});I.castShadow=o.cast!==false;I.receiveShadow=o.recv!==false;I.frustumCulled=false;g.add(I);return I}

/* ---------- төлөвлөлт ----------
   Дурын хэмжээст гурван бүдүүвч: өргөн барилгад орц бүрт 4 айл (wide), нарийнд 3 айл (slim), уртад дундаа коридортой (hall).
   Өрөө: [нэр, төрөл, [x0,z0,x1,z1]…], төрөл: w гэрэлтэй, t нойтон, h гэрэлгүй, s үйлчилгээ. Хана: [чиглэл, тогтмол тэнхлэг, эхлэл, төгсгөл, зузаан, [хаалганы төв, өргөн]…]
   Тавилга: [материал, x0,z0,x1,z1, өндөр, доод түвшин] */
const W2=B.w/2,D2=B.d/2,F=D2-.3,G=W2-.3,NS=B.ents,SW=B.w/NS,CUT=1.45,OFFICE=B.use==='office';
const KIND=OFFICE?(B.d>=16.5?'mid':'slim'):NS<=2&&SW>=18.5&&SW<=22.6&&B.d>=18.5&&B.d<=22.6?'wide':SW<=26&&B.d<=17.6?'slim':'hall';
const XS=Array.from({length:NS},(_,i)=>-W2+SW*(i+.5)),CW=KIND==='slim'&&SW<14.6?6.2:7;
const ku=(SW-7.3)/12.7,U=u=>u<=4.5?u*ku:u<=11.5?4.5*ku+u-4.5:4.5*ku+7+(u-11.5)*ku,ZC=KIND==='slim'?-F+(B.d<13.4?5.4:6.4):KIND==='hall'?-.9:3.2,ZM=ZC+(B.d<13.4&&KIND==='slim'?1.4:KIND==='hall'?1.8:1.7);
/* цөм: шат, лифт. s: толин дүр */
const C=CAD?[]:XS.map((x,i)=>{const s=i<NS/2?-1:1;return{x:KIND==='wide'?s*(U(8)+(NS===1?-SW/2:0)):x,s,z0:KIND==='slim'||KIND==='hall'?-F:-3.2,z1:ZC}});
const DOORS=CAD?CAD.doors.map(q=>q[0]):C.map(c=>c.x),sortR=(a,b,c,d)=>[Math.min(a,c),Math.min(b,d),Math.max(a,c),Math.max(b,d)];
const bed=(u0,z0,u1,z1,p)=>{const a=[['wood',u0,z0,u1,z1,.3],['cloth',u0+.04,z0+.04,u1-.04,z1-.04,.24,.3]],e=.42;
 if(p==='u0')a.push(['white',u0+.08,z0+.12,u0+e,z1-.12,.1,.54]);if(p==='u1')a.push(['white',u1-e,z0+.12,u1-.08,z1-.12,.1,.54]);if(p==='z0')a.push(['white',u0+.12,z0+.08,u1-.12,z0+e,.1,.54]);return a};
const sofa=(u0,z0,u1,z1,b)=>[['sofa',u0,z0,u1,z1,.42],b==='u0'?['sofa',u0,z0,u0+.25,z1,.8]:b==='u1'?['sofa',u1-.25,z0,u1,z1,.8]:b==='z1'?['sofa',u0,z1-.25,u1,z1,.8]:['sofa',u0,z0,u1,z0+.25,.8]];
const table=(u0,z0,u1,z1)=>{const c=(u0+u1)/2;return[['wood',u0,z0,u1,z1,.06,.7],['dark',c-.1,z0+.2,c+.1,z1-.2,.7],...[u0+.1,u1-.55].flatMap(u=>[['cloth',u,z0-.5,u+.45,z0-.08,.46],['cloth',u,z1+.08,u+.45,z1+.5,.46]])]};
const kit=(u0,z0,u1,z1)=>[['white',u0,z0,u1,z1,.86],['dark',u0-.01,z0-.01,u1+.01,z1+.01,.04,.86]];
/* (u,v) → барилгын координат: X, Z нь дан хувиргалт */
function placed(X,Z,a){const R=q=>sortR(X(q[0]),Z(q[1]),X(q[2]),Z(q[3]));
 return{rooms:a.rooms.map(r=>[r[0],r[1],...r.slice(2).map(R)]),
  walls:a.walls.map(([d,c,p,q,t,...dr])=>{const f=d==='u'?X:Z,g=d==='u'?Z:X,[lo,hi]=[f(p),f(q)].sort((m,n)=>m-n);return[d,g(c),lo,hi,t,...dr.map(([m,w])=>[f(m),w])]}),
  fur:a.fur.map(f=>{const q=R(f.slice(1,5));return[f[0],...q,f[5],f[6]]})}}
const W2T=[['z',.05,-9.7,9.7,.1],['u',4.9,0,14,.2,[6.2,.95],[12.9,.95]],['u',3.2,0,4.5,.2,[2.6,.95]],['z',2,3.2,4.9,.12,[4.05,.8]],['u',3.2,11.5,14,.2,[13.35,.95]],['z',14,1,4.9,.2],['u',1,14,19.7,.2],['z',9,4.9,9.7,.2],['z',7,-9.7,-3.2,.2],
 ['z',3.5,4.9,9.7,.12,[7.75,.85]],['z',5.4,4.9,7,.12,[6.35,.75]],['u',7,3.5,5.4,.12],
 ['z',12,4.9,9.7,.12,[6.2,.85]],['u',4.9,14,19.7,.12,[14.9,.75],[16.6,.85]],['z',15.9,1,4.9,.12,[1.85,.75]],['u',2.6,14,15.9,.12],
 ['z',14,-9.7,1,.12,[-4.4,1.6],[-1.2,.85]],['u',-3,14,19.7,.12],['z',12.8,-3.2,-.3,.12,[-1.3,.75]],['u',-.3,11.5,12.8,.12],['u',-2.5,11.5,12.8,.12],['u',-4.3,9.5,12.8,.12,[11.2,.75]],['z',12.8,-4.3,-3.2,.12],['u',-5.4,7,14,.12,[9.95,.85],[13,.85]],['z',10.5,-9.7,-5.4,.12],['z',9.5,-5.4,-3.2,.12,[-4.85,.75]],
 ['z',1.9,-3.2,3.2,.12,[-1.6,.75],[1.9,.75]],['u',.6,0,1.9,.12],['u',-4.6,0,3.3,.12,[1,.75],[2.65,.85]],['u',-3.2,0,1.9,.12],['z',3.3,-9.7,-4.6,.12]];
const WIDE=[
 {n:2,rooms:[['Зочны өрөө, гал тогоо','w',[3.5,7,9,9.7],[7,4.9,9,7]],['Унтлагын өрөө','w',[0,4.9,3.5,9.7]],['Угаалгын өрөө','t',[3.5,4.9,5.4,7]],['Үүдний хэсэг','h',[5.4,4.9,7,7]]]},
 {n:3,rooms:[['Зочны өрөө, гал тогоо','w',[14,4.9,19.7,9.7],[12,7,14,9.7]],['Том унтлагын өрөө','w',[15.9,1,19.7,4.9]],['Унтлагын өрөө','w',[9,4.9,12,9.7]],['Угаалгын өрөө','t',[14,2.6,15.9,4.9]],['Хувцасны өрөө','h',[14,1,15.9,2.6]],['Үүдний хэсэг','h',[12,4.9,14,7]]]},
 {n:4,rooms:[['Зочны өрөө, гал тогоо','w',[14,-9.7,19.7,-3]],['Том унтлагын өрөө','w',[14,-3,19.7,1]],['Унтлагын өрөө 1','w',[10.5,-9.7,14,-5.4]],['Унтлагын өрөө 2','w',[7,-9.7,10.5,-5.4]],['Угаалгын өрөө','t',[7,-5.4,9.5,-3.2]],['Ариун цэврийн өрөө','t',[11.5,-2.5,12.8,-.3]],['Хувцасны өрөө','h',[9.5,-4.3,12.8,-3.2]],['Үүд, коридор','h',[11.5,-.3,14,3.2],[12.8,-5.4,14,-.3],[9.5,-5.4,12.8,-4.3]]]},
 {n:2,rooms:[['Зочны өрөө, гал тогоо','w',[3.3,-9.7,7,-3.2]],['Унтлагын өрөө','w',[0,-9.7,3.3,-4.6]],['Угаалгын өрөө','t',[0,-3.2,1.9,.6]],['Агуулах','h',[0,.6,1.9,3.2]],['Хувцасны өрөө','h',[0,-4.6,1.9,-3.2]],['Үүдний хэсэг','h',[1.9,-3.2,4.5,3.2],[1.9,-4.6,3.3,-3.2]]]}];
const WFUR=[bed(.9,5.05,2.5,7.05,'z0'),[['wood',.15,7.6,.7,9.4,1.4]],[['white',3.62,5.05,5.3,5.75,.55],['white',3.62,6.2,4.2,6.6,.42],['white',4.5,6.55,5.1,6.92,.8]],kit(8.3,5.1,8.88,9.1),sofa(4.5,8.75,6.5,9.55,'z1'),table(6.4,7.55,7.5,8.2),
 bed(9.12,7.2,11.12,8.8,'u0'),[['wood',9.12,5.05,9.7,6.8,1.4]],kit(17.5,5,19.5,5.6),table(16.6,7.3,18.2,8.2),sofa(12.1,7.6,13,9.4,'u0'),[['wood',13.6,8,14.3,9,.38]],bed(17.4,1.12,19,3.12,'z0'),[['white',14.12,2.72,14.82,4.35,.55],['white',15.3,3.5,15.8,4,.42],['white',15.3,2.7,15.8,3.2,.8],['wood',14.1,1.1,14.6,2.5,1.4]],
 kit(14.1,-9.4,14.7,-6),table(16.3,-9,18.1,-8.1),sofa(15.8,-3.95,18.3,-3.07,'z1'),[['wood',16.4,-5.2,17.7,-4.6,.38]],bed(17.3,-1.9,19.3,-.2,'u1'),[['wood',14.6,.3,16.9,.88,1.4]],bed(11.9,-8.6,13.9,-7,'u1'),[['wood',10.6,-9.3,11.15,-7.2,1.4]],bed(7.12,-8.6,9.12,-7,'u0'),[['wood',9.85,-9.3,10.42,-7.2,1.4]],
 [['white',7.12,-5.25,7.82,-3.6,.55],['white',8.1,-3.8,8.5,-3.32,.42],['white',8.8,-3.75,9.35,-3.32,.8],['white',11.65,-2.3,12.1,-1.7,.42],['white',11.62,-.8,12.1,-.42,.8],['wood',9.6,-3.75,12.6,-3.32,1.4]],
 bed(.12,-8.4,2.12,-6.8,'u0'),[['wood',.12,-4.5,.6,-3.3,1.4],['white',.12,-3.05,.82,-1.4,.55],['white',.12,-.7,.6,-.3,.42],['white',.12,.05,.7,.5,.8]],kit(6.3,-9,6.88,-4.4),sofa(3.42,-8.9,4.3,-7,'u0'),table(4.3,-5.6,5.4,-4.9)].flat();
/* Нэг талдаа цонхтой айл: u хөндлөн 0…b, v цонхноос коридор хүртэл 0…e */
function bay(b,e){
 const wv=Math.min(2.6,Math.max(2,e*.36)),f=e-wv,nb=b<5.2?0:b<9.3?1:2,lw=nb?Math.max(3,b*(nb===1?.54:.4)):b,bw=nb?(b-lw)/nb:0,hall=Math.min(b,Math.max(3.8,b-lw+1.5)),end=b-hall<1.3?b:hall,rooms=[],walls=[],fur=[],L0=b-lw;
 rooms.push(['Зочны өрөө, гал тогоо','w',[L0,0,b,f],...(end<b?[[end,f,b,e]]:[])]);
 for(let i=0;i<nb;i++){const a=i*bw,z=a+bw;rooms.push([nb>1?'Унтлагын өрөө '+(i+1):'Унтлагын өрөө','w',[a,0,z,f]]);walls.push(['z',z,0,f,.12]);const m=Math.min(f/2,1.9);fur.push(...bed(a+.1,m-.75,a+2.1,m+.75,'u0'),['wood',a+.1,f-.68,a+Math.min(1.7,bw-1.2),f-.08,1.4])}
 rooms.push(['Угаалгын өрөө','t',[0,f,1.9,e]],['Үүдний хэсэг','h',[1.9,f,end,e]]);
 walls.push(['z',1.9,f,e,.12,[e-.65,.75]],['u',f,0,end,.12,...Array.from({length:nb},(_,i)=>[(i+1)*bw-.55,.8]).filter(q=>q[0]>2.35),[Math.max(L0+.75,nb?0:2.7),1.1]]);if(end<b)walls.push(['z',end,f,e,.12]);
 fur.push(['white',.1,f+.1,.8,Math.min(e-.1,f+1.75),.55],['white',1.3,f+.12,1.75,f+.6,.42],['white',.1,e-.55,.7,e-.12,.8]);
 const k0=end<b?f:Math.max(f-2.7,.8),k1=end<b?e-.1:f-.1;fur.push(...kit(b-.68,k0,b-.08,k1));const s0=Math.min(.7,f-2.4);if(lw>2.9)fur.push(...sofa(L0+.12,s0,L0+1,s0+1.9,'u0'),['wood',L0+1.4,s0+.45,L0+1.95,s0+1.45,.38]);if(f>4.2)fur.push(...table(L0+1.5,f-1.65,Math.min(L0+2.7,b-1.3),f-.95));
 return{n:nb+1,rooms,walls,fur}}
/* Хоёр талдаа цонхтой айл: u цөмөөс гадагш 0…a, z арын хананаас урд хана хүртэл */
function deep(a){
 const zb=-F+Math.min(4.2,(ZC+F)*.66),two=a>=5.8,k=two?2:1,bw=a/k,three=a>=6.4,lw=three?a*.56:a,rooms=[],walls=[],fur=[],pe=two?a:Math.min(a,1.5),wet=zb+(two?1.15:0);
 rooms.push(['Зочны өрөө, гал тогоо','w',[0,ZM,lw,F]]);if(three)rooms.push(['Том унтлагын өрөө','w',[lw,ZM,a,F]]);
 for(let i=0;i<k;i++){rooms.push([two?'Унтлагын өрөө '+(i+1):'Унтлагын өрөө','w',[i*bw,-F,(i+1)*bw,zb]]);if(i)walls.push(['z',bw,-F,zb,.12]);const q=i*bw;fur.push(...bed(q+.12,-F+.9,q+2.12,-F+2.4,'u0'),['wood',q+bw-2.6>q+.1?q+bw-1.8:q+1.3,-F+.12,q+bw-.1,-F+.7,1.4])}
 const x2=a-3.7>1.2?3.7:a;rooms.push(['Угаалгын өрөө','t',[1.5,wet,x2,ZM]]);if(x2<a)rooms.push([three?'Ариун цэвэр, угаалга':'Хувцасны өрөө',three?'t':'h',[x2,wet,a,ZM]]);
 rooms.push(['Үүд, коридор','h',[0,zb,1.5,ZM],...(two?[[1.5,zb,pe,wet]]:[])]);
 walls.push(['u',zb,0,a,.12,[.8,.85],...(two?[[bw+.6,.85]]:[])],['z',1.5,wet,ZM,.12,[(wet+ZM)/2,.75]],['u',ZM,0,a,.12,[.78,1.1]]);if(two)walls.push(['u',wet,1.5,a,.12,...(x2<a?[[x2+.6,.75]]:[])]);if(x2<a)walls.push(['z',x2,wet,ZM,.12]);if(three)walls.push(['z',lw,ZM,F,.12,[ZM+.65,.85]]);
 fur.push(['white',x2-.85,wet+.12,x2-.1,Math.min(ZM-.1,wet+1.75),.55],['white',1.75,ZM-.6,2.15,ZM-.12,.42],['white',2.4,ZM-.55,2.95,ZM-.1,.8]);if(x2<a)fur.push(['white',a-.75,wet+.15,a-.15,wet+.75,.85]);
 fur.push(...kit(1.6,ZM+.1,Math.min(lw-.2,3.9),ZM+.7),...sofa(.12,F-2.5,1,F-.6,'u0'),['wood',1.5,F-2.1,2.1,F-1,.38]);if(F-ZM>4.2&&lw>3.4)fur.push(...table(1.7,ZM+1.75,2.9,ZM+2.45));if(three)fur.push(...bed(a-2.12,F-2.6,a-.12,F-1,'u1'),['wood',lw+1.3,ZM+.1,a-.1,ZM+.7,1.4]);
 return{n:1+k+(three?1:0),rooms,walls,fur}}
const entOf=x=>XS.reduce((b,v,i)=>Math.abs(v-x)<Math.abs(XS[b]-x)-.01?i:b,0);
function flats(ground){                                      // нэг давхрын айлууд; ground: урд голд үүдний танхим
 const apts=[],walls=[],fur=[],lobby=[],add=(a,X,Z,ent)=>{const p=placed(X,Z,a);apts.push({n:a.n,ent,rooms:p.rooms});walls.push(...p.walls);fur.push(...p.fur)};
 if(KIND==='wide')C.forEach((c,i)=>{const X=u=>c.s*(U(u)-(NS===1?SW/2:0)),kf=(F-4.9)/4.8,kb=(F-3.2)/6.5,Z=z=>z>4.9?4.9+(z-4.9)*kf:z<-3.2?-3.2+(z+3.2)*kb:z;WIDE.forEach((a,j)=>add({n:a.n,rooms:a.rooms,walls:j?[]:W2T,fur:j?[]:WFUR},X,Z,i))});
 else if(KIND==='slim')C.forEach((c,i)=>{const xa=-W2+SW*i+(i?0:.3),xb=-W2+SW*(i+1)-(i===NS-1?.3:0),hw=CW/2,al=c.x-hw-xa,ar=xb-c.x-hw;
  add(deep(al),u=>c.x-hw-u,z=>z,i);if(!ground)add(bay(CW,F-ZM),u=>c.x-hw+u,v=>F-v,i);else lobby.push([c.x-hw,ZM,c.x+hw,F]);add(deep(ar),u=>c.x+hw+u,z=>z,i);
  for(const s of[-1,1])walls.push(['z',c.x+s*hw,ZC,F,.2,[(ZC+ZM)/2,.95]]);if(!ground)walls.push(['u',ZM,c.x-hw,c.x+hw,.2,[c.x-hw+2.75,.95]]);if(i)walls.push(['z',xa,-F,F,.2])});
 else{const row=(xa,xb,dir)=>{const len=xb-xa;if(len<3)return;const n=Math.max(1,Math.round(len/7.6)),e=F-.9,ends=[xa<-G+.1,xb>G-.1],wt=Array.from({length:n},(_,i)=>n>2&&(i===0&&ends[0]||i===n-1&&ends[1])?1.35:1),sum=wt.reduce((a,b)=>a+b);let x=xa;
   wt.forEach((w,i)=>{const b=len*w/sum,x0=x,fl=i%2===1;x+=b;const a=bay(b,e);add(a,fl?u=>x0+b-u:u=>x0+u,dir>0?v=>F-v:v=>-F+v,entOf(x0+b/2));const du=2.65;walls.push(['u',dir*.9,x0,x0+b,.2,[fl?x0+b-du:x0+du,.95]]);if(i||!ends[0])walls.push(['z',x0,dir>0?.9:-F,dir>0?F:-.9,.2]);if(i===n-1&&!ends[1])walls.push(['z',x,dir>0?.9:-F,dir>0?F:-.9,.2])})};
  let p=-G;for(const c of C){row(p,c.x-CW/2,-1);p=c.x+CW/2}row(p,G,-1);p=-G;if(ground){for(const c of C){row(p,c.x-2.6,1);lobby.push([c.x-2.6,.9,c.x+2.6,F]);p=c.x+2.6}}row(p,G,1)}
 return{apts,walls,fur,lobby}}
function shops(){                                            // 1-р давхар: үүдний танхим, хооронд нь үйлчилгээ
 const apts=[],walls=[],lobby=[],hw=CW/2;let p=-G;const cut=[...DOORS.slice().sort((a,b)=>a-b)];
 cut.forEach((x,i)=>lobby.push([x-2.3,ZC,x+2.3,F]));
 for(let i=0;i<=cut.length;i++){const l=i?cut[i-1]:null,r=i<cut.length?cut[i]:null,a0=l===null?-G:l+2.3,a1=r===null?G:r-2.3,b0=l===null?-G:l+hw,b1=r===null?G:r-hw,back=C[0].z0,rects=[[a0,ZC,a1,F],[b0,back,b1,ZC]];if(back>-F+.1)rects.push([l===null?-G:l,-F,r===null?G:r,back]);
  if(a1-a0<1.5)continue;apts.push({n:0,ent:entOf((a0+a1)/2),rooms:[['Үйлчилгээний талбай','s',...rects]]})}
 for(const x of cut){for(const s of[-1,1]){walls.push(['z',x+s*2.3,ZC,F,.2,[ZC+1.6,1.1]],['u',ZC,Math.min(x+s*2.3,x+s*hw),Math.max(x+s*2.3,x+s*hw),.2])}if(C[0].z0>-F+.1)walls.push(['z',x,-F,C[0].z0,.2])}
 return{apts,walls,fur:[],lobby}}
function offices(){                                          // задгай ажлын талбай, хурлын болон захирлын өрөө
 const apts=[],walls=[],fur=[];C.forEach((c,i)=>{const xa=-W2+SW*i+(i?0:.3),xb=-W2+SW*(i+1)-(i===NS-1?.3:0),hw=CW/2,s=i<NS/2?-1:1,X=u=>s<0?xb-u:xa+u,b=xb-xa,ca=s<0?xb-c.x-hw:c.x-hw-xa,cb=ca+CW,mr=Math.min(5,b-cb-.2),mz=Math.min(4.6,F-ZC-.4),wc=2.4;
  const open=[[0,ZC,b-mr,F]];if(b-cb>0)open.push([cb,c.z0===-F?-F+mz:c.z0,b,Math.min(ZC,F-mz)]);if(ca-wc>1)open.push([0,c.z0,ca-wc,ZC]);if(c.z0>-F+.5)open.push([0,-F,b-mr,c.z0]);
  const mb=c.z0===-F?-F+mz:-F+mz,a={n:0,rooms:[['Задгай ажлын талбай','w',...open],['Хурлын өрөө','w',[b-mr,F-mz,b,F]],['Захирлын өрөө','w',[b-mr,-F,b,mb]],['Ариун цэврийн өрөө','t',[ca-wc,c.z0,ca,c.z1]]],walls:[],fur:[]};
  if(ZC<F-mz-.05)a.rooms[0].push([b-mr,ZC,b,F-mz]);
  a.walls.push(['z',b-mr,F-mz,F,.1,[F-mz+.7,.95]],['u',F-mz,b-mr,b,.1],['z',b-mr,-F,mb,.1,[mb-.7,.95]],['u',mb,b-mr,b,.1],['z',ca-wc,c.z0,c.z1,.15],['u',c.z1,ca-wc,ca,.15,[ca-wc/2,.85]]);if(c.z0>-F+.5)a.walls.push(['u',c.z0,ca-wc,ca,.15]);if(i)walls.push(['z',xa,-F,F,.2]);
  const desk=(u0,u1,z0,z1)=>{const nx=Math.floor((u1-u0+.6)/3.4),nz=Math.floor((z1-z0+1)/3);for(let p=0;p<nx;p++)for(let q=0;q<nz;q++){const u=u0+p*3.4+.2,z=z0+q*3+.7;a.fur.push(['wood',u,z,u+2.8,z+1.4,.06,.68],['dark',u+.1,z+.66,u+2.7,z+.74,1.1]);for(const e of[.5,1.9])a.fur.push(['cloth',u+e,z-.6,u+e+.5,z-.12,.5],['cloth',u+e,z+1.52,u+e+.5,z+2,.5])}};
  desk(.8,b-mr-.6,ZC+1.9,F-.3);if(c.z0>-F+.5)desk(.8,b-mr-.6,-F+.3,c.z0-.5);const m=b-mr/2,z=F-mz/2;a.fur.push(...table(m-1.4,z-.6,m+1.4,z+.6),['wood',m-1,-F+mz/2-.4,m+1,-F+mz/2+.4,.06,.7],['cloth',m-.3,-F+mz/2-1.1,m+.3,-F+mz/2-.6,.5],['white',ca-wc+.2,c.z0+.3,ca-wc+.7,c.z0+.9,.42],['white',ca-wc+.2,c.z0+1.4,ca-wc+.7,c.z0+2,.42]);
  const p=placed(X,v=>v,a);apts.push({n:0,ent:i,rooms:p.rooms});walls.push(...p.walls);fur.push(...p.fur)});return{apts,walls,fur,lobby:[]}}
const WET=/угаал|ugaal|ариун|ariun|wc|bath|ванн|сан\.?\s?уз|туалет|toilet/i,HALL=/коридор|corr|hall|хонгил|танхим|холл|тамбур|үүд|прихож|шат|stair|лифт|lift/i;
const cadPlan=l=>({apts:l.rooms.map((q,i)=>({n:0,ent:0,area:q.area,name:q.name||'Өрөө '+(i+1),rooms:[[q.name||'Өрөө '+(i+1),WET.test(q.name)?'t':HALL.test(q.name)?'h':OFFICE?'s':'w',...q.rects]]})),walls:[],fur:[],lobby:[]});
const CADP=CAD&&CAD.levels.map(cadPlan),TYP=CAD?null:OFFICE?offices():flats(false),GND=CAD?null:B.shops||KIND==='wide'||OFFICE?shops():flats(true),PLAN=i=>CAD?CADP[CAD.seq[i]]:i?TYP:GND;
/* багана: айл хоорондын ханын дагуу */
const LX=CAD?[]:(()=>{const a=[-G+.3];const c=[...new Set(TYP.walls.filter(q=>q[0]==='z'&&q[4]>=.15).map(q=>+q[1].toFixed(1)).concat(C.flatMap(q=>[q.x-CW/2-.4,q.x+CW/2+.4])))].sort((p,q)=>p-q);for(const x of c)if(x-a.at(-1)>3.8&&G-.3-x>3.8)a.push(x);a.push(G-.3);const out=[a[0]];for(let i=1;i<a.length;i++){const n=Math.ceil((a[i]-a[i-1])/9);for(let k=1;k<=n;k++)out.push(a[i-1]+(a[i]-a[i-1])*k/n)}return out})();
const COL=CAD?{x:[],z:[]}:{x:KIND==='wide'?[...new Set(C.flatMap(c=>[3.6,12.4,19.2].map(u=>+(c.s*(U(u)-(NS===1?SW/2:0))).toFixed(2))))].concat(NS===1?[-G+.3]:[]).sort((a,b)=>a-b):LX,z:KIND==='wide'?[-F+.5,-2.9,2.9,F-.5]:KIND==='mid'?[-F+.5,-3.5,3.5,F-.5]:KIND==='hall'?[-F+.3,-1.15,1.15,F-.3]:[-F+.3,...(ZM<F-3?[ZM+.2]:[]),F-.3]};
const inCore=(x,z)=>C.some(c=>Math.abs(x-c.x)<CW/2+.25&&z<c.z1+.25&&z>c.z0-.25),COLS=COL.x.flatMap(x=>COL.z.filter(z=>!inCore(x,z)).map(z=>[x,z]));
/* цонх: [тал(0 урд,1 ар,2 баруун хажуу,3 зүүн хажуу), t0, t1, тавцан, дээд ирмэг, тагт] ; t нь x эсвэл z */
function windows(i){const P=PLAN(i),h=i?B.storey:B.first,out=[],top=Math.min(h-.75,i?2.55:3.4),push=(s,a,b,name,shop)=>{const len=b-a;if(len<1)return;if(shop||len>5.2){const n=Math.max(1,Math.round(len/3.2)),m=len/n;for(let k=0;k<n;k++)out.push([s,a+m*k+.35,a+m*(k+1)-.35,shop?.25:.9,top,false]);return}
  const liv=/Зочны/.test(name),w=Math.min(len-.9,liv?2.8:1.7),c=(a+b)/2;if(w<.6)return;const bal=B.balcony&&i>0&&liv&&s<2;out.push([s,c-w/2,c+w/2,bal?.06:.9,top,bal])};
 const seg=(r,name,shop)=>{if(Math.abs(r[3]-F)<.03)push(0,r[0],r[2],name,shop);if(Math.abs(r[1]+F)<.03)push(1,r[0],r[2],name,shop);if(Math.abs(r[2]-G)<.03)push(2,r[1],r[3],name,shop);if(Math.abs(r[0]+G)<.03)push(3,r[1],r[3],name,shop)};
 for(const a of P.apts)for(const r of a.rooms)if(r[1]!=='h'&&r[1]!=='t')r.slice(2).forEach((q,k)=>{if(r[1]==='w'&&!OFFICE&&k&&!/Зочны/.test(r[0]))return;seg(q,r[0],r[1]==='s')});
 for(const c of C)if(c.z0<-F+.05){const x=c.x+c.s*(CW/2-1.45);out.push([1,x-.6,x+.6,1.4,top,false])}
 if(KIND==='hall')for(const s of[2,3])out.push([s,-.55,.55,.9,top,false]);
 if(i===0)return out.filter(q=>q[0]||DOORS.every(d=>q[2]<d-2.9||q[1]>d+2.9));return out}

/* ---------- AutoCAD давхрын дотор тал (rooms.js) ---------- */
const CC=1.6,cutP=new T.Plane(new T.Vector3(0,-1,0),1e4);let tav=true,full=false,inside=null,jobs=[];
const span=(k,w,e,u)=>k===1||u&&e&&k===2?[w>2.6?.45:.9,Math.min(2.4,H(1)-.45)]:[0,2.1];
const RM=CAD?interiors(T,CAD.pal,{cut:CC,plane:cutP,ops:span}):null,INS=[],clones=new Map();
const cl=m=>{if(!clones.has(m)){const c=m.clone();c.onBeforeCompile=m.onBeforeCompile;c.clippingPlanes=[cutP];c.clipShadows=true;c.shadowSide=T.DoubleSide;clones.set(m,c)}return clones.get(m)};
const INNER=CAD&&{wall:std(0xf1eee7,.92),cap:std(0x4a4d4e,.9),line:new T.LineBasicMaterial({color:0x5b4a38}),floor:std(0xb7b2a8,.75)};
/* ---------- нэг давхар ---------- */
const NX=Math.round(B.w/B.mod),NZ=Math.round(B.d/B.mod),MX=B.w/NX,MZ=B.d/NZ;
const sides=[{n:NX,m:MX,at:t=>[-W2+t,D2],ax:0,s:1},{n:NX,m:MX,at:t=>[-W2+t,-D2],ax:0,s:-1},{n:NZ,m:MZ,at:t=>[W2,-D2+t],ax:1,s:1},{n:NZ,m:MZ,at:t=>[-W2,-D2+t],ax:1,s:-1}];
const WIN=CAD?[[],[]]:[windows(0),windows(1)];
const isDoor=(i,sd,x)=>i===0&&sd===0&&DOORS.some(d=>Math.abs(x-d)<2.5);
function build(i){
 const g=new T.Group(),h=H(i),y=0,o={g,shell:new T.Group(),inner:new T.Group(),lit:null};g.position.y=Y(i);g.add(o.shell,o.inner);
 if(CAD){many(g,M.slab,LV(i).slab.map(q=>flatBox(q,-B.slab,B.slab)));cadShell(o,i,h)}else{box(g,M.slab,0,-B.slab,0,B.w-.3,B.slab,B.d-.3);box(g,M.floor,0,0,0,B.w-.5,.02,B.d-.5,{cast:false})}
 if(!CAD)B.facade==='glass'?curtain(o,i,h):solid(o,i,h);if(B.balcony&&i)balconies(o,i,h);
 many(o.inner,M.conc,COLS.map(([x,z])=>[x,.02,z,.5,h-B.slab-.02,.5]));for(const c of C){const m=new T.Group();m.position.x=c.x;m.scale.x=-c.s;o.inner.add(m);core(m,c,h,i)}
 if(i===0&&!CAD)for(const x of DOORS)entrance(o.shell,x,h);
 scene.add(g);floors.push(o);
 const b=new T.Mesh(cube,new T.MeshBasicMaterial({visible:false}));b.scale.set(B.w+.6,h,B.d+.6);b.position.set(0,Y(i)+h/2,0);b.userData.i=i;b.updateMatrixWorld();hit.push(b)}
/* ---------- AutoCAD планаас: хана [x,z,урт,зузаан,эргэлт,гадна], нүх [төрөл,x,z,урт,зузаан,эргэлт,гадна] ---------- */
const flatBox=(q,y,h)=>[(q[0]+q[2])/2,y,(q[1]+q[3])/2,q[2]-q[0],h,q[3]-q[1]];
function cadWalls(l,top,open,up){                               // open: огтолсон давхар, бүх хана; үгүй бол зөвхөн гадна тал
 const out=[],inn=[],fr=[],gl=[],li=[],lf=[],sl=[];
 const put=(to,x,z,L,t,a,y0,y1,u=0)=>{y1=Math.min(y1,top);if(y1-y0>.005&&L>.01)to.push([x+Math.cos(a)*u,y0,z-Math.sin(a)*u,L,y1-y0,t,a])};
 for(const[x,z,L,t,a,e]of l.walls)if(e||open)put(e?out:inn,x,z,L,t,a,0,top);
 for(let[k,x,z,L,t,a,e]of l.ops){if(!e&&!open)continue;if(up&&e&&k===2)k=1;const w=e?out:inn,[s,hd]=span(k,L,e,up);if(s)put(w,x,z,L,t,a,0,s);put(w,x,z,L,t,a,hd,top);
  if(k===1){const y=Math.min(hd,top);put(gl,x,z,L,.03,a,s,y);const n=Math.max(1,Math.round(L/1.1));for(let j=0;j<=n;j++)put(fr,x,z,.06,.09,a,s,y,-L/2+.03+(L-.06)*j/n);put(fr,x,z,L,.09,a,s,s+.06);if(top>=hd)put(fr,x,z,L,.09,a,hd-.06,hd);put(sl,x,z,L+.1,t+.12,a,s-.05,s);if(!open)li.push([x,s,z,L-.1,y-s,.05,a])}
  else if(k===2)put(lf,x,z,L-.06,.05,a,.02,2.08)}
 return{out,inn,fr,gl,li,lf,sl}}
function cadShell(o,i,h){const l=LV(i),q=cadWalls(l,h,false,i>0);many(o.shell,M.wall,q.out);many(o.shell,M.frame,q.fr,{cast:false});many(o.shell,M.win,q.gl,{cast:false,recv:false});many(o.shell,M.fin,q.sl,{cast:false});many(o.shell,M.bronze,q.lf);
 if(i===0)many(o.shell,M.bronze,l.ops.filter(p=>p[0]!==1&&p[6]).map(p=>[p[1],2.45,p[2],p[3]+.8,.14,p[4]+2.2,p[5]]));glow(o,q.li,.55)}
function cadOpen(g,k){                                         // нээсэн давхар: бүтэн өндөр хана (огтлох хавтгайгаар таслана), өрөөний дотор тал
 const l=LV(k),h=H(k)-B.slab,u=k>0,q=cadWalls(l,h,true,u),I=RM.level(l,h,u,H(k),k>0&&k===B.floors-1);many(g,INNER.floor,l.slab.map(b=>flatBox(b,0,.006)),{cast:false});
 many(g,cl(M.wall),q.out);many(g,cl(INNER.wall),q.inn);many(g,cl(M.frame),q.fr,{cast:false});many(g,cl(M.glass),q.gl,{cast:false,recv:false});many(g,cl(M.fin),q.sl,{cast:false});
 many(g,cl(M.bronze),l.ops.filter(o=>o[0]===2&&!(o[7]||[]).length&&!(u&&o[6])).map(o=>[o[1],.02,o[2],o[3]-.06,2.06,.05,o[5]]));
 const cap=new T.Group();many(cap,INNER.cap,l.walls.map(w=>[w[0],CC-.012,w[1],w[2],.01,w[3],w[4]]).concat(l.ops.filter(o=>o[0]===1&&span(1,o[3])[0]>CC).map(o=>[o[1],CC-.012,o[2],o[3],.01,o[4],o[5]])),{cast:false});g.add(cap);
 let ln=null;if(l.lines.length){const b=new T.BufferGeometry();b.setAttribute('position',new T.BufferAttribute(new Float32Array(l.lines.flatMap(e=>[e[0],.03,e[1],e[2],.03,e[3]])),3));ln=new T.LineSegments(b,INNER.line);g.add(ln)}
 many(I.ceil,INNER.floor,l.slab.map(b=>flatBox(b,h+.005,.3)));g.add(I.all,I.fur,I.ceil);const caps=[cap];I.fur.traverse(o=>o.userData.cap&&caps.push(o));I.all.traverse(o=>o.userData.cap&&caps.push(o));INS[CAD.seq[k]]={...I,ln,caps}}
/* огтлол, тааз, тавилга: юу харагдахыг нэг газраас */
function dress(){if(!RM)return;const f=full||!!inside;cutP.constant=level>=0&&!f?Y(level)+CC:1e4;for(const i of INS)if(i){i.fur.visible=tav;if(i.ln)i.ln.visible=!tav;i.ceil.visible=!!inside;i.caps.forEach(c=>c.visible=!f)}
 const s=sun.shadow.camera,o=level>=0,r=Math.hypot(W2,D2)+3;Object.assign(s,o?{left:-r,right:r,top:r,bottom:-r}:{left:-(W2+48),right:W2+48,top:TOP+34,bottom:-(D2+48)});s.updateProjectionMatrix();sun.target.position.set(0,o?Y(level):0,0);sun.position.set(-48,78+(o?Y(level):0),58);sun.target.updateMatrixWorld();sun.shadow.normalBias=o?.025:.08;
 $('#tfur').hidden=$('#tfull').hidden=level<0||!!inside;$('#tin').hidden=!inside;$('#tnight').hidden=false;$('#tdim').hidden=!!inside;$('#app').classList.toggle('in',!!inside);mode();cl(M.glass).opacity=inside?(night?.3:.12):.5}
function glow(o,li,p){o.lit=many(o.shell,lit,li,{cast:false,recv:false});const c=new T.Color();for(let q=0;q<li.length;q++){const on=o.g.userData.i===0||rnd()<p,k=.55+rnd()*.45;c.set(on?(rnd()<.8?0xffcf8a:0xffe9c8):0x1a2733);if(on)c.multiplyScalar(k);o.lit.setColorAt(q,c)}o.lit.visible=false}
function curtain(o,i,h){                                     // шилэн фасад
 const gl=[],sp=[],mu=[],fin=[],tr=[],li=[];
 sides.forEach((s,k)=>{const L=k<2?B.w:B.d,put=(t,w,y0,hh,dep,off)=>{const p=s.at(t);return s.ax?[p[0]+off*s.s,y0,p[1],dep,hh,w]:[p[0],y0,p[1]+off*s.s,w,hh,dep]};
  for(let j=0;j<s.n;j++){const t=(j+.5)*s.m,x=s.at(t)[0];if(isDoor(i,k,x))continue;gl.push(put(t,s.m-.06,i?.55:.1,h-(i?.95:.5),.03,-.06));if(i)sp.push(put(t,s.m-.06,.02,.5,.05,-.05));li.push(put(t,s.m-.08,i?.56:.12,h-(i?1:.6),.02,-.5))}
  for(let j=0;j<=s.n;j++){const t=j*s.m,x=s.at(t)[0];if(i===0&&k===0&&DOORS.some(d=>Math.abs(x-d)<2.4))continue;mu.push(put(Math.min(Math.max(t,.04),L-.04),.06,0,h,.16,-.02));if(i&&j%2===0&&j>0&&j<s.n)fin.push(put(t,.07,-.1,h,.34,.2))}
  tr.push(put(L/2,L+.2,h-.4,.4,.16,.02));if(i)tr.push(put(L/2,L,.52,.05,.12,-.02))});
 many(o.shell,M.glass,gl,{cast:false,recv:false});many(o.shell,M.span,sp);many(o.shell,M.frame,mu);many(o.shell,M.fin,fin);many(o.shell,i===0?M.bronze:M.fin,tr.filter((_,q)=>i===0||q%2===0));if(i)many(o.shell,M.frame,tr.filter((_,q)=>q%2));glow(o,li,.58)}
/* s талын хананд t0…t1, y0…y1 хайрцаг; гадна гадаргуугаас off гадагш, dep зузаан */
const onWall=(s,t0,t1,y0,y1,dep,off=0)=>{const c=(t0+t1)/2,w=t1-t0,h=y1-y0,e=(s<2?D2:W2)+off-dep/2,q=s===0||s===2?1:-1;return s<2?[c,y0,q*e,w,h,dep]:[q*e,y0,c,dep,h,w]};
function openings(i,s){const L=s<2?W2:D2,a=WIN[i?1:0].filter(q=>q[0]===s).map(q=>[q[1],q[2],q[3],q[4],q[5]]);if(i===0&&s===0)for(const d of DOORS)a.push([d-2.45,d+2.45,0,9,'door']);return[a.sort((p,q)=>p[0]-q[0]),L]}
function solid(o,i,h,cutAt=0,g=o.shell){                     // шавардлага, тоосго: цонхтой хана
 const wa=[],ac=[],fr=[],gl=[],li=[],sl=[],top=cutAt||h;
 for(let s=0;s<4;s++){const[a,L]=openings(i,s);let p=-L;const wall=(t0,t1,y0,y1)=>{y1=Math.min(y1,top);if(t1-t0>.005&&y1-y0>.005)wa.push(onWall(s,t0,t1,y0,y1,.3))};
  for(const[t0,t1,z0,z1,b]of a){const q=p;wall(p,t0,0,h);p=t1;if(b==='door')continue;wall(t0,t1,0,z0);wall(t0,t1,z1,h);
   const z2=Math.min(z1,top);if(z2>z0){gl.push(onWall(s,t0,t1,z0,z2,.03,-.14));const n=Math.max(1,Math.round((t1-t0)/1.1));for(let k=0;k<=n;k++){const t=t0+(t1-t0)*k/n;fr.push(onWall(s,Math.max(t0,t-.03),Math.min(t1,t+.03),z0,z2,.09,-.1))}fr.push(onWall(s,t0,t1,z0,z0+.06,.09,-.1));if(z2===z1)fr.push(onWall(s,t0,t1,z1-.06,z1,.09,-.1));li.push(onWall(s,t0,t1,z0,z2,.02,-.7));if(z0>.3)sl.push(onWall(s,t0-.05,t1+.05,z0-.05,z0,.12,.08))}
   if(b&&!cutAt&&i&&B.facade==='plaster')for(const[q0,q1]of[[Math.max(q,t0-.55),t0],[t1,Math.min(t1+.55,L)]])if(q1-q0>.05)ac.push(onWall(s,q0,q1,0,h,.04,.03))}
  wall(p,L,0,h);if(!cutAt&&(i===0||i===B.floors-1))ac.push(onWall(s,-L-.08,L+.08,h-(i?.35:.45),h-(i?.1:.15),.12,.09))}
 many(g,M.wall,wa);many(g,M.acc,ac);many(g,M.frame,fr,{cast:false});many(g,cutAt?M.glass:M.win,gl,{cast:false,recv:false});many(g,M.fin,sl,{cast:false});if(!cutAt)glow(o,li,.55)}
function balconies(o,i,h,g=o.shell,cutAt=0){                 // тагт: хавтан, шилэн хашлага
 const sl=[],gr=[],ra=[],wd=[];for(const[s,t0,t1,,,b]of WIN[1]){if(!b)continue;const q=s?-1:1,a=t0-.55,c=t1+.55,z=q*(D2+.78),w=c-a,x=(a+c)/2;sl.push([x,-.2,z,w,.2,1.56]);wd.push([x,.0,z,w-.1,.02,1.44]);gr.push([x,.06,q*(D2+1.52),w,1.02,.025],[a+.02,.06,z,.025,1.02,1.5],[c-.02,.06,z,.025,1.02,1.5]);ra.push([x,1.08,q*(D2+1.52),w+.05,.05,.07],[a+.02,1.08,z,.06,.05,1.5],[c-.02,1.08,z,.06,.05,1.5]);if(B.facade!=='glass'&&!cutAt&&i<B.floors-1)for(const e of[a,c])ra.push([e+(e===a?.04:-.04),0,q*(D2+1.5),.07,h,.07])}
 many(g,M.fin,sl);many(g,M.step,wd,{cast:false});many(g,M.bal,gr,{cast:false,recv:false});many(g,M.frame,ra)}
function core(g,c,h,i,cut=0){                                // зүүн талд шат, баруун талд лифт, урд нь лифтийн танхим
 const w=CW,d=c.z1-c.z0,x0=-w/2,x1=w/2,z0=c.z0,z1=c.z1,t=.25,hh=cut||h-B.slab-.02,lh=cut||2.2,xs=x0+2.9,zl=z0+2.35,y=.02,L=[],cx=0,two=B.lifts>1;
 L.push([cx,y,z0+t/2,w,hh,t],[x0+t/2,y,(z0+z1)/2,t,hh,d],[x1-t/2,y,(z0+z1)/2,t,hh,d],[xs,y,(z0+z1)/2,t,hh,d],[(xs+x1)/2,y,zl,x1-xs,hh,t],[x0+.45,y,z1-t/2,.9,hh,t],[xs-.45,y,z1-t/2,.9,hh,t]);if(two)L.push([(xs+x1)/2,y,(z0+zl)/2,t,hh,zl-z0]);
 many(g,M.core,L);
 many(g,M.lift,(two?[1,3]:[2]).map(k=>[xs+(x1-xs)*k/4,y,zl+.14,1.1,lh,.05]));many(g,M.frame,(two?[1,3]:[2]).map(k=>[xs+(x1-xs)*k/4,y,zl+.175,.02,lh,.02]));
 const n=Math.round(h/.164/2),r=h/(2*n),fw=(2.9-t-t/2-.1)/2,a=x0+t+fw/2,b=xs-t/2-fw/2,zs=z1-(d<6?1.05:1.55),S=[];
 for(let k=0;k<n-1;k++){S.push([a,y+k*r,zs-(k+.5)*.28,fw,r,.28],[b,y+(n+k)*r,zs-(n-1.5-k)*.28,fw,r,.28])}
 S.push([(a+b)/2,y+(n-1)*r,(zs-(n-1)*.28+z0+t)/2,fw*2+.1,r,Math.abs(zs-(n-1)*.28-z0-t)]);many(g,M.step,cut?S.filter(q=>q[1]+q[4]<=cut+.05):S)}
function entrance(g,x,h){
 const z=D2;box(g,M.bronze,x-2.6,0,z+.55,.3,h+.2,1.5);box(g,M.bronze,x+2.6,0,z+.55,.3,h+.2,1.5);box(g,M.bronze,x,h-.15,z+.55,5.5,.35,1.5);
 box(g,M.bronze,x,3.05,z+1.5,6.6,.22,3.2);box(g,lamp,x,3.03,z+1.5,5.8,.02,2.4,{cast:false,recv:false});
 many(g,M.door,[-1.65,-.55,.55,1.65].map(k=>[x+k,.03,z-.1,1.04,2.5,.04]),{cast:false});box(g,M.door,x,2.62,z-.1,4.5,h-2.9,.04,{cast:false});
 many(g,M.frame,[-2.2,-1.1,0,1.1,2.2].map(k=>[x+k,0,z-.1,.06,h-.3,.12]));box(g,M.frame,x,2.54,z-.1,4.5,.08,.12);many(g,M.fin,[-.14,.14].map(k=>[x+k,.9,z-.02,.03,.9,.05]))}

/* ---------- нээсэн давхар ---------- */
const mid=a=>{const q=a.rooms[0].slice(2).sort((p,q)=>(q[2]-q[0])*(q[3]-q[1])-(p[2]-p[0])*(p[3]-p[1]))[0];return[(q[0]+q[2])/2,(q[1]+q[3])/2]};
const rA=r=>r.slice(2).reduce((a,q)=>a+Math.max(0,q[2]-q[0]-.1)*Math.max(0,q[3]-q[1]-.1),0),aA=a=>a.area??a.rooms.reduce((s,r)=>s+rA(r),0),items=l=>PLAN(l).apts;
const homes=l=>items(l).filter(a=>a.n),nApt=CAD?0:homes(0).length+homes(1).length*(B.floors-1);
const aptNo=(l,k)=>{const e=items(l)[k].ent;let n=0;for(let q=0;q<e;q++)for(let i=0;i<B.floors;i++)n+=homes(i).filter(a=>a.ent===q).length;for(let i=0;i<l;i++)n+=homes(i).filter(a=>a.ent===e).length;return n+items(l).slice(0,k+1).filter(a=>a.n&&a.ent===e).length};
const planG=new T.Group(),selG=new T.Group(),plans=[];
function plan(k){const g=new T.Group(),P=PLAN(k),FM={wood:std(0x9c7650,.7),cloth:std(0xb9c3c6,.95),white:std(0xf4f3ef,.5),sofa:std(0x5f7a78,.95),dark:std(0x3b3f41,.5)};
 const fl={w:std(0xc9a77c,.65),t:std(0xaebcc0,.5),h:std(0xd9d2c4,.7),s:std(0xcfd2d0,.6),c:std(0xb7b2a8,.75)},wall=std(0xf5f3ee,.9),at=(x0,z0,x1,z1,h,y=.02)=>[(x0+x1)/2,y,(z0+z1)/2,x1-x0,h,z1-z0];
 if(CAD){cadOpen(g,k);g.visible=false;planG.add(g);plans[CAD.seq[k]]=g;return}
 box(g,fl.c,0,.02,0,2*G,.012,2*F,{cast:false});
 for(const f of'wths')many(g,fl[f],P.apts.flatMap(a=>a.rooms.filter(r=>r[1]===f).flatMap(r=>r.slice(2).map(q=>at(...q,.02)))),{cast:false});
 const W=[];for(const[d,c,a,b,t,...dr]of P.walls){let p=a;const seg=(x,y)=>{if(y-x>.01)W.push(d==='u'?at(x,c-t/2,y,c+t/2,CUT):at(c-t/2,x,c+t/2,y,CUT))};for(const[m,w]of dr.sort((x,y)=>x[0]-y[0])){seg(p,m-w/2);p=m+w/2}seg(p,b)}many(g,wall,W);
 for(const m in FM)many(g,FM[m],P.fur.filter(f=>f[0]===m&&f[3]>f[1]&&f[4]>f[2]).map(f=>at(f[1],f[2],f[3],f[4],f[5],.04+(f[6]||0))));
 for(const c of C){const m=new T.Group();m.position.x=c.x;m.scale.x=-c.s;g.add(m);core(m,c,H(k),k,CUT)}
 many(g,M.conc,COLS.map(([x,z])=>[x,.02,z,.5,CUT,.5]));
 if(B.facade==='glass'){const gl=[],mu=[],rail=[];sides.forEach((s,q)=>{const L=q<2?B.w:B.d,put=(t,w,y,h,dep)=>{const p=s.at(t);return s.ax?[p[0],y,p[1],dep,h,w]:[p[0],y,p[1],w,h,dep]};for(let j=0;j<s.n;j++)if(!isDoor(k,q,s.at((j+.5)*s.m)[0]))gl.push(put((j+.5)*s.m,s.m-.06,.05,CUT-.05,.03));for(let j=0;j<=s.n;j++)mu.push(put(j*s.m,.06,-.1,CUT+.1,.14));rail.push(put(L/2,L+.1,-.3,.36,.2))});
  many(g,M.bal,gl,{cast:false,recv:false});many(g,M.frame,mu,{cast:false});many(g,M.fin,rail)}else solid({g},k,H(k),CUT,g);
 if(B.balcony&&k)balconies({},k,H(k),g,CUT);
 g.visible=false;planG.add(g);plans[k]=g}
const selM=new T.MeshBasicMaterial({color:0xf0903a,transparent:true,opacity:.38,depthWrite:false,toneMapped:false});
function mark(){selG.clear();if(level<0||apt<0||CAD)return;selG.position.y=Y(level)+.05;for(const r of items(level)[apt].rooms)for(const q of r.slice(2)){const m=box(selG,selM,(q[0]+q[2])/2,0,(q[1]+q[3])/2,q[2]-q[0],.012,q[3]-q[1],{cast:false,recv:false});m.renderOrder=2}}
const ground=(x,z)=>items(level).findIndex(a=>a.rooms.some(r=>r.slice(2).some(q=>x>=q[0]&&x<=q[2]&&z>=q[1]&&z<=q[3])));

/* ---------- орчин ---------- */
const roofG=new T.Group(),site=new T.Group();
const PM=B.facade==='glass'?M.fin:M.wall;
function roof(){roofG.position.y=TOP;if(CAD){const l=LV(B.floors-1);many(roofG,M.slab,l.slab.map(q=>flatBox(q,-B.slab,B.slab)));many(roofG,M.roof,l.slab.map(q=>flatBox(q,0,.06)));many(roofG,PM,l.edge.map(([a,b,c,d])=>[(a+c)/2,-.02,(b+d)/2,Math.abs(c-a)+.3,PAR+.02,Math.abs(d-b)+.3]));many(roofG,M.fin,l.edge.map(([a,b,c,d])=>[(a+c)/2,PAR,(b+d)/2,Math.abs(c-a)+.38,.06,Math.abs(d-b)+.38]));scene.add(roofG);return}
 box(roofG,M.slab,0,-B.slab,0,B.w-.3,B.slab,B.d-.3);box(roofG,M.roof,0,0,0,B.w-.4,.06,B.d-.4);
 for(const s of[-1,1]){box(roofG,PM,0,-.4,s*(D2-.1),B.w+.3,PAR+.4,.3);box(roofG,PM,s*(W2-.1),-.4,0,.3,PAR+.4,B.d+.3)}
 for(const c of C){const z=(c.z0+c.z1)/2,d=c.z1-c.z0;box(roofG,M.core,c.x,0,z,CW,3,d);box(roofG,M.frame,c.x,3,z,CW+.4,.18,d+.4)}
 many(roofG,M.conc,XS.flatMap(x=>[[x+SW*.32,.06,D2*.35,2.4,1.5,2],[x-SW*.32,.06,D2*.35,2.4,1.5,2.6]]));scene.add(roofG)}
const FAR=Math.max(1,(B.w+B.d+TOP)/105);
let yard;function outside(){
 const e=new T.Mesh(new T.CircleGeometry(1500,64),earth);e.rotation.x=-Math.PI/2;e.position.y=-.6;site.add(e);scene.fog=new T.Fog(0xe9edf0,170,620);
 if(CAD){many(site,M.stone,LV(0).slab.map(q=>flatBox([q[0]-.12,q[1]-.12,q[2]+.12,q[3]+.12],0,B.base-.02)));for(const[x,z]of CAD.doors){box(site,M.stone,x,0,z+.9,2.4,B.base,1.6);box(site,M.stone,x,0,z+1.9,2.4,B.base/2,.5)}}
 else box(site,M.stone,0,0,0,B.w+.5,B.base,B.d+.5);
 if(!CAD)for(const x of DOORS){box(site,M.stone,x,0,D2+1.9,7.4,B.base,3.6);box(site,M.stone,x,0,D2+3.9,7.4,B.base/2,.5);box(site,M.stone,x+5.2,0,D2+2.4,3,.02,4);const rp=box(site,M.stone,x+6.1,-.02,D2+1.1,4.8,.12,1.3);rp.rotation.z=-Math.atan(B.base/4.6);rp.position.y=B.base/2-.03}
 yard=land(T,{kind:CAD&&B.floors<4&&B.w<26?'house':'block',office:OFFICE,w:B.w,d:B.d,doors:DOORS.map(x=>['front',x])});site.add(yard.all);scene.add(site)}

/* ---------- тэнгэр, гэрэл ---------- */
function sky(n){const c=document.createElement('canvas');c.width=1024;c.height=512;const g=c.getContext('2d'),q=g.createLinearGradient(0,0,0,512);
 (n?[[0,'#0b1420'],[.3,'#1d2f45'],[.42,'#4a4760'],[.47,'#7a5a62'],[.5,'#3a3a4c'],[1,'#3a3a4c']]:[[0,'#4f8cc0'],[.3,'#93bcdc'],[.47,'#dce8ee'],[.5,'#e9edf0'],[1,'#e9edf0']]).forEach(s=>q.addColorStop(...s));g.fillStyle=q;g.fillRect(0,0,1024,512);
 seed=5;g.filter='blur(9px)';for(let i=0;i<34;i++){const x=rnd()*1024,y=110+rnd()*115,w=40+rnd()*110;g.fillStyle=n?`rgba(150,120,140,${.05+rnd()*.12})`:`rgba(255,255,255,${.2+rnd()*.45})`;for(let k=0;k<4;k++){g.beginPath();g.ellipse(x+(rnd()-.5)*w,y+(rnd()-.5)*14,w*.45,5+rnd()*11,0,0,7);g.fill()}}
 const t=new T.CanvasTexture(c);t.mapping=T.EquirectangularReflectionMapping;t.colorSpace=T.SRGBColorSpace;return t}
const sun=new T.DirectionalLight(0xfff0da,3),amb=new T.HemisphereLight(0xe6f1fa,0xb9b3a6,.9),pts=DOORS.map(x=>{const p=new T.PointLight(0xffcf90,0,26,1.6);p.position.set(x,3,D2+2.4);return p});
let envs=[],skies=[];
const room=()=>CAD&&level>=0;
function mode(){document.documentElement.classList.toggle('night',night);const k=+night;scene.environment=room()?envs[2]:envs[k];scene.environmentIntensity=room()?(inside?.62:.42)*(night?.8:1):night?.55:.85;scene.background=skies[k];scene.fog.color.set(night?0x3a3a4c:0xe9edf0);scene.fog.near=(night?120:170)*FAR;scene.fog.far=620*FAR;earth.color.set(night?0x1d2622:0x90ae68);scene.backgroundBlurriness=.03;
 sun.intensity=night?.25:room()?(inside?4:2.7):3;sun.color.set(night?0x9db4d8:0xfff0da);amb.intensity=room()?(night?.6:inside?1.25:.8):night?.35:.75;amb.color.set(room()?0xffffff:0xe6f1fa);amb.groundColor.set(inside?0xf4ece0:0xb9b3a6);pts.forEach(p=>p.intensity=night?110:0);M.glass.opacity=night?.42:.74;yard.night(night);lamp.color.set(night?0xffdca4:0xe9e4da);
 floors.forEach(f=>f.lit.visible=night);R.shadowMap.needsUpdate=true;need()}

/* ---------- камер ---------- */
const ease=t=>t<.5?4*t*t*t:1-(-2*t+2)**3/2;
const tween=(ms,f,end)=>{tweens.push({t0:performance.now(),ms:calm?1:ms,f,end});need()};
const size=()=>{const v=$('#view');return[v.clientWidth,v.clientHeight]},wide=()=>innerWidth>860;
function frameOff(){const[w,h]=size();wide()?cam.setViewOffset(w,h,120,0,w,h):cam.setViewOffset(w,h,0,h*.245,w,h);cam.updateProjectionMatrix()}
function fit(w,h){const[a,b]=size(),t=Math.tan(cam.fov*Math.PI/360);return Math.max(w/2/(t*(a/b)*(wide()?(a-560)/a:.96)),h/2/(t*(wide()?.8:.35)))}
function goal(){const dir=(x,y,z)=>new T.Vector3(x,y,z).normalize();
 if(level>=0&&apt>=0){const q=items(level)[apt].rooms.flatMap(r=>r.slice(2)),x0=Math.min(...q.map(c=>c[0])),x1=Math.max(...q.map(c=>c[2])),z0=Math.min(...q.map(c=>c[1])),z1=Math.max(...q.map(c=>c[3]));
  return{t:new T.Vector3((x0+x1)/2,Y(level)+.3,(z0+z1)/2),p:dir(.05,CAD?1.35:1.7,1).multiplyScalar(fit(x1-x0+(CAD?1.2:3),z1-z0+(CAD?1:2))+3)}}
 if(level>=0)return{t:new T.Vector3(0,Y(level)+.5,0),p:dir(.1,1.7,1).multiplyScalar(fit(B.w+(CAD?1.5:4),B.d+(CAD?1:3))+(CAD?3:6))};
 if(near)return{t:new T.Vector3(0,3.4,D2),p:dir(-.34,.16,1).multiplyScalar(fit(Math.min(B.w*.75,34),12)+3)};
 if(yardView)return{t:new T.Vector3(0,4,-D2-6),p:dir(-.6,.8,-1).multiplyScalar(fit(B.w+44,B.d+34)+8)};
 return{t:new T.Vector3(0,TOP*.47,0),p:dir(.72,.24,1).multiplyScalar(fit(B.w*.75+B.d*.9,TOP+7)+B.d*.8)}}
function fly(ms=1000){const g=goal(),t0=ctl.target.clone(),s0=new T.Spherical().setFromVector3(cam.position.clone().sub(t0)),s1=new T.Spherical().setFromVector3(g.p),dt=Math.atan2(Math.sin(s1.theta-s0.theta),Math.cos(s1.theta-s0.theta));
 if(flight)flight.dead=1;const me=flight={};tween(ms,k=>{if(me.dead)return;const s=new T.Spherical(s0.radius+(s1.radius-s0.radius)*k,s0.phi+(s1.phi-s0.phi)*k,s0.theta+dt*k);ctl.target.lerpVectors(t0,g.t,k);cam.position.setFromSpherical(s).add(ctl.target);cam.lookAt(ctl.target)})}
let up=1e3,run=null;                                           // up: үүнээс дээших давхрууд өргөгдсөн
function show(ms=1000){const cut=level<0?B.floors:level,me=run={},from=floors.map((f,i)=>f.g.position.y-Y(i)),r0=roofG.position.y-TOP;
 floors.forEach((f,i)=>{f.g.visible=f.g.visible||i<=cut;f.shell.visible=f.inner.visible=i!==level});plans.forEach((p,i)=>{p.visible=level>=0&&i===(CAD?CAD.seq[level]:+(level>0))});if(level>=0)planG.position.y=Y(level);roofG.visible=roofG.visible||level<0;
 tween(ms,k=>{if(me!==run)return;floors.forEach((f,i)=>f.g.position.y=Y(i)+from[i]+((i>cut?55:0)-from[i])*k);roofG.position.y=TOP+r0+((level>=0?55:0)-r0)*k;R.shadowMap.needsUpdate=true},
  ()=>{if(me!==run)return;floors.forEach((f,i)=>f.g.visible=i<=cut);roofG.visible=level<0;R.shadowMap.needsUpdate=true;need()})}

/* ---------- шошго, хэмжээ ---------- */
let tags=[];const dimG=new T.Group(),sel=new T.LineSegments(new T.EdgesGeometry(cube),new T.LineBasicMaterial({color:0xf0903a}));scene.add(dimG,sel);sel.visible=false;
function labels(){const bx=$('#labels');bx.textContent='';tags=[];$('#labels').classList.toggle('many',level>=0);dimG.clear();
 const add=(t,s,x,y,z,c='')=>{if(inside)return;const e=document.createElement('div');e.className='lb '+c;e.textContent=t;if(s){const m=document.createElement('small');m.textContent=s;e.append(m)}bx.append(e);tags.push({e,pos:new T.Vector3(x,y,z)})};
 sel.visible=level<0&&hot!==null;if(sel.visible){sel.scale.set(B.w+.9,H(hot),B.d+.9);sel.position.set(0,Y(hot)+H(hot)/2,0);add(hot+1+'-р давхар','дарж нээнэ',W2-3,Y(hot)+H(hot)/2,D2+.6,'on')}
 if(level>=0){const y=Y(level),a=items(level);  if(apt<0)a.forEach(q=>{const[u,z]=mid(q);add(CAD?q.name:q.n?q.n+' өрөө':wide()?(OFFICE&&level?'Оффис':'Үйлчилгээ'):'',a.length>8?null:'≈ '+n0(aA(q))+' м²',u,y+.6,z)});
  else a[apt].rooms.forEach(q=>{const c=q[2];if(rA(q)>4)add(q[0].split(',')[0],null,(c[0]+c[2])/2,y+.8,(c[1]+c[3])/2)});C.forEach((c,i)=>{if(apt<0?wide():a[apt].ent===i){add('Шат',null,c.x+c.s*(CW/2-1.45),y+1.6,(c.z0+c.z1)/2);add('Лифт',null,c.x-c.s*(CW/2-2),y+1.6,c.z0+1.3)}});if(level===0)DOORS.forEach((x,i)=>add(i+1+'-р орц',null,x,y+1,D2+.8,'on'))}
 else if(near)DOORS.forEach((x,i)=>add(i+1+'-р орц',null,x,Y(0)+5.2,D2+2.6,'on'));
 if(dims){const m=new T.LineBasicMaterial({color:0xd9691a}),L=(...p)=>dimG.add(new T.Line(new T.BufferGeometry().setFromPoints(p.map(q=>new T.Vector3(...q))),m)),y=level<0?.4:Y(level)+.1,o=level<0?4.6:2.2,k=.6;
  L([-W2,y,D2+o],[W2,y,D2+o]);for(const s of[-1,1])L([s*W2,y,D2+o-k],[s*W2,y,D2+o+k]);add(mm(B.w)+' м',null,0,y,D2+o+1,'dim');
  L([W2+o,y,-D2],[W2+o,y,D2]);for(const s of[-1,1])L([W2+o-k,y,s*D2],[W2+o+k,y,s*D2]);add(mm(B.d)+' м',null,W2+o+1.6,y,0,'dim');
  if(level<0){const h=TOP+PAR;L([-W2-2,0,D2],[-W2-2,h,D2]);for(const q of[0,h])L([-W2-2-k,q,D2],[-W2-2+k,q,D2]);add(mm(h)+' м',null,-W2-3.6,h*.5,D2,'dim')}
  else if(apt<0){const x=COL.x,z=COL.z.at(-1);for(let i=0;i<x.length-1;i++)add(mm(x[i+1]-x[i]),null,(x[i]+x[i+1])/2,y,z,'dim')}}need()}
const v=new T.Vector3();
function layout(){if(inside)return;const[w,h]=size(),used=[];                 // давхцсан шошгоны хоёр дахийг нуана
 for(const t of tags){v.copy(t.pos).project(cam);const x=(v.x+1)/2*w,y=(1-v.y)/2*h,bw=(t.w??=t.e.offsetWidth)/2+1,bh=(t.h??=t.e.offsetHeight)/2+1,hit=level>=0&&used.some(u=>Math.abs(u[0]-x)<u[2]+bw&&Math.abs(u[1]-y)<u[3]+bh);
  t.e.style.visibility=v.z>1||hit?'hidden':'visible';if(!hit)used.push([x,y,bw,bh]);t.e.style.transform=`translate(${x.toFixed(1)}px,${y.toFixed(1)}px) translate(-50%,-50%)`}}

/* ---------- самбар ---------- */
const row=(a,b)=>`<div class="it"><div>${a}</div><span>${b}</span></div>`,mat=(c,t,w)=>`<div class="row"><i style="background:${c}"></i><div><small>${t}</small>${w}</div></div>`;
const hx=c=>'#'+new T.Color(c).getHexString(),FACE=B.facade==='glass'?[['#7fa3b5','Фасад','Шилэн фасад, '+mm(MX)+' м алхамтай'],['#43606e','Давхрын зааг','Бараан шилэн хавтан'],['#e9ebea','Босоо хавирга, хүрээ','Цайвар хөнгөн цагаан'],['#9a5b22','Орцны хүрээ, саравч','Хүрэл өнгийн металл']]
 :[[hx(PAL[0]),'Фасад',B.facade==='brick'?'Өнгөлгөөний тоосго':'Дулаалгатай, нимгэн шавардлага'],[hx(PAL[1]),'Онцлох хэсэг, орцны хүрээ',B.facade==='brick'?'Цайвар тууз':'Өнгөт шавардлага'],['#4b626d','Цонх','Бараан хүрээтэй шилэн цонх']];if(B.balcony)FACE.push(['#a9c4cd','Тагт','Шилэн хашлагатай, гүн 1,5 м']);
const fine=CAD?'<p class="fine">Таны AutoCAD зургаас босгосон. Өндөр, цонхны хэмжээ, гадна тохижилтыг таамаглаж авсан.</p>':'<p class="fine">Эскиз загвар. Давхрын өндөр, баганын алхам, өрөөний хуваалтыг таамаглаж авсан. Бүтээц, галын аюулгүй байдал, шат, лифтийн тоог инженерүүд тооцож батална.</p>';
const head=k=>{const a=items(level)[k];return CAD?a.name:a.n?`${aptNo(level,k)} тоот, ${a.n} өрөө`:level?'Оффисын талбай':'Үйлчилгээний талбай'},orts=k=>CAD?'':items(level)[k].ent+1+'-р орц';
const dm=(a,b)=>mm(a)+' × '+mm(b)+' м',inn=()=>LV(level).inner[apt];
function cadPanel(q){const x=q.rooms[0].slice(2),w=Math.max(...x.map(c=>c[2]))-Math.min(...x.map(c=>c[0])),d=Math.max(...x.map(c=>c[3]))-Math.min(...x.map(c=>c[1])),r=inn(),fin=new Map(r.sides.filter(s=>s.tag).map(s=>[s.fin.join(),s])),el=r.sides.map((s,i)=>[s,i]).filter(([s])=>s.tag);
 return`<h2>${q.name}</h2><p class="sub">${level+1}-р давхар${r.guess?'. Зурагт нэргүй тул зориулалтыг таамаглав.':''}</p><div class="big"><div>${q.area.toFixed(1).replace('.',',')} м²<small>цэвэр талбай</small></div></div>${row('Дотор хэмжээ','≈ '+dm(w,d))}${row('Таазны өндөр',mm(H(level)-B.slab)+' м')}
 ${inside?'<button class="enter" data-a="'+apt+'">Дээрээс нь харах</button>':'<button class="enter" data-in>Дотор нь орж харах</button>'}
 <h3>Өнгөлгөө</h3>${mat('#'+r.floor[1],'Шал',r.floor[2])}${[...fin.values()].map(s=>mat('#'+s.fin[1],fin.size>1?[...new Set(el.filter(([t])=>t.fin.join()===s.fin.join()).map(([t])=>t.tag))].join(', ')+' хана':'Хана',s.fin[2])).join('')}
 ${r.rows.length?'<h3>Тавилга'+(r.drawn?', зургаас таньсан':', санал болгосон')+'</h3>'+r.rows.map(t=>row(t[0]+(t[2]>1?' × '+t[2]:''),t[1])).join(''):''}
 ${el.length?'<h3>Ханын дэлгээс, мм</h3><div class="els">'+el.map(([s,i])=>`<button class="pic" data-e="${i}" aria-label="${s.tag} ханыг томоор харах"><img alt="${s.tag} ханын дэлгээс"></button>`).join('')+'</div>':''}<div class="nav one"><button data-a="-1">Давхрыг бүтнээр</button></div>${fine}`}
const wallPic=(i,W=900)=>RM.elevation(R,envs[2],[CAD.seq[level],apt,i,W].join(),inn(),inn().sides[i],H(level)-B.slab,level>0,W);
function elevs(){jobs=[];if(!CAD||apt<0)return;const l=level,a=apt;for(const b of document.querySelectorAll('.els [data-e]'))jobs.push(()=>{if(l===level&&a===apt)b.firstChild.src=wallPic(+b.dataset.e)});need()}
function zoom(i){let d=$('#full');if(!d){d=document.createElement('dialog');d.id='full';d.innerHTML='<img alt=""><button class="x">Хаах</button><button class="p" aria-label="Өмнөх хана">‹</button><button class="q" aria-label="Дараагийн хана">›</button><p></p>';document.body.append(d)}
 const r=inn(),L=r.sides.map((s,k)=>k).filter(k=>r.sides[k].tag);const set=k=>{i=k;jobs.push(()=>{d.querySelector('img').src=wallPic(i,1800)});d.querySelector('p').textContent=items(level)[apt].name+', '+r.sides[k].tag+' хана';need()},step=n=>set(L[(L.indexOf(i)+n+L.length)%L.length]);
 d.querySelector('.x').onclick=()=>d.close();d.querySelector('.p').onclick=()=>step(-1);d.querySelector('.q').onclick=()=>step(1);d.onkeydown=e=>{if(e.key==='ArrowLeft')step(-1);if(e.key==='ArrowRight')step(1)};set(i);if(!d.open)d.showModal()}
/* ---------- өрөөн дотор: чирж эргэж харна, шалан дээр дарж эсвэл сумаар явна ---------- */
const EYE=1.5,solidAt=(x,z,m)=>LV(level).st.some(q=>x>q[0]-m&&x<q[2]+m&&z>q[1]-m&&z<q[3]+m)||tav&&LV(level).inner.some(r=>r.items.some(i=>{if(['rug','art','pendant'].includes(i[0])||i[7]>1.2)return false;const c=Math.cos(i[3]),s=Math.sin(i[3]),a=x-i[1],b=z-i[2];return Math.abs(a*c-b*s)<i[4]/2+m&&Math.abs(a*s+b*c)<i[5]/2+m}));
const leafAt=(x,z,m)=>LV(level).ops.some(o=>o[0]===2&&(o[7]||[]).some(([a,b,c,d])=>{const L=(c-a)**2+(d-b)**2,t=Math.max(0,Math.min(1,((x-a)*(c-a)+(z-b)*(d-b))/L));return Math.hypot(x-a-(c-a)*t,z-b-(d-b)*t)<m}));
const clear=(x,z,m)=>[[m,0],[-m,0],[0,m],[0,-m]].every(([a,b])=>ground(x+a,z+b)>=0)&&!solidAt(x,z,m*.8);
const doorAt=(x,z)=>LV(level).ops.some(o=>{if(o[0]===1||o[6])return false;const c=Math.cos(o[5]),s=Math.sin(o[5]),a=x-o[1],b=z-o[2];return Math.abs(a*c-b*s)<o[3]/2-.12&&Math.abs(a*s+b*c)<o[4]/2+.45});
function look(){cam.position.set(inside.x,Y(level)+EYE,inside.z);const c=Math.cos(inside.p);cam.lookAt(inside.x+Math.sin(inside.a)*c,Y(level)+EYE+Math.sin(inside.p),inside.z-Math.cos(inside.a)*c);need()}
function enter(k){const r=LV(level).inner[k],pts=[];let cx=0,cz=0,n=0;for(const[x0,z0,x1,z1]of r.rects){const a=(x1-x0)*(z1-z0);cx+=a*(x0+x1)/2;cz+=a*(z0+z1)/2;n+=a}cx/=n;cz/=n;
 for(const m of[.35,.22,.08]){for(const[x0,z0,x1,z1]of r.rects)for(let x=x0+.1;x<x1;x+=.2)for(let z=z0+.1;z<z1;z+=.2)if(ground(x,z)===k&&clear(x,z,m))pts.push([x,z,Math.hypot(x-cx,z-cz)]);if(pts.length)break}
 const it=r.items.filter(i=>!['rug','art','pendant','plant','lamp'].includes(i[0]));let best=[cx,cz],bs=-1e9;for(const[x,z,d]of pts){const yaw=Math.atan2(cx-x,-(cz-z));let v=Math.min(d,3.4)-(leafAt(x,z,1.1)?2.5:0);for(const i of it){const a=i[1]-x,b=i[2]-z,e=Math.hypot(a,b)||1,f=(a*Math.sin(yaw)-b*Math.cos(yaw))/e;if(f>.72&&e>.8)v+=.25*Math.min(1,i[4]*i[5])+(-(a*Math.sin(i[3])+b*Math.cos(i[3]))/e>.3?.35:0)}if(v>bs){bs=v;best=[x,z]}}
 inside={x:best[0],z:best[1],a:Math.atan2(cx-best[0],-(cz-best[1])),p:-.13};if(flight)flight.dead=1;ctl.enabled=false;apt=k;cam.fov=wide()?66:78;cam.near=.05;frameOff();dress();labels();panel();$('header').hidden=!wide();$('#hint').textContent='Чирж эргэж харна. Шалан дээр дарж эсвэл сумтай товчоор явна.';look()}
function leave(back=true){inside=null;ctl.enabled=true;cam.fov=34;cam.near=.5;frameOff();const g=goal();ctl.target.copy(g.t);cam.position.copy(g.p).add(g.t);dress();if(back){bar();panel();labels()}need()}
function moved(){const k=ground(inside.x,inside.z);if(k>=0&&k!==apt){apt=k;panel()}}
function walk(e){const f={ArrowUp:1,w:1,ArrowDown:-1,s:-1}[e.key]||0,t={ArrowLeft:-1,a:-1,ArrowRight:1,d:1}[e.key]||0;if(!f&&!t)return false;e.preventDefault();if(t)inside.a+=t*.12;else{const s=.22*f,x=inside.x+Math.sin(inside.a)*s,z=inside.z-Math.cos(inside.a)*s,ok=(p,q)=>clear(p,q,.16)||doorAt(p,q);if(ok(x,z)){inside.x=x;inside.z=z}else if(ok(x,inside.z))inside.x=x;else if(ok(inside.x,z))inside.z=z}look();moved();return true}
function step(ev){const b=$('#view').getBoundingClientRect();pt.set((ev.clientX-b.left)/b.width*2-1,1-(ev.clientY-b.top)/b.height*2);ray.setFromCamera(pt,cam);const o=ray.ray.origin,d=ray.ray.direction;if(d.y>-.03)return;const t=(Y(level)-o.y)/d.y;let k=1;
 for(;k>0;k-=.04){const x=o.x+d.x*t*k,z=o.z+d.z*t*k;if(clear(x,z,.2))break}if(k<=0)return;const x0=inside.x,z0=inside.z,x1=o.x+d.x*t*k,z1=o.z+d.z*t*k;let ok=true;for(let q=0;q<=1;q+=.02){const x=x0+(x1-x0)*q,z=z0+(z1-z0)*q;if(ground(x,z)<0&&!doorAt(x,z))ok=false}if(!ok)return;
 const me=inside;tween(500,q=>{if(inside!==me)return;me.x=x0+(x1-x0)*q;me.z=z0+(z1-z0)*q;look()},()=>inside===me&&moved())}
function aptPanel(){const q=items(level)[apt];if(CAD)return cadPanel(q);return`<h2>${head(apt)}</h2><p class="sub">${level+1}-р давхар, ${orts(apt)}</p><div class="big"><div>≈ ${n0(aA(q))} м²<small>өрөөнүүдийн нийт талбай</small></div></div><h3>Өрөөнүүд</h3>${q.rooms.map(r=>row(r[0],'≈ '+rA(r).toFixed(1).replace('.',',')+' м²')).join('')}<div class="nav one"><button data-a="-1">Давхрыг бүтнээр</button></div>${fine}`}
function panel(){$('#panel').innerHTML='<div class="in">'+(apt>=0?aptPanel():level<0?`<h2>Барилгын үзүүлэлт</h2><div class="big"><div>${n0(allArea)} м²<small>нийт талбай</small></div><div>${mm(TOP+PAR)} м<small>өндөр, парапеттай</small></div></div>
 <h3>Хэмжээ</h3>${row('Гадна хэмжээ',mm(B.w).replace(',00','')+' × '+mm(B.d).replace(',00','')+' м')}${CAD?'':row('Зориулалт',OFFICE?'Оффис':'Орон сууц')}${row('Давхар',B.floors)}${OFFICE||CAD?'':row('Айл',nApt)}${row('Нэг давхрын талбай',n0(GA(Math.max(level,0)))+' м²')}${row('1-р давхрын өндөр',mm(B.first)+' м')}${B.floors>1?row('Бусад давхрын өндөр',mm(B.storey)+' м'):''}${CAD?'':row('Орц',NS+', урд талд')}${CAD?'':row('Шат, лифт',NS+' шат, '+NS*B.lifts+' лифт')}
 <h3>Гадна тал</h3>${FACE.map(q=>mat(...q)).join('')}${fine}`
 :`<h2>${level+1}-р давхар</h2><p class="sub">Шалны түвшин +${mm(Y(level)-B.base)} м</p><div class="big"><div>${n0(GA(Math.max(level,0)))} м²<small>нийт талбай</small></div><div>${CAD?items(level).length:homes(level).length||NS}<small>${CAD?'өрөө':homes(level).length?'айл':'орц'}</small></div></div>
 <h3>${CAD?'Өрөөнүүд':homes(level).length?'Айлууд':'Талбайнууд'}</h3>${items(level).map((a,k)=>[a,k]).sort((p,q)=>p[0].ent-q[0].ent||p[1]-q[1]).map(([a,k])=>`<button class="apt" data-a="${k}"><b>${head(k)}</b><small>${orts(k)}</small><span>≈ ${n0(aA(a))} м²</span></button>`).join('')}
 <h3>Энэ давхарт</h3>${row('Давхрын өндөр',mm(H(level))+' м')}${CAD?'':row('Багана',COLS.length+' ш, 500 × 500 мм')}${CAD?'':row('Шат, лифт',NS+' шат, '+NS*B.lifts+' лифт')}<div class="nav"><button data-l="${level-1}" ${level===0?'disabled style="visibility:hidden"':''} aria-label="Доод давхар">↓</button><button data-l="-1">Барилгыг бүтнээр</button><button data-l="${level+1}" ${level===B.floors-1?'disabled style="visibility:hidden"':''} aria-label="Дээд давхар">↑</button></div>${fine}`)+'</div>';$('#panel').scrollTop=0;elevs()}
function bar(){if(yard)yard.tall.visible=!near;$('#lev').innerHTML=`<button data-l="-1" aria-pressed="${level<0}">Гадна тал</button>`+Array.from({length:B.floors},(_,k)=>B.floors-1-k).map(i=>`<button data-l="${i}" aria-pressed="${i===level}" aria-label="${i+1}-р давхар">${wide()?i+1+'-р давхар':i+1}</button>`).join('');$('#lev [aria-pressed=true]')?.scrollIntoView({block:'nearest',inline:'nearest'});
 $('#tent').hidden=$('#tyard').hidden=level>=0;$('#tyard').setAttribute('aria-pressed',yardView);$('header').hidden=near||level>=0&&!wide();$('#tent').setAttribute('aria-pressed',near);$('#tent').textContent=near?'Бүтнээр харах':'Орц руу ойртох';$('#hint').textContent=level<0?'Чирж эргүүлнэ. Давхар дээр дарж дотрыг нь нээнэ.':CAD?'Өрөө дээр дарж хэмжээг нь үзнэ.':homes(level).length?'Айл дээр дарж өрөөнүүдийг нь үзнэ.':'Талбай дээр дарж дэлгэрэнгүйг нь үзнэ.'}
function go(l){if(inside)leave(false);const ch=l!==level;hot=null;near=yardView=false;apt=-1;level=l;mark();bar();panel();if(!ready)return;dress();if(ch)show();labels();fly();$('#lev [aria-pressed=true]').scrollIntoView({block:'nearest',inline:'center'})}
const open=k=>{if(inside)leave(false);apt=k;$('header').hidden=k>=0||!wide();mark();panel();labels();fly(800)};
document.addEventListener('click',e=>{const a=e.target.closest('[data-a]');if(a)return open(+a.dataset.a);const b=e.target.closest('[data-l]');if(b)return go(+b.dataset.l);if(e.target.closest('[data-in]'))return enter(apt);const p=e.target.closest('[data-e]');if(p)zoom(+p.dataset.e)});
$('#tfur').onclick=e=>{tav=!tav;e.currentTarget.setAttribute('aria-pressed',tav);dress()};
$('#tfull').onclick=e=>{full=!full;e.currentTarget.setAttribute('aria-pressed',full);dress()};
$('#tin').onclick=()=>leave();
$('#tnight').onclick=e=>{night=!night;e.currentTarget.setAttribute('aria-pressed',night);mode()};
$('#tdim').onclick=e=>{dims=!dims;e.currentTarget.setAttribute('aria-pressed',dims);labels()};
$('#tyard').onclick=()=>{yardView=!yardView;near=false;bar();labels();fly(1300)};
$('#tent').onclick=()=>{yardView=false;near=!near;bar();labels();fly()};
addEventListener('keydown',e=>{if($('#full')?.open)return;if(inside&&walk(e))return;if(e.key==='Escape'){if(inside)return leave();if(apt>=0)open(-1);else if(level>=0||near||yardView)go(-1)}});
const ray=new T.Raycaster(),pt=new T.Vector2();
const pick=ev=>{const b=$('#view').getBoundingClientRect();pt.set((ev.clientX-b.left)/b.width*2-1,1-(ev.clientY-b.top)/b.height*2);ray.setFromCamera(pt,cam);if(level>=0){const y=Y(level)+.3,o=ray.ray.origin,d=ray.ray.direction,t=(y-o.y)/d.y,x=o.x+d.x*t,z=o.z+d.z*t;return t>0?ground(x,z):-1}const h=ray.intersectObjects(hit)[0];return h?h.object.userData.i:null};

bar();panel();
function start(){
 if(!R){$('#wait').hidden=false;$('#wait').textContent='Энэ хөтөч 3D загварыг харуулж чадахгүй байна.';return}
 $('#view').append(R.domElement);R.setPixelRatio(Math.min(devicePixelRatio,2));R.toneMapping=T.NeutralToneMapping;R.shadowMap.enabled=true;R.shadowMap.type=T.PCFShadowMap;R.shadowMap.autoUpdate=false;
 for(let i=0;i<B.floors;i++)build(i);roof();outside();if(CAD)[...new Set(CAD.seq)].forEach(q=>plan(CAD.seq.indexOf(q)));else{plan(0);plan(1)}scene.add(planG,selG);
 const pm=new T.PMREMGenerator(R);skies=[sky(0),sky(1)];envs=skies.map(s=>pm.fromEquirectangular(s).texture);if(CAD){R.localClippingEnabled=true;envs.push(pm.fromScene(new T.RoomEnvironment(),.04).texture)}
 sun.position.set(-48,78,58);sun.castShadow=true;sun.shadow.mapSize.set(4096,4096);Object.assign(sun.shadow.camera,{left:-(W2+48),right:W2+48,top:TOP+34,bottom:-(D2+48),near:5,far:330});sun.shadow.bias=-.0006;sun.shadow.normalBias=.08;scene.add(sun,sun.target,amb,...pts);
 ctl=new T.OrbitControls(cam,R.domElement);Object.assign(ctl,{enableDamping:!calm,dampingFactor:.09,minDistance:CAD?3:9,maxDistance:420*FAR,maxPolarAngle:1.53});ctl.addEventListener('change',()=>need());ctl.addEventListener('start',()=>{if(flight)flight.dead=1});
 const resize=()=>{const[w,h]=size();document.documentElement.style.setProperty('--lb',h-$('#lev').getBoundingClientRect().bottom+'px');R.setSize(w,h);cam.aspect=w/h;frameOff();bar();if(inside)return look();const g=goal();ctl.target.copy(g.t);cam.position.copy(g.p).add(g.t);ctl.update();need()};resize();new ResizeObserver(resize).observe($('#view'));
 dress();mode();ready=true;labels();
 let down=null,wait=null,last=null;const el=R.domElement;
 el.addEventListener('pointerdown',e=>{down=[e.clientX,e.clientY];if(inside){last=down;el.setPointerCapture(e.pointerId)}});
 el.addEventListener('pointermove',e=>{if(!inside||!last||!e.buttons)return;const k=cam.fov/size()[1]*Math.PI/180*1.15;inside.a-=(e.clientX-last[0])*k;inside.p=Math.max(-1.2,Math.min(1.1,inside.p+(e.clientY-last[1])*k));last=[e.clientX,e.clientY];look()});
 el.addEventListener('pointerup',e=>{if(down&&Math.hypot(e.clientX-down[0],e.clientY-down[1])<7&&inside)step(e);else if(down&&!inside&&Math.hypot(e.clientX-down[0],e.clientY-down[1])<7){const h=pick(e);if(level>=0){if(h>=0&&h!==apt)open(h)}else if(h!==null)go(h)}down=null});
 el.addEventListener('pointermove',e=>{if(e.pointerType!=='mouse'||e.buttons||wait||level>=0)return;wait=requestAnimationFrame(()=>{wait=null;if(tweens.length)return;const h=pick(e);if(h!==hot){hot=h;el.style.cursor=h===null?'':'pointer';labels()}})});
 el.addEventListener('pointerleave',()=>{if(hot!==null){hot=null;labels()}});
 requestAnimationFrame(loop);window.__app={go,open,enter,step,zoom,jobs:()=>jobs.length,inside:()=>inside,set:(a,p)=>{inside.a=a;inside.p=p;look()},cam:(a,b)=>{cam.position.set(...a);ctl.target.set(...b);ctl.update();need()}}}
function loop(){requestAnimationFrame(loop);if(document.hidden)return;
 for(const t of[...tweens]){const k=Math.min(1,(performance.now()-t.t0)/t.ms);t.f(ease(k));if(k===1){tweens.splice(tweens.indexOf(t),1);t.end?.()}need()}
 if(!inside)ctl.update();if(jobs.length&&!tweens.length){jobs.shift()();need(jobs.length?1:2)}if(dirty>0){dirty--;R.render(scene,cam);layout()}}
start();
}
