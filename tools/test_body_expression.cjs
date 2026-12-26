'use strict';
const {test}=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const {applyExpression,channels,tailWave}=require('./body_expression.cjs');
const {MotionDirector}=require('./motion_director.cjs');
const {KEYS,REST}=require('./ik_motion.cjs');
const {anchor}=require('./motion_sequence.cjs');
const {createRenderer}=require('./live_rig_worker.cjs');
const dist=(a,b)=>Math.hypot(a[0]-b[0],a[1]-b[1]);
const near=(a,b,tol=1e-6)=>assert(Math.abs(a-b)<=tol,`${a} != ${b}`);
test('expressions are deterministic but independent, mood-dependent and react locally to attention',()=>{
 const a=channels(23,'curious',1.2),b=channels(23,'curious',1.2);
 assert.deepEqual(a,b);assert.notDeepEqual(a,channels(24,'curious',1.2));
 assert.notEqual(a.tailTip,channels(23,'relaxed',1.2).tailTip);
 assert.notEqual(a.tailBase,a.tailTip);
 const reaction=channels(23,'curious',1.2,1.08);
 assert(reaction.ear>a.ear);assert(reaction.reaction>0);
 assert.deepEqual(a,channels(23,'curious',1.2,.1));
});
test('live body expressions preserve head transforms, roots, planted/swing targets and calibrated limb lengths',()=>{
 let samples=0,moved=0,contacts=0;
 for(const mood of ['curious','playful','relaxed'])for(const seed of [7,23,1234,49827])for(const ambient of [false,true]){
  const d=new MotionDirector(seed,mood,ambient?0:160,ambient);
  let prev;
  for(let i=0;i<=Math.ceil(d.duration*60);i++){
   const t=Math.min(d.duration,i/60),base=d.sample(t),p=applyExpression(base,seed,mood,t,1.3);
   assert.deepEqual(p.body,base.body);assert.deepEqual(p.feet,base.feet);
   for(const f of ['x','y','r','shut','gaze','yawn','tongue','view'])assert.deepEqual(p.m[f],base.m[f]);
   for(const k of KEYS){
    const c=p.chains[k],r=REST[k];near(c.reachError,0);near(dist(c.root,c.knee),r.lengths[0]);near(dist(c.knee,c.wrist),r.lengths[1]);
    near(dist(anchor(p,k),anchor(base,k)),0);
    if(prev&&p.feet[k].contact&&prev.feet[k].contact){near(dist(anchor(p,k),anchor(prev,k)),0);contacts++;}
   }
   if(p.m.hip!==base.m.hip||p.m.sy!==base.m.sy)moved++;
   prev=p;samples++;
  }
  if(!ambient)for(const s of d.sequence.segments){
   const p=d.sample(s.start);assert.equal(applyExpression(p,seed,mood,s.start),p);
  }
  const end=d.sample(d.duration);assert.equal(applyExpression(end,seed,mood,d.duration),end);
 }
 console.log({samples,moved,contacts});assert(moved>1000);
});
test('ambient pauses fit a bounded native idle gap and have no travel or reroute',()=>{
 for(const mood of ['curious','relaxed','playful'])for(const seed of [1,77,23456]){
  const d=new MotionDirector(seed,mood,0,true);assert(d.duration>=3&&d.duration<=3.6);near(d.distance,0);
  assert.equal(d.redirect('pounce',1,1).status,'rejected');assert.equal(d.revision,0);
  for(let i=0;i<20;i++){let p=d.sample(i/20*d.duration);near(p.body.x,0);assert(KEYS.every(k=>p.feet[k].contact));}
 }
});
test('actual live pixels vary with expressions; ambient endpoints remain the exact original idle PNG',async()=>{
 const render=await createRenderer(),idle=fs.readFileSync(path.join(__dirname,'../art/idle/0.png'));
 let id=0;
 for(const mood of ['curious','playful','relaxed'])for(const seed of [23,49827]){
  const basic={op:'render',seed,mood,t:1.1,limit:160};
  const base=render({...basic,id:++id}),overlay=render({...basic,id:++id,expressions:true});
  assert.notEqual(base.png,overlay.png);near(base.x,overlay.x);
  const r={op:'render',seed,mood,limit:0,ambient:true,expressions:true};
  const first=render({...r,id:++id,t:0});
  assert(Buffer.from(first.png,'base64').equals(idle));
  for(let i=1;i<24;i++){
   const p=render({...r,id:++id,t:first.duration*i/24,attention:1.2});
   assert.equal(p.distance,0);assert.equal(p.x,0);assert(p.planted);
   const png=Buffer.from(p.png,'base64');assert.equal(png.readUInt32BE(16),304);assert.equal(png.readUInt32BE(20),240);
  }
  const last=render({...r,id:++id,t:first.duration});assert(Buffer.from(last.png,'base64').equals(idle));
 }
});

test('expression render remains valid through full actions',async()=>{
 const render=await createRenderer();let id=0;
 for(const mood of ['curious','playful','relaxed']){
  const r={op:'render',seed:23,mood,limit:160,expressions:true};
  const first=render({...r,id:++id,t:0});
  for(let i=1;i<16;i++){
   const p=render({...r,id:++id,t:first.duration*i/16});
   const png=Buffer.from(p.png,'base64');assert.equal(png.readUInt32BE(16),304);assert.equal(png.readUInt32BE(20),240);
  }
 }
});

test('idle tail follows a continuous closed sweep without interior holds or velocity jumps',()=>{
 for(const mood of ['relaxed','curious','playful'])for(const seed of [7,23,77,49827,1234]){
  const duration=3+(seed%601)/1000,dt=1/240;
  const vec=t=>{const c=tailWave(seed,mood,t,1.08,duration);return [c.tailBase,c.tailTip,c.tailLift];};
  for(const q of [...vec(0),...vec(duration)])near(q,0);
  let minSpeed=Infinity,maxAccel=0;
  for(let t=.24;t<duration-.24;t+=dt){
   const a=vec(t-dt),b=vec(t),c=vec(t+dt);
   const speed=Math.hypot(...c.map((v,i)=>(v-a[i])/(2*dt)));
   const accel=Math.hypot(...c.map((v,i)=>(v-2*b[i]+a[i])/dt**2));
   minSpeed=Math.min(minSpeed,speed);maxAccel=Math.max(maxAccel,accel);
  }
  assert(minSpeed>4, 'tail held still inside sweep: '+minSpeed);
  assert(maxAccel<450,'abrupt tail acceleration: '+maxAccel);
  assert(Math.hypot(...vec(dt))/dt<.3,'abrupt entry');
  assert(Math.hypot(...vec(duration-dt))/dt<.3,'abrupt exit');
 }
});
