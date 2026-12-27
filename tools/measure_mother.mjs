// D-221 (proposed): makes the figure of the 3D guide "How to measure" (app/mb360/static/measure-mother.js and .bin) from distance functions.
// Run from the repository root, about 20 s: node tools/measure_mother.mjs
// Solids given as distance functions are blended into each other, then turned into triangles.
import fs from 'node:fs';import zlib from 'node:zlib';
const sub=(a,b)=>[a[0]-b[0],a[1]-b[1],a[2]-b[2]],add=(a,b,k=1)=>[a[0]+b[0]*k,a[1]+b[1]*k,a[2]+b[2]*k],dot=(a,b)=>a[0]*b[0]+a[1]*b[1]+a[2]*b[2],len=a=>Math.hypot(...a),nor=a=>{const l=len(a)||1;return a.map(x=>x/l)},cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const smin=(a,b,k)=>{const h=Math.max(k-Math.abs(a-b),0)/k;return Math.min(a,b)-h*h*k/4},smax=(a,b,k)=>-smin(-a,-b,k);
const ell=(p,c,r)=>{const q=sub(p,c),a=Math.hypot(q[0]/r[0],q[1]/r[1],q[2]/r[2]),b=Math.hypot(q[0]/r[0]**2,q[1]/r[1]**2,q[2]/r[2]**2);return b<1e-9?-Math.min(...r):a*(a-1)/b};
const cone=(p,a,b,ra,rb)=>{const pa=sub(p,a),ba=sub(b,a),h=Math.min(1,Math.max(0,dot(pa,ba)/dot(ba,ba)));return len(add(pa,ba,-h))-(ra+(rb-ra)*h)};
const plane=(p,o,n)=>dot(sub(p,o),n);
const mir=(v,s)=>[v[0]*s,v[1],v[2]];
/* joints in the rest pose */
const J={spine:[0,.53,-.06],head:[0,1.035,-.05]};
for(const s of[1,-1]){const k=s>0?'L':'R',S=[.136*s,.957,-.05],u=nor([.5*s,-.6,.5]),f=nor([.25*s,-.05,1]),E=add(S,u,.27),H=add(E,f,.235);
 J[k+'U']=S;J[k+'F']=E;J[k+'H']=H;J[k+'Hend']=add(H,f,.14);J[k+'T']=[.092*s,.525,0];J[k+'S']=[.1*s,.505,.42];J[k+'A']=[.1*s,.09,.42];J[k+'Aend']=[.115*s,.035,.56]}
const N=['root','spine','head','LU','LF','LH','RU','RF','RH','LT','LS','LA','RT','RS','RA'];
const B={root:[[0,.5,-.05],[0,.54,-.03],.13],spine:[[0,.62,-.04],[0,.94,-.05],.13],head:[[0,1.06,-.04],[0,1.24,-.03],.06]};
for(const k of['L','R'])Object.assign(B,{[k+'U']:[J[k+'U'],J[k+'F'],.045],[k+'F']:[J[k+'F'],J[k+'H'],.03],[k+'H']:[J[k+'H'],J[k+'Hend'],.02],[k+'T']:[J[k+'T'],J[k+'S'],.075],[k+'S']:[J[k+'S'],J[k+'A'],.05],[k+'A']:[J[k+'A'],J[k+'Aend'],.035]});
/* ---- parts of the body ---- */
const torso=p=>{let d=ell(p,[0,.85,-.055],[.122,.16,.09]);d=smin(d,cone(p,[-.1,.95,-.055],[.1,.95,-.055],.044,.044),.07);d=smin(d,ell(p,[0,.7,-.055],[.128,.2,.096]),.05);
 d=smin(d,ell(p,[0,.56,-.03],[.165,.115,.12]),.07);d=smin(d,ell(p,[0,.685,.055],[.128,.143,.13]),.075);d=smin(d,ell(p,[0,.842,.02],[.115,.06,.062]),.05);for(const s of[1,-1])d=smin(d,ell(p,[.06*s,.838,.035],[.046,.046,.04]),.055);return d};
const tunic=p=>{let d=torso(p);d=smin(d,cone(p,[0,.99,-.052],[0,1.035,-.045],.058,.044),.04);
 for(const k of['L','R']){const S=J[k+'U'],u=nor(sub(J[k+'F'],S));d=smin(d,smax(cone(p,S,J[k+'F'],.05,.047),plane(p,add(S,u,.108),u),.016),.045)}
 d=smax(d,plane(p,[0,1.028,-.05],nor([0,1,.42])),.006);return smax(d,.53-p[1]-.12*Math.max(0,p[2]),.012)};
const trousers=p=>{let d=ell(p,[0,.545,-.03],[.155,.1,.112]);const o=[];for(const s of[1,-1]){let g=cone(p,[.088*s,.525,-.01],[.1*s,.508,.415],.086,.062);g=smin(g,cone(p,[.1*s,.505,.415],[.1*s,.09,.415],.06,.047),.03);o.push(smin(d,g,.05))}
 return smax(smax(Math.min(...o),.105-p[1],.016),.442-p[1]-Math.max(0,p[2]-.3)*9,.02)};
const leg=s=>p=>cone(p,[.1*s,.16,.415],[.1*s,.05,.415],.036,.031);
const shoe=s=>p=>{let d=cone(p,[.1*s,.044,.392],[.113*s,.034,.545],.039,.037);d=smin(d,cone(p,[.104*s,.03,.44],[.115*s,.024,.565],.036,.034),.03);d=smax(d,-cone(p,[.1*s,.2,.412],[.1*s,.066,.42],.036,.034),.006);d=smax(d,-ell(p,[.107*s,.093,.475],[.03,.034,.055]),.012);return smax(d,.001-p[1],.008)};
const C=[0,1.185,-.018],h=(x,y,z)=>[C[0]+x,C[1]+y,C[2]+z],PIV=[0,1.06,-.045],BIG=1.42,un=p=>add(PIV,sub(p,PIV),1/BIG);
const face=p=>{const q=[Math.abs(p[0]),p[1],p[2]];let d=ell(q,h(0,.028,-.012),[.078,.082,.087]);d=smin(d,ell(q,h(0,-.028,.012),[.066,.056,.062]),.05);d=smin(d,ell(q,h(.034,-.034,.028),[.031,.028,.031]),.045);
 d=smin(d,ell(q,h(0,-.073,.037),[.026,.016,.022]),.045);
 d=smin(d,ell(q,h(0,-.0215,.0775),[.0068,.0058,.0075]),.014);
 let e=ell(q,h(.0795,-.01,-.014),[.0085,.02,.0145]);e=smax(e,-ell(q,h(.0885,-.008,-.008),[.0055,.0125,.0085]),.005);return smin(d,e,.007)};
const headS=p=>smin(face(un(p))*BIG,smin(cone(p,[0,1.13,-.045],[0,.985,-.055],.036,.042),cone(p,[0,1.0,-.055],[0,.95,-.055],.055,.066),.03),.03);
/* hair: a cap parted in the middle, swept behind the ears */
const sm=x=>{x=Math.min(1,Math.max(0,x));return x*x*(3-2*x)};
const cap=p=>{const ax=Math.abs(p[0]),y=p[1]-C[1],z=p[2]-C[2],z0=z+.55*(.1-y);let d=ell(p,h(0,.031,-.019),[.0875,.0935,.103]);
 d+=(.0011*Math.sin(z0*135)+.0004*Math.sin(z0*290+1))*sm(ax/.03)+.0045*Math.exp(-((ax/.005)**2))*sm((y-.04)/.04);
 const o=smax(y-(.066-.42*ax-3.2*ax*ax),-.032+.034*sm((y+.002)/.035)-z,.014);return smax(d,-o,.009)};
/* shoulder-length hair: an oval at each height, open in front, ends curling in */
const bob=p=>{const ax=Math.abs(p[0]),y=p[1]-C[1],z=p[2]-C[2],k=sm((.03-y)/.15),curl=sm((-.105-y)/.045),wv=.0035*Math.sin((y+.02)*62)*k,rx=.0862+.0165*k-.02*curl+wv,rz=.1-.006*k-.018*curl+wv,cz=-.019-.012*k;
 const a=ax/rx,b=(z-cz)/rz,q=Math.hypot(a,b);let d=(q-1)*Math.min(rx,rz);d+=.0015*Math.sin(Math.atan2(ax,cz-z)*13+y*16)*sm((.03-y)/.04)*sm(q*3-1);
 d=smax(d,y-.045,.03);d=smax(d,-.142-y-.012*(1-Math.min(1,ax/.09)),.03);
 const zc=-.034+.03*sm((-y-.03)/.09)+.55*Math.max(0,ax-.066)*sm((-y-.02)/.05);return smax(d,z-zc,.022)};
const hair=p=>{const q=un(p);return smin(cap(q),bob(q),.014)*BIG};
const rbox=(p,c,b,r)=>{const q=[0,1,2].map(i=>Math.abs(p[i]-c[i])-b[i]+r);return Math.hypot(...q.map(v=>Math.max(v,0)))+Math.min(Math.max(...q),0)-r};
const chair=p=>{const z=p[2]+(p[1]-.45)*.1;return smin(smin(rbox(p,[0,.375,.01],[.275,.068,.265],.06),rbox([p[0],p[1],z],[0,.64,-.228],[.275,.265,.075],.07),.05),rbox(p,[0,.3,.0],[.26,.05,.25],.04),.02)};
const arm=(k,curl)=>{const S=J[k+'U'],E=J[k+'F'],H=J[k+'H'],f=nor(sub(H,E)),side=nor(cross([0,1,0],f)),up=cross(f,side),at=(a,b,c)=>add(add(add(H,f,a),side,b),up,c*curl);
 const fing=[[.0268,.066,.0078],[.0089,.074,.0081],[-.0089,.069,.0078],[-.0262,.053,.0069]];   // index finger on the thumb side
 const bent=fing.map(([b,l,r])=>[at(.056,b*.9,0),at(.058+l*.5,b*1.04,.001),at(.058+l,b*1.1,.006),r]);
 return p=>{let d=cone(p,S,E,.037,.0305);d=smin(d,cone(p,E,add(E,f,.08),.0305,.031),.03);d=smin(d,cone(p,add(E,f,.07),H,.031,.0195),.03);d=smin(d,cone(p,H,at(.03,0,0),.0195,.02),.02);
  const q=sub(p,at(.042,.0005,0)),x=[dot(q,f),dot(q,side),dot(q,up)],b=[Math.abs(x[0])-.024,Math.abs(x[1])-.0215,Math.abs(x[2])-.002];const palm=Math.hypot(...b.map(v=>Math.max(v,0)))+Math.min(Math.max(...b),0)-.0115;
  d=smin(d,palm,.025);let g=1e9;for(const[a,m,e,r]of bent)g=smin(g,smin(cone(p,a,m,r*1.08,r),cone(p,m,e,r,r*.84),.004),.002);d=smin(d,g,.009);
  const t=smin(cone(p,at(.018,.02,.002),at(.046,.046,.006),.0125,.0098),cone(p,at(.046,.046,.006),at(.077,.058,.008),.0096,.0078),.005);return smin(d,t,.016)}};
const box=(k,m)=>{const v=[J[k+'U'],J[k+'F'],J[k+'H'],J[k+'Hend']];return[0,1,2].map(i=>[Math.min(...v.map(a=>a[i]))-m,Math.max(...v.map(a=>a[i]))+m])};
const PARTS=[['top',tunic,[[-.38,.38],[.44,1.09],[-.2,.25]],.0085,['root','spine','LU','RU']],['trousers',trousers,[[-.2,.2],[.08,.68],[-.17,.5]],.0092,['root','LT','LS','RT','RS']],
 ['skin',headS,[[-.145,.145],[.87,1.42],[-.17,.16]],.005,['spine','head']],['hair',hair,[[-.17,.17],[.98,1.46],[-.24,.15]],.0052,['spine','head']],['face',null,null,0,['head']],
 ['skin',arm('L',1),box('L',.07),.003,['LU','LF','LH']],['skin',arm('R',-1),box('R',.07),.003,['RU','RF','RH']],['chair',chair,[[-.3,.3],[.23,.93],[-.38,.3]],.021,['root']]];
for(const[k,s]of[['L',1],['R',-1]])PARTS.push(['skin',leg(s),[[s*.1-.05,s*.1+.05],[.01,.21],[.36,.47]],.008,[k+'S']],['shoe',shoe(s),[[s*.107-.055,s*.107+.055],[-.01,.1],[.34,.62]],.0052,[k+'A']]);
/* ---- surface nets: one vertex in each cell the surface crosses, then pulled onto the surface ---- */
const mesh=(f,bb,st,e=.0006)=>{const n=bb.map(([a,b])=>Math.ceil((b-a)/st)+1),[X,Y,Z]=n,id=(i,j,k)=>i+X*(j+Y*k),F=new Float32Array(X*Y*Z);
 for(let k=0;k<Z;k++)for(let j=0;j<Y;j++)for(let i=0;i<X;i++)F[id(i,j,k)]=f([bb[0][0]+i*st,bb[1][0]+j*st,bb[2][0]+k*st]);
 const vi=new Int32Array(X*Y*Z).fill(-1),P=[],T=[];
 for(let k=0;k<Z-1;k++)for(let j=0;j<Y-1;j++)for(let i=0;i<X-1;i++){let c=0,s=[0,0,0];const v=[];for(let o=0;o<8;o++)v.push(F[id(i+(o&1),j+(o>>1&1),k+(o>>2))]);if(v.every(x=>x<0)||v.every(x=>x>=0))continue;
  for(let a=0;a<8;a++)for(const e of[1,2,4]){const b=a|e;if(b===a||(v[a]<0)===(v[b]<0))continue;const t=v[a]/(v[a]-v[b]);s[0]+=(a&1)+(e===1?t:0);s[1]+=(a>>1&1)+(e===2?t:0);s[2]+=(a>>2)+(e===4?t:0);c++}
  vi[id(i,j,k)]=P.length;P.push([bb[0][0]+(i+s[0]/c)*st,bb[1][0]+(j+s[1]/c)*st,bb[2][0]+(k+s[2]/c)*st])}
 const quad=(a,b,c,d,flip)=>{if(a<0||b<0||c<0||d<0)return;flip?T.push(a,c,b,a,d,c):T.push(a,b,c,a,c,d)};
 for(let k=1;k<Z-1;k++)for(let j=1;j<Y-1;j++)for(let i=1;i<X-1;i++){const a=F[id(i,j,k)]<0;
  if(a!==F[id(i+1,j,k)]<0)quad(vi[id(i,j-1,k-1)],vi[id(i,j,k-1)],vi[id(i,j,k)],vi[id(i,j-1,k)],!a);
  if(a!==F[id(i,j+1,k)]<0)quad(vi[id(i-1,j,k-1)],vi[id(i-1,j,k)],vi[id(i,j,k)],vi[id(i,j,k-1)],!a);
  if(a!==F[id(i,j,k+1)]<0)quad(vi[id(i-1,j-1,k)],vi[id(i,j-1,k)],vi[id(i,j,k)],vi[id(i-1,j,k)],!a)}
 const G=p=>nor([0,1,2].map(a=>{const u=[...p],w=[...p];u[a]+=e;w[a]-=e;return f(u)-f(w)}));
 for(const p of P)for(let r=0;r<3;r++){const g=G(p),d=Math.max(-st*.6,Math.min(st*.6,f(p)));for(let a=0;a<3;a++)p[a]-=g[a]*d*.85}
 return{P,T,Nn:P.map(G)}};
/* patch over the front of the face: the page draws eyes, brows and mouth on it */
const FX=.064,FY=[-.078,.066],facePatch=()=>{const nx=64,ny=72,P=[],T=[],Nn=[],id=(i,j)=>i+j*(nx+1),e=.0006;
 for(let j=0;j<=ny;j++)for(let i=0;i<=nx;i++){const x=-FX+2*FX*i/nx,y=FY[0]+(FY[1]-FY[0])*j/ny;let z=.12;for(let k=0;k<70;k++)z-=face(h(x,y,z))*.7;const q=h(x,y,z),g=nor([0,1,2].map(a=>{const u=[...q],w=[...q];u[a]+=e;w[a]-=e;return face(u)-face(w)}));P.push(add(PIV,sub(add(q,g,.0005),PIV),BIG));Nn.push(g)}
 for(let j=0;j<ny;j++)for(let i=0;i<nx;i++)T.push(id(i,j),id(i+1,j),id(i+1,j+1),id(i,j),id(i+1,j+1),id(i,j+1));return{P,T,Nn}};
const meta=[],buf=[];let vt=0,tt=0;
for(const[mat,f,bb,st,bones]of PARTS){const{P,T,Nn}=f?mesh(f,bb,st,mat==='hair'?.0035:.0006):facePatch(),n=P.length,pos=new Int16Array(n*3),nrm=new Int8Array(n*3),ix=new Uint32Array(T),sk=new Uint8Array(n*4),w=new Uint8Array(n*4);
 P.forEach((p,i)=>{for(let a=0;a<3;a++){pos[i*3+a]=Math.round(p[a]*20000);nrm[i*3+a]=Math.round(Nn[i][a]*127)}
  const d=bones.map(b=>[N.indexOf(b),cone(p,B[b][0],B[b][1],B[b][2],B[b][2])]).sort((a,b)=>a[1]-b[1]).slice(0,4),W=d.map(x=>Math.exp(-(x[1]-d[0][1])/(mat==='top'||mat==='trousers'||mat==='hair'?.022:.011))),t=W.reduce((a,b)=>a+b);let left=255;for(let q=d.length-1;q>=0;q--){const v=q?Math.round(W[q]/t*255):left;left-=v;sk[i*4+q]=d[q][0];w[i*4+q]=v}});
 const m={mat,n,t:ix.length};for(const a of[pos,nrm,sk,w,n<65536?new Uint16Array(ix):ix]){buf.push(Buffer.from(a.buffer));const r=(4-a.byteLength%4)%4;if(r)buf.push(Buffer.alloc(r))}meta.push(m);vt+=n;tt+=ix.length/3}
const out=Buffer.concat(buf),dir=process.argv[2]??'app/mb360/static';
fs.writeFileSync(dir+'/measure-mother.bin',zlib.gzipSync(out,{level:9}));
fs.writeFileSync(dir+'/measure-mother.js',`/* Written by tools/measure_mother.mjs, do not edit */\nexport const JOINTS=${JSON.stringify(J,(k,v)=>typeof v==='number'?+v.toFixed(5):v)};\nexport const FACE=${JSON.stringify({x:FX*BIG,y0:PIV[1]+(C[1]+FY[0]-PIV[1])*BIG,y1:PIV[1]+(C[1]+FY[1]-PIV[1])*BIG,mm:[FX*1000,FY[0]*1000,FY[1]*1000]})};\nexport const BONES=${JSON.stringify(N)};\nexport const PARTS=${JSON.stringify(meta)};\n`);
console.log(vt,'vertices',tt,'triangles');
