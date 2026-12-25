'use strict';
const {test}=require('node:test'),assert=require('node:assert/strict');
const {rigPose,BASE,KEYS,LIMITS}=require('./skeletal_rig.cjs');
const {clipPose,pawAt}=require('./full.js');
const data=require('./rig_curves.json');
const actions={idle:5,walk:4.8,run:3.2,jump:2.4,sit:5,sit_front:5,sit_three:5,groom:6,yawn:4,bed:6,sleep:5,wake:3.6,stretch:5.6,play:3,pet:1.6,feed:3};
const options={strength:1,automatic:true};
const protectedFields=['x','y','r','view','shut','ear','yawn','tongue','gaze','hip','sy','walk','u','a','nap','dist'];
test('disabled mode returns untouched approved poses',()=>{
 for(const [name,len] of Object.entries(actions))for(let i=0;i<=30;i++)assert.deepEqual(rigPose(name,len*i/30,len),clipPose(name,len*i/30,len));
});
test('all non-opted-in clips including front-facing head phases remain identical',()=>{
 for(const [name,len] of Object.entries(actions).filter(([k])=>!['idle','walk','run'].includes(k)))for(let i=0;i<=30;i++)assert.deepEqual(rigPose(name,len*i/30,len,options),clipPose(name,len*i/30,len));
 for(const n of ['seat_front_look','seat_front_breathe','seat_front_wash','sleep_stir'])for(let i=0;i<=30;i++)assert.deepEqual(rigPose(n,4*i/30,4,options),clipPose(n,4*i/30,4));
});
test('pose seams remain exactly original at both endpoints',()=>{
 for(const k of ['idle','walk','run'])for(const t of [0,actions[k]])assert.deepEqual(rigPose(k,t,actions[k],options),clipPose(k,t,actions[k]));
});
test('source motion has correct bounded finite samples',()=>{
 for(const c of Object.values(data.clips))for(const x of Object.values(c)){
  const values=Array.isArray(x)?x.flat():Object.values(x).flat(2);
  assert(values.every(v=>Number.isFinite(v)&&Math.abs(v)<=1.00001));
 }
});
test('all four leg controls only act during swing; original travel, face and contact preserved',()=>{
 const exercised=new Set();
 for(const name of ['walk','run']){
  const len=actions[name];
  for(let i=0;i<=Math.round(len*120);i++){
   const t=Math.min(i/120,len),[a,ay,at]=clipPose(name,t,len),[b,by,bt]=rigPose(name,t,len,options);
   assert.equal(ay,by);assert.equal(at,bt);for(const key of protectedFields)assert.deepEqual(b[key],a[key]);
   for(const k of KEYS){
    const p=pawAt(a,k),q=pawAt(b,k);
    assert(q.every(Number.isFinite));assert(Math.abs(q[0]-p[0])<=LIMITS.pawX+1e-7);assert(Math.abs(q[1]-p[1])<=LIMITS.pawY+1e-7);
    if(BASE[k][1]-p[1]<=2.5){assert.deepEqual(p,q);assert(!b.rigLegs?.[k]);}
    if(b.rigLegs?.[k]){exercised.add(k);for(const [j,v] of Object.entries(b.rigLegs[k]))assert(Math.abs(v)<=LIMITS[j]);}
   }
  }
 }
 assert.equal(exercised.size,4);
});
test('manual controls isolate each joint, preserve other legs and bound input',()=>{
 for(const k of KEYS){
  let t=0;while(t<4.8&&BASE[k][1]-pawAt(clipPose('walk',t,4.8)[0],k)[1]<10)t+=.01;
  assert(t<4.8);const [a]=clipPose('walk',t,4.8),[b]=rigPose('walk',t,4.8,{strength:1,legs:{[k]:{kneeX:10,wristY:-10,pawX:10}}});
  assert(b.rigLegs[k].kneeX>0);assert(b.rigLegs[k].wristY<0);assert.equal(b.rigLegs[k].kneeY,undefined);assert.equal(b.rigLegs[k].wristX,undefined);
  for(const j of KEYS.filter(j=>j!==k)){assert.equal(b.rigLegs?.[j],undefined);assert.deepEqual(pawAt(a,j),pawAt(b,j));}
 }
});
test('spine and tail controls are independent without changing face or paws',()=>{
 for(const control of ['spine','tailBase','tailTip','tailLift']){
  const [a]=clipPose('idle',2.5,5),[b]=rigPose('idle',2.5,5,{strength:1,body:{[control]:999}});
  assert.deepEqual(b.rigBody,{[control]:LIMITS[control]});
  for(const k of KEYS)assert.deepEqual(pawAt(a,k),pawAt(b,k));
  for(const k of protectedFields)assert.deepEqual(a[k],b[k]);
 }
});
test('malformed numeric controls fail safe',()=>{
 assert.throws(()=>rigPose('idle',NaN,5),RangeError);
 assert.deepEqual(rigPose('idle',2,5,{strength:Infinity,automatic:true}),clipPose('idle',2,5));
 assert.deepEqual(rigPose('idle',2,5,{strength:1,body:{spine:NaN,tailTip:Infinity}}),clipPose('idle',2,5));
});
