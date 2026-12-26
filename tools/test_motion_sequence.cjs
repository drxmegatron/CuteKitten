'use strict';
const {test}=require('node:test'),assert=require('node:assert/strict');
const {buildSequence,sequencePose,transitionPose,anchor,warp}=require('./motion_sequence.cjs');
const {REST,KEYS,actionPose}=require('./ik_motion.cjs');
const near=(a,b,tol=1e-6)=>assert(Math.abs(a-b)<=tol,`${a} != ${b}`);
const dist=(a,b)=>Math.hypot(a[0]-b[0],a[1]-b[1]);
const fields=['hip','sy','r','x','y','down','reach','tailDown','a','breath','shut','ear'];
test('seeded sequences are reproducible and mood selects distinct routines',()=>{
 const a=buildSequence({seed:23,mood:'curious'}),b=buildSequence({seed:23,mood:'curious'});
 assert.deepEqual(a,b);assert.notEqual(a.duration,buildSequence({seed:24}).duration);
 const names=s=>s.segments.filter(x=>x.kind==='action').map(x=>x.name);
 assert.notDeepEqual(names(a),names(buildSequence({mood:'playful'})));
 assert(!names(buildSequence({mood:'relaxed'})).includes('pounce'));
 assert(new Set(Array.from({length:30},(_,i)=>buildSequence({seed:i}).variant.paw)).size===2);
});
test('all 24 varied sequences preserve lengths, reachable paws, and world stance anchors',()=>{
 for(const mood of ['curious','playful','relaxed'])for(const seed of [1,2,3,4,5,23,1234,49827]){
  const s=buildSequence({mood,seed});let prev;
  for(let i=0;i<=Math.ceil(s.duration*120);i++){
   const p=sequencePose(s,i/120);
   for(const k of KEYS){
    const c=p.chains[k],r=REST[k];
    near(dist(c.root,c.knee),r.lengths[0]);near(dist(c.knee,c.wrist),r.lengths[1]);near(c.reachError,0);
    if(p.feet[k].contact)near(anchor(p,k)[1],r.paw[1]);
    if(prev&&p.feet[k].contact&&prev.feet[k].contact)near(dist(anchor(p,k),anchor(prev,k)),0);
   }
   prev=p;
  }
 }
});
test('there is no jump in pose or world root across segment boundaries',()=>{
 for(const mood of ['curious','playful','relaxed']){
  const s=buildSequence({mood,seed:23});
  for(const seg of s.segments.slice(1)){
   const a=sequencePose(s,seg.start-1e-5),b=sequencePose(s,seg.start),c=sequencePose(s,seg.start+1e-5);
   for(const p of [a,c]){
    near(dist([p.body.x,p.body.y],[b.body.x,b.body.y]),0,.001);
    for(const f of fields)near(p.m[f]??0,b.m[f]??0,.001);
    for(const k of KEYS){near(dist(anchor(p,k),anchor(b,k)),0,.001);near(dist(p.chains[k].knee,b.chains[k].knee),0,.001);}
   }
  }
 }
});
test('stalk flows into crouched pounce without returning to standing',()=>{
 const s=buildSequence({seed:23}),bridge=s.segments.find(x=>x.name==='stalk → pounce');
 assert(bridge);for(let i=0;i<=20;i++){let p=sequencePose(s,bridge.start+bridge.duration*i/20);assert(p.m.sy>-65);assert(KEYS.every(k=>p.feet[k].contact));}
});
test('unsafe midair or mismatched stance transitions fail explicitly',()=>{
 assert.throws(()=>transitionPose(actionPose('pounce',1.75),actionPose('pounce',2.46),.5),RangeError);
 assert.throws(()=>transitionPose(actionPose('stalk',0),actionPose('stalk',5.4),.5),RangeError);
});
test('probe lifts exactly one chosen paw and returns to planted stance',()=>{
 for(const seed of [1,2,3,4,5,6,7,8]){
  const s=buildSequence({seed,mood:'relaxed'}),seg=s.segments.find(x=>x.name==='paw_probe');
  let lifts=new Set();
  for(let i=0;i<=100;i++){const p=sequencePose(s,seg.start+seg.duration*i/100);for(const k of KEYS)if(!p.feet[k].contact)lifts.add(k);}
  assert.deepEqual([...lifts],[s.variant.paw]);
 }
});
test('warp is monotonic, exact at endpoints and smoothly starts and stops',()=>{
 for(const d of [.08,.4,3.6]){
  near(warp(0,d),0);near(warp(d,d),d);
  near(warp(1e-6,d)/1e-6,0,.001);near((d-warp(d-1e-6,d))/1e-6,0,.001);
  for(let i=1;i<=100;i++)assert(warp(d*i/100,d)>=warp(d*(i-1)/100,d));
 }
});
