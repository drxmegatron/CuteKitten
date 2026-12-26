/** Stage 15.5: deliberate window-to-floor leap with planted anticipation,
 * a ballistic overlay trajectory, and contact-constrained landing. */
'use strict';
const {clipPose}=require('./full.js');
const {solve,S,world}=require('./natural_climb.cjs');
const {REST,KEYS}=require('./ik_motion.cjs');
const {topWalk,WALK}=require('./ledge_crest.cjs');
const WALK_IN=2.4,PREP=.86,RECOVER=.72,APEX=42,GRAVITY=1500,TRAVEL=310,STEP=103;
const clamp=x=>Math.max(0,Math.min(1,x));
const smooth=x=>{x=clamp(x);return x*x*(3-2*x)};
const mix=(a,b,u)=>a+(b-a)*u;
const ramp=(t,a,b)=>smooth((t-a)/(b-a));
const rear=k=>k%8===4;
const ground={x:152,y:235,angle:0};
const anchors=Object.fromEntries(KEYS.map(k=>[k,world(REST[k].paw,ground)]));
const flightTime=height=>(Math.sqrt(2*GRAVITY*APEX)+Math.sqrt(2*GRAVITY*(APEX+height)))/GRAVITY;
const jumpDuration=height=>WALK_IN+PREP+flightTime(height)+RECOVER;
function makePose(crouch,launch,air,land,rearLift,frontReach,angle,horizontal,vertical,contacts){
 const m=clipPose('idle',0,5)[0],pose={x:152+horizontal,y:235+vertical,angle},feet={};
 m.hip+=25*crouch-6*launch+9*air+24*land;
 m.sy+=28*crouch-5*launch-8*air+30*land;
 m.x+=3*crouch+3*land;m.y+=15*crouch+13*land;
 m.r+=.15*crouch+.10*land;
 m.rigBody={spine:4*crouch-5*launch+4*land,tailBase:5*crouch-7*air,tailTip:12*air-5*land,tailLift:5*launch+9*air};
 for(const k of KEYS){
  const p=anchors[k],isRear=rear(k),dx=isRear?-8*air:frontReach,dy=isRear?-rearLift:-14*launch-3*air;
  feet[k]={p:[p[0]+dx,p[1]+dy],angle:isRear?-.22*air:.17*air-.1*launch,contact:contacts[k],surface:contacts[k]?'ground':'air'};
 }
 return solve(m,pose,feet);
}
const all=Object.fromEntries(KEYS.map(k=>[k,true])),none=Object.fromEntries(KEYS.map(k=>[k,false])),hind=Object.fromEntries(KEYS.map(k=>[k,rear(k)])),fore=Object.fromEntries(KEYS.map(k=>[k,!rear(k)]));
function prepPose(t){
 const c=ramp(t,0,.48)*(1-ramp(t,.52,PREP)),l=ramp(t,.52,PREP);
 return makePose(c,l,0,0,0,8*l,-.16*l,3*l,-7*l,t<.52?all:hind);
}
function airPose(u){
 const l=1-ramp(u,0,.35),a=Math.sin(Math.PI*u)**2,reach=8*l+22*Math.sin(Math.PI*u)**2;
 const rl=27*Math.sin(Math.PI*u)**2+12*ramp(u,.68,1);
 return makePose(0,l,a,0,rl,reach,-.16*l+.34*Math.sin(Math.PI*u)**2,3*l,-7*l-3*a,none);
}
function landPose(t){
 const rearRelease=1-ramp(t,0,.16),c=ramp(t,0,.19)*(1-ramp(t,.23,RECOVER));
 return makePose(0,0,0,c,12*rearRelease,0,0,0,0,t<.16?fore:all);
}
function jumpSample(t,height){
 const D=jumpDuration(height),F=flightTime(height);t=Math.max(0,Math.min(D,t));
 let p,phase,dx,rise;
 if(t<WALK_IN){const q=topWalk(t/WALK_IN*WALK);dx=q.x-352;rise=height;phase='edgewalk';p={...q,x:152,y:235};}
 else if(t<WALK_IN+PREP){p=prepPose(t-WALK_IN);dx=STEP;rise=height;phase='prepare';}
 else if(t<WALK_IN+PREP+F){
  const tau=t-WALK_IN-PREP,u=tau/F;p=airPose(u);dx=STEP+(TRAVEL-STEP)*u;
  rise=height+Math.sqrt(2*GRAVITY*APEX)*tau-.5*GRAVITY*tau*tau;phase='flight';
 }else{p=landPose(t-WALK_IN-PREP-F);dx=TRAVEL;rise=0;phase='landing';}
 if(p.error>1e-6)throw new RangeError('unreachable jump pose');
 return {...p,dx,rise,t,phase};
}
module.exports={jumpSample,jumpDuration,flightTime,prepPose,airPose,landPose,WALK_IN,PREP,RECOVER,APEX,TRAVEL,STEP};
