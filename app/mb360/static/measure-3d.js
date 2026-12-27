/* D-221 (proposed): the 3D picture of the guide "How to measure". measure.js starts it on the first opening and tells it,
   through ui.changed(), which guide, step and side (right way, usual mistake) to show. Values on the devices are examples. */
import * as THREE from 'three';
import {OrbitControls} from 'three/addons/controls/OrbitControls.js';
import {RoomEnvironment} from 'three/addons/environments/RoomEnvironment.js';
import {RoundedBoxGeometry} from 'three/addons/geometries/RoundedBoxGeometry.js';
import * as BODY from './measure-mother.js?v=1';

export async function start(ui){
const stage=ui.$('stage'),W=ui.W,{guides,scale:scaleText}=W;
const file=await fetch('/static/measure-mother.bin?v=1');if(!file.ok)throw new Error('measure-mother.bin '+file.status);
const raw=await new Response(file.body.pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
const R=new THREE.WebGLRenderer({antialias:true,alpha:true});
stage.prepend(R.domElement);R.setPixelRatio(Math.min(devicePixelRatio,2));R.shadowMap.enabled=true;R.shadowMap.type=THREE.PCFShadowMap;R.toneMapping=THREE.NeutralToneMapping;R.toneMappingExposure=1.02;
const V=(x,y,z)=>new THREE.Vector3(x,y,z),A=a=>V(...a),calm=ui.still;

/* ---------- 1. Stage: camera and three lights ---------- */
const scene=new THREE.Scene(),cam=new THREE.PerspectiveCamera(27,1,.1,30),orbit=new OrbitControls(cam,R.domElement);
Object.assign(orbit,{enablePan:false,enableDamping:true,minDistance:.45,maxDistance:6,minPolarAngle:.5,maxPolarAngle:1.55});
const pm=new THREE.PMREMGenerator(R);scene.environment=pm.fromScene(new RoomEnvironment(),.039).texture;scene.environmentIntensity=.75;
const sun=new THREE.DirectionalLight('#fff0e0',1.7);sun.position.set(1.5,2.9,2.7);sun.castShadow=true;sun.shadow.mapSize.set(2048,2048);sun.shadow.radius=7;sun.shadow.bias=-.0004;sun.shadow.normalBias=.012;
Object.assign(sun.shadow.camera,{left:-1.2,right:1.3,top:1.5,bottom:-1,near:.5,far:8});scene.add(sun);
const rim=new THREE.DirectionalLight('#ffd3c2',1.5);rim.position.set(-2.2,2,-1.8);scene.add(rim);const fill=new THREE.DirectionalLight('#dff3ea',.5);fill.position.set(-2,1,2.5);scene.add(fill);
const mat=(color,roughness=.7,o={})=>new THREE.MeshPhysicalMaterial({color,roughness,...o}),cloth=(c,s)=>mat(c,.92,{sheen:.7,sheenColor:new THREE.Color(s),sheenRoughness:.5});
const M={skin:mat('#f6c3a6',.5,{sheen:.5,sheenColor:new THREE.Color('#ff9c7c'),sheenRoughness:.5,emissive:'#c8563a',emissiveIntensity:.07}),lip:mat('#cf7069',.45),top:cloth('#d9776a','#ffc9ba'),trousers:cloth('#efe6d8','#ffffff'),hair:mat('#5a3c32',.68,{sheen:.35,sheenColor:new THREE.Color('#c08a72'),sheenRoughness:.5}),shoe:mat('#f7f3ec',.7),chair:cloth('#86a898','#cfe6da'),
 wood:mat('#c99a6b',.55),table:mat('#f5efe6',.5),white:mat('#fbfbfa',.35),dark:mat('#2c3236',.45),cuff:cloth('#2f5277','#86aed4'),band:cloth('#8fb4d6','#ffffff'),btn:mat('#2f7de1',.35),brow:mat('#4a2a1c',.7),lash:mat('#2a1712',.6)};
const add=(geo,m,p,to=scene)=>{const o=new THREE.Mesh(geo,m);if(p)o.position.copy(p);o.castShadow=o.receiveShadow=true;to.add(o);return o};
const box=(w,h,d,r,m,p,to)=>add(new RoundedBoxGeometry(w,h,d,6,r),m,p,to);
const floor=new THREE.Mesh(new THREE.PlaneGeometry(9,9),new THREE.ShadowMaterial({color:'#3a5a4b',opacity:.2}));floor.rotation.x=-Math.PI/2;floor.receiveShadow=true;scene.add(floor);

/* ---------- 2. Furniture and the blood pressure device ---------- */
const seat=new THREE.Group();scene.add(seat);
for(const[x,z]of[[-.21,-.21],[.21,-.21],[-.21,.21],[.21,.21]]){const l=add(new THREE.CylinderGeometry(.018,.011,.27,24),M.wood,V(x*1.03,.13,z*1.03),seat);l.rotation.set(z>0?-.1:.1,0,x>0?.1:-.1)}
const desk=new THREE.Group();scene.add(desk);const slab=add(new THREE.CylinderGeometry(.36,.35,.03,90),M.table,V(.5,.688,.44),desk);slab.scale.set(1,1,.86);
add(new THREE.CylinderGeometry(.02,.024,.66,30),M.wood,V(.54,.345,.46),desk);const foot=add(new THREE.CylinderGeometry(.17,.185,.022,60),M.wood,V(.54,.012,.46),desk);
const unit=new THREE.Group();unit.position.set(.58,.703,.47);unit.rotation.y=.42;desk.add(unit);
box(.165,.05,.12,.018,M.white,V(0,.027,0),unit);box(.104,.006,.078,.003,M.dark,V(-.02,.052,-.006),unit);
const cv=document.createElement('canvas');cv.width=384;cv.height=288;const cx=cv.getContext('2d'),tex=new THREE.CanvasTexture(cv);tex.colorSpace=THREE.SRGBColorSpace;tex.anisotropy=8;
const lcd=new THREE.Mesh(new THREE.PlaneGeometry(.092,.068),new THREE.MeshBasicMaterial({map:tex,toneMapped:false}));lcd.rotation.x=-Math.PI/2;lcd.position.set(-.02,.0556,-.006);unit.add(lcd);
const knob=add(new THREE.CylinderGeometry(.0125,.0125,.008,40),M.btn,V(.057,.054,-.006),unit);
const SEGS={0:'abcdef',1:'bc',2:'abged',3:'abgcd',4:'fgbc',5:'afgcd',6:'afgedc',7:'abc',8:'abcdefg',9:'abcdfg'},BAR={a:[4,0,40,9],g:[4,44,40,9],d:[4,88,40,9],f:[0,5,9,42],b:[39,5,9,42],e:[0,50,9,42],c:[39,50,9,42]};
let shown='';const screen=(a,b)=>{if(shown===a+'/'+b)return;shown=a+'/'+b;cx.fillStyle='#cfdccb';cx.fillRect(0,0,384,288);cx.fillStyle='#1d2822';cx.font='600 24px system-ui';cx.fillText('SYS',20,44);cx.fillText('DIA',20,176);cx.font='20px system-ui';cx.fillText('mmHg',20,72);cx.fillText('mmHg',20,204);
 [[a,24],[b,156]].forEach(([t,y])=>[...t].reverse().forEach((ch,i)=>{for(const q of SEGS[ch]||''){const[x,yy,w,h]=BAR[q];cx.fillRect(296-i*72+x*1.15,y+yy*1.12,w*1.15,h*1.12)}}));tex.needsUpdate=true};

/* ---------- Face, drawn on a canvas in millimetres from its middle ---------- */
const fc=document.createElement('canvas'),[FW,FA,FB]=BODY.FACE.mm;fc.width=1024;fc.height=Math.round(1024*(FB-FA)/2/FW);const ftex=new THREE.CanvasTexture(fc);ftex.colorSpace=THREE.SRGBColorSpace;ftex.anisotropy=8;M.face=mat('#fff',.85,{map:ftex,transparent:true,polygonOffset:true,polygonOffsetFactor:-2,polygonOffsetUnits:-2});
let faceKey='';const drawFace=(shut,talk)=>{shut=Math.round(shut*8)/8;talk=Math.round(talk*6)/6;if(faceKey===shut+'|'+talk)return;faceKey=shut+'|'+talk;const g=fc.getContext('2d'),k=512/FW;g.setTransform(1,0,0,1,0,0);g.clearRect(0,0,fc.width,fc.height);g.setTransform(k,0,0,-k,512,FB*k);g.lineCap=g.lineJoin='round';
 const blob=(x,y,r,c,a)=>{const q=g.createRadialGradient(x,y,0,x,y,r);q.addColorStop(0,c+a);q.addColorStop(.45,c+a.replace(/./,v=>(parseInt(v,16)*.62|0).toString(16)));q.addColorStop(1,c+'00');g.fillStyle=q;g.fillRect(x-r,y-r,2*r,2*r)};
 for(const s of[1,-1]){blob(42*s,-27,20,'#ff7a68','58');
  g.save();g.translate(30.5*s,-4);g.scale(s,1);const rx=15,ry=16.4,up=ry*(1-1.75*shut);
  g.save();g.beginPath();g.ellipse(0,0,rx,ry,0,Math.PI,0);if(1){g.ellipse(0,0,rx,Math.abs(up),0,0,Math.PI,up<0)}g.clip();   // the part of the eye under the upper lid
  if(up>-ry*.6){g.fillStyle='#fffaf6';g.fillRect(-20,-20,40,40);const x=-.6,y=-.9;g.fillStyle='#2f1a14';g.beginPath();g.ellipse(x,y,12.9,14.9,0,0,7);g.fill();const q=g.createRadialGradient(x,y-9,1,x,y-4,13);q.addColorStop(0,'#9a6040');q.addColorStop(.55,'#5e3727');q.addColorStop(1,'#33201a00');g.fillStyle=q;g.beginPath();g.ellipse(x,y,12,14,0,0,7);g.fill();g.fillStyle='#140b09';g.beginPath();g.ellipse(x,y+.4,6.8,8,0,0,7);g.fill();
   const sh=g.createLinearGradient(0,up,0,up-9);sh.addColorStop(0,'#3a201a88');sh.addColorStop(1,'#3a201a00');g.fillStyle=sh;g.fillRect(-20,up-9,40,10);g.fillStyle='#fff';g.beginPath();g.ellipse(x-4*s,y+5.6,3.7,4.2,0,0,7);g.fill();g.globalAlpha=.8;g.beginPath();g.arc(x+4.2*s,y-5.2,1.5,0,7);g.fill();g.globalAlpha=1}g.restore();
  g.fillStyle='#35201b';g.beginPath();const N=26,at=(a,o)=>[Math.cos(a)*(rx+o),Math.sin(a)*(up+o*(up<0?-.2:1))];for(let i=0;i<=N;i++){const a=Math.PI*(.02+.9*i/N),p=at(a,.9+3*Math.sin(Math.PI*Math.min(1,.2+.8*(i/N)))**.7);g.lineTo(...p)}for(let i=N;i>=0;i--)g.lineTo(...at(Math.PI*(.02+.9*i/N),-.35));g.fill();
  g.strokeStyle='#35201b';for(const[a,l]of[[.07,4.6],[.17,3.8]]){const[x,y]=at(Math.PI*a,.8);g.lineWidth=1.7;g.beginPath();g.moveTo(x,y);g.quadraticCurveTo(x+l*.7,y+l*.15,x+l,y+l*.75);g.stroke()}
  g.strokeStyle='#b9694e66';g.lineWidth=.8;g.beginPath();g.ellipse(0,1.5,rx*.95,ry+2.6,0,Math.PI*.22,Math.PI*.8);g.stroke();
  g.fillStyle='#5a3a30';g.beginPath();g.moveTo(-10.5,26);g.bezierCurveTo(-4,29.6,6,29.8,16,23.4);g.bezierCurveTo(6,26.6,-3,26,-10,21.6);g.bezierCurveTo(-12.6,20.8,-13,24.8,-10.5,26);g.fill();g.restore()}
 blob(0,-23,10,'#ff7a66','48');
 const o=talk*9,y=-47;if(talk>0){g.fillStyle='#7c2f30';g.beginPath();g.moveTo(-10,y);g.bezierCurveTo(-6,y-1,6,y-1,10,y);g.bezierCurveTo(8,y-5-o,-8,y-5-o,-10,y);g.fill();g.fillStyle='#e0807a';g.beginPath();g.ellipse(0,y-3-o*.55,5,1+o*.18,0,0,7);g.fill()}
 else{g.fillStyle='#d9766f';g.beginPath();g.moveTo(-11.5,y+.6);g.bezierCurveTo(-6,y-1.4,-3,y-.6,0,y-1.6);g.bezierCurveTo(3,y-.6,6,y-1.4,11.5,y+.6);g.bezierCurveTo(6.5,y-8.6,-6.5,y-8.6,-11.5,y+.6);g.fill()}
 g.strokeStyle='#a8483f';g.lineWidth=1.05;if(!talk){g.beginPath();g.moveTo(-13,y+1.3);g.bezierCurveTo(-7,y-4.6,7,y-4.6,13,y+1.3);g.stroke()}
 ftex.needsUpdate=true};

/* ---------- 3. The mother: the mesh of tools/measure_mother.mjs on its bones ---------- */
const J=Object.fromEntries(Object.entries(BODY.JOINTS).map(([k,v])=>[k,A(v)])),JN={root:V(0,0,0),spine:J.spine,head:J.head};
const bones=BODY.BONES.map(n=>{const b=new THREE.Bone();b.name=n;b.position.copy(JN[n]||J[n]);scene.add(b);b.updateMatrixWorld();return b}),B=Object.fromEntries(bones.map(b=>[b.name,b])),skel=new THREE.Skeleton(bones);
{let o=0;const take=(T,n)=>{const a=new T(raw,o,n);o+=Math.ceil(a.byteLength/4)*4;return a};
 for(const p of BODY.PARTS){const q=take(Int16Array,p.n*3),nr=take(Int8Array,p.n*3),si=take(Uint8Array,p.n*4),sw=take(Uint8Array,p.n*4),ix=take(p.n<65536?Uint16Array:Uint32Array,p.t),g=new THREE.BufferGeometry();
  g.setAttribute('position',new THREE.BufferAttribute(Float32Array.from(q,v=>v/20000),3));g.setAttribute('normal',new THREE.BufferAttribute(nr,3,true));g.setAttribute('skinIndex',new THREE.BufferAttribute(si,4));g.setAttribute('skinWeight',new THREE.BufferAttribute(sw,4,true));g.setIndex(new THREE.BufferAttribute(ix,1));
  let mt=M[p.mat];if(p.mat==='face'){const F=BODY.FACE,uv=new Float32Array(p.n*2);for(let i=0;i<p.n;i++)uv.set([(q[i*3]/20000+F.x)/2/F.x,(q[i*3+1]/20000-F.y0)/(F.y1-F.y0)],i*2);g.setAttribute('uv',new THREE.BufferAttribute(uv,2))}
  const m=new THREE.SkinnedMesh(g,mt);m.bind(skel,new THREE.Matrix4());m.frustumCulled=false;if(p.mat==='chair')seat.userData.m=m;m.castShadow=p.mat!=='face';m.receiveShadow=true;scene.add(m)}}

/* ---------- 4. Arms and legs: the elbow follows from shoulder and wrist ---------- */
const UPL=.27,FO=.235,rest={};for(const k of['L','R']){rest[k+'U']=J[k+'F'].clone().sub(J[k+'U']).normalize();rest[k+'F']=J[k+'H'].clone().sub(J[k+'F']).normalize();rest[k+'H']=J[k+'Hend'].clone().sub(J[k+'H']).normalize();rest[k+'T']=J[k+'S'].clone().sub(J[k+'T']).normalize();rest[k+'S']=J[k+'A'].clone().sub(J[k+'S']).normalize();rest[k+'A']=V(rest[k+'S'].x*0,0,1)}
const knee=(S,H,l1,l2,pole)=>{const d=H.clone().sub(S),n=Math.min(d.length(),l1+l2-.003),u=d.normalize(),a=(l1*l1-l2*l2+n*n)/(2*n),h=Math.sqrt(Math.max(0,l1*l1-a*a)),p=pole.clone().addScaledVector(u,-pole.dot(u)).normalize();return[S.clone().addScaledVector(u,a).addScaledVector(p,h),S.clone().addScaledVector(u,n)]};
const aim=(b,p,dir)=>{B[b].position.copy(p);B[b].quaternion.setFromUnitVectors(rest[b],dir.clone().normalize())};
/* hand: direction of the fingers and of the palm; the forearm takes part of the turn, so the wrist is not twisted */
const basis=(d,n)=>{const z=d.clone().normalize(),y=n.clone().addScaledVector(z,-n.dot(z)).normalize();return new THREE.Matrix4().makeBasis(y.clone().cross(z),y,z)},Q=()=>new THREE.Quaternion(),palm0={};
for(const k of['L','R']){const f=rest[k+'F'],s=V(0,1,0).cross(f).normalize();palm0[k]=f.clone().cross(s).multiplyScalar(k==='L'?1:-1)}
const poseArm=(k,S,H,pole,dir,palm,soft=.35)=>{const[E,W]=knee(S,H,UPL,FO,pole),fd=W.clone().sub(E).normalize();aim(k+'U',S,E.clone().sub(S));
 const ud=E.clone().sub(S).normalize(),qF=Q().setFromUnitVectors(rest[k+'U'].clone().applyQuaternion(B[k+'U'].quaternion),ud).multiply(B[k+'U'].quaternion);qF.premultiply(Q().setFromUnitVectors(rest[k+'F'].clone().applyQuaternion(qF),fd));
 const d=dir.clone().normalize().lerp(fd,soft).normalize(),qH=Q().setFromRotationMatrix(basis(d,palm).multiply(basis(rest[k+'H'],palm0[k]).transpose()));
 const now=palm0[k].clone().applyQuaternion(qF),want=palm.clone().addScaledVector(fd,-palm.dot(fd)).normalize();let a=Math.atan2(now.clone().cross(want).dot(fd),now.dot(want));qF.premultiply(Q().setFromAxisAngle(fd,a*.6));
 B[k+'F'].position.copy(E);B[k+'F'].quaternion.copy(qF);B[k+'H'].position.copy(W);B[k+'H'].quaternion.copy(qH);return[E,W]};
const poseLeg=(k,hip,an,q)=>{const[Kn,An]=knee(hip,an,J[k+'T'].distanceTo(J[k+'S']),J[k+'S'].distanceTo(J[k+'A']),V(0,1,.35));aim(k+'T',hip,Kn.clone().sub(hip));aim(k+'S',Kn,An.clone().sub(Kn));aim(k+'A',An,V(q*.3,-q*.25,1));return An};

/* ---------- 5. Cuff, tube, heart ---------- */
const cuffG=new THREE.Group();scene.add(cuffG);const ring=(p,m)=>add(new THREE.LatheGeometry(p.map(q=>new THREE.Vector2(...q)),72),m,null,cuffG);
ring([[.041,-.058],[.046,-.0615],[.0505,-.056],[.053,-.03],[.0535,0],[.053,.03],[.0505,.056],[.046,.0615],[.041,.058]],M.cuff);ring([[.0536,-.04],[.0546,-.037],[.0546,-.027],[.0536,-.024]],M.band);
const flap=add(new THREE.CylinderGeometry(.0552,.0552,.088,30,1,true,.2,1.15),M.cuff,null,cuffG);flap.material=M.cuff.clone();flap.material.side=2;flap.material.color.set('#3b628b');
const tube=add(new THREE.BufferGeometry(),M.dark);
const hs=new THREE.Shape();hs.moveTo(0,-.05);hs.bezierCurveTo(-.09,.01,-.05,.07,0,.03);hs.bezierCurveTo(.05,.07,.09,.01,0,-.05);
const heart=new THREE.Mesh(new THREE.ExtrudeGeometry(hs,{depth:.012,bevelSize:.009,bevelThickness:.009,bevelSegments:8,curveSegments:24}),new THREE.MeshPhysicalMaterial({color:'#e23d3d',emissive:'#e23d3d',emissiveIntensity:.25,roughness:.25,clearcoat:1,transparent:true}));B.spine.add(heart);heart.position.set(.03,.335,.185);
const level=new THREE.Line(new THREE.BufferGeometry().setFromPoints([V(0,0,0),V(1,0,0)]),new THREE.LineDashedMaterial({color:'#c62f2f',dashSize:.016,gapSize:.011,transparent:true}));scene.add(level);

/* ---------- The other devices: one group per metric, only the one on screen is visible ---------- */
const PR={};for(const k of['glu','uri','tmp','hr','wt']){PR[k]=new THREE.Group();scene.add(PR[k])}
const paper=(w,h,W,H)=>{const c=document.createElement('canvas');c.width=W;c.height=H;const t=new THREE.CanvasTexture(c);t.colorSpace=THREE.SRGBColorSpace;t.anisotropy=8;const m=new THREE.Mesh(new THREE.PlaneGeometry(w,h),new THREE.MeshBasicMaterial({map:t,toneMapped:false}));let last='';return{m,c,g:c.getContext('2d'),set(key,f){if(key===last)return;last=key;f(this.g,W,H);t.needsUpdate=true}}};
const digits=(p,v,u)=>p.set(v+u,(g,W,H)=>{g.fillStyle='#cfdccb';g.fillRect(0,0,W,H);g.fillStyle='#1d2822';g.textAlign='center';g.textBaseline='middle';g.font=`700 ${H*.56}px "Segoe UI",system-ui`;g.fillText(v,W/2,u?H*.42:H*.54);if(u){g.font=`600 ${H*.2}px "Segoe UI",system-ui`;g.fillText(u,W/2,H*.84)}});
const metal=mat('#c9d1d3',.25,{metalness:.8}),red=mat('#c81e2b',.15,{clearcoat:1}),water=mat('#8fd0f2',.05,{transparent:true,opacity:.75,clearcoat:1});
/* blood glucose */
const meter=new THREE.Group();PR.glu.add(meter);box(.056,.018,.09,.009,M.white,null,meter);box(.044,.004,.046,.002,M.dark,V(0,.0085,-.012),meter);const mScr=paper(.039,.04,256,264);mScr.m.rotation.x=-Math.PI/2;mScr.m.position.set(0,.0109,-.012);meter.add(mScr.m);add(new THREE.CylinderGeometry(.007,.007,.004,30),M.btn,V(0,.0098,.027),meter);
const gs=add(new THREE.BoxGeometry(.0075,.0012,.034),M.white,V(0,0,-.06),meter);add(new THREE.BoxGeometry(.0076,.0014,.006),M.dark,V(0,0,-.0735),meter);
const pen=new THREE.Group();PR.glu.add(pen);add(new THREE.CapsuleGeometry(.0095,.075,8,30),M.cuff,V(0,.066,0),pen);add(new THREE.CylinderGeometry(.0085,.0055,.018,30),M.white,V(0,.012,0),pen);add(new THREE.CylinderGeometry(.0006,.0003,.007,8),metal,V(0,0,0),pen);box(.006,.014,.004,.0018,M.btn,V(0,.07,.0095),pen);
const drop=add(new THREE.SphereGeometry(.0042,24,18),red,null,PR.glu),wet=[...Array(9)].map((_,i)=>add(new THREE.SphereGeometry(.0022+.0011*(i%3),16,12),water,null,PR.glu));
/* urine protein */
const glass=mat('#ffffff',.08,{transparent:true,opacity:.28,side:2,clearcoat:1,depthWrite:false}),cup=new THREE.Group();cup.position.set(.4,.703,.42);PR.uri.add(cup);
add(new THREE.LatheGeometry([[0,.002],[.026,.002],[.033,.085],[.0345,.087],[.0355,.085],[.0285,0],[0,0]].map(q=>new THREE.Vector2(...q)),60),glass,null,cup).castShadow=false;const pee=add(new THREE.CylinderGeometry(.0308,.0262,.045,50),mat('#f0c94c',.15,{transparent:true,opacity:.82}),V(0,.0255,0),cup);pee.castShadow=false;
const stick=new THREE.Group();PR.uri.add(stick);box(.009,.115,.0016,.0006,M.white,V(0,.0575,0),stick);const PADS=['#e9df78','#f0b58c','#d8e6c4'],stickS=stick.scale.setScalar(1.3),pads=PADS.map((c,i)=>add(new THREE.BoxGeometry(.0084,.0084,.0012),mat(c,.8),V(0,.007+i*.0125,.0013),stick));
const card=paper(.17,.085,1024,512);card.m.position.set(.6,.757,.36);card.m.rotation.set(-.16,.3,0,'YXZ');PR.uri.add(card.m);const back=box(.176,.092,.012,.005,M.white,V(0,0,-.0068),card.m);
const paintCard=()=>card.set('x',(g,W,H)=>{g.fillStyle='#fff';g.fillRect(0,0,W,H);g.fillStyle='#17241d';g.font='700 62px "Segoe UI",system-ui';g.textAlign='center';g.fillText(guides[2].n,W/2,94);['#e9df78','#cfd873','#a9c77a','#7fb58a','#5a9f93'].forEach((c,i)=>{const x=112+i*200;g.fillStyle=c;g.beginPath();g.roundRect(x-80,150,160,170,18);g.fill();g.fillStyle='#17241d';g.font='600 42px "Segoe UI",system-ui';g.fillText(scaleText[i],x,398)})});paintCard();
const napkin=box(.075,.003,.15,.001,mat('#eef4f1',.95),V(.5,.7045,.52),PR.uri);
/* thermometer: origin at the metal tip, body along y */
const therm=new THREE.Group();PR.tmp.add(therm);add(new THREE.CapsuleGeometry(.0028,.012,6,20),metal,V(0,.008,0),therm);box(.0095,.04,.0065,.003,M.white,V(0,.034,0),therm);box(.0185,.07,.0095,.0045,M.white,V(0,.084,0),therm);box(.0135,.03,.002,.0009,M.dark,V(0,.077,.0045),therm);const tScr=paper(.027,.0115,512,218);tScr.m.rotation.z=Math.PI/2;tScr.m.position.set(0,.077,.0057);therm.add(tScr.m);add(new THREE.CylinderGeometry(.0036,.0036,.002,24),M.btn,V(0,.106,.005),therm).rotation.x=Math.PI/2;
/* heart rate: waves at the wrist */
const waves=[0,1].map(()=>{const m=new THREE.Mesh(new THREE.RingGeometry(.9,1,60),new THREE.MeshBasicMaterial({color:'#e23d3d',transparent:true,side:2,depthTest:false}));m.renderOrder=5;PR.hr.add(m);return m});
/* scale */
const scale=new THREE.Group();PR.wt.add(scale);box(.34,.026,.32,.012,M.white,V(0,.02,.03),scale);box(.32,.004,.3,.002,mat('#dfeee6',.25,{clearcoat:1}),V(0,.0335,.03),scale);const wScr=paper(.085,.036,512,217);wScr.m.rotation.x=-Math.PI/2;wScr.m.position.set(0,.0362,.147);scale.add(wScr.m);const rug=box(.74,.03,.66,.014,cloth('#d9a441','#ffe3a3'),V(0,.014,.04),PR.wt);

/* ---------- 6. Pose of each step: S right way, B usual mistake, cam camera position and target ---------- */
const near=[V(.44,1.4,.93),V(.275,.735,.43)],tab=[V(.72,1.32,1.22),V(.495,.735,.445)],all=[V(1.75,1.2,2.9),V(.08,.64,.08)],bust=[V(1.25,1.2,1.45),V(.1,.93,.06)],wrist=[V(.35,1.3,1.35),V(.03,.83,.14)],up=[V(1.6,1.45,3.9),V(.0,.83,.02)];
const POSE={bp:[{S:{L:'belly'},B:{lean:1,cross:1,L:'belly'},cam:all},{S:{desk:1,L:'table'},B:{L:'hang'},cam:[V(1.15,1.45,2.6),V(.17,.8,.14)]},{S:{desk:1,cuff:1,L:'table'},B:{desk:1,cuff:1,slip:1,L:'table'},cam:[V(1.3,1.35,1.7),V(.2,.86,.12)]},{S:{desk:1,cuff:1,L:'table'},B:{lean:.3,desk:1,cuff:1,talk:1,L:'table'},cam:[V(1.0,1.6,2.3),V(.26,.85,.18)]}],
 glu:[0,1,2,3].map(()=>({S:{desk:1,L:'table'},B:{desk:1,L:'table'},cam:near})),uri:[0,1,2,3].map(()=>({S:{desk:1,L:'belly'},B:{desk:1,L:'belly'},cam:tab})),
 tmp:[{S:{L:'open'},cam:bust},{S:{L:'close'},B:{L:'open'},cam:bust},{S:{L:'close'},cam:[V(.75,1.1,1.35),V(.14,.93,.1)]}],
 hr:[{S:{L:'belly'},cam:all},{S:{L:'pulse',R:'pulse'},B:{L:'pulse',R:'thumb'},cam:wrist},{S:{L:'pulse',R:'pulse'},B:{L:'pulse',R:'pulse',talk:1},cam:[V(.5,1.35,1.9),V(.03,.93,.1)]}],
 wt:[{S:{away:1,stand:1,L:'hang',R:'hang'},B:{away:1,rug:1,stand:1,L:'hang',R:'hang'},cam:[V(.55,.95,1.15),V(0,.03,.04)]},{S:{stand:1,L:'hang',R:'hang'},B:{stand:1,tilt:1,L:'hang',R:'hang'},cam:up},{S:{stand:1,L:'hang',R:'hang'},cam:up}]};
POSE.glu[3].cam=[V(.5,1.3,1.0),V(.37,.72,.5)];
const KEYS=['lean','cross','desk','cuff','slip','talk','stand','tilt','away','rug'],now={},GID=()=>W.guides[ui.gi].id,CUR=()=>POSE[GID()][ui.step];let from={},to=CUR().S,clock=0,hFrom={},hNow={};const DUR=1.5;
let fly=null;const frame=jump=>{const c=CUR().cam,w=stage.clientWidth/stage.clientHeight,k=Math.max(1,.98/w)*1.03,pos=c[1].clone().add(c[0].clone().sub(c[1]).multiplyScalar(k));
 if(jump){fly=null;cam.position.copy(pos);orbit.target.copy(c[1]);return}fly={p0:cam.position.clone(),t0:orbit.target.clone(),p1:pos,t1:c[1],t:0}};
orbit.addEventListener('start',()=>fly=null);
const changed=ui.changed=why=>{const set=POSE[GID()],p=CUR();to=ui.bad?p.B:p.S;from={...now};hFrom={...hNow};clock=0;
 if(why==='again'&&!ui.bad&&(ui.step||set[0].B)){const q=ui.step?set[ui.step-1].S:set[0].B;from=q;hFrom={L:q.L,R:q.R||'belly'}}
 if(why==='guide'){from=to;hFrom={L:to.L,R:to.R||'belly'}}
 if(why!=='side')frame(calm.matches||why==='guide');if(calm.matches)clock=99};
changed('guide');
/* ---------- 7. Labels tied to a 3D point: point, side, height; the words are in measuring.py ---------- */
const spot=(b,v)=>B[b].localToWorld(v),P={back:()=>spot('spine',V(.13,.36,-.05)),feet:()=>spot('LA',V(.01,-.03,.06)),feetBad:()=>spot('RA',V(0,-.02,.05)),heart:()=>heart.getWorldPosition(V(0,0,0)).add(V(-.03,.03,0)),hand:()=>spot('LH',V(.01,.01,.06)),cuff:()=>cuffG.position,elbow:()=>B.LF.position,knob:()=>knob.getWorldPosition(V(0,0,0)),mouth:()=>spot('head',V(0,.115,.1)),tip:()=>tipAt(.123,-.0098,.006),tipSide:()=>tipAt(.121,-.0168,.003),drop:()=>drop.position,meter:()=>meter.localToWorld(V(.02,.011,-.01)),gstrip:()=>meter.localToWorld(V(0,0,-.055)),cup:()=>cup.localToWorld(V(-.02,.03,.025)),pad:()=>stick.localToWorld(V(0,.007,.002)),stick:()=>stick.localToWorld(V(0,.09,.002)),card:()=>card.m.localToWorld(V(-.066,.008,.002)),therm:()=>therm.localToWorld(V(0,.06,.005)),tscr:()=>therm.localToWorld(V(0,.08,.006)),arm:()=>B.LF.position,wristL:()=>hNow.pulse||B.LH.position,scale:()=>V(.1,.036,.08),wscr:()=>V(0,.037,.15),rug:()=>V(.26,.03,.27),head:()=>spot('head',V(.06,.2,.05))};
const LB={bp:[[[['back',1,-.13],['feet',1,.06]],[['back',1,-.13],['feetBad',1,.08]]],[[['heart',-1,-.12],['hand',1,.16]],[['hand',1,-.1]]],[[['cuff',1,-.2],['elbow',-1,.24]],[['elbow',1,.18]]],[[['knob',1,.16],['mouth',1,-.05]],[['mouth',1,-.05]]]],
 glu:[[[['tip',1,-.2],['gstrip',1,.12]],[['tip',1,-.2]]],[[['tipSide',-1,.2]],[['tip',-1,.2]]],[[['drop',-1,-.2]],[['drop',-1,-.2],['meter',1,.16]]],[[['meter',1,-.22]]]],
 uri:[[[['cup',-1,-.2]]],[[['pad',-1,-.22]],[['pad',-1,-.22]]],[[['stick',-1,.12]],[['pad',-1,.1]]],[[['card',-1,-.2]]]],
 tmp:[[[['therm',1,-.2]]],[[['arm',1,.05]],[['arm',1,-.05]]],[[['tscr',1,-.16]]]],
 hr:[[[['back',1,-.13]]],[[['wristL',1,-.24]],[['wristL',1,-.24]]],[[['wristL',1,.16]],[['mouth',1,-.05]]]],
 wt:[[[['scale',1,-.22]],[['rug',1,-.24]]],[[['scale',1,-.12]],[['head',1,-.02]]],[[['wscr',1,-.14]]]]};
const els=[0,1].map(()=>{const d=document.createElement('p');d.className='m-label';stage.append(d);return d});
const label=(show)=>{const side=ui.bad?1:0,list=LB[GID()][ui.step][side],text=W.guides[ui.gi].steps[ui.step].lb[side],w0=stage.clientWidth,H=stage.clientHeight;let svg='';
 els.forEach((d,i)=>{const l=list[i];if(!l||!show){d.style.opacity=0;return}const q=P[l[0]]().clone().project(cam),x=(q.x+1)/2*w0,y=(1-q.y)/2*H;const tx=l[0]==='knob'&&shown==='118/76'?W.shows:text[i];if(d.textContent!==tx)d.textContent=tx;d.classList.toggle('bad',ui.bad);
  const w=d.offsetWidth,h=d.offsetHeight,cxx=Math.min(w0-w-10,Math.max(10,x+l[1]*w0*.17-(l[1]<0?w:0))),cy=Math.min(H-h-86,Math.max(10,y+l[2]*H-h/2));d.style.transform=`translate(${cxx}px,${cy}px)`;d.style.opacity=1;
  const c=ui.bad?'#b42318':'#00733a',ex=l[1]<0?cxx+w:cxx;svg+=`<path d="M${x} ${y}L${Math.min(cxx+w,Math.max(cxx,ex))} ${cy+h/2}" stroke="${c}" stroke-width="2"/><circle cx="${x}" cy="${y}" r="5" fill="${c}" stroke="#fff" stroke-width="2"/>`});ui.$('ln').innerHTML=svg};

/* ---------- 8. Loop: pose, then draw ---------- */
const ease=x=>{x=Math.min(1,Math.max(0,x));return x*x*(3-2*x)},mix=(a,b,k)=>a+(b-a)*k,T=new THREE.Clock(),UP=V(0,1,0);
const tipAt=(a,b,c)=>{const f=rest.LF,s=V(0,1,0).cross(f).normalize(),u=f.clone().cross(s);return B.LH.localToWorld(f.clone().multiplyScalar(a).addScaledVector(s,b).addScaledVector(u,c))};
/* movement of each device, by step and time */
const upTo=(o,dir)=>o.quaternion.setFromUnitVectors(V(0,1,0),dir.normalize());
const props=(id,t,live)=>{for(const k in PR)PR[k].visible=k===id;seat.visible=seat.userData.m.visible=id!=='wt';M.shoe.color.set(id==='wt'?'#f6c3a6':'#f7f3ec');const c=clock,go1=ease((c-.6)/1.2);
 if(id==='glu'){const side=tipAt(.121,-.0165,.004),mid=tipAt(.121,-.0098,.0125),at=ui.step===1&&ui.bad?mid:side,big=ui.step===2&&ui.bad?.45:1;
  pen.visible=ui.step===1;const pd=(ui.bad?V(.12,1,.35):V(-.75,.75,.35)).normalize(),dist=mix(.09,.001,go1)+(c>2.1&&c<2.3?-.002:0);pen.position.copy(at).addScaledVector(pd,dist);upTo(pen,pd.clone());
  drop.visible=ui.step===2||(ui.step===1&&c>2.3);drop.position.copy(at).addScaledVector(ui.step===1&&ui.bad?V(0,1,0):V(-.6,.8,0),.002);drop.scale.setScalar(big*(ui.step===1?ease((c-2.3)/.8):1));
  const rest0=V(.41,.7125,.5),on=drop.position.clone();const dir=V(.62,-.12,.6).normalize(),q=ui.step===2?go1:ui.step===3?1-go1:0;
  /* the end of the strip is at z = -.077 of the meter */
  const flat=new THREE.Quaternion().setFromAxisAngle(V(0,1,0),.55),hold=new THREE.Quaternion().setFromUnitVectors(V(0,0,1),V(-.22,.1,1).normalize());meter.quaternion.slerpQuaternions(flat,hold,q);meter.position.lerpVectors(rest0,on.clone().addScaledVector(V(-.22,.1,1).normalize(),.077),q);
  digits(mScr,ui.step===3?'5.0':ui.step===2&&c>2.2?(ui.bad?'Err':c<4.2?String(Math.ceil(4.2-c)):'5.0'):'--',ui.step===3||(ui.step===2&&!ui.bad&&c>4.2)?'mmol/L':'');
  wet.forEach((w,i)=>{w.visible=ui.step===0&&ui.bad;w.position.copy(tipAt(.03+.01*i,((i*7)%5-2)*.0085,.0115-(i%2)*.0015))})}
 if(id==='uri'){const C0=cup.position,vert=V(.12,1,-.1).normalize();let p,q=new THREE.Quaternion(),stain=0;const qv=new THREE.Quaternion().setFromUnitVectors(V(0,1,0),vert),ql=new THREE.Quaternion().setFromEuler(new THREE.Euler(-Math.PI/2,0,0)),lie=V(.5,.7078,.585);
  if(ui.step===0){p=lie;q=ql}else if(ui.step===1){const dip=ui.bad?go1:c<2.6?go1:1-ease((c-2.6)/.9);p=C0.clone().add(V(-.004,mix(.115,.012,dip),.004));q=qv;stain=ui.bad?ease((c-2.2)/2):c>1.6?.25:0}
  else if(ui.step===2){if(ui.bad){p=V(.5,.725,.52);q.setFromUnitVectors(V(0,1,0),V(.1,1,0).normalize());stain=ease((c-.8)/2)}else{p=C0.clone().add(V(0,.115,0)).lerp(lie,go1);q.slerpQuaternions(qv,ql,go1);stain=.25}}
  else{p=lie.clone().lerp(V(.545,.7078,.55),go1);q=ql;stain=.25}
  stick.position.copy(p);stick.quaternion.copy(q);napkin.visible=ui.step!==1;const run=ui.step===2&&ui.bad||ui.step===1&&ui.bad;pads.forEach((m,i)=>m.material.color.set(PADS[i]).lerp(new THREE.Color(run?'#a98f5a':PADS[i]),run?stain*.8:0));
  const lv=ui.step===0?Math.max(.01,ease((c-1)/2.2)):1;pee.scale.y=lv;pee.position.y=.003+.0225*lv;cup.visible=ui.step<3}
 if(id==='tmp'){const S=B.LU.position,tip=S.clone().add(V(-.004,-.082,.035)),d0=V(.12,.3,1).normalize(),q0=new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().makeBasis(d0.clone().cross(V(0,1,0)).normalize().negate(),d0,V(0,1,0).cross(d0).cross(d0).normalize()));
  const face=new THREE.Quaternion().setFromUnitVectors(V(0,0,1),cam.position.clone().sub(therm.position).normalize()).multiply(new THREE.Quaternion().setFromAxisAngle(V(0,0,1),-1.571)),k=ui.step===2?go1:0;const inn=ui.step===0?go1:1;
  therm.position.copy(tip).addScaledVector(d0,(1-inn)*.12).lerp(V(.06,.955,.33),k);therm.quaternion.slerpQuaternions(q0,face,k);therm.scale.setScalar(1.45+.35*k);
  const v=Math.min(36.8,34.2+Math.max(0,c-1)*.65);digits(tScr,ui.step===0?'Lo':ui.bad?Math.min(35.6,34.2+c*.3).toFixed(1):ui.step===1?v.toFixed(1):'36.8','')}
 if(id==='hr'){const on=ui.step>0&&!ui.bad&&c>1.8;waves.forEach((w,i)=>{const f=((t*1.3+i*.5)%1);w.visible=on&&live>0;w.position.copy(hNow.pulse);w.quaternion.copy(cam.quaternion);w.scale.setScalar(.012+f*.045);w.material.opacity=(1-f)*.8})}
 if(id==='wt'){rug.visible=now.rug>.01;rug.scale.set(1,Math.max(.01,now.rug),1);scale.position.y=now.rug*.026;scale.rotation.z=now.rug*.05;const v=ui.step===0?(ui.bad?(c%1<.5?'0.4':'1.1'):'0.0'):ui.bad?(c%.7<.35?'56.9':'59.6'):c<1.6&&ui.step===1?(40+c*11).toFixed(1):'58.4';digits(wScr,v,'kg')}};
/* first step of the scale: nobody stands on it */
const crowd=[];scene.traverse(o=>{if(o.isSkinnedMesh&&o!==seat.userData.m)crowd.push(o)});
const size=()=>{const w=stage.clientWidth,h=stage.clientHeight;if(!w||!h)return;R.setSize(w,h,false);cam.aspect=w/h;cam.updateProjectionMatrix();frame(true)};
new ResizeObserver(size).observe(stage);size();
let slow=0;R.setAnimationLoop(()=>{if(!ui.box.open){T.getDelta();return}const raw=T.getDelta(),dt=Math.min(.1,raw),t=T.elapsedTime;
 /* slow phone: draw fewer pixels to stay smooth */
 slow=raw>.034?slow+1:Math.max(0,slow-2);if(slow>45&&R.getPixelRatio()>1){R.setPixelRatio(1);R.setSize(stage.clientWidth,stage.clientHeight,false);slow=0}
 clock+=dt;const id=GID(),wait=.3,k=ease((clock-wait)/DUR),live=calm.matches?0:1;
 for(const n of KEYS)now[n]=mix(from[n]||0,to[n]||0,k);
 const hip=now.stand*.425;B.root.position.y=hip;B.spine.position.copy(J.spine).add(V(now.tilt*-.03,hip,0));B.spine.rotation.z=now.tilt*.16;
 const breath=Math.sin(t*1.5)*live;B.spine.rotation.x=now.lean*.34;B.spine.scale.set(1+breath*.003,1,1+breath*.006);B.spine.updateMatrixWorld();
 const sp=v=>B.spine.localToWorld(v.clone().sub(J.spine));
 B.head.position.copy(sp(J.head));B.head.rotation.set(now.lean*.3+.05+breath*.006,.2+now.talk*Math.sin(t*2.1)*.22*live,now.talk*Math.sin(t*3.1)*.05*live);
 const bl=t%4.2,shut=Math.max(.125,live&&bl<.2?Math.sin(bl/.2*Math.PI):0);drawFace(shut,now.talk>.5?Math.abs(Math.sin(t*5.2))*live+.01:0);
 const c=now.cross,u=now.stand,HP=V(0,hip,0);poseLeg('L',J.LT.clone().add(HP),V(mix(mix(.1,-.035,c),.075,u),mix(.09,.127,u),mix(mix(.42,.4,c),-.01,u)),0);poseLeg('R',J.RT.clone().add(HP),V(mix(mix(-.1,.06,c),-.075,u),mix(mix(.09,.12,c),.127,u),mix(mix(.42,.53,c),-.01,u)),c);
 const S=sp(J.LU),SR=sp(J.RU);
 /* a hand resting on the belly: a point on its surface, palm against it */
 const belly=(u,d)=>{const n=V(...u).normalize(),p=V(n.x*.128,.685+n.y*.143,.055+n.z*.13),m=V(n.x/.128,n.y/.143,n.z/.13).normalize(),q=V(...d);q.addScaledVector(m,-q.dot(m)).normalize();return{p:sp(p.addScaledVector(m,.021).addScaledVector(q,-.05)),d:q.transformDirection(B.spine.matrixWorld),n:m.negate().transformDirection(B.spine.matrixWorld)}};
 const lo=belly([.32,-.4,.85],[-1,-.1,.1]),hi=belly([-.3,.22,.9],[1,-.3,.1]),wp=sp(V(.035,.775,.2)),pn=V(.1,.85,.45).normalize(),pd=V(.95,-.3,-.05).normalize(),tp=wp.clone().addScaledVector(pn,.022);hNow.pulse=tp;
 /* each arm pose: p wrist, d fingers, n palm, e elbow */
 const HL={belly:{...lo,e:V(1,-.55,-.7)},table:{p:V(.25,.737,.285),d:V(.08,.03,1),n:V(-.1,1,0),e:V(.35,-1,-.1),soft:0},hang:{p:S.clone().add(V(.075,-.488,.03)),d:V(.02,-1,.1),n:V(-1,0,.1),e:V(.3,0,-1)},close:{...lo,e:V(.12,-1,-.55)},open:{p:S.clone().add(V(.27,-.3,.17)),d:V(.7,-.6,.4),n:V(-.4,-.9,0),e:V(.6,-.2,-1)},pulse:{p:wp,d:V(-1,.12,.2),n:pn,e:V(.6,-1,-.5)}},
  HR={belly:{...hi,e:V(-1,-.55,-.7)},hang:{p:SR.clone().add(V(-.075,-.488,.03)),d:V(-.02,-1,.1),n:V(1,0,.1),e:V(-.3,0,-1)},pulse:{p:tp.clone().addScaledVector(pd,-.125),d:pd,n:V(-.25,-.9,-.35),e:V(-1,-.5,-.6)}};
 {const n=HR.pulse.n.clone().normalize();HR.thumb={...HR.pulse,p:tp.clone().addScaledVector(pd,-.075).addScaledVector(n.clone().negate().cross(pd).normalize(),-.057).addScaledVector(n,-.012)}}
 const blend=(T,a,b)=>{const x=T[a]||a,y=T[b],q=x===y?{...x}:{soft:mix(x.soft??.35,y.soft??.35,k),p:x.p.clone().lerp(y.p,k),d:x.d.clone().lerp(y.d,k),n:x.n.clone().lerp(y.n,k),e:x.e.clone().lerp(y.e,k)};if(x!==y)q.p.addScaledVector(V(0,.5,.8),Math.sin(k*Math.PI)*.09);return q};
 const l=hNow.L=blend(HL,hFrom.L||'belly',to.L),rr=hNow.R=blend(HR,hFrom.R||'belly',to.R||'belly');
 const[E]=poseArm('L',S,l.p,l.e,l.d,l.n,l.soft);poseArm('R',SR,rr.p,rr.e,rr.d,rr.n);
 for(const b of bones)b.updateMatrixWorld();
 props(id,t,live);
 desk.visible=now.desk>.01;desk.position.set((1-now.desk)*.8,0,0);desk.scale.setScalar(.75+.25*now.desk);desk.updateMatrixWorld(true);
 unit.visible=id==='bp';const m=id==='bp'&&ui.step===3&&!ui.bad?Math.max(0,clock-1.4):0,going=m>.3&&m<7,pump=going?Math.min(1,(m-.3)/2.5):0,sys=m<.3?0:m<3?Math.round((m-.3)/2.7*162):m<7?Math.round(mix(162,118,ease((m-3)/4))):118;
 knob.position.y=.054-(m>0&&m<.4?.003:0);if(m>=7)screen('118','76');else if(going)screen(String(sys),'');else screen('0','0');
 const dir=E.clone().sub(S).normalize(),on=S.clone().addScaledVector(dir,mix(.188,.275,now.slip)),off=V(.42,1.12,.32);cuffG.visible=now.cuff>.01;cuffG.position.lerpVectors(off,on,now.cuff);
 cuffG.quaternion.setFromUnitVectors(UP,dir.negate());const fat=1+pump*(.08+.012*Math.sin(t*9)*live)+(1-now.cuff)*.3;cuffG.scale.set(fat,1,fat);
 tube.visible=now.cuff>.4;if(tube.visible){const u=unit.localToWorld(V(-.082,.026,-.02)),w=cuffG.localToWorld(V(.02,-.057,.044));tube.geometry.dispose();tube.geometry=new THREE.TubeGeometry(new THREE.CatmullRomCurve3([w,w.clone().lerp(u,.3).add(V(.05,-.05,.02)),w.clone().lerp(u,.72).setY(.712).add(V(.0,0,.03)),u]),32,.0042,10)}
 const hv=id==='bp'&&ui.step===1?ease((clock-.8)/.6):0;heart.visible=level.visible=hv>.01;heart.material.opacity=hv;heart.scale.setScalar(.5+.035*Math.sin(t*7)*live);
 if(level.visible){const h=heart.getWorldPosition(V(0,0,0));level.geometry.setFromPoints([h,V(.36,h.y,h.z)]);level.computeLineDistances();level.material.opacity=hv}
 if(fly){fly.t+=dt/1.3;const q=ease(fly.t);cam.position.lerpVectors(fly.p0,fly.p1,q);orbit.target.lerpVectors(fly.t0,fly.t1,q);if(fly.t>=1)fly=null}
 for(const m of crowd)m.visible=now.away<.5;orbit.update();R.render(scene,cam);label(clock>wait+DUR*.8)});
}
