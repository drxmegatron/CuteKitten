'use strict';
const {test}=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const {createRenderer,sample,duration,valid,MOUNT,PAUSE}=require('./edge_climb_worker.cjs');
const {CYCLE,STRIDE}=require('./climb_pose.cjs');
test('bounded climb requests and all excursions return to the exact idle root',()=>{
 for(const invalid of [null,{}, {op:'climb',id:1,t:0,cycles:9},{op:'climb',id:1,t:-1,cycles:4}])assert(!valid(invalid));
 for(const cycles of [3,6,8]){
  let prior=0,phase='mount',max=0;
  for(let i=0;i<=1000;i++){
   const p=sample(duration(cycles)*i/1000,cycles);assert(p.rise>=-1e-6&&p.rise<=cycles*STRIDE*.58+1e-6);
   if(p.phase==='ascend'){assert(p.rise>=prior-1e-6);assert(p.planted>=3);}
   if(p.phase==='descend'){assert(p.rise<=prior+1e-6);assert(p.planted>=3);}
   if(p.phase==='pause')assert.equal(p.planted,4);
   prior=p.rise;phase=p.phase;max=Math.max(max,p.rise);
  }
  assert.equal(prior,0);assert(Math.abs(max-cycles*STRIDE*.58)<1e-6);
  assert.equal(phase,'dismount');
 }
});
test('mount seams preserve body angle, native head transform, and limb targets',()=>{
 const eps=1e-7;
 for(const cycles of [3,6,8]){
  const D=duration(cycles);
  for(const t of [MOUNT,D-MOUNT]){
   const a=sample(t-eps,cycles),b=sample(t+eps,cycles);
   for(const k of ['x','y','angle','rise'])assert(Math.abs(a[k]-b[k])<1e-4);
   for(const k of ['x','y','r','hip','sy'])assert(Math.abs(a.m[k]-b.m[k])<1e-4);
   for(const k of [0,4,8,12])assert(Math.hypot(a.m.paws[k][0]-b.m.paws[k][0],a.m.paws[k][1]-b.m.paws[k][1])<1e-4);
  }
 }
});
test('real PNG worker preserves original idle endpoints and all sampled mount and climb frames fit the overlay',async()=>{
 const render=await createRenderer(),idle=fs.readFileSync(path.join(__dirname,'../art/idle/0.png'));
 let id=0;
 for(const cycles of [3,6,8]){
  const D=duration(cycles);
  for(let i=0;i<=Math.ceil(D*24);i++){
   const t=Math.min(D,i/24),r=render({op:'climb',id:++id,cycles,t}),png=Buffer.from(r.png,'base64');
   assert.equal(png.readUInt32BE(16),304);assert.equal(png.readUInt32BE(20),240);
   if(t===0||t===D)assert(png.equals(idle));
  }
 }
});
