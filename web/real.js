/* Бодит харагдах байдал: материалын хээ, тэнгэр, навч, цонхны цаадах өрөө, шилэн фасад, зогсох үед нарийсдаг зөөлөн сүүдэр.
   Байшин (viewer.html), олон давхар барилга (tower.html), гадна тохижилт (land.js) хэрэглэнэ. Зургийн файл татахгүй, бүгдийг хөтөч өөрөө бодно. */
function real(T){
 let s=5;const rnd=()=>(s=(s*16807)%2147483647)/2147483647;
 const small=Math.min(innerWidth,innerHeight)<620||/Mobi|Android/i.test(navigator.userAgent);

 /* ---------- давтагдах шуугиан: R том толбо, G дунд, B ширхэг, A судал ---------- */
 const NZ=(()=>{const n=256,o=new Uint8Array(n*n*4),layer=(f0,oct,gain)=>{const out=new Float32Array(n*n);let a=1,sum=0,f=f0;for(let k=0;k<oct;k++,f*=2,a*=gain){const g=new Float32Array(f*f);for(let i=0;i<g.length;i++)g[i]=rnd();sum+=a;
    for(let y=0;y<n;y++){const v=y*f/n,j=v|0,q=v-j,w=q*q*(3-2*q),r0=j%f*f,r1=(j+1)%f*f;for(let x=0;x<n;x++){const u=x*f/n,i=u|0,p=u-i,e=p*p*(3-2*p),i1=(i+1)%f;out[y*n+x]+=a*((g[r0+i]*(1-e)+g[r0+i1]*e)*(1-w)+(g[r1+i]*(1-e)+g[r1+i1]*e)*w)}}}
   let lo=9,hi=-9;for(const v of out){lo=Math.min(lo,v);hi=Math.max(hi,v)}return out.map(v=>(v-lo)/(hi-lo))};
  [layer(4,5,.5),layer(24,4,.6),layer(128,2,.8),layer(8,4,.75)].forEach((c,k)=>{for(let i=0;i<n*n;i++)o[i*4+k]=c[i]*255});
  const t=new T.DataTexture(o,n,n);t.wrapS=t.wrapT=T.RepeatWrapping;t.magFilter=T.LinearFilter;t.minFilter=T.LinearMipmapLinearFilter;t.generateMipmaps=true;t.anisotropy=8;t.needsUpdate=true;return{value:t}})();

 /* ---------- гадаргуугийн хээ. q: гадаргуу дээрх метр, px: нэг цэгийн хэмжээ, C өнгө, H өндөр (м), K барзгар ---------- */
 const ROW=(w,h,j)=>`vec2 u=q/vec2(${w},${h});float rw=floor(u.y);u.x+=mod(rw,2.)*.5;vec2 f=fract(u),id=floor(u);vec2 e=vec2(${j})/vec2(${w},${h}),aa=px/vec2(${w},${h});vec2 m2=smoothstep(e-aa,e+aa,f)*smoothstep(e-aa,e+aa,1.-f);float m=m2.x*m2.y,tn=hs(id);`;
 const SK={
  stucco:'vec4 a=N(q*.8),b=N(q*.11);float st=N(vec2(q.x*.55,q.y*.035)).r;C*=.93+.1*b.r+.06*(a.g-.5);C*=1.-.07*smoothstep(.55,.85,st);C*=mix(vec3(.8,.78,.75),vec3(1.),smoothstep(-.1,.75,vW.y+b.g*.5-.25));H=(a.g*.6+a.b*.4)*.0035*near(.02);',
  batten:'float bd=floor(q.x/.15),r=hs(vec2(bd,3.));vec4 a=N(vec2(q.x*1.9+r*5.,q.y*.1+r)),b=N(vec2(q.x*7.,q.y*.35+r));C*=(.72+.4*r)*(.72+.5*a.g)*(.9+.2*b.b);H=(a.g+b.b*.5)*.0016*near(.03);K=.85+.4*a.g;',
  seam:'vec4 a=N(q*.09),b=N(q*vec2(.5,.13));C*=.86+.3*a.r;H=b.r*.012*near(.5);K=.75+.55*a.g;',
  brick:ROW('.26','.077','.006')+'vec4 a=N(q*1.7);C=mix(vec3(.42,.4,.37)*(.8+.3*a.g),C*(.68+.5*tn)*(.8+.4*a.g),m);H=(m*.006+a.b*.0015)*near(.03);K=1.;',
  stone:ROW('.6','.3','.007')+'vec4 a=N(q*.9);C=mix(C*.45,C*(.75+.5*tn)*(.7+.6*a.g),m);H=(m*.006+a.g*.006)*near(.05);',
  panel:ROW('2.4','.6','.007')+'vec4 a=N(q*.2);C=mix(C*.25,C*(.93+.1*tn)*(.95+.1*a.g),m);H=m*.006*near(.1);',
  wood:'vec3 ax=normalize(vA),cr=normalize(cross(ax,abs(dot(ax,vN))>.9?vec3(1.,.01,0.):vN));vec2 w=vec2(dot(vW,cr),dot(vW,ax))+vI*9.;vec4 a=N(w*vec2(3.,.16)),b=N(w*vec2(9.,.5));C*=(.7+.45*vI)*(.62+.62*a.g)*(.88+.24*b.b);H=(a.g+b.b*.4)*.0018*near(.03);',
  deck:'float bd=floor(q.x/.14),r=hs(vec2(bd,3.)),f=fract(q.x/.14);vec4 a=N(vec2(q.x*2.2+r*5.,q.y*.14+r));float g=smoothstep(.0,.05+px*4.,min(f,1.-f));C*=(.75+.4*r)*(.65+.6*a.g)*(.35+.65*g);H=(g*.006+a.g*.0015)*near(.05);',
  grass:'vec4 a=N(q*.043),b=N(q*.31),c=N(q*1.9);float d=clamp(b.g*.55+c.g*.6-.1,0.,1.);C*=mix(vec3(.5,.56,.42),vec3(1.3,1.24,1.15),d);C=mix(C,C*vec3(1.4,1.15,.8),smoothstep(.5,.8,a.r)*.6);C*=.84+.32*a.g;H=(c.g*.03+c.b*.012)*near(.12);K=1.;',
  pave:ROW('.4','.2','.004')+'vec4 a=N(q*1.3),b=N(q*.09);C=mix(C*.42,C*(.82+.26*tn)*(.86+.22*a.b),m)*(.84+.3*b.r);H=(m*.004+a.b*.0012)*near(.03);',
  slab:'vec2 u=q/1.2,f=fract(u);float g=min(min(f.x,1.-f.x),min(f.y,1.-f.y))*1.2;vec4 a=N(q*1.1),b=N(q*.13);C*=(.78+.36*b.r)*(.9+.2*a.b);C*=.55+.45*smoothstep(.002,.008+px,g);H=(smoothstep(.0,.012,g)*.004+a.b*.001)*near(.03);',
  road:'vec4 a=N(q*2.3),b=N(q*.07),c=N(q*.4);C*=(.72+.5*a.b)*(.8+.4*b.r);C*=1.-.3*smoothstep(.02,.0,abs(c.a-.5))*b.g;H=a.b*.004*near(.03);',
  city:'vec2 u=q/vec2(3.3,3.1),f=fract(u),id=floor(u);vec4 a=N(q*.13);C*=.85+.25*a.r;if(wn.y<.6){float w=step(.24,f.x)*step(f.x,.76)*step(.3,f.y)*step(f.y,.8),t=hs(id+vI*7.);C=mix(C,mix(vec3(.05,.07,.09),vec3(.22,.26,.3),t),w);K=mix(1.,.1,w);cityL=w*step(.55,t);}',
  conc:'vec4 a=N(q*.7),b=N(q*.1);C*=(.84+.26*b.r)*(.92+.16*a.g);H=a.b*.001*near(.02);',
  soil:'vec4 a=N(q*2.);C*=.5+.9*a.g;H=a.g*.03*near(.05);',
  bark:'vec4 a=N(vec2((vW.x+vW.z)*2.6,vW.y*.45));C*=.45+1.*a.g;H=a.g*.02*near(.05);K=1.;',
  metal:'vec4 a=N(q*.4);C*=.92+.14*a.r;K=.8+.4*a.g;'};
 const paneU={eve:{value:0}};
 function skin(m,kind){if(!SK[kind])return m;
  m.onBeforeCompile=h=>{h.uniforms.nz=NZ;
   h.vertexShader=h.vertexShader.replace('#include <common>','#include <common>\nvarying vec3 vW,vN,vA;varying float vI;').replace('#include <begin_vertex>',`#include <begin_vertex>
    mat4 iM=mat4(1.);\n#ifdef USE_INSTANCING\niM=instanceMatrix;\n#endif
    iM=modelMatrix*iM;vec4 w4=iM*vec4(position,1.);vW=w4.xyz;vec3 ls=vec3(length(iM[0].xyz),length(iM[1].xyz),length(iM[2].xyz));vN=mat3(iM)*(normal/(ls*ls));
    vA=ls.y>=ls.x&&ls.y>=ls.z?iM[1].xyz:ls.x>=ls.z?iM[0].xyz:iM[2].xyz;vI=fract(dot(iM[3].xyz,vec3(12.98,7.31,5.17)));`);
   h.fragmentShader=h.fragmentShader.replace('#include <common>',`#include <common>\nuniform sampler2D nz;varying vec3 vW,vN,vA;varying float vI;vec4 N(vec2 p){return texture2D(nz,p);}float hs(vec2 p){return fract(sin(dot(p,vec2(41.3,289.1)))*4371.5);}`)
    .replace('#include <color_fragment>',`#include <color_fragment>\nfloat H=0.,K=1.,cityL=0.;{vec3 wn=abs(normalize(vN));vec2 q=wn.y>.6?vW.xz:wn.x>wn.z?vW.zy:vW.xy;float px=length(fwidth(vW));vec3 C=diffuseColor.rgb;\n${SK[kind].replace(/near\(([^)]+)\)/g,'clamp(1.6-px/$1*1.6,0.,1.)')}\ndiffuseColor.rgb=C;}`)
    .replace('#include <roughnessmap_fragment>','#include <roughnessmap_fragment>\nroughnessFactor=clamp(roughnessFactor*K,.03,1.);')
    .replace('#include <normal_fragment_maps>',`#include <normal_fragment_maps>\n{vec3 sx=dFdx(-vViewPosition),sy=dFdy(-vViewPosition),r1=cross(sy,normal),r2=cross(normal,sx);float dt=dot(sx,r1);vec3 gr=sign(dt)*(dFdx(H)*r1+dFdy(H)*r2);normal=normalize(abs(dt)*normal-gr+normal*1e-9);}`)};
  if(kind==='city'){const f=m.onBeforeCompile;m.onBeforeCompile=h=>{f(h);h.uniforms.eve=paneU.eve;h.fragmentShader=h.fragmentShader.replace('#include <common>','#include <common>\nuniform float eve;').replace('#include <emissivemap_fragment>','#include <emissivemap_fragment>\ntotalEmissiveRadiance+=vec3(1.,.62,.3)*cityL*eve*.8;')}}
  m.customProgramCacheKey=()=>'sk'+kind;return m}
 const shiny=[];let envT=null;const shine=(m,k=1)=>{m.userData.k=k;shiny.push(m);if(envT){m.envMap=envT;m.envMapIntensity=k}return m};
 function setEnv(t){envT=t;for(const m of shiny){m.envMap=t;m.envMapIntensity=m.userData.k;m.needsUpdate=true}}
 const mat=(kind,c,r=.9,m=0,o={})=>skin(new T.MeshStandardMaterial({color:c,roughness:r,metalness:m,...o}),kind);

 /* ---------- тэнгэр ---------- */
 const SKY=`uniform sampler2D nz;uniform float env,eve;uniform vec3 sd;vec3 sky(vec3 d){float y=max(d.y,0.);
  vec3 c=mix(vec3(.66,.84,1.02),vec3(.045,.20,.72),1.-exp(-y*4.2));c=mix(c,mix(vec3(.62,.33,.20),vec3(.025,.045,.13),1.-exp(-y*5.)),eve);
  float g=max(dot(d,sd),0.);c+=vec3(1.,.82,.55)*(pow(g,6.)*.10+pow(g,90.)*.35)*(1.-eve*.6);
  vec2 p=d.xz/(d.y+.16)*.085;float a=texture2D(nz,p).r*.62+texture2D(nz,p*2.7+.31).r*.28+texture2D(nz,p*7.+.7).g*.14;float k=smoothstep(.56,.80,a)*smoothstep(.015,.16,d.y);
  float th=texture2D(nz,p+sd.xz*.012).r;vec3 cl=mix(vec3(1.75,1.72,1.66),vec3(.78,.85,.95),smoothstep(.45,.95,th));cl=mix(cl,vec3(.34,.22,.24),eve);c=mix(c,cl,k*.88);
  if(env>.5){vec3 gd=mix(vec3(.20,.21,.15),vec3(.03,.035,.03),eve),tr=mix(vec3(.05,.075,.045),vec3(.008,.012,.012),eve);float tl=.045+.075*texture2D(nz,vec2(atan(d.x,d.z)*.9,.3)).r+.03*texture2D(nz,vec2(atan(d.x,d.z)*5.,.6)).g;c=mix(c,tr,smoothstep(tl+.012,tl-.012,d.y));c=mix(c,gd,smoothstep(.0,-.05,d.y));}
  else c=mix(c,mix(vec3(.72,.86,1.),vec3(.42,.24,.17),eve),smoothstep(.02,-.02,d.y));return c;}`;
 const skyU=(env,sd)=>({nz:NZ,env:{value:env},eve:{value:0},sd:{value:sd}});
 function dome(rad,sd,env=0){const o=new T.Mesh(new T.SphereGeometry(rad,48,32),new T.ShaderMaterial({side:T.BackSide,depthWrite:false,depthTest:true,uniforms:skyU(env,sd),vertexShader:'varying vec3 d;void main(){d=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',fragmentShader:SKY+'varying vec3 d;void main(){gl_FragColor=vec4(sky(normalize(d)),1.);\n#include <tonemapping_fragment>\n#include <colorspace_fragment>\n}'}));o.frustumCulled=false;o.renderOrder=-9;o.onBeforeRender=(r,sc,c)=>{if(!env){o.position.setFromMatrixPosition(c.matrixWorld);o.updateMatrixWorld();o.modelViewMatrix.multiplyMatrices(c.matrixWorldInverse,o.matrixWorld)}};return o}
 function envMap(R,sd,eve=0){const sc=new T.Scene(),o=dome(20,sd,1);o.material.uniforms.eve.value=eve;sc.add(o);const g=new T.PMREMGenerator(R),t=g.fromScene(sc,0,.1,50).texture;g.dispose();o.geometry.dispose();return t}
 /* алсын уул */
 function hills(rad,far){const g=new T.Group();for(const[k,h,c]of[[1,.075,0x8fa6b4],[.86,.045,0x7f9788]]){const n=220,p=[],ix=[];for(let i=0;i<=n;i++){const a=i/n*Math.PI*2,e=h*rad*k*(.42+.24*Math.sin(a*3+k*9)+.18*Math.sin(a*7+k*4)+.1*Math.sin(a*17+k)+.05*Math.sin(a*41));p.push(Math.sin(a)*rad*k,-rad*.02,Math.cos(a)*rad*k,Math.sin(a)*rad*k,Math.max(e,rad*.004),Math.cos(a)*rad*k);if(i<n){const q=i*2;ix.push(q,q+1,q+2,q+2,q+1,q+3)}}
   const b=new T.BufferGeometry();b.setAttribute('position',new T.Float32BufferAttribute(p,3));b.setIndex(ix);const m=new T.Mesh(b,new T.MeshBasicMaterial({color:c,side:T.DoubleSide,fog:false}));m.userData.c=c;m.frustumCulled=false;m.renderOrder=-8;g.add(m)}
  g.night=e=>g.children.forEach(m=>m.material.color.set(m.userData.c).multiplyScalar(e?.09:1));return g}

 /* ---------- навч ---------- */
 const cut=(n,draw,base)=>{const c=document.createElement('canvas');c.width=c.height=n;const g=c.getContext('2d',{willReadFrequently:true});draw(g,n);const im=g.getImageData(0,0,n,n),d=im.data;for(let i=0;i<d.length;i+=4)if(d[i+3]<12){d[i]=base[0];d[i+1]=base[1];d[i+2]=base[2]}
  const t=new T.DataTexture(new Uint8Array(d.buffer),n,n);t.colorSpace=T.SRGBColorSpace;t.flipY=false;t.magFilter=T.LinearFilter;t.minFilter=T.LinearMipmapLinearFilter;t.generateMipmaps=true;t.anisotropy=4;t.needsUpdate=true;return t};
 const leafT=cut(256,(g,n)=>{g.lineCap='round';for(let i=0;i<95;i++){const a=rnd()*6.28,r=Math.sqrt(rnd())*n*.4,x=n/2+Math.cos(a)*r,y=n/2+Math.sin(a)*r,l=n*(.055+rnd()*.045),h=74+rnd()*34,li=26+rnd()*26;g.save();g.translate(x,y);g.rotate(rnd()*6.28);g.fillStyle=`hsl(${h} ${38+rnd()*18}% ${li}%)`;g.beginPath();g.moveTo(-l,0);g.quadraticCurveTo(-l*.1,-l*.72,l,0);g.quadraticCurveTo(-l*.1,l*.72,-l,0);g.fill();g.strokeStyle=`hsl(${h} 35% ${li+12}%)`;g.lineWidth=1;g.beginPath();g.moveTo(-l,0);g.lineTo(l*.8,0);g.stroke();g.restore()}},[62,82,34]);
 const firT=cut(256,(g,n)=>{const twig=(x0,y0,x1,y1,l,w)=>{g.strokeStyle='#4b3a28';g.lineWidth=w;g.beginPath();g.moveTo(x0,y0);g.lineTo(x1,y1);g.stroke();const L=Math.hypot(x1-x0,y1-y0),a=Math.atan2(y1-y0,x1-x0);for(let d=0;d<L;d+=1.7)for(const s of[-1,1]){const b=a+s*(.75+rnd()*.35),q=l*(.7+rnd()*.5);g.strokeStyle=`hsl(${128+rnd()*28} ${24+rnd()*16}% ${17+rnd()*20}%)`;g.lineWidth=1.7;g.beginPath();const x=x0+Math.cos(a)*d,y=y0+Math.sin(a)*d;g.moveTo(x,y);g.lineTo(x+Math.cos(b)*q,y+Math.sin(b)*q);g.stroke()}};
   twig(2,n/2,n-14,n/2,13,4);for(let i=0;i<12;i++){const x=n*(.07+i*.07),l=n*.42*(1-i/14);for(const s of[-1,1])twig(x,n/2,x+l*.72,n/2+s*l*.78,11,2)}},[38,56,38]);
 const petT=cut(128,(g,n)=>{for(let k=0;k<7;k++){const x=n*(.22+rnd()*.56),y=n*(.22+rnd()*.56),r=n*.1;g.fillStyle='#fff';for(let i=0;i<5;i++){const a=i*1.257+k;g.beginPath();g.ellipse(x+Math.cos(a)*r,y+Math.sin(a)*r,r*.85,r*.6,a,0,7);g.fill()}g.fillStyle='#e8c14d';g.beginPath();g.arc(x,y,r*.45,0,7);g.fill()}},[235,225,225]);
 function leafM(map,c=0xffffff,back=.22){const m=new T.MeshStandardMaterial({map,color:c,alphaTest:.38,side:T.DoubleSide,roughness:.75,vertexColors:true,alphaToCoverage:true,envMapIntensity:.7});
  m.onBeforeCompile=h=>{h.fragmentShader=h.fragmentShader.replace('#include <normal_fragment_begin>',T.ShaderChunk.normal_fragment_begin.replace('gl_FrontFacing ? 1.0 : - 1.0','1.0')).replace('#include <emissivemap_fragment>',`#include <emissivemap_fragment>\ntotalEmissiveRadiance+=diffuseColor.rgb*vec3(1.15,1.1,.55)*${back.toFixed(3)}*sunK;`).replace('#include <common>','#include <common>\nuniform float sunK;');h.uniforms.sunK=sunK};m.customProgramCacheKey=()=>'lf'+back;return m}
 const sunK={value:1};
 /* карт: төв, хагас тэнхлэг u v, нормал, гэрэл */
 function cards(list){const p=[],nr=[],uv=[],c=[],ix=[];list.forEach((q,i)=>{const[o,u,v,n,l]=q;for(const[a,b]of[[-1,-1],[1,-1],[1,1],[-1,1]]){p.push(o.x+u.x*a+v.x*b,o.y+u.y*a+v.y*b,o.z+u.z*a+v.z*b);nr.push(n.x,n.y,n.z);uv.push((a+1)/2,(b+1)/2);c.push(l,l,l)}const k=i*4;ix.push(k,k+1,k+2,k,k+2,k+3)});
  const g=new T.BufferGeometry();g.setAttribute('position',new T.Float32BufferAttribute(p,3));g.setAttribute('normal',new T.Float32BufferAttribute(nr,3));g.setAttribute('uv',new T.Float32BufferAttribute(uv,2));g.setAttribute('color',new T.Float32BufferAttribute(c,3));g.setIndex(ix);return g}
 const V=(x,y,z)=>new T.Vector3(x,y,z),dirR=()=>{const z=rnd()*2-1,a=rnd()*6.28,r=Math.sqrt(1-z*z);return V(Math.cos(a)*r,z,Math.sin(a)*r)};
 function canopy(blobs,n,size){const list=[],mid=V(0,0,0);let w=0;for(const b of blobs){mid.add(V(b[0],b[1],b[2]).multiplyScalar(b[3]));w+=b[3]}mid.multiplyScalar(1/w);const lo=Math.min(...blobs.map(b=>b[1]-b[3])),hi=Math.max(...blobs.map(b=>b[1]+b[3])),area=blobs.map(b=>b[3]*b[3]),sum=area.reduce((a,b)=>a+b);
  for(let i=0;i<n;i++){let k=0,r=rnd()*sum;while(k<area.length-1&&(r-=area[k])>0)k++;const b=blobs[k],d=dirR(),f=.55+.5*Math.sqrt(rnd()),o=V(b[0]+d.x*b[3]*f,b[1]+d.y*b[3]*f*.85,b[2]+d.z*b[3]*f),ax=d.clone().addScaledVector(dirR(),.9).normalize(),u=ax.clone().cross(dirR()).normalize(),v=ax.clone().cross(u),z=size*(.7+rnd()*.6),nn=o.clone().sub(mid).normalize().multiplyScalar(.6).addScaledVector(d,.6).add(V(0,.25,0)).normalize();
   list.push([o,u.multiplyScalar(z),v.multiplyScalar(z),nn,(.42+.58*Math.min(1,(f-.55)/.5+.15))*(.62+.38*(o.y-lo)/(hi-lo))])}return cards(list)}
 const TREE=[[0,4.3,0,1.45],[1.05,3.7,.35,1.05],[-1,3.75,-.45,1.1],[.2,3.6,-1.1,1],[-.25,3.55,1.1,1.05],[.35,5.3,.2,.95],[-.6,4.9,.4,.9]];
 function firG(n){const L=[];for(let i=0;i<n;i++){const t=i/(n-1),y=.55+t*4.75,r=1.75*Math.pow(1-t,.85)+.3,k=Math.max(4,Math.round(9-5*t));for(let j=0;j<k;j++){const a=j/k*6.28+i*1.9+rnd()*.3,q=r*(.85+rnd()*.3),d=V(Math.cos(a),-.34-.12*rnd(),Math.sin(a)).normalize(),side=V(-Math.sin(a),0,Math.cos(a)),up=side.clone().cross(d);if(up.y<0)up.negate();const o=V(0,y,0).addScaledVector(d,q/2),nn=V(Math.cos(a)*.75,.6,Math.sin(a)*.75).normalize(),l=.62+.38*t;
    L.push([o,d.clone().multiplyScalar(q/2),side.clone().multiplyScalar(q*.36+.12),nn,l]);if(!small)L.push([o.clone().addScaledVector(up,-.03),d.clone().multiplyScalar(q/2),up.clone().multiplyScalar(q*.2+.08).addScaledVector(side,.05),nn,l*.85])}}for(const a of[0,1.05,2.1])L.push([V(0,5.45,0),V(0,.62,0),V(Math.cos(a)*.24,0,Math.sin(a)*.24),V(0,1,0),1]);return cards(L)}
 const trunkG=(()=>{const list=[],one=(a,b,r0,r1)=>{const d=b.clone().sub(a),g=new T.CylinderGeometry(r1,r0,d.length(),8,1,true);g.applyQuaternion(new T.Quaternion().setFromUnitVectors(V(0,1,0),d.clone().normalize()));g.translate((a.x+b.x)/2,(a.y+b.y)/2,(a.z+b.z)/2);list.push(g)};one(V(0,0,0),V(.03,2.2,0),.16,.12);one(V(.03,2.2,0),V(.1,4.6,.1),.12,.04);for(const b of TREE.slice(1,5))one(V(.03,1.9+rnd()*.7,0),V(b[0]*.8,b[1],b[2]*.8),.07,.025);
  const p=[],n=[],ix=[];let o=0;for(const g of list){p.push(...g.attributes.position.array);n.push(...g.attributes.normal.array);for(const i of g.index.array)ix.push(i+o);o+=g.attributes.position.count}const g=new T.BufferGeometry();g.setAttribute('position',new T.Float32BufferAttribute(p,3));g.setAttribute('normal',new T.Float32BufferAttribute(n,3));g.setIndex(ix);return g})();
 const leaf=leafM(leafT),leaf2=leafM(leafT,0xe6e0a8),leaf3=leafM(leafT,0xb9d0a8),firM=leafM(firT,0xffffff,.08),petal=leafM(petT,0xffffff,.15);
 const G={tree:canopy(TREE,small?230:430,.42),tree2:canopy(TREE.map(b=>[b[2]*1.1,b[1]*1.02,-b[0],b[3]*.95]),small?230:430,.42),far:canopy(TREE,90,.8),fir:firG(small?12:17),farFir:firG(9),bush:canopy([[0,.5,0,.8],[.35,.42,.2,.62],[-.35,.4,-.15,.62]],small?70:130,.24),flower:canopy([[0,.7,0,.75]],16,.24),trunk:trunkG};
 /* өвсний ширхэг */
 const tuft=(()=>{const p=[],n=[],c=[];for(let i=0;i<7;i++){const a=rnd()*6.28,r=rnd()*.09,x=Math.cos(a)*r,z=Math.sin(a)*r,b=rnd()*6.28,w=.007,h=.05+rnd()*.055,l=.035*rnd();p.push(x-Math.cos(b)*w,0,z-Math.sin(b)*w,x+Math.cos(b)*w,0,z+Math.sin(b)*w,x+Math.cos(a)*l,h,z+Math.sin(a)*l);for(let k=0;k<3;k++)n.push(Math.cos(a)*.25,.97,Math.sin(a)*.25);const t=.8+rnd()*.5;c.push(.42,.45,.4,.42,.45,.4,t*1.1,t,t*.8)}const g=new T.BufferGeometry();g.setAttribute('position',new T.Float32BufferAttribute(p,3));g.setAttribute('normal',new T.Float32BufferAttribute(n,3));g.setAttribute('color',new T.Float32BufferAttribute(c,3));return g})();
 function meadow(x0,z0,x1,z1,holes,y=0){const n=Math.min(small?9000:30000,Math.round((x1-x0)*(z1-z0)*(small?16:42))),m=new T.MeshStandardMaterial({color:0x6f9440,roughness:.9,side:T.DoubleSide,vertexColors:true}),I=new T.InstancedMesh(tuft,m,n),q=new T.Object3D();let k=0;for(let i=0;i<n;i++){const x=x0+rnd()*(x1-x0),z=z0+rnd()*(z1-z0);if(holes.some(h=>x>h[0]&&x<h[2]&&z>h[1]&&z<h[3]))continue;q.position.set(x,y,z);q.rotation.y=rnd()*6.28;const e=.75+rnd()*.7;q.scale.set(1.3,e,1.3);q.updateMatrix();I.setMatrixAt(k++,q.matrix)}I.count=k;I.receiveShadow=true;I.castShadow=false;I.frustumCulled=false;return I}

 /* ---------- машин ---------- */
 function car(color){const g=new T.Group(),paint=shine(new T.MeshPhysicalMaterial({color,roughness:.38,metalness:.55,clearcoat:1,clearcoatRoughness:.05}),.9),black=new T.MeshStandardMaterial({color:0x111315,roughness:.55}),gl=shine(new T.MeshPhysicalMaterial({color:0x0a0f12,roughness:.04,ior:2}),1),rim=shine(new T.MeshStandardMaterial({color:0xb8bcbf,roughness:.28,metalness:.9}),.9);
  const S=(pts,cl=true)=>{const h=new T.Shape();h.moveTo(...pts[0]);for(let i=1;i<pts.length;i++)pts[i].length===2?h.lineTo(...pts[i]):h.quadraticCurveTo(...pts[i]);if(cl)h.closePath();return h};
  const ex=(sh,w,m,b,taper)=>{const e=new T.ExtrudeGeometry(sh,{depth:w-2*b,bevelEnabled:b>0,bevelThickness:b,bevelSize:b*.8,bevelOffset:-b*.8,bevelSegments:4,curveSegments:14});e.translate(0,0,-(w-2*b)/2);if(taper){const p=e.attributes.position;for(let i=0;i<p.count;i++){const y=p.getY(i);p.setZ(i,p.getZ(i)*(1-Math.max(0,y-.92)*taper))}e.computeVertexNormals()}const o=new T.Mesh(e,m);o.castShadow=o.receiveShadow=true;g.add(o);return o};
  g.userData.paint=paint;
  const sh=new T.Shape();sh.moveTo(-2.2,.3);sh.quadraticCurveTo(-2.3,.75,-2.18,.95);sh.lineTo(-1.5,1.02);sh.lineTo(.8,1);sh.quadraticCurveTo(1.7,.95,2.08,.8);sh.quadraticCurveTo(2.28,.7,2.24,.32);sh.lineTo(1.76,.26);sh.absarc(1.36,.33,.4,0,Math.PI,false);sh.lineTo(-.96,.24);sh.absarc(-1.36,.33,.4,0,Math.PI,false);sh.lineTo(-1.77,.28);sh.closePath();
  ex(sh,1.84,paint,.17);
  ex(S([[-1.86,.98],[-1.55,1.4,-1.2,1.47],[-.6,1.53,.05,1.49],[.45,1.45,1.12,.98]]),1.62,gl,.13,.3);
  ex(S([[-1.5,1.425],[-1.2,1.5],[-.5,1.565,.08,1.51],[.28,1.465],[-.5,1.52,-1.2,1.455]]),1.42,paint,.05,.2);
  const bx=(m,x,y,z,w,h,d)=>{const o=new T.Mesh(new T.BoxGeometry(w,h,d),m);o.position.set(x,y,z);o.castShadow=true;g.add(o)};
  bx(black,0,.33,0,4.1,.2,1.5);const plate=new T.MeshStandardMaterial({color:0xdcdcd6,roughness:.5}),head=new T.MeshStandardMaterial({color:0xf2f6f8,roughness:.12,metalness:.3}),tail=new T.MeshStandardMaterial({color:0x8d1016,roughness:.2});
  for(const k of[-1,1]){bx(head,2.13,.71,k*.62,.16,.075,.36);bx(tail,-2.19,.8,k*.62,.09,.07,.4);bx(paint,.72,1.02,k*.97,.18,.13,.16);bx(black,.2,.9,k*.915,.16,.025,.02);bx(black,-.75,.9,k*.915,.16,.025,.02)}
  bx(black,2.2,.47,0,.09,.13,1.15);bx(black,-2.2,.38,0,.09,.1,1.2);bx(plate,-2.235,.6,0,.03,.11,.5);bx(plate,2.25,.5,0,.02,.11,.5);
  const ty=new T.CylinderGeometry(.33,.33,.23,28),ri=new T.CylinderGeometry(.215,.215,.24,20),sp=new T.BoxGeometry(.4,.245,.045);for(const x of[-1.36,1.36])for(const k of[-1,1]){const w=new T.Group();const a=new T.Mesh(ty,black),b=new T.Mesh(ri,black);w.add(a,b);for(let i=0;i<5;i++){const c=new T.Mesh(sp,rim);c.rotation.y=i*.628;w.add(c)}a.castShadow=true;w.rotation.x=Math.PI/2;w.position.set(x,.33,k*.79);g.add(w)}
  return g}

 /* ---------- цонхны шил: гаднаас тэнгэр, мод тусна, цаана нь өрөө мэдрэгдэнэ ---------- */
 
 function pane(o){const m=new T.MeshPhysicalMaterial({color:o.color||0x0b1114,roughness:o.rough??.03,metalness:0,ior:2.15,...o.x});const u={bs:{value:new T.Vector3(o.w||3.6,o.h,o.d||4.4)},b0:{value:o.y||0},eve:paneU.eve,nz:NZ,dimK:{value:new T.Color(...(o.tint||[1,1,1]))}};
  m.onBeforeCompile=h=>{Object.assign(h.uniforms,u);h.vertexShader=h.vertexShader.replace('#include <common>','#include <common>\nvarying vec3 vW,vN;').replace('#include <begin_vertex>','#include <begin_vertex>\nmat4 iM=modelMatrix;\n#ifdef USE_INSTANCING\niM=iM*instanceMatrix;\n#endif\nvW=(iM*vec4(position,1.)).xyz;vN=normalize(mat3(iM)*normal);');
   h.fragmentShader=h.fragmentShader.replace('#include <common>',`#include <common>\nvarying vec3 vW,vN;uniform vec3 bs;uniform float b0,eve;uniform vec3 dimK;uniform sampler2D nz;float h1(vec2 p){return fract(sin(dot(p,vec2(12.98,78.23)))*4375.5);}
    vec3 room(vec3 w,vec3 n,vec3 d){vec3 t=vec3(n.z,0.,-n.x);float u=dot(w,t),v=w.y-b0,du=dot(d,t),dn=max(-dot(d,n),1e-3);vec2 c=vec2(u/bs.x,v/bs.y),id=floor(c),f=c-id;float sd=h1(id+floor(n.xz*3.)),li=mix(1.,sd>.38?1.:.05,eve);
     float tu=(du>0.?1.-f.x:f.x)*bs.x/max(abs(du),1e-3),tv=(d.y>0.?1.-f.y:f.y)*bs.y/max(abs(d.y),1e-3),tn=bs.z/dn,q=min(min(tu,tv),tn);vec3 p=vec3(f.x*bs.x+du*q,f.y*bs.y+d.y*q,dn*q);float dp=p.z/bs.z,fall=mix(1.,.28,dp);
     vec3 wall=mix(vec3(.60,.55,.48),vec3(.52,.55,.56),step(.5,sd)),k;
     if(q==tn){k=wall*.75;vec2 e=vec2(p.x/bs.x,p.y);k=mix(k,vec3(.12,.10,.09),step(abs(e.x-.35-sd*.2),.2)*step(abs(e.y-1.55),.32)*.8);k=mix(k,mix(vec3(.24,.27,.27),vec3(.33,.24,.17),sd),step(abs(e.x-.5),.34)*step(e.y,.78));}
     else if(q==tv)k=d.y>0.?vec3(.78,.77,.74):vec3(.30,.19,.11)*(.8+.4*texture2D(nz,vec2(p.x*2.,p.z*.2)).g);else k=wall*.85;
     float cu=.12*bs.x*(.8+sd),x=f.x*bs.x+du*.2/dn;float ed=min(x,bs.x-x);if(ed<cu&&ed>-.4){float fo=.72+.28*sin(x*42.);k=mix(vec3(.66,.62,.55),vec3(.46,.49,.50),step(.6,sd))*fo;fall=1.;}
     vec3 day=k*fall*.34,nt=k*vec3(1.6,1.08,.62)*mix(1.,.6,dp)*1.5*li;return mix(day*dimK,nt,eve);}`)
    .replace('#include <emissivemap_fragment>','#include <emissivemap_fragment>\n{vec3 dv=normalize(vW-cameraPosition),wn=normalize(vN);if(abs(wn.y)<.5&&dot(dv,wn)<0.){float fr=.14+.86*pow(1.-abs(dot(dv,wn)),5.);totalEmissiveRadiance+=room(vW,wn,dv)*(1.-fr);}}')};
  m.customProgramCacheKey=()=>'pane';return shine(m,o.env||1)}

 /* ---------- шилэн фасад: ирмэг бүрийн дагуу босоо, хөндлөн профиль, шил. Давхар бүр тусдаа бүлэг ----------
    o = {pts: суурийн хүрээ (планы м, цагийн зүүний эсрэг), w, d, n, h, y, doors: [[тал, төвөөс м, төрөл]], planes} */
 function curtain(o){const out=[],cube=new T.BoxGeometry(1,1,1),cp={clippingPlanes:o.planes,clipShadows:true},fr=skin(new T.MeshStandardMaterial({color:0x23282b,roughness:.38,metalness:.6,...cp}),'metal'),span=shine(new T.MeshPhysicalMaterial({color:0x1d2a30,roughness:.08,ior:2.1,...cp})),vis=pane({h:o.h,y:o.y,w:3.75,env:1.9,tint:[.72,.8,.84],x:cp}),clear=shine(new T.MeshPhysicalMaterial({color:0xbfd3d8,transparent:true,opacity:.22,roughness:.03,depthWrite:false,...cp})),flr=mat('conc',0xbdb7ac,.8,0,cp),SP=.42;
  const E=o.pts.map((a,i)=>{const b=o.pts[(i+1)%o.pts.length],L=Math.hypot(b[0]-a[0],b[1]-a[1]);return{a,L,dx:(b[0]-a[0])/L,dy:(b[1]-a[1])/L}}).filter(e=>e.L>.2);
  for(let l=0;l<o.n;l++){const G=new T.Group(),y0=o.y+l*o.h,bars=[];const add=(g,m,x,y,z,w,h,d,cast=true)=>{const q=new T.Mesh(cube,m);q.position.set(x,y+h/2,z);q.scale.set(w,h,d);q.castShadow=cast;q.receiveShadow=true;g.add(q);return q};G.pane=[];G.clear=[];
   for(const e of E){const g=new T.Group();g.position.set(e.a[0]-o.w/2,y0,o.d/2-e.a[1]);g.rotation.y=Math.atan2(e.dy,e.dx);G.add(g);const n=Math.max(1,Math.round(e.L/1.25)),m=e.L/n;
    G.pane.push(add(g,vis,e.L/2,.04,.0,e.L,o.h-SP-.04,.03));const c=add(g,clear,e.L/2,.04,.0,e.L,o.h-SP-.04,.02,false);c.visible=false;G.clear.push(c);add(g,span,e.L/2,o.h-SP,.0,e.L,SP,.03);add(g,flr,e.L/2,-.04,-.2,e.L,.05,.4,false);
    for(let i=0;i<=n;i++){const k=i===0||i===n;add(g,fr,i*m,0,k?.03:.055,k?.1:.05,o.h,k?.14:.15)}for(const[y,h]of[[0,.06],[o.h-SP,.05],[o.h-.03,.06]])add(g,fr,e.L/2,y,.04,e.L,h,.11);if(l===0)add(g,fr,e.L/2,-.05,.03,e.L,.08,.16);
    if(l===0)for(const q of o.doors){const front=q[0]==='front'||q[0]==='back',px=front?o.w/2+q[1]:q[0]==='left'?0:o.w,py=front?(q[0]==='front'?0:o.d):o.d/2+q[1],u=(px-e.a[0])*e.dx+(py-e.a[1])*e.dy,off=Math.abs(-(px-e.a[0])*e.dy+(py-e.a[1])*e.dx),nx=e.dy,ny=-e.dx;
      if(u<.4||u>e.L-.4||off>o.d*.5||(q[0]==='front'?ny>-.9:q[0]==='back'?ny<.9:q[0]==='left'?nx>-.9:nx<.9))continue;const W=q[2]==='garage'?2.8:1.9,H=2.35;
      for(const x of[u-W/2,u+W/2,...(q[2]==='garage'?[]:[u])])add(g,fr,x,0,.09,.08,H,.14);add(g,fr,u,H,.09,W+.08,.09,.16);
      if(q[2]==='garage')for(let i=0;i<5;i++)add(g,span,u,.03+i*H/5,.1,W-.08,H/5-.02,.05);else for(const s of[-1,1])add(g,fr,u+s*.13,.8,.2,.03,.9,.03);
      const r=q[2]==='garage'?.5:1.4;add(g,fr,u,H+.18,r/2+.1,W+.9,.1,r);add(g,fr,u,H+.28,.12,W+.9,.02,.06)}}
   out.push(G)}
  return{levels:out,frame:fr,open(l){out.forEach((g,i)=>{const k=i===l;g.pane.forEach(p=>p.visible=!k);g.clear.forEach(p=>p.visible=k)})}}}

 /* ---------- зураглагч: хөдөлж байхад шууд, зогсмогц олон кадрыг нийлүүлж зөөлөн сүүдэр, өнцгийн бараан, гөлгөр ирмэг гаргана ---------- */
 function studio(R,scene,cam,o){let rad=o.rad;const sun=o.sun,amb=o.amb,ctr=o.ctr||new T.Vector3(),sky=new T.DirectionalLight(0xffffff,0);sky.castShadow=true;sky.shadow.mapSize.set(small?1024:2048,small?1024:2048);Object.assign(sky.shadow.camera,{left:-rad,right:rad,top:rad,bottom:-rad,near:1,far:rad*4.2});sky.shadow.bias=-.0008;sky.shadow.normalBias=.06;scene.add(sky,sky.target);
  let buf,acc,n=0,sp=null,ai=0,last=0,slow=0,held=false,prev=0;const MAX=small?48:110,qs=new T.Scene(),qc=new T.OrthographicCamera(-1,1,1,-1,0,1),q=new T.Mesh(new T.PlaneGeometry(2,2));q.frustumCulled=false;qs.add(q);const vs='varying vec2 u;void main(){u=uv;gl_Position=vec4(position.xy,0.,1.);}',
   add=new T.ShaderMaterial({uniforms:{t:{value:null},a:{value:1}},vertexShader:vs,fragmentShader:'uniform sampler2D t;uniform float a;varying vec2 u;void main(){gl_FragColor=vec4(min(texture2D(t,u).rgb,vec3(30.)),a);}',transparent:true,blending:T.CustomBlending,blendSrc:T.SrcAlphaFactor,blendDst:T.OneMinusSrcAlphaFactor,depthTest:false,depthWrite:false,toneMapped:false}),
   show=new T.ShaderMaterial({uniforms:{t:{value:null}},vertexShader:vs,fragmentShader:'uniform sampler2D t;varying vec2 u;void main(){gl_FragColor=vec4(texture2D(t,u).rgb,1.);\n#include <tonemapping_fragment>\n#include <colorspace_fragment>\n}',depthTest:false,depthWrite:false});
  const float=R.extensions.has('EXT_color_buffer_float')&&R.extensions.has('EXT_float_blend'),sz=new T.Vector2(),half=R.extensions.has('EXT_color_buffer_float')||R.extensions.has('EXT_color_buffer_half_float');
  const halton=(i,b)=>{let f=1,r=0;while(i>0){f/=b;r+=f*(i%b);i=Math.floor(i/b)}return r};
  function free(){if(!held)return;held=false;sun.position.copy(sp);amb.intensity=ai;sky.intensity=0;R.shadowMap.needsUpdate=true}
  const frame=(r,c)=>{free();n=0;rad=r;ctr.copy(c);Object.assign(sky.shadow.camera,{left:-r,right:r,top:r,bottom:-r,far:r*4.2});sky.shadow.camera.updateProjectionMatrix()};
  return{sky,free,frame,moving(){free();n=0;slow=0;last=performance.now();R.render(scene,cam)},reset(){free();n=0},get n(){return n},max:MAX,
   still(k=1){if(!half||n>=MAX||slow>6)return false;if(performance.now()-last<140&&!n)return true;R.getDrawingBufferSize(sz);if(!buf||buf.width!==sz.x||buf.height!==sz.y){buf?.dispose();acc?.dispose();buf=new T.WebGLRenderTarget(sz.x,sz.y,{type:T.HalfFloatType});acc=new T.WebGLRenderTarget(sz.x,sz.y,{type:float?T.FloatType:T.HalfFloatType,depthBuffer:false})}
    if(!held){held=true;sp=sun.position.clone();ai=amb.intensity}const ac=R.autoClear;
    for(let z=0;z<k&&n<MAX;z++){n++;const jx=halton(n,2)-.5,jy=halton(n,3)-.5,L=sp.length(),a=halton(n,5)*6.283,r=Math.sqrt(halton(n,7))*.02*L;const e1=new T.Vector3().crossVectors(sp,new T.Vector3(0,1,0)).normalize(),e2=new T.Vector3().crossVectors(e1,sp).normalize();sun.position.copy(sp).addScaledVector(e1,Math.cos(a)*r).addScaledVector(e2,Math.sin(a)*r);
     const u=halton(n,2)*.93+.07,b=halton(n,3)*6.283,c=Math.sqrt(1-u*u),share=o.share?o.share():.75;sky.position.set(Math.cos(b)*c,u,Math.sin(b)*c).multiplyScalar(rad*2).add(ctr);sky.target.position.copy(ctr);sky.target.updateMatrixWorld();sky.color.copy(amb.color);sky.intensity=ai*2*share;amb.intensity=ai*(1-share);
     const e=cam.projectionMatrix.elements,p8=e[8],p9=e[9];e[8]+=jx*2/sz.x;e[9]+=jy*2/sz.y;cam.projectionMatrixInverse.copy(cam.projectionMatrix).invert();R.shadowMap.needsUpdate=true;R.setRenderTarget(buf);R.render(scene,cam);e[8]=p8;e[9]=p9;cam.projectionMatrixInverse.copy(cam.projectionMatrix).invert();
     q.material=add;add.uniforms.t.value=buf.texture;add.uniforms.a.value=1/n;R.autoClear=false;R.setRenderTarget(acc);R.render(qs,qc);R.autoClear=ac}
    R.setRenderTarget(null);if(n>5||k>1){q.material=show;show.uniforms.t.value=acc.texture;R.render(qs,qc)}
    const tn=performance.now();if(k===1)slow=n>2&&tn-prev>350?slow+1:0;prev=tn;return n<MAX}}}

 return{small,NZ,skin,mat,shine,setEnv,dome,envMap,hills,leaf,leaf2,leaf3,firM,petal,G,meadow,car,pane,paneU,curtain,studio,sunK,
  night(k){paneU.eve.value=k?1:0;sunK.value=k?.1:1}}}
