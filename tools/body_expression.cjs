/** Stage 13: independent procedural body expression, layered over live IK.
 * No source art, head tracking, head transform, root trajectory or paw targets change.
 */
'use strict';
const {REST,KEYS,solveTwoBone}=require('./ik_motion.cjs');
const TAU=2*Math.PI,clamp=(x,a=0,b=1)=>Math.max(a,Math.min(b,x));
const smooth=x=>{x=clamp(x);return x*x*(3-2*x)};
function random(seed,salt){
 let x=(seed^Math.imul(salt,0x9e3779b9))>>>0;
 x=Math.imul(x^(x>>>16),0x7feb352d);x=Math.imul(x^(x>>>15),0x846ca68b);
 return ((x^(x>>>16))>>>0)/4294967296;
}
const pulse=(t,a,b,c,d)=>smooth((t-a)/(b-a))*smooth((d-t)/(d-c));
// A smooth, plateau-free accent. Both velocity AND acceleration are zero
// at its edges; unlike the former flick it never holds a flat peak.
const bump=(t,d)=>t<=0||t>=d?0:Math.sin(Math.PI*t/d)**4;
function tailWave(seed,mood,t,attention=null,duration=null){
 const phase=TAU*random(seed,2),rate=mood==='relaxed'?1.65:mood==='playful'?2.15:1.9;
 const [base,tip,lift]=mood==='relaxed'?[10,20,7]:mood==='playful'?[17,31,11]:[14,26,9];
 const accent=attention===null?0:bump(t-attention,.85);
 // One continuous travelling wave; cursor input bends the phase instead
 // of adding a second abrupt tail flick or changing the trajectory.
 let a=rate*t+.16*Math.sin(t*.81+phase)+phase+.12*accent;
 if(duration!==null){
  // Complete a closed sweep during the actual idle interval. Soft,
  // short endpoint easing preserves the exact original transition pose.
  const u=clamp(t/duration),edge=.065;
  const easeIn=x=>{const z=x/edge;return edge*z**3*(6-8*z+3*z*z);};
  const easeEnds=x=>x<edge?easeIn(x):x>1-edge?1-easeIn(1-x):x;
  const v=easeEnds(u);
  a=phase+TAU*v+.10*Math.sin(TAU*v)+.10*accent*Math.sin(Math.PI*v)**2;
  return {
   tailBase:.70*base*(Math.sin(a)-Math.sin(phase)),
   tailTip:.70*tip*(Math.sin(a-.82)-Math.sin(phase-.82)),
   tailLift:.85*lift*(Math.cos(a-.82)-Math.cos(phase-.82))
  };
 }
 return {tailBase:base*Math.sin(a),tailTip:tip*Math.sin(a-.82),tailLift:lift*Math.cos(a-.82)};
}
function rhythm(seed,t,interval,salt){
 // Seeded intermittent impulses, with zero derivatives at the edges.
 const k=Math.floor(t/interval),local=t-k*interval;
 const center=.35+random(seed,k*19+salt)*(interval-.95);
 const amplitude=.55+.45*random(seed,k*31+salt+1);
 return amplitude*pulse(local,center,center+.10,center+.17,center+.45);
}
function channels(seed,mood,t,attention=null){
 const phase=TAU*random(seed,1),shiftPhase=TAU*random(seed,3);
 const [breathRate,earAmp]=mood==='relaxed'?[.36,.50]:mood==='playful'?[.56,.86]:[.46,.72];
 const breath=.5+.5*Math.sin(TAU*breathRate*t+phase+.14*Math.sin(t*.73));
 const shift=Math.sin(TAU*.18*t+shiftPhase+.28*Math.sin(t*.40));
 const earFlick=rhythm(seed,t,3.35,31);
 const reaction=attention===null?0:pulse(t-attention,0,.09,.16,.53);
 return {
  breath,shift,shoulder:3.8*breath+3.9*(1+shift)/2,hip:2.1*breath+3.5*(1-shift)/2,
  spine:2.8*breath+2.2*shift,
  ...tailWave(seed,mood,t,attention),
  ear:clamp(earAmp*earFlick+.75*reaction,0,1),
  reaction
 };
}
function solve(m,feet){
 const chains={};
 for(const k of KEYS){
  const r=REST[k],f=feet[k],root=[r.root[0],k%8===4?m.hip+3:m.sy];
  const target=[f.x+r.distal[0],f.y+r.distal[1]];
  const v=solveTwoBone(root,target,...r.lengths,r.bend);
  if(v.reachError>1e-6)return null;
  chains[k]={root,knee:v.knee,wrist:v.wrist,contact:f.contact,reachError:v.reachError,target};
 }
 return chains;
}
function applyExpression(p,seed,mood,t,attention=null){
 const segment=p.segment;
 // Do not perturb bridge endpoints or airborne root trajectories.
 if(!segment||segment.kind!=='action')return p;
 const gate=smooth((t-segment.start)/.32)*smooth((segment.endTime-t)/.32);
 if(gate<=0)return p;
 const c=channels(seed,mood,t,attention),stationary=segment.name==='observe';
 // Keep motion accents modest during authored action; full weight transfer
 // only when standing and all four feet are planted.
 const ambient=segment.ambient===true;
 const tailGain=ambient?1:gate*(stationary?1:segment.name==='pounce'?.12:.25);
 const tail=ambient?tailWave(seed,mood,t-segment.start,attention===null?null:attention-segment.start,segment.duration):c;
 const m={...p.m,rigBody:{...p.m.rigBody}};
 m.rigBody.tailBase=(m.rigBody.tailBase??0)+tail.tailBase*tailGain;
 m.rigBody.tailTip=(m.rigBody.tailTip??0)+tail.tailTip*tailGain;
 m.rigBody.tailLift=(m.rigBody.tailLift??0)+tail.tailLift*tailGain;
 let chains=p.chains,weightScale=0;
 if(stationary&&KEYS.every(k=>p.feet[k].contact)){
  m.ear=clamp((m.ear??0)+c.ear*gate,-1.1,1.1); // existing ear articulation only
  // Re-solve joints without moving the head transform or any paw endpoint.
  // Compression is limited if any target cannot be reached.
  for(const strength of [1,.5,.25,0]){
   m.hip=p.m.hip+c.hip*gate*strength;m.sy=p.m.sy+c.shoulder*gate*strength;
   const solution=solve(m,p.feet);
   if(solution){chains=solution;m.ikLegs=chains;weightScale=strength;break;}
  }
  m.rigBody.spine=(m.rigBody.spine??0)+c.spine*gate*weightScale;
 }
 return {...p,m,chains,expression:{...c,gate,tailGain,weightScale}};
}
module.exports={channels,tailWave,applyExpression};
