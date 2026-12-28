'use strict';
const {test}=require('node:test'),assert=require('node:assert/strict');
const {MotionDirector}=require('./motion_director.cjs');
const {sceneExpression}=require('./body_expression.cjs');
const {KEYS}=require('./ik_motion.cjs');
const {anchor}=require('./motion_sequence.cjs');

for(const play of [null,'hunt','investigate','probe']){
 test('continuous planted bridges and unchanged endpoints for '+(play||'free play'),()=>{
  for(const seed of [2,21,451])for(const mood of ['relaxed','curious','playful']){
   const director=new MotionDirector(seed,mood,160,false,play);
   const sample=t=>sceneExpression(director.sample(t),seed,mood,t,null,director.duration);
   for(const t of [0,director.duration])assert.deepEqual(sample(t),director.sample(t));
   for(const seg of director.sequence.segments){
    if(seg.kind!=='transition')continue;
    const tail=[],rib=[];
    for(let i=0;i<=20;i++){
     const t=seg.start+i*seg.duration/20,p=sample(t),base=director.sample(t);
     assert.deepEqual(p.chains,base.chains);
     for(const k of KEYS){
      assert.deepEqual(anchor(p,k),anchor(base,k));
      assert(p.chains[k].reachError<1e-6);
     }
     assert.equal(p.m.r,base.m.r);
     tail.push(p.m.rigBody.tailTip);
     rib.push(p.m.rigBody.ribExpansion);
    }
    for(const values of [tail,rib])assert(Math.max(...values)-Math.min(...values)>1e-5);
    for(const t of [seg.start,seg.endTime]){
     const a=sample(t-1e-6),b=sample(t+1e-6);
     for(const key of ['tailBase','tailTip','ribExpansion','bellyExpansion'])
      assert(Math.abs(a.m.rigBody[key]-b.m.rigBody[key])<.001);
    }
   }
  }
 });
}
