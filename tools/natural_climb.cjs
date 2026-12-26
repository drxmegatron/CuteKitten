/** Contact-constrained rearing, forepaw grip, hind-leg push and wall gait.
 * World contact positions are expressed in overlay pixels before root ascent. */
'use strict';
const {clipPose}=require('./full.js');
const {climbingPose,CYCLE,STRIDE}=require('./climb_pose.cjs');
const {KEYS,REST,solveTwoBone}=require('./ik_motion.cjs');
const S=.58,W=304,H=240,MOUNT=2.55,PAUSE=.45;
const WALL_HIND_FLEX=15, WALL_HIND_REACH=24;
const HOP_LAUNCH=1.12,HOP_GRIP=1.45,HOP_SECOND_GRIP=1.58,HOP_HEIGHT=18;
const clamp=(x,a=0,b=1)=>Math.max(a,Math.min(b,x));
const smooth=x=>{x=clamp(x);return x*x*(3-2*x)};
const mix=(a,b,u)=>a+(b-a)*u;
const rot=(p,a)=>[p[0]*Math.cos(a)-p[1]*Math.sin(a),p[0]*Math.sin(a)+p[1]*Math.cos(a)];
const world=(p,pose)=>{let v=rot(p,pose.angle);return [pose.x+v[0]*S,pose.y+v[1]*S]};
const local=(p,pose)=>rot([(p[0]-pose.x)/S,(p[1]-pose.y)/S],-pose.angle);
const rear=k=>k%8===4;
const base=()=>clipPose('idle',0,5)[0];
const ground={x:W/2,y:H-5,angle:0};
const wall={x:W-4,y:121,angle:-Math.PI/2};
function bodyAt(delta,shift=0){
 const angle=wall.angle+delta,pivot=[0,-70],p=world(pivot,wall),v=rot(pivot,angle);
 return {x:p[0]-v[0]*S+shift,y:p[1]-v[1]*S,angle};
}
// Solve paw positions in world space, including pad orientation at contact.
function solve(m,pose,feet){
 m.armFlex=0;m.paws={};m.ikLegs={};
 let error=0;
 for(const k of KEYS){
  const r=REST[k],f=feet[k],p=local(f.p,pose),roll=f.angle-pose.angle;
  const d=rot(r.distal,roll),root=[r.root[0]+(rear(k)?m.rigBody?.climbHip||0:m.rigBody?.climbShoulder||0),rear(k)?m.hip+3:m.sy],target=[p[0]+d[0],p[1]+d[1]];
  const c=solveTwoBone(root,target,...r.lengths,r.bend);
  error=Math.max(error,c.reachError);
  m.paws[k]=[...p,roll];m.ikLegs[k]={root,knee:c.knee,wrist:c.wrist,target,reachError:c.reachError,contact:!!f.contact};
 }
 return {m,...pose,feet,error,planted:KEYS.filter(k=>feet[k].contact).length};
}
function wallPose(t,cycles,stride=STRIDE){
 const p=climbingPose(t,cycles,stride),phase=p.travel/stride;
 const swing=Math.sin(phase*2*Math.PI), sway=Math.sin(phase*2*Math.PI+.8);
 // Front feet are above the shoulders, and the hind feet tuck below the hips.
 // Retain the existing world anchor schedule (offset independent of time).
 const extension=Math.sin(phase*2*Math.PI-.6)+Math.sin(.6);
 const delta=.23+.055*swing,pose=bodyAt(delta,-1.2*(1-Math.cos(phase*2*Math.PI)));
 const m=p.m;m.hip+=WALL_HIND_FLEX+4.5*(sway-Math.sin(.8));m.sy-=3.5*(sway-Math.sin(.8));
 m.rigBody.spine=6*extension;
 m.rigBody.climbShoulder=5+4*extension;
 m.rigBody.climbHip=-3*extension;
 m.rigBody.climbTail=-.48+.045*Math.sin(phase*2*Math.PI-.8);
 m.rigBody.climbHead=.39+.025*swing;
 m.rigBody.climbNeck=13;
 m.rigBody.climbArm=1;
 m.rigBody.mountHind=0;
 const feet={};for(const k of KEYS){const f=p.feet[k];feet[k]={p:world([f.x+(rear(k)?WALL_HIND_REACH:47),f.y],wall),angle:wall.angle,contact:f.contact,surface:'wall'};}
 return {...solve(m,pose,feet),rise:p.travel*S};
}
function track(t,initial,swings){
 let p=initial.p,angle=initial.angle,surface=initial.surface;
 for(const s of swings){const [a,b,target,lift=0,drive=false]=s;if(t<a)break;
  if(t<b){const u=(t-a)/(b-a),v=smooth(u),q=[mix(p[0],target.p[0],v),mix(p[1],target.p[1],v)];
   // Lift off the current surface; forepaw arcs rise above the floor and
   // wall regrips lift inward, rather than sliding along a contact plane.
   const h=lift*Math.sin(Math.PI*u)**2;
   if(drive){
    // A hind paw pushes off the floor, sweeps under the rising pelvis,
    // and only then lifts toward the wall. Avoid dragging it straight
    // through the hip, which can flip the hock over abruptly.
    q[1]=mix(p[1],target.p[1],smooth((u-.22)/.78))-2*Math.sin(Math.PI*u)**2;
   }else if(surface==='ground')q[1]-=h;else q[0]-=h;
   return {p:q,angle:mix(angle,target.angle,v),contact:false,surface:'air'};
  }p=target.p;angle=target.angle;surface=target.surface;
 }
 return {p,angle,contact:true,surface};
}
function groundFoot(k,dx=0){const p=world(REST[k].paw,ground);return {p:[p[0]+dx,p[1]],angle:0,surface:'ground'};}
function interpolate(t,a,b,A,B){const u=smooth((t-a)/(b-a));return {x:mix(A.x,B.x,u),y:mix(A.y,B.y,u),angle:mix(A.angle,B.angle,u)};}
function mountPose(t,cycles){
 t=clamp(t,0,MOUNT);
 const terminal=wallPose(0,cycles),last={x:terminal.x,y:terminal.y,angle:terminal.angle};
 const approach={x:201,y:235,angle:0},rearUp={x:270,y:210,angle:-Math.PI/4};
 let pose=t<=.84?interpolate(t,0,.84,ground,approach):t<=1.58?interpolate(t,.84,1.58,approach,rearUp):interpolate(t,1.58,MOUNT,rearUp,last);
 const m=base(),progress=smooth(t/MOUNT),crouch=smooth(t/.24)*(1-smooth((t-1.12)/.46));
 m.hip+=12*crouch+(terminal.m.hip-base().hip-WALL_HIND_FLEX)*progress;
 // The pelvis approaches the wall only after the floor-braced push.
 m.hip+=WALL_HIND_FLEX*smooth((t-1.92)/(MOUNT-1.92));
 m.sy+=15*crouch+(terminal.m.sy-base().sy)*progress;
 m.rigBody={};for(const k of ['tailBase','tailTip','tailLift','spine','climbShoulder','climbHip','climbTail','climbHead','climbNeck','climbArm'])m.rigBody[k]=progress*(terminal.m.rigBody[k]??0)+Math.sin(Math.PI*progress)*(k==='tailLift'?8:k==='tailTip'?7:k==='tailBase'?-4:0);
 m.rigBody.climbTail=(terminal.m.rigBody.climbTail||0)*smooth((t-2.05)/.50);
 m.rigBody.climbArm=smooth((t-1.03)/.7);
 m.rigBody.climbNeck=terminal.m.rigBody.climbNeck*smooth((t-1.15)/1.4);
 // Keep the rear feet on the floor as the pelvis rises independently
 // from the reaching shoulders. Release the extension during tuck.
 const brace=smooth((t-.84)/.38)*(1-smooth((t-1.46)/.58));
 const shift=rot([-9*brace/S,-20*brace/S],-pose.angle);
 m.rigBody.climbHip+=shift[0];m.hip+=shift[1];
 m.rigBody.mountHind=smooth((t-.84)/.31)*(1-smooth((t-1.74)/.50));
 const feet={};
 for(const k of KEYS){
  const i=KEYS.indexOf(k),o=[0,.19,.19,0][i],swings=[[o,.18+o,groundFoot(k,24.5),5],[.40+o,.58+o,groundFoot(k,49),5]];
  const f=terminal.feet[k];
  if(rear(k))swings.push([k===4?1.60:1.75,k===4?2.14:2.24,f,8,true]);
  else {const intermediate={p:[f.p[0],k===0?128:137],angle:wall.angle,surface:'wall'};
    swings.push([k===0?.87:1.01,k===0?1.45:1.58,intermediate,5]);
    swings.push([k===0?2.24:2.14,k===0?2.52:2.40,f,8]);}
  feet[k]=track(t,groundFoot(k),swings);
 }
 return {...solve(m,pose,feet),rise:0};
}
/** Optional short ballistic lift into the first wall grip. The ground
 * approach and wall gait are shared with the contact-based step mount. */
function hopPose(t,cycles){
 t=clamp(t,0,MOUNT);
 const p=mountPose(t,cycles);
 if(t<HOP_LAUNCH||t>=2.24)return p;
 const u=clamp((t-HOP_LAUNCH)/(HOP_GRIP-HOP_LAUNCH));
 // Constant downward acceleration over a short, bounded hop. The
 // body and reaching paws follow this arc until the first grip.
 const lift=4*HOP_HEIGHT*u*(1-u);
 const pose={x:p.x,y:p.y-lift,angle:p.angle},feet={};
 const launch=mountPose(HOP_LAUNCH,cycles);
 for(const k of KEYS){
  const f=p.feet[k];
  if(!rear(k)){
   feet[k]={...f,p:[f.p[0],f.p[1]-lift]};
   continue;
  }
  const end=k===4?2.14:2.24;
  const landing=mountPose(end,cycles),goal=landing.feet[k];
  if(t>=end){feet[k]=goal;continue;}
  // Sweep the hock around the moving hip, rather than interpolating
  // the paw back through the old floor stance. The radial shortening
  // folds the thigh/ankle, then extends into the fixed wall anchor.
  const vector=(j,pose)=>{const a=world(j.root,pose),b=world(j.wrist,pose);
   return {r:Math.hypot(b[0]-a[0],b[1]-a[1]),a:Math.atan2(b[1]-a[1],b[0]-a[0])};};
  const A=vector(launch.m.ikLegs[k],launch),B=vector(landing.m.ikLegs[k],landing);
  const w=clamp((t-HOP_LAUNCH)/(end-HOP_LAUNCH)),v=smooth(w);
  const angle=mix(A.a,B.a,v),radius=mix(A.r,B.r,v)-30*Math.sin(Math.PI*w)**2;
  const hip=world(p.m.ikLegs[k].root,pose),pad=mix(0,goal.angle,v),d=rot(REST[k].distal,pad);
  feet[k]={p:[hip[0]+radius*Math.cos(angle)-d[0]*S,hip[1]+radius*Math.sin(angle)-d[1]*S],
           angle:pad,contact:false,surface:'air'};
 }
 return {...solve(p.m,pose,feet),rise:0,hopLift:lift};
}
module.exports={solve,mountPose,hopPose,wallPose,MOUNT,PAUSE,S,world,HOP_LAUNCH,HOP_GRIP,HOP_SECOND_GRIP,HOP_HEIGHT};
