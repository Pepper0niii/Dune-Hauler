/* ---------- v4: objects, wires, rigs, steps (spliced into the v3 guide engine by tools/build_assembly_v4.py) ---------- */
const VAR=(location.hash||'').toLowerCase()==='#b'?'B':'A';
const L4=VAR==='B'?DATA.layB:DATA.layA;
const FT=L4.FT,RT=L4.RT,IX=L4.IX,IY=L4.IY;
const C={};L4.comps.forEach(c=>C[c[0]]=c.slice(2,8));
const cb=(name,m)=>{const q=C[name];return box(q[0],q[1],q[2],q[3],q[4],q[5],m)};
const H=L4.hub,P=L4.pca,B=L4.buck,RM=L4.remote,DK=L4.dock,FZ=L4.fuse,SW=L4.switch,SB=L4.bridge,PB=L4.block;
const OBJ={};const RIGS={};const rigGroup=id=>RIGS[id]||(RIGS[id]=(()=>{const g=new THREE.Group();scene.add(g);return g})());
function add(id,o,rig,show,opt={}){const leds=Object.values(LEDS);o.traverse(c=>{if(c.isMesh){c.castShadow=true;if(!o.userData.mats&&c.material&&!leds.includes(c.material))c.material=c.material.clone()}});rigGroup(rig).add(o);OBJ[id]=Object.assign({id,o,rig,show,base:o.position.clone()},opt);return o}

/* printed parts */
add('base',printed(VAR==='B'?'trayB':'baseA'),'tray','layout',{from:[0,0,80]});
[1,2,3].forEach(k=>add('dog'+k,printed((VAR==='B'?'dogB':'dogA')+k,'#9fb4c8'),'dog'+k,'layout',{from:[0,0,60],d:.3+k*.12}));
if(VAR==='B')add('v3base',printed('v3base','#dcebff'),'v3base','layout',{from:[0,0,80],d:.2});

/* inserts */
H.clamps.forEach(([x,y],i)=>add('insC'+i,insert(x,y,H.z1-5,H.z1,2.4),'tray','ins',{from:[0,0,7],d:.4+i*.8,dur:.7,iron:1}));
P.holes.forEach(([x,y],i)=>add('insP'+i,insert(x,y,P.z0-4,P.z0,1.9),'tray','ins',{from:[0,0,7],d:2.8+i*.7,dur:.6,iron:1}));
B.holes.forEach(([x,y],i)=>add('insB'+i,insert(x,y,B.z0-4,B.z0,1.9),'tray','ins',{from:[0,0,7],d:5.6+i*.7,dur:.6,iron:1}));
if(VAR==='B')L4.holesB.forEach(([x,y],i)=>add('insU'+i,insert(x,y,0,5,2.4),'tray','ins_under',{from:[0,0,-7],d:.6+i*.9,dur:.75,iron:-1}));

/* hub (built and tested on the bench, as in v3) */
const hubG=G(box(H.x0,H.x1,H.y0,H.y1,H.z0,H.z1,perfMat));
add('hubBoard',hubG,'hub','hub',{from:[0,0,50]});
add('hubParts',G(cb('hub ports + plugs',MT.black),cb('hub 5 V terminal',MT.term),cb('optos + resistors',MT.black)),'hub','hub',{from:[0,0,30],d:.6});
add('esp',G(cb('ESP32 + headers',MT.pcbBlack),(()=>{const q=C['ESP32 + headers'];return box(q[0]+14,q[0]+34,q[2]+5,q[3]-5,q[5],q[5]+2.5,MT.can)})()),'hub','hub_test',{from:[0,0,40],d:.2});
add('mpu',G(cb('MPU-6050',MT.pcbPurple)),'hub','hub_test',{from:[0,0,40],d:.8});
add('wUsbPlug',G(cb('USB-C plug',MT.grey)),'hub','hub_test',{from:[-30,0,0],d:1.6,hide:'v3mount'});

/* floor parts */
add('switch',G(cb('switch body',MT.dark),cylZ(SW.hole[0],SW.hole[1],SB.z1,SB.z1+9,3,MT.steel),cylZ(SW.hole[0],SW.hole[1],SB.z1,SB.z1+2,5,MT.steel),cylZ(SW.hole[0],SW.hole[1],SB.z1+9,SB.z1+20,1.1,MT.steel)),'tray','switch',{from:[0,0,-25],d:.4,dur:1.1});
add('fuse',G(box(FZ.x0,FZ.x1,FZ.y0+1,FZ.y1-1,FZ.z0,FZ.z1,MT.black),cylX(FZ.x0+6,FZ.x1-6,(FZ.y0+FZ.y1)/2,(FZ.z0+FZ.z1)/2,3.4,MT.fuseGlass),box(FZ.x0-3,FZ.x0+2,FZ.y0+3,FZ.y1-3,FZ.z0+2,FZ.z1-2,MT.gold),box(FZ.x1-2,FZ.x1+3,FZ.y0+3,FZ.y1-3,FZ.z0+2,FZ.z1-2,MT.gold)),'tray','fuse',{from:[0,0,35],d:.8});
L4.bars.forEach((m,i)=>add('zipF'+i,G(box((m.x0+m.x1)/2-1.6,(m.x0+m.x1)/2+1.6,m.y0,m.y1,FZ.z1,FZ.z1+1,MT.zip)),'tray','fuse',{from:[0,0,10],d:2.0+i*.4,dur:.5}));
add('buck',G(box(B.x0,B.x1,B.y0,B.y1,B.z0,B.z0+1.6,MT.pcbBlue),cylZ((B.x0+B.x1)/2,(B.y0+B.y1)/2,B.z0+1.6,B.z0+8.6,6,MT.dark),cylZ((B.x0+B.x1)/2-4,B.y1-8,B.z0+1.6,B.z0+11.6,4,MT.black),cylZ((B.x0+B.x1)/2-4,B.y0+8,B.z0+1.6,B.z0+11.6,4,MT.black),box(B.x1-7,B.x1-2,(B.y0+B.y1)/2+6,(B.y0+B.y1)/2+12,B.z0+1.6,B.z0+10.6,MT.term),cylZ(B.x0+3,B.y0+3,B.z0+1.6,B.z0+2.6,1,MT.ledB)),'tray','buck',{from:[0,0,40],d:.2});
B.holes.forEach(([x,y],i)=>add('scrB'+i,screw(x,y,B.z0+1.6,-1,'m25'),'tray','buck',{from:[0,0,16],d:1.4+i*.5,dur:.7,spin:1}));
H.clamps.forEach(([x,y],i)=>add('scrC'+i,screw(x,y,H.z1+1.6,-1,'m3'),'dog'+(i+1),'hub_in',{from:[0,0,16],d:2.6+i*.5,dur:.7,spin:1}));
const rz=RM.z0;
add('remote',G(box(RM.x0,RM.x1,RM.y0,RM.y1,rz,rz+1.6,MT.pcbGreen),...[0,1,2,3].map(i=>cylZ(RM.x0+16+i*12,(RM.y0+RM.y1)/2,rz+1.6,rz+4,2.4,MT.black)),cb('remote LED',MT.ledR),cb('remote slide switch tab',MT.white)),'tray','remote',{from:[0,0,40],d:.2});
RM.holes.forEach(([x,y],i)=>add('scrR'+i,screw(x,y,rz+1.6,-1,'m2'),'tray','remote',{from:[0,0,16],d:1.3+i*.5,dur:.7,spin:1}));
const pz=P.z1;const pcaG=G(box(P.x0,P.x1,P.y0,P.y1,P.z0,pz,MT.pcbBlue),box(P.x0+2,P.x0+9,-5,5,pz,pz+9,MT.termG),box((P.x0+P.x1)/2-3,(P.x0+P.x1)/2+5,-6,6,pz,pz+1.4,MT.black),cb('PCA9685 bent header',MT.black));
for(let ch=0;ch<16;ch++){const y=P.y0+6.985+ch*2.54+(ch>=4?2.54*Math.floor(ch/4)*0:0)+Math.floor(ch/4)*2.54*0;const yy=P.y0+[6.985,19.685,32.385,45.085][Math.floor(ch/4)]+(ch%4)*2.54;
 pcaG.add(box(P.x1-8,P.x1-1,yy-1.1,yy+1.1,pz,pz+8.5,MT.dark));pcaG.add(box(P.x1-2.4,P.x1-1,yy-.4,yy+.4,pz+8.5,pz+12,MT.gold));pcaG.add(box(P.x1-5.2,P.x1-3.8,yy-.4,yy+.4,pz+8.5,pz+12,MT.red));pcaG.add(box(P.x1-8,P.x1-6.6,yy-.4,yy+.4,pz+8.5,pz+12,MT.black))}
pcaG.add(cylZ(P.x0+5.5,P.y0+10,pz,pz+1,1,MT.ledG));
add('pca',pcaG,'tray','pca',{from:[0,0,55],d:.2,dur:1.3});
P.holes.forEach(([x,y],i)=>add('scrP'+i,screw(x,y,pz,-1,'m25'),'tray','pca',{from:[0,0,16],d:1.6+i*.4,dur:.6,spin:1}));
add('dock',G(cb('remote plug in dock',MT.black)),'tray','ribbons',{from:[0,0,20],d:3.2});
/* power block posts */
PB.posts.forEach(([x,y],i)=>{
 add('pbHead'+i,G(cylZ(x,y,FT+6.8,FT+8.8,2.75,MT.steel,6),cylZ(x,y,FT+6,FT+6.8,3,MT.gold),cylZ(x,y,FT+8.8,PB.z1+9,1.4,MT.steel)),'tray','pdb',{from:[0,0,-22],d:.4+i*1.4,dur:1});
 add('pbNut'+i,G(cylZ(x,y,PB.z1,PB.z1+2.4,3.1,MT.steel,6)),'tray','pdb',{from:[0,0,14],d:1.1+i*1.4,dur:.6,spin:1});
 add('pbOut'+i,G(cylZ(x,y,PB.z1+2.4,PB.z1+3.2,3,MT.gold),cylZ(x,y,PB.z1+3.2,PB.z1+3.7,3.4,MT.steel),cylZ(x,y,PB.z1+3.7,PB.z1+6.1,3.1,MT.steel,6)),'tray','out5v',{from:[0,0,14],d:2.8+i*.4,dur:.6,spin:1});
});
add('cap',G(cylZ(P.x0-6,-10,FT+0.5,FT+14,4,M('#2b4fa0')),cylZ(P.x0-6,-10,FT+14,FT+14.4,3.6,MT.steel)),'tray','out5v',{from:[0,0,30],d:4.2});
/* B: four screws up through the v3 base */
if(VAR==='B')L4.holesB.forEach(([x,y],i)=>add('scrU'+i,screw(x,y,-3,1,'m3'),'v3base','v3mount',{from:[0,0,-22],d:2.4+i*.4,dur:.8,spin:1}));
/* car */
const DZ=VAR==='B'?-16.5:-L4.rails.h;const car=new THREE.Group();const X=xd=>xd-L4.deck_x;
car.add(box(X(-40),X(300),-48,48,DZ-18,DZ,MT.chassis));car.add(box(X(25.5),X(103.5),-31,31,DZ,DZ+11.5,MT.dark));
car.add(cylZ(X(114),-4,DZ,DZ+7.5,16,MT.dark));
[[-19,1],[-19,-1],[230,1],[230,-1]].forEach(([x,s])=>{car.add(cylY(X(x),s*76,s*116,DZ-14,46,MT.rubber,40));car.add(cylY(X(x),s*114,s*117,DZ-14,26,MT.rimO,24))});
car.add(box(X(135),X(160),-22,22,DZ,DZ+18,MT.armGrey));car.add(cylZ(X(147),0,DZ+18,DZ+52,9,MT.armGrey));car.add(box(X(140),X(250),-6,6,DZ+46,DZ+58,MT.armGrey));
add('car',car,'car','car',{from:[0,0,0]});
const tieX=VAR==='B'?L4.tiesB:L4.rails.ties;
add('ties',G(...tieX.flatMap(x=>[box(x-2.4,x+2.4,-51,51,DZ-21,DZ-19.6,MT.zip),box(x-2.4,x+2.4,49.6,51,DZ-21,DZ+1,MT.zip),box(x-2.4,x+2.4,-51,-49.6,DZ-21,DZ+1,MT.zip)])),'car','car',{from:[0,0,-12],d:2.2,dur:.7});
if(VAR==='A')add('cover',printed('cover','#ff9fb6'),'cover','cover',{from:[0,0,90],d:.3,dur:1.6});

/* ---------- wires ---------- */
const WIRES=[];
function addWire(id,pts,col,r,show,opt={}){const mesh=new THREE.Mesh(new THREE.BufferGeometry(),M(col,{roughness:.45}));mesh.castShadow=true;scene.add(mesh);
 const w=Object.assign({id,pts,r,mesh,show,col},opt);WIRES.push(w);OBJ[id]={id,o:mesh,rig:null,show,wire:w,d:opt.d||0,dur:opt.dur||1.4,hide:opt.hide};return w}
const RB=['#6d4c41','#e03131','#f08c00','#fcc419','#2f9e44','#1c7ed6','#7048e8','#868e96'];
function ribbon(id,pts,n,side,show,opt={},colors){for(let i=0;i<n;i++){const k=(i-(n-1)/2)*1.35;addWire(id+i,pts.map(p=>[p[0]+side[0]*k,p[1]+side[1]*k,p[2]+side[2]*k,p[3]]),(colors||RB)[i%8],.62,show,Object.assign({},opt,{d:(opt.d||0)+i*.06}))}}
const RED='#d8342c',BLK='#1c1c1e',gz=FT-1.6,T='tray';
const G1=L4.grooves[0].pts,lx=G1[0][0],fy=G1[1][1];
addWire('wBatP',[[lx+1.2,IY+40,FT+6,'world'],[lx+1.2,IY+4,RT+3,T],[lx+1.2,IY-3,gz,T],[lx+1.2,fy+1,gz,T],[FZ.x0-1,fy+1,(FZ.z0+FZ.z1)/2,T]],RED,1.15,'fuse',{d:.2,dur:1.2});
addWire('wBatN',[[lx-1.2,IY+40,FT+6,'world'],[lx-1.2,IY+4,RT+3,T],[lx-1.2,IY-3,gz,T],[lx-1.2,fy-1,gz,T],[lx+4,fy-4,gz,T],[lx+6,B.y1-3,FT+4,T]],BLK,1.15,'fuse',{d:.5,dur:1.2});
addWire('wFuseSw',[[FZ.x1+1,fy,(FZ.z0+FZ.z1)/2,T],[SW.hole[0]+2,fy-1,gz,T],[SW.hole[0]+2,SB.y1-1,gz,T],[SW.hole[0]+1,SW.hole[1],SW.z0+1,T]],RED,1.0,'buck_in',{d:.2,dur:1});
addWire('wSwBuck',[[SW.hole[0]-1,SW.hole[1],SW.z0+1,T],[SB.x0-1,SW.hole[1],FT+2,T],[B.x1-4,B.y1+1,FT+3,T],[B.x1-4,B.y1-4,B.z0+3,T]],RED,1.0,'buck_in',{d:.8,dur:1.1});
addWire('wBatBuck',[[lx+6,B.y1-3,FT+4,T],[B.x0+5,B.y1+1,FT+3,T],[B.x0+5,B.y1-4,B.z0+3,T]],BLK,1.0,'buck_in',{d:1.3,dur:.8});
const G2x=L4.grooves[1].pts[0][0],pbx=L4.grooves[3].pts[2][0];
const pbP=PB.posts[1],pbN=PB.posts[0];
const route5=(dy,end)=>[[B.x0+6+dy,B.y0+3,B.z0+2,T],[G2x+dy,B.y0-1,gz,T],[G2x+dy,-6+dy,gz,T],[2+dy,-6+dy,gz,T],[2+dy,22+dy,gz,T],[pbx+dy,22+dy,gz,T],[pbx+dy,end[1],gz,T],[end[0]+3,end[1],FT+4,T],[end[0],end[1],FT+6.4,T]];
addWire('wOutP',route5(1.2,pbP),RED,.95,'pdb',{d:.1,dur:1.6});
addWire('wOutN',route5(-1.2,pbN),BLK,.95,'pdb',{d:.3,dur:1.6});
const outTo=(post,dy,pts)=>[[post[0],post[1],PB.z1+2.8,T],[post[0]+6,post[1],PB.z1+2,T],[pbx+dy,post[1]-2,gz,T],[pbx+dy,22-2+dy,gz,T],...pts];
addWire('wPcaP',outTo(pbP,2.6,[[2+2.6,20,gz,T],[3.6,-3.4,gz,T],[P.x0-2,-3.4,gz,T],[P.x0+2,-2,P.z1+4,T]]),RED,.95,'out5v',{d:.2,dur:1.6});
addWire('wPcaN',outTo(pbN,-2.6,[[2-2.6,18,gz,T],[-0.6,-8.6,gz,T],[P.x0-2,-8.6,gz,T],[P.x0+2,-6,P.z1+4,T]]),BLK,.95,'out5v',{d:.5,dur:1.6});
const ht=C['hub 5 V terminal'];
addWire('wHubP',outTo(pbP,3.6,[[3.6,12,gz,T],[3.6,H.y1+2,FT+3,T],[ht[0]+2,(ht[2]+ht[3])/2,ht[5]+.5,'hub']]),RED,.7,'out5v',{d:1.1,dur:1.4});
addWire('wHubN',outTo(pbN,-3.6,[[0.4,12,gz,T],[0.4,H.y1+2,FT+3,T],[ht[1]-2,(ht[2]+ht[3])/2,ht[5]+.5,'hub']]),BLK,.7,'out5v',{d:1.4,dur:1.4});
/* ribbons */
const port=C['hub ports + plugs'],px=(port[0]+port[1])/2,pcx=(P.x0+P.x1)/2;
ribbon('rA',[[px,-34,port[5]-4,'hub'],[px+4,-30,FT+6,T],[px+6,-18,gz,T],[pcx-6,-18,gz,T],[pcx-6,P.y0-5,gz,T],[pcx,P.y0-5,P.z1+3,T]],4,[1,0,0],'ribbons',{dur:1.3});
ribbon('rC',[[px,-20,port[5]-4,'hub'],[px+5,-16,FT+6,T],[px+8,-18,gz,T],[pcx+4,-18,gz,T],[P.x1-6,P.y0+18,P.z1+12,T]],5,[0,1,0],'ribbons',{d:1.4,dur:1.3});
const dk=C['remote plug in dock'],dkx=(dk[0]+dk[1])/2;
ribbon('rD',[[px,-6,port[5]-4,'hub'],[px-3,0,FT+6,T],[4,10,gz,T],[4,22,gz,T],[dkx,22,gz,T],[dkx,(dk[2]+dk[3])/2,gz,T],[dkx,(dk[2]+dk[3])/2,DK.z1-3,T]],6,[1,0,0],'ribbons',{d:2.6,dur:1.4});
ribbon('rRem',[[RM.x1-3,(RM.y0+RM.y1)/2,rz+2,T],[RM.x1+2,RM.y0+2,rz+6,T],[dkx,(dk[2]+dk[3])/2,dk[5],T]],6,[1,0,0],'ribbons',{d:3.6,dur:.9});
/* servos */
const sy=L4.grooves[6].pts[0][1];
addWire('srvL',[[P.x1-2,P.servo_y[0],P.z1+12,T],[P.x1+1,sy+1,FT+3,T],[IX+3,sy+1,gz,T],[IX+30,sy+1,FT+4,'world'],[IX+90,sy+4,FT+40,'world']],'#5a3a22',1.1,'servos',{d:.2,dur:1.2});
addWire('srvG',[[P.x1-2,P.servo_y[1],P.z1+12,T],[P.x1+1,sy-1.5,FT+3,T],[IX+3,sy-1.5,gz,T],[IX+30,sy-1.5,FT+4,'world'],[IX+90,sy-4,FT+44,'world']],'#5a3a22',1.1,'servos',{d:.5,dur:1.2});
/* USB cable for flashing on the bench */
const usb=C['USB-C plug'];
addWire('wUsb',[[usb[0],(usb[2]+usb[3])/2,(usb[4]+usb[5])/2,'hub'],[usb[0]-30,(usb[2]+usb[3])/2,(usb[4]+usb[5])/2,'hub'],[usb[0]-70,(usb[2]+usb[3])/2+20,usb[4]-8,'hub']],'#e8e8e8',1.4,'hub_test',{d:2.0,dur:1,hide:VAR==='B'?'v3mount':'switch'});

/* ---------- rigs ---------- */
const BENCH_Z=VAR==='B'?-16.5:-L4.rails.h;
const D0=[[ 'layout',[0,0,0]]];
const RIGK={
 world:[['layout',[0,0,0]]],
 tray:VAR==='B'?[['layout',[0,0,BENCH_Z]],['ins_under',[0,0,BENCH_Z+30],{rx:180,dur:1.6}],['ins',[0,0,BENCH_Z],{rx:0,dur:1.6}],['v3mount',[0,0,0],{dur:1.4}]]:[['layout',[0,0,0]]],
 v3base:[['layout',[0,-175,0]],['v3mount',[0,0,0],{d:.6,dur:1.6}]],
 hub:[['layout',[-215,30,BENCH_Z-H.z0+2]],['hub_in',[0,0,0],{d:.2,dur:1.8}]],
 dog1:[['layout',[150,-170,BENCH_Z-H.z1]],['hub_in',[0,0,0],{d:1.4,dur:1}]],
 dog2:[['layout',[175,-170,BENCH_Z-H.z1]],['hub_in',[0,0,0],{d:1.6,dur:1}]],
 dog3:[['layout',[200,-170,BENCH_Z-H.z1]],['hub_in',[0,0,0],{d:1.8,dur:1}]],
 cover:[['layout',[0,0,0]]],
 car:[['layout',[-560,0,0]],['car',[0,0,0],{d:.3,dur:1.8}]]};

/* ---------- the steps ---------- */
const STAGES={prep:['Prepare','#8ec5ff'],ins:['Inserts','#f2c94c'],hub:['Hub board','#6fcf97'],floor:['Floor parts','#56ccf2'],power:['Power','#ff6b6b'],sig:['Signals','#f2994a'],close:['Test & mount','#a0e7b8']};
const ALL=[
 {id:'layout',st:'prep',t:VAR==='B'?'Lay everything out: tray on your v3 base':'Lay everything out: one-piece base',cam:[[160,-470,330],[0,-20,-10],.8],
  do:VAR==='B'?['Peel the tray off the plate once it is cold; clean strings out of the grooves, pockets and tunnels.','Your printed v3 base comes off the car for now: cut its 2 zip ties.','Lay out the tray, the v3 base, the 3 clamp dogs, the screws and the inserts.']:['Peel the base off the plate once it is cold.','Pull the tree supports out from under the floor, from the open ends and the sides. Check both zip-tie tunnels in the rails are clear.','Lay out the base, the 3 clamp dogs, the screws and the inserts.'],
  ok:'Every groove, pocket and tunnel clear; a small zip tie passes each fuse tie-bar tunnel.',chips:['Print files v4','PETG translucent',VAR==='B'?'v3 base reused':'Supports out'],
  labels:[[VAR==='B'?'Tray':'Base (one piece)',[0,-IY+8,RT+6],'tray'],['Clamp dogs',[0,0,H.z1+3],'dog2'],...(VAR==='B'?[['v3 base',[0,0,3],'v3base']]:[])]},
 {id:'ins',st:'ins',t:'Inserts: clamp posts, PCA9685 pegs, buck pegs',cam:[[140,-190,170],[0,0,0]],hl:['base'],
  do:['Iron at 230–245 °C. Three M3 inserts in the hub clamp posts (2 by the hub\'s left edge, 1 at its front-right corner).','Four M2.5 inserts in the tall PCA9685 pegs: steady each peg with a finger from the side.','Two M2.5 inserts in the short buck pegs.'],
  ok:'Every insert flush and takes a screw without spinning.',chips:['3 × M3 insert','6 × M2.5 insert'],
  labels:[['Hub clamp posts',[H.clamps[1][0],H.clamps[1][1],H.z1+2],'tray'],['PCA9685 pegs',[P.holes[3][0],P.holes[3][1],P.z0+2],'tray'],['Buck pegs',[B.holes[0][0],B.holes[0][1],B.z0+2],'tray']]},
 {id:'ins_under',st:'ins',var:'B',t:'Inserts under the tray',cam:[[150,-200,140],[0,0,10]],hl:['base'],
  do:['Turn the tray upside down on a flat board.','Four M3 inserts into the holes underneath: the v3 base screws up into these.','Turn it back over.'],
  ok:'Four flush inserts underneath.',chips:['4 × M3 insert'],labels:VAR==='B'?[['M3 inserts underneath',[L4.holesB[0][0],L4.holesB[0][1],-3],'tray']]:[]},
 {id:'hub',st:'hub',t:'Hub: the same board as v3',cam:[[-150,-120,120],[-215,10,-14]],
  do:['The hub is built exactly as in the v3 guide, Stage 3: ESP32 rows (USB-C to the rear edge), MPU-6050, opto and resistor sockets, ports A–D along the front edge, 5 V terminal on the left edge.','Cold check with the meter: every port pin beeps to its ESP32 pin, no beep between 5 V, 3V3 and GND.','If yours is already built and tested, skip ahead.'],
  ok:'Hub soldered, ports labelled, no shorts.',hud:'meter',chips:['Hub from v3','Multimeter'],labels:[['Ports A–D',[16,-25,36],'hub'],['5 V in',[3.7,4,24],'hub']]},
 {id:'hub_test',st:'hub',t:'Plug in the modules and flash',cam:[[-140,-150,120],[-215,10,-10]],hud:'i2c',hl:['esp','mpu'],
  do:['Plug in the ESP32, the MPU-6050, the four PC817s and their resistors.','USB only: flash the firmware and run an I2C scan.','The MPU answers at 0x68. The PCA9685 is tested later, with real 5 V.'],
  ok:'ESP32 flashes, MPU found at 0x68.',chips:['USB cable','ESP32','MPU-6050'],labels:[['ESP32',[-44,-11,28],'hub'],['MPU-6050',[-3,-20,26],'hub']]},
 ...(VAR==='B'?[{id:'v3mount',st:'floor',t:'Tray onto your v3 base',cam:[[200,-240,40],[0,0,-6]],hl:['v3base'],
  do:['Set the tray on the v3 base, its 4 inserts over the v3 base\'s 4 holes; the tray hangs past the plate at the rear.','Four M3 × 4 up through the v3 base into the inserts. Snug, not tight.','The two grooves under the tray line up with the v3 base\'s zip-tie slots.'],
  ok:'Tray and v3 base are one piece and don\'t rock.',chips:['4 × M3 × 4'],labels:[['M3 from below',[L4.holesB[1][0],L4.holesB[1][1],-6],'v3base']]}]:[]),
 {id:'switch',st:'floor',t:'Switch under its bridge',cam:[[150,170,110],[50,35,12]],hl:['switch'],
  do:['Solder two red wires to the switch first: one on the middle tag (from the fuse), one on an outer tag (to the buck). Heat-shrink both.','From under the bridge, push the bushing up through the 6.4 mm hole. Nut and washer on top, snug plus a quarter turn.','The lever points up. Decide which way is ON and mark it.'],
  ok:'Switch firm in the bridge, lever up.',chips:['Mini toggle 6 mm','18 AWG red'],labels:[['Switch lever',[SW.hole[0],SW.hole[1],SB.z1+20],'tray']]},
 {id:'fuse',st:'floor',t:'Battery lead and fuse holder',cam:[[80,210,110],[35,45,8]],hl:['fuse'],
  do:['Lay the battery lead in through the notch in the left rim, down into groove G1. The car connector stays outside; leave about 15 cm inside.','Fuse holder along the left rim on its two tie bars: a small zip tie through each bar\'s tunnel and round it.','Battery + to the holder\'s rear end, the switch middle-tag wire to its front end. Battery − stays loose for now.'],
  ok:'Lead in G1, holder tied down.',warn:'Keep the fuse out and the battery unplugged.',chips:['T5A fuse holder','2 small zip ties'],labels:[['Battery lead in',[lx,IY+2,RT+3],'tray'],['Fuse holder',[(FZ.x0+FZ.x1)/2,(FZ.y0+FZ.y1)/2,FZ.z1+2],'tray']]},
 {id:'buck',st:'floor',t:'Buck onto its pegs',cam:[[150,-90,140],[32,22,12]],hl:['buck'],
  do:['Solder 18 AWG leads first: IN+ / IN− about 10 cm, OUT+ / OUT− about 12 cm. Mark IN and OUT.','IN end toward the switch, OUT end toward the hub corner.','Two M2.5 × 4 screws into the peg inserts.'],
  ok:'Buck firm on its pegs, trim pot reachable from above.',warn:'Swapping IN and OUT destroys the buck.',chips:['LM2596','2 × M2.5 × 4'],labels:[['Buck: IN end',[ (B.x0+B.x1)/2,B.y1-4,B.z1+2],'tray'],['OUT end',[(B.x0+B.x1)/2,B.y0+4,B.z1+2],'tray']]},
 {id:'hub_in',st:'floor',t:'Hub onto its pads, 3 clamp dogs',cam:[[60,-280,220],[-30,-20,6]],hl:['hubBoard'],
  do:['Lay the hub on its 4 corner pads in the rear-right corner, USB-C at the rear rim.','Clamp dogs: 2 on its left edge, 1 over its front-right corner. One M3 × 4 each.','Check a USB cable reaches the ESP32 over the rear rim.'],
  ok:'Board can\'t move; USB reachable.',chips:['3 clamp dogs','3 × M3 × 4'],labels:[['Clamp dogs',[H.clamps[0][0],H.clamps[0][1],H.z1+3],'tray'],['Front-right dog',[H.clamps[2][0],H.clamps[2][1],H.z1+3],'tray']]},
 {id:'remote',st:'floor',t:'Remote onto its posts',cam:[[30,230,150],[-20,48,10]],hl:['remote'],
  do:['Two M2 self-tapping screws hold the remote PCB on its 2 posts along the left rim.','Its LED and slide switch overhang toward the middle. Leave the slide switch on.','Its male 6-pin plug waits beside the dock.'],
  ok:'Remote firm on its posts.',chips:['Car remote PCB','2 × M2'],labels:[['Car remote',[(RM.x0+RM.x1)/2,(RM.y0+RM.y1)/2,RM.z1+8],'tray']]},
 {id:'pca',st:'floor',t:'PCA9685 onto its 4 pegs',cam:[[200,-130,160],[58,0,14]],hl:['pca'],
  do:['Four M2.5 × 4 screws into the tall pegs at the front.','Servo pins face the front rim; the V+ terminal faces the buck.','The bent control header points to the right.'],
  ok:'Board flat and screwed down.',chips:['PCA9685','4 × M2.5 × 4'],labels:[['Servo pins',[P.x1-4,0,P.z1+14],'tray'],['V+ terminal',[P.x0+5,0,P.z1+11],'tray']]},
 {id:'buck_in',st:'power',t:'Wire the buck input',cam:[[150,170,140],[40,30,14]],
  do:['Fuse front end to the switch middle tag (already soldered); switch outer tag to buck IN+.','Battery − to buck IN−. Heat-shrink both.','Check: switch OFF, no steady beep across the battery plug; OUT+ / OUT− touch nothing.'],
  ok:'Only the input is wired.',chips:['Heat-shrink']},
 {id:'set5v',st:'power',t:'Set the buck to 5.0 V',cam:[[110,-60,120],[32,22,20]],hud:'set5v',hl:['buck'],led:['buck'],
  do:['Fuse in, battery in, switch ON. The buck LED lights.','Meter on the buck output. Turn the trim pot until it reads 5.0–5.1 V (10+ turns; counter-clockwise usually lowers it).','Switch OFF, battery out.'],
  ok:'5.0–5.1 V with nothing connected to the output.',warn:'A new LM2596 can come set to 12 V or more: that would kill the ESP32 and the PCA9685 at once.',chips:['Multimeter','Small screwdriver']},
 {id:'pdb',st:'power',t:'Power block: feed the two posts',cam:[[-20,120,90],[-60,45,10]],hl:['pbHead0','pbHead1'],
  do:['Buck OUT+ and OUT− along grooves G2, G3 and G4 to the block. Crimp and solder a ring lug on each.','For each post: lug on the bolt, push it up from the pocket (head in its hex recess), lock nut down on top.','OUT+ to the + post, OUT− to the − post. Mark them.'],
  ok:'Both bolts fixed, they don\'t spin.',chips:['2 × M3 × 14 hex head','2 nuts','2 ring lugs'],labels:[['+ post',[pbP[0],pbP[1],PB.z1+10],'tray'],['− post',[pbN[0],pbN[1],PB.z1+10],'tray']]},
 {id:'out5v',st:'power',t:'Power block out to the PCA9685 and the hub',cam:[[60,-160,200],[-10,10,10]],
  do:['18–20 AWG red and black, lugs on the block ends, along G4 and G3 to the PCA9685\'s V+ / GND terminal.','22 AWG red and black along G4, up at the hub\'s left edge into its 5 V terminal.','Output lugs on the posts, washer, clamp nut. 1000 µF capacitor across the PCA9685 V+ and GND, stripe to GND.'],
  ok:'Every wire in its groove, nuts tight, capacitor the right way round.',warn:'The stripe on the capacitor is the minus leg.',chips:['18–20 & 22 AWG','1000 µF 16 V'],labels:[['Servo power (thick)',[30,-6,FT+4],'tray'],['Hub 5 V (thin)',[2,15,FT+4],'tray']]},
 {id:'check5v',st:'power',t:'Check the 5 V side',cam:[[160,-180,170],[0,0,20]],hud:'check5v',led:['buck','esp','pca'],
  do:['USB unplugged. Battery in, switch ON.','5.0 V at the PCA9685\'s V+ terminal and at the hub\'s 5 V terminal; the ESP32 power LED lights.','Switch OFF and unplug the battery.'],
  ok:'5 V at both ends, ESP32 alive.',chips:['Multimeter']},
 {id:'ribbons',st:'sig',t:'Ribbons A, C and D',cam:[[170,-150,170],[20,0,14]],
  do:['Ribbon A (4 wires) in G5: hub port A to the PCA9685 control header. Ribbon C (5 wires) in G5: CH4–CH7 PWM pins + GND to port C.','Ribbon D (6 wires) along G4 and G7: its housing pushes down into the dock.','Remote plug into the dock, pin 1 (GND) to pin 1.'],
  ok:'CH4–CH7 on the PWM row only; every plug fully home.',chips:['4-, 5-, 6-wire ribbons'],labels:[['Ribbons A + C (G5)',[36,-18,FT+4],'tray'],['Dock',[dkx,(dk[2]+dk[3])/2,dk[5]+2],'tray']]},
 {id:'servos',st:'sig',t:'Servos out through the front notch',cam:[[230,-150,120],[70,-14,20]],
  do:['Lift servo on CH2, grip servo on CH3, brown wire on the GND row.','Their leads go down into groove G6 and out through the front rim notch to the arm.','Press every wire into its groove; nothing crosses the servo pins or the USB socket.'],
  ok:'Leads out the front, nothing pinched.',chips:['2 servos'],labels:[['Lift CH2 · Grip CH3',[IX+40,sy,FT+20],'world']]},
 {id:'tests',st:'close',t:'Bench tests, in order',cam:[[190,-210,200],[0,0,20]],hud:'tests',led:['buck','esp','pca','remote'],
  do:['On the bench. Battery in, switch ON.','Run the six tests on the left. Stop at the first one that fails.','Flash or use the serial monitor only with the box switch OFF.'],
  ok:'All six pass before it goes on the car.',chips:['Web app','Car on']},
 {id:'car',st:'close',t:'Onto the car',cam:[[420,-460,260],[40,0,-20],.8],
  do:VAR==='B'?['A dab of hot glue on each ribbon housing at its header and on the remote cable.','v3 base (with the tray on it) back on the deck strips; 2 new wide zip ties through its slots, round the chassis.','Battery lead into the pack, car switch ON, box switch ON. Drive hard while moving the arm.']:['A dab of hot glue on each ribbon housing at its header and on the remote cable.','Rails on the flat strips beside the battery lid; 2 wide zip ties through the rail tunnels, round the chassis.','Battery lead into the pack, car switch ON, box switch ON. Drive hard while moving the arm.'],
  ok:'Doesn\'t rock; no ESP32 reset when driving hard.',chips:['2 × zip tie 4.8 mm','Hot glue'],labels:[['Zip ties round the chassis',[tieX[0],-50.5,DZ-8],'car']]},
 ...(VAR==='A'?[{id:'cover',st:'close',t:'Optional cover',cam:[[300,-340,240],[20,0,10]],hl:['cover'],
  do:['Drop the cover onto the 4 pins on the rim.','The switch lever comes up through its hole; USB-C is reachable at the rear.','Leave it off to show the electronics.'],ok:'Cover sits flat on the rim.',chips:['Optional']}]:[]),
 {id:'done',st:'close',t:'Done',cam:[[250,-300,190],[20,0,10]],spin:true,led:['buck','esp','pca','remote'],
  do:['Everything flat on one floor: hub, buck, remote and fuse low; the PCA9685 raised at the front; wires in the grooves.','Turn on X-ray to see the grooves, or pick any step to replay it.'],
  ok:'Dune Hauler · CCQ graduation project.',chips:['X-ray','Replay any step']}];
const S=ALL.filter(s=>!s.var||s.var===VAR);
