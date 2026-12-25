/** Stage 8 offline body choreography + calibrated analytic limb IK.
 * Draws only with Ginger's original procedural renderer. No new artwork.
 */
'use strict';
const {clipPose,pawAt,draw}=require('./full.js');
const KEYS=Object.freeze([0,4,8,12]);
const DURATIONS=Object.freeze({stalk:5.4,pounce:3.6,long_stretch:5.8});
const cap=(v,a=0,b=1)=>Math.max(a,Math.min(b,v));
const smooth=v=>{v=cap(v);return v*v*(3-2*v)};
const ramp=(t,a,b)=>smooth((t-a)/(b-a));
const pulse=(t,a,b,c,d)=>ramp(t,a,b)*(1-ramp(t,c,d));
const mix=(a,b,t)=>a+(b-a)*t;
const norm=(p,q)=>Math.hypot(p[0]-q[0],p[1]-q[1]);
const cross=(a,b,c)=>(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]);
const neutral=()=>clipPose('idle',0,5)[0];
function calibration(k){
 const m=neutral(),rear=k%8===4,far=k<8,off=far?3:-3,[fx,fy]=pawAt(m,k);
 const root=[(rear?-56:58)+off,rear?m.hip+3:m.sy];
 let knee,wrist;
 if(rear){
  const a=.33+.004*(fx-root[0]);wrist=[fx-31*Math.sin(a),fy-31*Math.cos(a)];
  const dx=wrist[0]-root[0],dy=wrist[1]-root[1],dist=Math.hypot(dx,dy),arc=Math.sqrt(Math.max(0,48**2-dist**2/4));
  knee=[root[0]+dx/2+arc*dy/dist,root[1]+dy/2-arc*dx/dist];
 }else{knee=[42,-64];wrist=[fx-5,fy-17];}
 return {root,knee,wrist,paw:[fx,fy],distal:[wrist[0]-fx,wrist[1]-fy],lengths:[norm(root,knee),norm(knee,wrist)],bend:Math.sign(cross(root,wrist,knee))||1};
}
const REST=Object.freeze(Object.fromEntries(KEYS.map(k=>[k,calibration(k)])));
function solveTwoBone(root,target,l1,l2,bend){
 if(![...root,...target,l1,l2,bend].every(Number.isFinite)||l1<=0||l2<=0)throw new RangeError('invalid limb');
 const dx=target[0]-root[0],dy=target[1]-root[1],d=Math.hypot(dx,dy);
 const low=Math.abs(l1-l2)+1e-6,high=l1+l2-1e-6,d2=cap(d,low,high);
 const ux=d>1e-9?dx/d:0,uy=d>1e-9?dy/d:1;
 const along=(l1*l1-l2*l2+d2*d2)/(2*d2),h=Math.sqrt(Math.max(0,l1*l1-along*along)),sign=bend<0?-1:1;
 return {knee:[root[0]+along*ux-sign*h*uy,root[1]+along*uy+sign*h*ux],wrist:[root[0]+d2*ux,root[1]+d2*uy],reachError:Math.abs(d-d2)};
}
function footTrack(t,start,swings,height){
 let x=start;
 for(const [a,b,target] of swings){
  if(t<a)break;
  if(t<b){const u=cap((t-a)/(b-a));return {x:mix(x,target,smooth(u)),lift:height*Math.sin(Math.PI*u)**2,contact:false};}
  x=target;
 }
 return {x,lift:0,contact:true};
}
function stalkRoot(t){return 112*ramp(t,.65,4.7);}
function stalkFoot(k,t){
 const offsets={0:.25,4:.49,8:0,12:.74},o=offsets[k],start=REST[k].paw[0],swings=[];
 // Four staggered lifted steps ending at the exact translated neutral stance.
 for(let i=0;i<4;i++){
  const a=.68+o+i*.88,b=a+.25;
  const target=start+(i===3?112:stalkRoot(b+.29));
  swings.push([a,b,target]);
 }
 return footTrack(t,start,swings,13);
}
function choreograph(name,t){
 const len=DURATIONS[name],m=neutral(),feet={},body={x:0,y:0};
 let low=0,tail=0,spine=0;
 if(name==='stalk'){
  low=pulse(t,0,.65,4.75,len);
  const step=low*Math.sin(2*Math.PI*(t-.7)/.88);
  body.x=stalkRoot(t);
  m.hip+=24*low+1.5*step;m.sy+=32*low-1.5*step;
  m.down=.30*low;m.reach=.12*low;m.x+=12*low;m.y+=38*low;m.r+=.24*low;
  tail=.95*low;spine=4*low;
  for(const k of KEYS){const f=stalkFoot(k,t);feet[k]={x:f.x-body.x,y:REST[k].paw[1]-f.lift,contact:f.contact};}
 }else if(name==='pounce'){
  const crouch=pulse(t,0,.7,1.12,1.45),air=cap((t-1.45)/.60),fly=Math.sin(Math.PI*air),land=pulse(t,2.05,2.22,2.46,3.2);
  body.x=142*ramp(t,1.45,2.05);body.y=-65*fly;low=crouch+land;
  m.hip+=28*crouch+21*land-3*fly;m.sy+=40*crouch+32*land-5*fly;
  m.down=.27*low;m.reach=.22*fly;m.x+=8*crouch+8*fly+5*land;m.y+=40*crouch+31*land-4*fly;m.r+=.20*crouch-.25*fly+.13*land;
  tail=.85*low+.7*fly;spine=5*low-4*fly;
  for(const k of KEYS){const rear=k%8===4,far=k<8,p=REST[k].paw;
   // Root follows the leap arc; all paws stay planted before takeoff/after landing.
   feet[k]={x:p[0]+fly*(rear?-30:45)*(far?.9:1),y:p[1]-fly*(rear?17:23),contact:fly<1e-7};
  }
 }else{
  const s=pulse(t,0,1.45,4.1,len);low=s;body.x=0;
  m.hip-=3*s;m.sy+=49*s;m.down=.46*s;m.reach=.40*s;m.x+=35*s;m.y+=55*s;m.r+=.40*s;
  tail=.62*s;spine=-6*s;
  for(const k of KEYS){
   const p=REST[k].paw,rear=k%8===4,far=k<8;
   const track=rear?{x:p[0],lift:0,contact:true}:footTrack(t,p[0],[[far?.45:.15,far?1.45:1.12,p[0]+(far?39:49)],[far?4.5:4.15,far?5.55:5.25,p[0]]],10);
   feet[k]={x:track.x,y:p[1]-track.lift,contact:track.contact};
  }
 }
 m.armFlex=0; // keep the connected foreleg path responsive to joints
 m.tailDown=(name==='stalk'?.66:.35)*cap(tail);m.a=.7*Math.sin(2*Math.PI*t/len)*Math.sin(Math.PI*t/len)**2;
 m.rigBody={spine,tailBase:9*tail*Math.sin(t*2.1),tailTip:13*tail*Math.sin(t*2.1-.9),tailLift:7*tail};
 return {m,feet,body};
}
function actionPose(name,t){
 const len=DURATIONS[name];if(!len||!Number.isFinite(t))throw new RangeError('unknown action or time');
 t=cap(t,0,len);
 const {m,feet,body}=choreograph(name,t),chains={},paws={};
 for(const k of KEYS){
  const r=REST[k],rear=k%8===4,f=feet[k],root=[r.root[0],rear?m.hip+3:m.sy];
  const target=[f.x+r.distal[0],f.y+r.distal[1]];
  // Preserve planted target, using reach-error diagnostics to catch poses
  // that do not fit Ginger's calibrated limb geometry.
  const joint=solveTwoBone(root,target,...r.lengths,r.bend);
  chains[k]={root,knee:joint.knee,wrist:joint.wrist,contact:f.contact,reachError:joint.reachError,target};
  paws[k]=[f.x,f.y,0];
 }
 m.paws=paws;m.ikLegs=chains;
 // Identical neutral endpoints for subsequent clips; no altered original pose.
 if(t===0||t===len)return {m:neutral(),body,chains,feet};
 return {m,body,chains,feet};
}
function drawAction(ctx,sheet,name,t,x,y,size){
 const p=actionPose(name,t);draw(ctx,sheet,p.m,x+p.body.x*size,y+p.body.y*size,size);return p;
}
module.exports={DURATIONS,REST,KEYS,solveTwoBone,footTrack,actionPose,drawAction};
