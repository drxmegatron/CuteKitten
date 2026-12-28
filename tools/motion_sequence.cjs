/** Stage 9 offline pose sequencing. Uses Ginger's existing renderer and Stage 8
 * calibrated limb IK. New transitions are solved in world space; no cross-fade
 * between PNG images and no replacement artwork.
 */
'use strict';
const {clipPose,draw}=require('./full.js');
const {DURATIONS,REST,KEYS,solveTwoBone,footTrack,actionPose}=require('./ik_motion.cjs');
const clamp=(v,a=0,b=1)=>Math.max(a,Math.min(b,v));
const smooth=x=>{x=clamp(x);return x*x*(3-2*x)};
const lerp=(a,b,u)=>a+(b-a)*u;
const ramp=(t,a,b)=>smooth((t-a)/(b-a));
const pulse=(t,a,b,c,d)=>ramp(t,a,b)*(1-ramp(t,c,d));
const neutral=()=>clipPose('idle',0,5)[0];
const BODY_FIELDS=['hip','sy','r','x','y','down','reach','tailDown','a','breath','shut','ear','lift','nap','tuck','rest','stretch'];
const TAIL_FIELDS=['spine','tailBase','tailTip','tailLift'];
const AUX_DURATIONS={observe:2.4,paw_probe:3.6};
const lengthOf=n=>DURATIONS[n]??AUX_DURATIONS[n];
function solvePose(m,feet,body){
 const chains={},paws={};
 for(const k of KEYS){
  const r=REST[k],f=feet[k],root=[r.root[0],k%8===4?m.hip+3:m.sy];
  const target=[f.x+r.distal[0],f.y+r.distal[1]];
  const v=solveTwoBone(root,target,...r.lengths,r.bend);
  chains[k]={root,knee:v.knee,wrist:v.wrist,contact:f.contact,reachError:v.reachError,target};
  paws[k]=[f.x,f.y,0];
 }
 m.armFlex=0;m.paws=paws;m.ikLegs=chains;
 return {m,feet,body,chains};
}
function auxiliary(name,t,variant){
 const len=lengthOf(name),m=neutral(),feet={},body={x:0,y:0};
 if(name==='observe'){
  const e=pulse(t,0,.35,1.85,len),breath=e*(.5+.5*Math.sin(t*5.5));
  m.hip+=2.3*breath;m.sy+=3.1*breath;m.y+=3.1*breath;
  m.r+=.15*e*Math.sin(t*2.6);m.shut=pulse(t,.83,.93,1.01,1.13);
  m.rigBody={spine:1.8*breath,tailBase:8*e*Math.sin(t*2.3),tailTip:13*e*Math.sin(t*2.3-.8),tailLift:4*e};
  for(const k of KEYS)feet[k]={x:REST[k].paw[0],y:REST[k].paw[1],contact:true};
 }else{
  const e=pulse(t,0,.75,2.75,len),paw=variant.paw;
  m.hip+=8*e;m.sy+=22*e;m.y+=25*e;m.x+=7*e;m.r+=.23*e;m.down=.20*e;m.reach=.10*e;
  m.shut=pulse(t,1.55,1.64,1.73,1.83);
  m.rigBody={spine:3*e,tailBase:11*e*Math.sin(t*3),tailTip:16*e*Math.sin(t*3-1),tailLift:5*e};
  for(const k of KEYS){
   const p=REST[k].paw;
   const f=k===paw?footTrack(t,p[0],[[.5,1.3,p[0]+(variant.reach??32)],[2.05,2.9,p[0]]],21):{x:p[0],lift:0,contact:true};
   feet[k]={x:f.x,y:p[1]-f.lift,contact:f.contact};
  }
 }
 return solvePose(m,feet,body);
}
function pose(name,t,variant){
 return name in DURATIONS?actionPose(name,t):auxiliary(name,t,variant);
}
// Endpoint time-warp: starts and stops with zero pose velocity, while retaining
// the original internal gait timing away from a short edge window.
function warp(t,d){
 if(t<=0)return 0;if(t>=d)return d;
 const edge=Math.min(.14,d/4);
 function w(x){let u=x/edge;return edge*(2*u*u-u*u*u);}
 return t<edge?w(t):t>d-edge?d-w(d-t):t;
}
function offset(p,x){
 return {...p,body:{x:p.body.x+x,y:p.body.y}};
}
function anchor(p,k){return [p.feet[k].x+p.body.x,p.feet[k].y+p.body.y];}
function transitionPose(from,to,u){
 const f=smooth(u),m=neutral(),body={x:lerp(from.body.x,to.body.x,f),y:lerp(from.body.y,to.body.y,f)},feet={};
 for(const k of BODY_FIELDS)m[k]=lerp(from.m[k]??0,to.m[k]??0,f);
 m.rigBody=Object.fromEntries(TAIL_FIELDS.map(k=>[k,lerp(from.m.rigBody?.[k]??0,to.m.rigBody?.[k]??0,f)]));
 // A transition may only join mutually planted, coincident world anchors.
 // This excludes midair cuts and prevents hidden dragging during blends.
 for(const k of KEYS){
  const a=anchor(from,k),b=anchor(to,k);
  if(!from.feet[k].contact||!to.feet[k].contact||Math.hypot(a[0]-b[0],a[1]-b[1])>1e-6)throw new RangeError('unsafe transition at paw '+k);
  feet[k]={x:a[0]-body.x,y:a[1]-body.y,contact:true};
 }
 return solvePose(m,feet,body);
}
function rng(seed){let x=seed>>>0;return ()=>{x=(x+0x6D2B79F5)>>>0;let t=x;t=Math.imul(t^(t>>>15),t|1);t^=t+Math.imul(t^(t>>>7),t|61);return ((t^(t>>>14))>>>0)/4294967296;};}
const PLAY = {
 investigate:['stalk','observe'],
 probe:['stalk','observe','paw_probe'],
 hunt:['observe','stalk','pounce','observe']
};
function buildSequence({seed=23,mood='curious',play=null}={}){
 if(!['curious','playful','relaxed'].includes(mood))throw new RangeError('unknown mood');
 const random=rng(seed),variant={paw:random()<.5?8:0,reach:26+random()*10};
 if(play==='probe')variant.paw=8;
 if(play && !Object.hasOwn(PLAY,play))throw new RangeError('unknown play routine');
 const actions=play?PLAY[play].map(name=>({
  name,a:name==='pounce'?.94:0,b:name==='stalk'&&play==='hunt'?4.7:lengthOf(name)
 })):mood==='relaxed'?
  [{name:'observe',a:0,b:2.4},{name:'long_stretch',a:0,b:5.8},{name:'paw_probe',a:0,b:3.6},{name:'observe',a:0,b:2.4}]:
  [{name:'observe',a:0,b:2.4},{name:'stalk',a:0,b:4.70},{name:'pounce',a:.94,b:2.46},
   ...(mood==='playful'?[{name:'paw_probe',a:0,b:3.6},{name:'long_stretch',a:0,b:5.8}]:[{name:'long_stretch',a:.12,b:5.8},{name:'paw_probe',a:0,b:3.6}]),
   {name:'observe',a:0,b:2.4}];
 const segments=[];let clock=0,x=0,previous=null;
 for(const a of actions){
  const rate=.90+random()*.20,duration=(a.b-a.a)/rate;
  const beginning=offset(pose(a.name,a.a,variant),x-pose(a.name,a.a,variant).body.x);
  const xOffset=beginning.body.x-pose(a.name,a.a,variant).body.x;
  const end=offset(pose(a.name,a.b,variant),xOffset);
  if(previous){
   const d=.32+random()*.18;
   // Validate at construction, not after a renderer has begun playback.
   const bridge=transitionPose(previous.end,beginning,.5);
   if(KEYS.some(k=>bridge.chains[k].reachError>1e-6))throw new RangeError('transition out of reach');
   segments.push({kind:'transition',name:previous.name+' → '+a.name,start:clock,endTime:clock+d,duration:d,from:previous.end,to:beginning});
   clock+=d;
  }
  const clip={kind:'action',name:a.name,start:clock,endTime:clock+duration,duration,a:a.a,b:a.b,offset:xOffset,end};
  segments.push(clip);clock+=duration;x=end.body.x;previous=clip;
 }
 return {segments,variant,duration:clock,seed,mood,play};
}
function sequencePose(sequence,t){
 if(!Number.isFinite(t)||!sequence.segments.length)throw new RangeError('invalid sequence time');
 t=clamp(t,0,sequence.duration);
 const segment=sequence.segments.find(s=>t<s.endTime)??sequence.segments.at(-1);
 const local=clamp(t-segment.start,0,segment.duration);
 const p=segment.kind==='transition'?transitionPose(segment.from,segment.to,local/segment.duration):
  offset(pose(segment.name,lerp(segment.a,segment.b,warp(local,segment.duration)/segment.duration),sequence.variant),segment.offset);
 if(sequence.play && segment.kind==='action'){
  const u=local/segment.duration;
  if(segment.name==='observe' && sequence.play!=='hunt'){
   // Two short nose dips while the paws remain at rest.
   const lean=pulse(u,0,.25,.75,1),dip=lean*(.5+.5*Math.sin(6*Math.PI*u));
   p.m.x+=10*lean;
   p.m.y+=22*lean+5*dip;
   p.m.r+=.22*lean+.045*dip;
  }
  if(sequence.play==='hunt' && segment.name==='stalk' && u>.80){
   // Compress and release the loaded hind legs before the launch bridge.
   const phase=(u-.80)/.20;
   p.m.hip+=4*Math.sin(4*Math.PI*phase)*Math.sin(Math.PI*phase)**2;
   return {...solvePose(p.m,p.feet,p.body),segment};
  }
 }
 return {...p,segment};
}
function drawSequence(ctx,sheet,sequence,t,x,y,size){
 const p=sequencePose(sequence,t);draw(ctx,sheet,p.m,x+p.body.x*size,y+p.body.y*size,size);return p;
}
module.exports={buildSequence,sequencePose,drawSequence,transitionPose,warp,anchor,actionSample:pose,actionDuration:lengthOf,offsetPose:offset};
