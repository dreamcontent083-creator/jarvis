/* Гадна тохижилт: мод, зүлэг, явган зам, зогсоол, тоглоомын талбай, хашаа. Байшин (viewer.html), олон давхар барилга (tower.html) хоёулаа хэрэглэнэ.
   land(T, o): o = {kind:'house'|'block', w, d, doors:[[тал, төв]], cars, fence}. Барилга голдоо, урд тал нь +z. → {all, tall, night(асаах)} */
function land(T,o){
 const all=new T.Group(),low=new T.Group(),tall=new T.Group();all.add(low,tall);
 let s=17;const rnd=()=>(s=(s*16807)%2147483647)/2147483647,W=o.w/2,D=o.d/2;
 const M=(c,r=.9,m=0,x={})=>new T.MeshStandardMaterial({color:c,roughness:r,metalness:m,...x});
 const m={lawn:M(0x86a062,1),lawn2:M(0x7a9558,1),pave:M(0xcac5bb,.95),slab:M(0xb3aca0,.95),road:M(0x585b5e,.95),line:M(0xf1f1ec,.8),leaf:M(0x5f7d4e,1),leaf2:M(0x78925a,1),fir:M(0x3f6048,1),bush:M(0x6b8a4e,1),bark:M(0x6b4f38,1),
  wood:M(0xa77a4d,.8),dark:M(0x34383b,.6),white:M(0xeeeeea,.6),steel:M(0x9da3a6,.4,.6),rubber:M(0xc46a45,1),rubber2:M(0xe0a65a,1),court:M(0x4f7f92,1),sand:M(0xdcc79a,1),red:M(0xb9483c,.6),blue:M(0x3f6f9f,.6),yellow:M(0xe0b03c,.6),glass:M(0x2c383e,.1,.6),skin:M(0xc79a78,.9),soil:M(0x6d5640,1),rose:M(0xc9667a,.9),lila:M(0x8f7fc0,.9),lamp:new T.MeshBasicMaterial({color:0xf4efe2})};
 const cube=new T.BoxGeometry(1,1,1),disc=new T.CylinderGeometry(1,1,1,40),pole=new T.CylinderGeometry(1,1,1,10),cone=new T.ConeGeometry(1,1,12),ball=new T.SphereGeometry(1,12,9),ico=new T.IcosahedronGeometry(1,3);
 {const p=ico.attributes.position,v=new T.Vector3();for(let i=0;i<p.count;i++){v.fromBufferAttribute(p,i);const n=v.clone();v.multiplyScalar(1+.13*Math.sin(v.x*7+v.y*5)*Math.cos(v.z*6));p.setXYZ(i,v.x,v.y,v.z);ico.attributes.normal.setXYZ(i,n.x,n.y,n.z)}}
 const L=new Map(),put=(g,geo,mat,a,cast=true)=>{const k=[g===tall,geo.uuid,mat.uuid,cast].join();if(!L.has(k))L.set(k,{g,geo,mat,cast,list:[]});L.get(k).list.push(a)};
 /* [x, y доод ирмэг, z, өргөн, өндөр, гүн, эргэлт] */
 const box=(mt,x,y,z,w,h,d,r=0,g=low)=>put(g,cube,m[mt],[x,y+h/2,z,w,h,d,r]),flat=(mt,x,z,w,d,y=0,r=0)=>put(low,cube,m[mt],[x,y-.03,z,w,.06,d,r],false);
 const cyl=(mt,x,y,z,r,h,g=low)=>put(g,pole,m[mt],[x,y+h/2,z,r,h,r,0]),pad=(mt,x,z,rx,rz,y)=>put(low,disc,m[mt],[x,y-.03,z,rx,.06,rz,0],false),orb=(mt,x,y,z,r,g=low)=>put(g,ball,m[mt],[x,y,z,r,r,r,0]);
 const tree=(x,z,k=1)=>{put(tall,pole,m.bark,[x,1.35*k,z,.12*k,2.7*k,.12*k,0]);for(let i=0;i<5;i++)put(tall,ico,m[i%2?'leaf':'leaf2'],[x+(rnd()-.5)*1.7*k,(3.1+rnd()*1.9)*k,z+(rnd()-.5)*1.7*k,(1+rnd()*.6)*k,(1+rnd()*.5)*k,(1+rnd()*.6)*k,rnd()*6])};
 const fir=(x,z,k=1)=>{put(tall,pole,m.bark,[x,.5*k,z,.12*k,k,.12*k,0]);for(let i=0;i<4;i++)put(tall,cone,m.fir,[x,(1.7+i*1.15)*k,z,(1.5-i*.33)*k,1.9*k,(1.5-i*.33)*k,i])};
 const bush=(x,z,k=.5)=>put(low,ico,m.bush,[x,k*.65,z,k,k*.8,k,rnd()*6]);
 const bed=(x,z,w,d)=>{box('slab',x,0,z,w,.28,d);box('soil',x,.02,z,w-.2,.3,d-.2);const n=Math.max(2,Math.round(w*d*1.6));for(let i=0;i<n;i++){const a=x+(rnd()-.5)*(w-.6),b=z+(rnd()-.5)*(d-.5);i%3?orb(['rose','lila','yellow','white'][i%4],a,.45+rnd()*.12,b,.1+rnd()*.05):put(low,ico,m.bush,[a,.5,b,.3,.28,.3,i])}};
 const bench=(x,z,r=0)=>{const c=Math.cos(r),q=Math.sin(r),P=(u,v)=>[x+u*c+v*q,z-u*q+v*c];const b=(mt,u,y,v,w,h,d)=>{const[a,e]=P(u,v);box(mt,a,y,e,w,h,d,r)};b('wood',0,.42,0,1.7,.06,.45);b('wood',0,.55,-.24,1.7,.35,.05);b('dark',-.65,0,0,.08,.42,.4);b('dark',.65,0,0,.08,.42,.4)};
 const lights=[],lamp=(x,z,h=4)=>{cyl('dark',x,0,z,.05,h);box('dark',x,h,z,.5,.05,.5);put(low,cube,m.lamp,[x,h-.1,z,.38,.18,.38,0],false);lights.push([x,h,z])};
 const car=(x,z,r,c)=>{const C=Math.cos(r),S=Math.sin(r),b=(mt,u,y,w,h,d,v=0)=>box(mt,x+u*C+v*S,y,z-u*S+v*C,w,h,d,r);b(c,0,.32,4.4,.55,1.78);b('glass',-.15,.87,2.5,.5,1.56);b(c,-.15,1.37,2.2,.05,1.5);for(const u of[-1.35,1.35])for(const v of[-.82,.82])b('dark',u,.02,.62,.62,.18,v)};
 const man=(x,z,c)=>{box('dark',x,0,z,.3,.8,.2);box(c,x,.8,z,.42,.62,.24);orb('skin',x,1.58,z,.12)};
 const paint=['white','steel','dark','red','blue'];

 if(o.kind==='house'){
  const X=W+7,Zf=D+9,Zb=D+8,side={front:[0,1],back:[0,-1],left:[-1,0],right:[1,0]};
  put(low,cube,m.lawn,[0,-.16,(Zf-Zb)/2,2*X,.3,Zf+Zb,0]);
  const doors=o.doors.filter(q=>q[2]!=='garage'),main=doors.find(q=>q[0]==='front')||doors[0],gx=main?(main[0]==='front'?main[1]:0):0,gar=o.doors.find(q=>q[2]==='garage'&&q[0]==='front'),cx=gar?gar[1]:(gx>0?-1:1)*(W+3.6);
  flat('slab',0,(0),o.w+1.6,o.d+1.6,.01);                     // хаяавч
  if(main){const[a,b]=side[main[0]];if(b===1)flat('pave',gx,(D+Zf)/2+.4,1.8,Zf-D-.8,.03);else{const px=a?a*(W+2.2):main[1],pz=a?-main[1]:-(D+2.2),e=(px>0?1:-1)*(W+2.2);
    flat('pave',a?a*(W+1.2):px,a?pz:-(D+1.4),a?2.6:1.8,a?1.8:2.8,.03);if(!a)flat('pave',(px+e)/2,-(D+2.2),Math.abs(px-e)+1.6,1.6,.031);flat('pave',e,((a?pz:-(D+2.2))+Zf)/2,1.6,Zf-(a?pz:-(D+2.2)),.032)}}
  const gate=main&&main[0]!=='front'?((main[0]==='left'||main[0]==='back'&&main[1]<=0)?-1:1)*(W+2.2):gx;
  const cz=gar?D+4.6:D+1,cl=gar?Zf-D:Zf-D+7;flat('slab',cx,Zf-cl/2,3.6,cl,.035);car(cx,gar?D+4.8:D-.5,Math.PI/2,'steel');
  for(const sx of[-1,1])for(const q of[[-W*.55,0],[W*.55,0]]){const x=q[0];if(sx<0||main&&main[0]==='front'&&Math.abs(x-gx)<2.6||gar&&Math.abs(x-cx)<3.4)continue;bed(x,D+1.6,Math.min(3.2,o.w*.24),.9)}
  // ар талын тавцан
  const px=main&&main[0]==='back'?(main[1]>0?-W*.5:W*.5):0;flat('wood',px,-(D+4.6),4.6,3.6,.05);cyl('dark',px,0,-(D+4.6),.04,2.5);put(low,cone,m.rubber2,[px,2.5,-(D+4.6),1.6,.5,1.6,0]);cyl('wood',px,.7,-(D+4.6),.6,.06);cyl('dark',px,0,-(D+4.6),.08,.7);for(let i=0;i<4;i++){const a=.8+i*1.57;box('white',px+Math.cos(a)*1.05,0,-(D+4.6)+Math.sin(a)*1.05,.45,.45,.45,-a)}
  // хашаа, хаалга
  const gaps=[[gate-1,gate+1],[cx-1.9,cx+1.9]],post=(x,z)=>box('dark',x,0,z,.1,1.35,.1),run=(x0,z0,x1,z1)=>{const l=Math.hypot(x1-x0,z1-z0),n=Math.max(1,Math.round(l/.16)),v=x1===x0;for(let i=0;i<=n;i++){const t=i/n;if(i%14===0||i===n)post(x0+(x1-x0)*t,z0+(z1-z0)*t);else box('wood',x0+(x1-x0)*t,.08,z0+(z1-z0)*t,v?.03:.1,1.15,v?.1:.03)}for(const y of[.3,.95])box('wood',(x0+x1)/2,y,(z0+z1)/2,v?.05:l,.07,v?l:.05)};
  const E=.2;run(-X+E,-Zb+E,X-E,-Zb+E);run(-X+E,-Zb+E,-X+E,Zf-E);run(X-E,-Zb+E,X-E,Zf-E);let at=-X+E;for(const[a,b]of gaps.map(q=>[Math.max(q[0],-X+E),Math.min(q[1],X-E)]).sort((a,b)=>a[0]-b[0])){if(a>at+.3)run(at,Zf-E,a,Zf-E);at=Math.max(at,b)}if(at<X-E-.3)run(at,Zf-E,X-E,Zf-E);
  tree(-X+2.6,-Zb+2.8,1.15);tree(X-2.4,-Zb+3,1);tree(-cx/Math.abs(cx||1)*(X-1.7),Zf-1.8,.5);fir(-X+2.2,0,.85);fir(-X+2.4,-4.2,1.05);fir(X-1.9,-2.5,cx>0?.6:.95);
  for(let i=0;i<9;i++){const x=-X+1+i*(2*X-2)/8;bush(x,-Zb+1,.42+rnd()*.2)}for(const k of[-1,1])for(let i=0;i<3;i++)bush(k*(W+1.3),-D+1+i*2.1,.36+rnd()*.14);
  lamp(gate+1.5,Zf-1.1,2.2);if(Math.abs(cx)<X-2.4)lamp(cx-2.3*Math.sign(cx),D+2.4,2.2);
 }else{
  const road=D+23,walk=D+17,X=W+46,back=-D-52,ax=W+9.5,lot=ax+3.4,py=-D-22;           // ax: орох зам, lot: зогсоол
  put(low,cube,m.lawn,[0,-.21,(road+back)/2+6,2*X+60,.4,road-back+60,0],false);
  flat('road',0,road,2*X+60,8,.01);for(let x=-X-26;x<X+26;x+=6.2)flat('line',x,road,2.6,.14,.022);flat('pave',0,walk,2*X+60,3,.02);
  flat('slab',0,0,o.w+3.6,o.d+3.6,.03);flat('pave',0,D+8,o.w+8,14.6,.022);                   // урд талбай
  flat('road',ax,(road-4+py-9)/2,6.4,road-4-(py-9),.026);
  // машины зогсоол
  const n=Math.floor((walk-5-(-D-9))/2.6);for(let i=0;i<n;i++){const z=walk-5.5-i*2.6;if(i<n)flat('slab',lot+2.6,z,5.2,2.6,.024);flat('line',lot+2.6,z+1.3,5,.1,.032);if(rnd()<.62)car(lot+2.7,z,rnd()<.5?0:Math.PI,paint[Math.floor(rnd()*5)])}flat('line',lot+2.6,walk-5.5-n*2.6+1.3,5,.1,.032);
  for(let i=0;i<Math.ceil(n/4);i++){tree(lot+7.8,walk-6-i*10.4,1+rnd()*.25);bush(lot+6.4,walk-11-i*10.4,.6)}
  // урд тал: цэцгийн мандал, сандал, гэрэл
  const ds=o.doors.map(q=>q[1]).sort((a,b)=>a-b),edges=[-W-2,...ds,W+2];for(let i=0;i<edges.length-1;i++){const a=edges[i]+(i?4.6:0),b=edges[i+1]-(i<edges.length-2?4.6:0),w=b-a;if(w<2.4)continue;const k=Math.max(1,Math.round(w/9));for(let j=0;j<k;j++){const c=a+w*(j+.5)/k,q=Math.min(6,w/k-1.4);bed(c,D+7.2,q,1.7);bench(c,D+9.2,0);bench(c,D+5.2,Math.PI)}}
  for(const x of[...ds.flatMap(x=>[x-3.9,x+3.9]),-W-1,W+1])lamp(x,D+11.6,4);
  const free=x=>ds.every(q=>Math.abs(q-x)>5.5)&&Math.abs(x-ax)>5;for(let x=-X+4;x<X;x+=8.5)if(free(x)&&(Math.abs(x)>W*.8||o.low))tree(x,walk-2.6,.95+rnd()*.3);for(let x=-X;x<X+20;x+=9.5)tree(x,road+7+rnd()*2,1.1+rnd()*.4);
  // ар хашаа: тоглоомын талбай, спорт талбай, явган зам
  const gx=-W*.45-4,sx=Math.min(W*.5+2,ax-14);
  flat('pave',(-W-6+ax-3.2)/2,-D-7,ax-3.2+W+6,2.4,.028);flat('pave',-W-6,(D+8-D-37)/2,2.4,2*D+45,.027);flat('pave',(-W-6+ax-3.2)/2,py-15,ax-3.2+W+6,2.4,.028);flat('pave',(gx+sx)/2+1,py,2.2,28,.027);
  if(o.office){pad('pave',gx,py,7.4,6,.045);for(let q=0;q<6;q++){const a=q*Math.PI/3;bench(gx+Math.cos(a)*4.6,py+Math.sin(a)*3.6,Math.PI/2-a)}tree(gx,py,1.2);man(gx+2.4,py+.8,'blue');man(gx-2.2,py-1.4,'white')}else{
  pad('rubber',gx,py,8.4,6.6,.045);pad('rubber2',gx-2.6,py+1.6,3.2,2.8,.055);
  // гулсуур
  {const x=gx+2.6,z=py-1.8;for(const a of[-.7,.7])for(const b of[-.7,.7])cyl('blue',x+a,0,z+b,.06,2.7);box('wood',x,1.5,z,1.5,.08,1.5);put(low,cone,m.red,[x,3.05,z,1.3,.9,1.3,.4]);const t=new T.Mesh(cube,m.yellow);t.scale.set(3.2,.08,.62);t.position.set(x+2.1,.86,z);t.rotation.z=-.44;t.castShadow=true;low.add(t);for(let i=0;i<5;i++)box('blue',x-.95-.1*(4-i),.25+i*.28,z,.1,.05,.7)}
  // савлуур
  {const x=gx-3,z=py-3;for(const a of[-1.7,1.7])for(const b of[-.7,.7]){const t=new T.Mesh(pole,m.red);t.scale.set(.05,2.5,.05);t.position.set(x+a,1.18,z+b/2);t.rotation.x=-b*.42;t.castShadow=true;low.add(t)}box('red',x,2.3,z,3.5,.08,.08);for(const a of[-.75,.75]){box('dark',x+a,.45,z,.5,.05,.2);for(const b of[-.22,.22])box('steel',x+a+b,.48,z,.02,1.85,.02)}}
  // элсний талбай, дүүжин
  box('wood',gx-2.6,.02,py+1.6,2.8,.25,2.4);box('sand',gx-2.6,.06,py+1.6,2.5,.23,2.1);{const x=gx+1.8,z=py+3;cyl('dark',x,0,z,.12,.5);const t=new T.Mesh(cube,m.blue);t.scale.set(3,.08,.28);t.position.set(x,.55,z);t.rotation.z=.16;t.castShadow=true;low.add(t)}
  man(gx+.2,py+.4,'yellow');man(gx-5.4,py-.8,'blue');bench(gx-6.6,py+6.4,Math.PI);bench(gx+3.6,py+7,Math.PI);}
  if(sx-gx>17){flat('court',sx,py,15,9,.045);for(const[a,b,c,d]of[[0,-4.2,14.2,.08],[0,4.2,14.2,.08],[-7.1,0,.08,8.4],[7.1,0,.08,8.4],[0,0,.08,8.4]])flat('line',sx+a,py+b,c,d,.052);pad('line',sx,py,1.3,1.3,.05);pad('court',sx,py,1.22,1.22,.054);for(const k of[-1,1]){cyl('dark',sx+k*7.6,0,py,.07,3);box('white',sx+k*7.3,2.6,py,.06,.95,1.6);box('red',sx+k*7,2.75,py,.5,.04,.5)}}
  for(const[x,z]of[[gx-9,py+7],[gx+7,py+8.4],[sx,py-7],[sx+3,py+8.4]])lamp(Math.min(x,ax-5),z,4);
  for(let x=-X+2;x<X+16;x+=6.4){const k=rnd();(k<.45?fir:tree)(x+rnd()*2,back+16+rnd()*12,1.1+rnd()*.6)}
  for(let i=0;i<8;i++){(i%3?tree:fir)(-W-15-rnd()*14,D+6-i*8.4,1+rnd()*.5);if(i<5)tree(lot+17+rnd()*10,D+6-i*11,1.1+rnd()*.5)}
  for(let i=0;i<9;i++){const x=-W-3+i*(ax+W-3)/8;if(x<ax-5)(i%2?bush(x,-D-9.6,.7):tree(x,-D-10.6,.85))}for(let i=0;i<14;i++)bush(-W-8.4,D+8-i*2.6,.62);
  let k=0;for(const x of ds)for(const[a,b]of[[-2.6,7],[2.2,9.4]])man(x+a+rnd()*2,D+b,['blue','red','white','steel','yellow'][k++%5]);man(-W*.3,walk+.4,'red');man(W*.2,walk-.4,'white');car(-W-4,road+2,0,'white');car(W*.4,road-2,Math.PI,'red');car(ax+1.6,-D+2,Math.PI/2,'blue');
 }
 const q=new T.Object3D();for(const e of L.values()){const I=new T.InstancedMesh(e.geo,e.mat,e.list.length);e.list.forEach((a,i)=>{q.position.set(a[0],a[1],a[2]);q.scale.set(a[3],a[4],a[5]);q.rotation.y=a[6]||0;q.updateMatrix();I.setMatrixAt(i,q.matrix)});I.castShadow=e.cast;I.receiveShadow=true;I.frustumCulled=false;e.g.add(I)}
 return{all,low,tall,lights,night(k){m.lamp.color.set(k?0xffd9a0:0xf4efe2)}}}
