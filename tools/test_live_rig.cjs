'use strict';
const {test}=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const {createRenderer,validRequest}=require('./live_rig_worker.cjs');
const {buildSequence}=require('./motion_sequence.cjs');
const req=(seed,mood,t,id=1)=>({op:'render',id,seed,mood,t});
test('invalid requests cannot reach the renderer',()=>{
 for(const r of [null,{},req(-1,'curious',0),req(1,'unknown',0),req(1,'curious',NaN),req(1,'curious',121)])assert(!validRequest(r));
 assert(validRequest(req(1,'relaxed',0)));
});
test('all sampled live poses use native artwork, complete safely, and retain exact idle endpoints',async()=>{
 const render=await createRenderer(),idle=fs.readFileSync(path.join(__dirname,'../art/idle/0.png'));
 for(const mood of ['curious','playful','relaxed'])for(const seed of [7,23,1234,49827]){
  const seq=buildSequence({mood,seed});let lastX=0;
  for(let i=0;i<=12;i++){
   const t=i===12?seq.duration:seq.duration*i/12,r=render(req(seed,mood,t,i)),png=Buffer.from(r.png,'base64');
   assert.equal(png.readUInt32BE(16),304);assert.equal(png.readUInt32BE(20),240);
   assert.equal(r.seed,seed);assert.equal(r.t,t);assert(r.x>=lastX-1e-6&&r.x<=r.distance+1e-6);lastX=r.x;
   if(i===0||i===12){assert(png.equals(idle));assert(r.planted);}
  }
  assert(Math.abs(lastX-(mood==='relaxed'?0:254*.58))<1e-6);
 }
});
test('fresh seeds produce actual different live pixels, not merely speed variation',async()=>{
 const render=await createRenderer();
 const a=render(req(7,'curious',5)),b=render(req(23,'curious',5));
 assert.notEqual(a.duration,b.duration);assert.notEqual(a.png,b.png);
 assert.equal(render(req(7,'curious',5)).png,a.png);
});
