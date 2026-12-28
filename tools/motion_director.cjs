/** Stage 12: safe live replanning. Preserve the rendered prefix, replace only
 * the future trajectory at a planted, zero-velocity seam. */
'use strict';
const {buildSequence,sequencePose,transitionPose,actionSample,actionDuration,offsetPose}=require('./motion_sequence.cjs');
const {KEYS}=require('./ik_motion.cjs');
const SCALE=.58,MAX_TRAVEL=160,MAX_DURATION=40,MAX_REVISIONS=2,LEAD=.06;
const TARGETS=new Set(['observe','long_stretch','paw_probe','stalk','pounce']);
const distance=seq=>sequencePose(seq,seq.duration).body.x*SCALE;
function checkedBridge(from,to){
 for(let i=0;i<=24;i++){
  const p=transitionPose(from,to,i/24);
  if(KEYS.some(k=>p.chains[k].reachError>1e-6))throw new RangeError('unreachable redirect bridge');
 }
}
function appendAction(segments,variant,from,source,name,clock,a,b){
 const initial=actionSample(name,a,variant),offset=from.body.x-initial.body.x;
 const beginning=offsetPose(initial,offset),end=offsetPose(actionSample(name,b,variant),offset);
 checkedBridge(from,beginning);
 const d=.42;
 segments.push({kind:'transition',name:source+' → '+name,start:clock,endTime:clock+d,duration:d,from,to:beginning});
 clock+=d;
 const duration=b-a;
 segments.push({kind:'action',name,start:clock,endTime:clock+duration,duration,a,b,offset,end});
 return {clock:clock+duration,end};
}
function replan(sequence,target,requestedAt,limit=MAX_TRAVEL){
 if(!TARGETS.has(target)||!Number.isFinite(requestedAt)||requestedAt<0||
 !Number.isFinite(limit)||limit<0||limit>MAX_TRAVEL)throw new RangeError('invalid redirect');
 // Existing authored segment boundaries were endpoint-time-warped to zero
 // velocity. Mid-swing, mismatched stance, and midair requests wait for one.
 const candidates=sequence.segments.map(s=>s.endTime).filter(t=>t>=requestedAt+LEAD);
 for(const seam of candidates){
  const from=sequencePose(sequence,seam);
  if(!KEYS.every(k=>from.feet[k].contact)||Math.abs(from.body.y)>1e-6)continue;
  const prefix=sequence.segments.filter(s=>s.endTime<=seam);
  const source=prefix.at(-1)?.name.split(' → ').at(-1)??'observe';
  // A crouched stalk can flow directly into a pounce preparation.
  const starts=target==='pounce'&&from.m.sy>-65?[.94,0]:[0];
  for(const a of starts){
   const segments=prefix.slice();
   try{
    let next=appendAction(segments,sequence.variant,from,source,target,seam,a,actionDuration(target));
    if(target!=='observe')next=appendAction(segments,sequence.variant,next.end,target,'observe',next.clock,0,actionDuration('observe'));
    const changed={...sequence,segments,duration:next.clock};
    if(changed.duration>MAX_DURATION||distance(changed)>limit+1e-6)continue;
    return {sequence:changed,seam,target};
   }catch(e){if(!(e instanceof RangeError))throw e;}
  }
 }
 return null;
}
class MotionDirector{
 constructor(seed,mood,limit=MAX_TRAVEL,ambient=false,play=null){
  this.seed=seed;this.mood=mood;this.limit=limit;this.ambient=ambient;this.sequence=buildSequence({seed,mood,play});this.revision=0;
  if(ambient){
   if(limit!==0)throw new RangeError('ambient pose must reserve zero travel');
   this.ambientDuration=3+(seed%601)/1000;
   this.ambientSegment={ambient:true,kind:'action',name:'observe',start:0,endTime:this.ambientDuration,duration:this.ambientDuration};
  }
  if(!ambient&&distance(this.sequence)>limit+1e-6)throw new RangeError('initial movement exceeds reserved space');
 }
 redirect(target,t,id){
  if(this.ambient)return {id,status:'rejected',target,reason:'ambient pause'};
  if(this.revision>=MAX_REVISIONS)return {id,status:'rejected',target,reason:'revision limit'};
  const result=replan(this.sequence,target,t,this.limit);
  if(!result)return {id,status:'rejected',target,reason:'no compatible seam within reserved space'};
  this.sequence=result.sequence;this.revision++;
  return {id,status:'accepted',target,seam:result.seam};
 }
 sample(t){
  if(this.ambient)return {...actionSample('observe',0,this.sequence.variant),segment:this.ambientSegment};
  return sequencePose(this.sequence,t);
 }
 get duration(){return this.ambient?this.ambientDuration:this.sequence.duration;}
 get distance(){return this.ambient?0:distance(this.sequence);}
}
module.exports={MotionDirector,replan,TARGETS,MAX_TRAVEL,MAX_REVISIONS,LEAD};
