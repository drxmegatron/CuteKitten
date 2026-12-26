'use strict';
const {test}=require('node:test'),assert=require('node:assert/strict');
const {MotionDirector,replan,TARGETS}=require('./motion_director.cjs');
const {buildSequence,sequencePose,anchor}=require('./motion_sequence.cjs');
const {KEYS,REST}=require('./ik_motion.cjs');
const near=(a,b,tol=1e-6)=>assert(Math.abs(a-b)<=tol,`${a} != ${b}`);
const dist=(a,b)=>Math.hypot(a[0]-b[0],a[1]-b[1]);
const same=(a,b,tol=1e-6)=>{
 near(dist([a.body.x,a.body.y],[b.body.x,b.body.y]),0,tol);
 for(const k of KEYS){near(dist(anchor(a,k),anchor(b,k)),0,tol);near(dist(a.chains[k].knee,b.chains[k].knee),0,tol);}
 for(const f of ['hip','sy','r','x','y','down','reach','tailDown','a','breath','shut','ear'])near(a.m[f]??0,b.m[f]??0,tol);
};
test('stalking can be redirected to stretching before the intended pounce',()=>{
 const d=new MotionDirector(23,'curious'),original=d.sequence,stalk=original.segments.find(s=>s.name==='stalk');
 const decision=d.redirect('long_stretch',stalk.start+.8,1);
 assert.equal(decision.status,'accepted');near(decision.seam,stalk.endTime);
 assert(!d.sequence.segments.some(s=>s.name==='pounce'));assert(d.distance<147.32);assert(d.duration<original.duration);
 for(let t=0;t<=decision.seam;t+=.07)same(sequencePose(original,t),d.sample(t));
 const seam=decision.seam;same(sequencePose(original,seam),d.sample(seam));
 same(d.sample(seam-1e-5),d.sample(seam+1e-5),.001);
 assert.equal(d.sample(seam+.2).segment.name,'stalk → long_stretch');
});
test('a midair interruption waits until landing and preserves the entire leap',()=>{
 const d=new MotionDirector(23,'curious'),original=d.sequence,pounce=original.segments.find(s=>s.name==='pounce');
 let airborne;for(let t=pounce.start;t<pounce.endTime;t+=.005)if(!KEYS.every(k=>d.sample(t).feet[k].contact)){airborne=t;break;}
 assert(airborne);const dec=d.redirect('observe',airborne,2);
 assert.equal(dec.status,'accepted');assert(dec.seam>=pounce.endTime-1e-7);
 for(let t=airborne;t<=dec.seam;t+=.005)same(d.sample(t),sequencePose(original,t));
 assert(KEYS.every(k=>d.sample(dec.seam).feet[k].contact));
});
test('reserved space prevents extra travel; revision limit keeps stories bounded',()=>{
 const d=new MotionDirector(23,'relaxed',0),old=d.sequence;
 assert.equal(d.redirect('pounce',1,1).status,'rejected');assert.equal(d.sequence,old);
 assert.equal(d.redirect('paw_probe',1,2).status,'accepted');
 assert.equal(d.redirect('observe',3,3).status,'accepted');
 assert.equal(d.redirect('long_stretch',4,4).status,'rejected');
 assert.equal(d.revision,2);near(d.distance,0);
});
test('replanned paths remain contact-safe, length-constrained, and continuous over many seeds and targets',()=>{
 let accepted=0,rejected=0,pairs=0;
 for(const mood of ['curious','playful','relaxed'])for(const seed of [7,23,49827]){
  const original=buildSequence({seed,mood});
  const limit=mood==='relaxed'?0:160;
  for(const target of TARGETS)for(const fraction of [.12,.31,.48,.73]){
   const at=original.duration*fraction,change=replan(original,target,at,limit);
   if(!change){rejected++;continue;}accepted++;
   const seq=change.sequence;assert(change.seam>at);assert(seq.duration<=40);
   same(sequencePose(original,at),sequencePose(seq,at));
   same(sequencePose(original,change.seam),sequencePose(seq,change.seam));
   same(sequencePose(seq,change.seam-1e-5),sequencePose(seq,change.seam+1e-5),.001);
   let prev;
   for(let i=0;i<=Math.ceil(seq.duration*60);i++){
    const p=sequencePose(seq,Math.min(seq.duration,i/60));
    if(prev)assert(p.body.x>=prev.body.x-1e-6);
    for(const k of KEYS){
     const c=p.chains[k],r=REST[k];near(c.reachError,0);near(dist(c.root,c.knee),r.lengths[0]);near(dist(c.knee,c.wrist),r.lengths[1]);
     if(prev&&p.feet[k].contact&&prev.feet[k].contact){near(dist(anchor(p,k),anchor(prev,k)),0);pairs++;}
    }
    prev=p;
   }
   assert(sequencePose(seq,seq.duration).body.x*.58<=limit+1e-6);
  }
 }
 console.log({accepted,rejected,plantedPairs:pairs});assert(accepted>100&&rejected>0);
});
