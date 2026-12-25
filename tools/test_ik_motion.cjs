'use strict';
const {test}=require('node:test'),assert=require('node:assert/strict');
const {DURATIONS,REST,KEYS,solveTwoBone,footTrack,actionPose}=require('./ik_motion.cjs');
const {clipPose}=require('./full.js');
const dist=(a,b)=>Math.hypot(a[0]-b[0],a[1]-b[1]);
const close=(a,b,tol=1e-6)=>assert(Math.abs(a-b)<=tol,`${a} != ${b}`);
const samples=Object.entries(DURATIONS).flatMap(([n,len])=>Array.from({length:Math.round(len*120)+1},(_,i)=>[n,Math.min(i/120,len)]));
test('solver preserves lengths even for unreachable or coincident targets',()=>{
 for(const t of [[0,0],[99,99],[0,1],[5,4],[-4,-3]])for(const sign of [-1,1]){
  const r=solveTwoBone([0,0],t,5,3,sign);close(dist([0,0],r.knee),5);close(dist(r.knee,r.wrist),3);assert(r.reachError>=0);
 }
 assert.throws(()=>solveTwoBone([0,0],[NaN,0],5,3,1),RangeError);
});
test('calibrated neutral joints are recovered',()=>{
 for(const k of KEYS){const r=REST[k],v=solveTwoBone(r.root,r.wrist,...r.lengths,r.bend);assert(dist(v.knee,r.knee)<1e-5);assert(dist(v.wrist,r.wrist)<1e-5);}
});
test('all sampled chains preserve upper and lower lengths and reach paw targets',()=>{
 for(const [n,t] of samples){const p=actionPose(n,t);for(const k of KEYS){const c=p.chains[k],r=REST[k];close(dist(c.root,c.knee),r.lengths[0]);close(dist(c.knee,c.wrist),r.lengths[1]);close(c.reachError,0);close(dist(c.wrist,c.target),0);close(dist(c.wrist,[p.feet[k].x,p.feet[k].y]),Math.hypot(...r.distal));}}
});
test('contact-locked paws do not slide between consecutive planted samples',()=>{
 for(const [n,len] of Object.entries(DURATIONS)){
  let prev=actionPose(n,0);let planted=0;
  for(let i=1;i<=Math.round(len*120);i++){
   const p=actionPose(n,i/120);
   for(const k of KEYS)if(p.feet[k].contact&&prev.feet[k].contact){
    close(p.feet[k].x+p.body.x,prev.feet[k].x+prev.body.x,1e-3);
    close(p.feet[k].y+p.body.y,REST[k].paw[1],1e-3);planted++;
   }
   prev=p;
  }
  assert(planted>0);
 }
});
test('all three actions finish in exact original standing pose',()=>{
 for(const [n,len] of Object.entries(DURATIONS)){assert.deepEqual(actionPose(n,0).m,clipPose('idle',0,5)[0]);assert.deepEqual(actionPose(n,len).m,clipPose('idle',0,5)[0]);}
});
test('all three actions visibly change body geometry and pounce travels in air',()=>{
 const s=actionPose('stalk',2.4);assert(s.m.sy>-70);assert(s.body.x>20);
 const p=actionPose('pounce',1.75);assert(p.body.y<-60);assert(p.body.x>50);assert(KEYS.every(k=>!p.feet[k].contact));
 const q=actionPose('long_stretch',2.5);assert(q.m.sy>-50);assert(q.feet[8].x-REST[8].paw[0]>=48);assert(q.feet[4].contact);
});
test('foot track lift is zero at boundaries with stable planted anchors',()=>{
 const s=[[1,2,12],[3,4,24]];
 for(const t of [0,1,2,2.5,3,4,5])close(footTrack(t,0,s,10).lift,0);
 assert.equal(footTrack(2.5,0,s,10).x,12);assert.equal(footTrack(5,0,s,10).x,24);assert.equal(footTrack(1.5,0,s,10).lift,10);
});
