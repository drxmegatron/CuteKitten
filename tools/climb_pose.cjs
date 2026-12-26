/** Experimental vertical gait: original kitten art in a wall-local coordinate
 * frame. Not yet attached to desktop physics: mounting and cresting are future.
 * Local +x is upwards along the wall, local +y is towards the wall. */
'use strict';
const {clipPose,draw}=require('./full.js');
const {KEYS,REST,footTrack,solveTwoBone}=require('./ik_motion.cjs');
const clamp=(v,a=0,b=1)=>Math.max(a,Math.min(b,v));
const STRIDE=28,CYCLE=.82,MAX_CYCLES=12;
const ORDER=[8,4,0,12];
function climbingPose(t,cycles=8,stride=STRIDE){
 if(!Number.isInteger(cycles)||cycles<1||cycles>MAX_CYCLES||!Number.isFinite(t)||!Number.isFinite(stride)||stride<23-1e-8||stride>33+1e-8)throw new RangeError('invalid climb time');
 const duration=cycles*CYCLE,time=clamp(t,0,duration);
 // Time-warp the global clock only near the ends, not between strides.
 const edge=.16,ease=x=>x*x*(2*edge-x)/(edge*edge);
 const clock=time<edge?ease(time):time>duration-edge?duration-ease(duration-time):time;
 const progress=clock/CYCLE,travel=stride*progress;
 const m=clipPose('idle',0,5)[0];
 // A slightly flexed posture near the wall, no scaling or change of head art.
 m.hip+=10;m.sy+=12;m.armFlex=0;
 m.rigBody={tailBase:6*Math.sin(progress*Math.PI),tailTip:11*Math.sin(progress*Math.PI-.8),tailLift:4*Math.sin(progress*Math.PI+.4)};
 const feet={},chains={},paws={};
 for(const k of KEYS){
  const r=REST[k],offset=.035+ORDER.indexOf(k)*.235,swings=[];
  for(let i=0;i<cycles;i++)swings.push([i+offset,i+offset+.19,r.paw[0]+(i+1)*stride]);
  const f=footTrack(progress,r.paw[0],swings,9);
  const fx=f.x-travel,fy=r.paw[1]-f.lift;
  const root=[r.root[0],k%8===4?m.hip+3:m.sy],target=[fx+r.distal[0],fy+r.distal[1]];
  const s=solveTwoBone(root,target,...r.lengths,r.bend);
  feet[k]={x:fx,y:fy,contact:f.contact,anchor:[f.x,fy]};
  chains[k]={root,knee:s.knee,wrist:s.wrist,reachError:s.reachError,target,contact:f.contact};
  paws[k]=[fx,fy,0];
 }
 m.paws=paws;m.ikLegs=chains;
 return {m,feet,chains,travel,duration,time};
}
function drawClimb(ctx,sheet,p,wallX,startY,scale=.58,side='right'){
 if(!['left','right'].includes(side)||!Number.isFinite(scale)||scale<=0)throw new RangeError('invalid wall transform');
 ctx.save();
 ctx.translate(wallX,startY-p.travel*scale);
 if(side==='left')ctx.scale(-1,1);
 ctx.rotate(-Math.PI/2);
 draw(ctx,sheet,p.m,0,0,scale);
 ctx.restore();
}
module.exports={climbingPose,drawClimb,STRIDE,CYCLE};
