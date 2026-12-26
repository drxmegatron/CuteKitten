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
   for(const k of Object.keys(a.m.rigBody))assert(Math.abs(a.m.rigBody[k]-b.m.rigBody[k])<1e-4);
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
test('mount reaches with front paws before hind push and preserves planted contacts and joint lengths',()=>{
 const {mountPose,wallPose}=require('./natural_climb.cjs');
 const {KEYS,REST}=require('./ik_motion.cjs');
 const base=require('./full.js').clipPose('idle',0,5)[0];
 const distance=(a,b)=>Math.hypot(a[0]-b[0],a[1]-b[1]);
 const check=p=>{
  assert(p.error<1e-6);assert(p.planted>=2);
  for(const k of ['x','y','r','shut','gaze','view','yawn','tongue','ear'])assert.deepEqual(p.m[k],base[k]);
  for(const k of KEYS){
   const l=p.m.ikLegs[k],r=REST[k];
   assert(Math.abs(distance(l.root,l.knee)-r.lengths[0])<1e-6);
   assert(Math.abs(distance(l.knee,l.wrist)-r.lengths[1])<1e-6);
  }
 };
 for(const cycles of [3,6,8]){
  let prior=null,reached=false,pushed=false;
  for(let i=0;i<=1020;i++){
   const p=mountPose(MOUNT*i/1020,cycles);check(p);
   const front= [0,8].some(k=>p.feet[k].surface==='wall'&&p.feet[k].contact);
   const hindGround=[4,12].every(k=>p.feet[k].surface==='ground'&&p.feet[k].contact);
   if(front&&hindGround)reached=true;
   if(reached&&[4,12].some(k=>p.feet[k].surface==='wall'&&p.feet[k].contact))pushed=true;
   if(prior)for(const k of KEYS){
    const a=prior.feet[k],b=p.feet[k];if(a.contact&&b.contact)assert(distance(a.p,b.p)<1e-7);
   }prior=p;
  }
  assert(reached&&pushed);assert.equal(prior.planted,4);
  let angleMin=Infinity,angleMax=-Infinity;prior=null;
  for(let i=0;i<=cycles*240;i++){
   const p=wallPose(cycles*CYCLE*i/(cycles*240),cycles);check(p);
   angleMin=Math.min(angleMin,p.angle);angleMax=Math.max(angleMax,p.angle);
   if(prior)for(const k of KEYS){
    const a=prior.feet[k],b=p.feet[k];
    if(a.contact&&b.contact)assert(distance([a.p[0],a.p[1]-prior.rise],[b.p[0],b.p[1]-p.rise])<1e-7);
   }prior=p;
  }
  assert(angleMax-angleMin>.08);
 }
});

test('anatomical climb reaches above shoulders, articulates pelvis and neck independently, and relaxes the tail',()=>{
 const {wallPose,mountPose,world}=require('./natural_climb.cjs');
 const base=require('./full.js').clipPose('idle',0,5)[0];
 const start=mountPose(0,6);
 for(const key of ['climbArm','climbHead','climbNeck','climbTail','climbHip','climbShoulder'])assert(start.m.rigBody[key]===0);
 let shoulder=[],hip=[],spine=[],tail=[],reach=[];
 for(let i=0;i<=600;i++){
  const p=wallPose(6*CYCLE*i/600,6),b=p.m.rigBody;
  shoulder.push(b.climbShoulder);hip.push(b.climbHip);spine.push(b.spine);tail.push(b.climbTail);
  assert(b.climbHead>.3&&b.climbHead<.5);assert.equal(b.climbNeck,13);
  assert.equal(p.m.r,base.r); // Native head motion data has not been edited.
  for(const k of [0,8]){
   const root=world(p.m.ikLegs[k].root,p);
   reach.push(root[1]-p.feet[k].p[1]);assert(root[1]-p.feet[k].p[1]>14);
  }
 }
 const span=a=>Math.max(...a)-Math.min(...a);
 assert(span(shoulder)>7&&span(hip)>5&&span(spine)>10);
 assert(Math.max(...tail)<-.4&&span(tail)>.08);
 assert(span(reach)>14);
});
test('hind paws brace during forepaw reach and push into a controlled tuck',()=>{
 const {mountPose,world}=require('./natural_climb.cjs');
 const {REST}=require('./ik_motion.cjs');
 const lengths=(k,j)=>Math.hypot(j.wrist[0]-j.root[0],j.wrist[1]-j.root[1])/(REST[k].lengths[0]+REST[k].lengths[1]);
 const first=mountPose(1.25,6),grip=mountPose(1.55,6);
 assert(grip.feet[0].surface==='wall');
 for(const k of [4,12]){
  assert(first.feet[k].contact&&grip.feet[k].contact);
  assert.deepEqual(first.feet[k].p,grip.feet[k].p);
  assert(world(grip.m.ikLegs[k].root,grip)[1]<first.feet[k].p[1]-48);
 }
 let minStretch=1,minTuck=1;
 for(let i=0;i<=1020;i++){
  const t=MOUNT*i/1020,p=mountPose(t,6);assert(p.error<1e-6);assert(p.planted>=2);
  for(const k of [4,12]){
   const ratio=lengths(k,p.m.ikLegs[k]);
   if(t>=1.25&&t<=1.55)minStretch=Math.min(minStretch,ratio);
   if(t>=1.60&&p.feet[k].surface==='air')minTuck=Math.min(minTuck,ratio);
  }
 }
 assert(minStretch>.73,'rear limbs should visibly extend during the forepaw reach');
 assert(minTuck>.18,'hind hock must not collapse through its hip during tuck');
 assert.equal(mountPose(MOUNT,6).m.rigBody.mountHind,0);
});
test('wall hind knees stay tucked up with room to extend for each push',()=>{
 const {wallPose,world}=require('./natural_climb.cjs');
 const {REST}=require('./ik_motion.cjs');
 for(const cycles of [3,6,8]){
  const ranges={4:[1,0],12:[1,0]};
  for(let i=0;i<=cycles*240;i++){
   const p=wallPose(cycles*CYCLE*i/(cycles*240),cycles);
   for(const k of [4,12]){
    const j=p.m.ikLegs[k],hip=world(j.root,p),knee=world(j.knee,p);
    const extension=Math.hypot(j.wrist[0]-j.root[0],j.wrist[1]-j.root[1])/(REST[k].lengths[0]+REST[k].lengths[1]);
    assert(extension>.46&&extension<.73,'hind leg should stay flexed, not stand straight');
    assert(hip[1]-knee[1]>16,'hind knee should remain above hip in wall space');
    ranges[k][0]=Math.min(ranges[k][0],extension);ranges[k][1]=Math.max(ranges[k][1],extension);
   }
  }
  for(const k of [4,12])assert(ranges[k][1]-ranges[k][0]>.15,'leg must still extend during push');
 }
});
test('optional hop has a bounded parabolic flight and sequential forepaw grips',()=>{
 const {hopPose,mountPose,wallPose,HOP_LAUNCH,HOP_GRIP,HOP_SECOND_GRIP,HOP_HEIGHT}=require('./natural_climb.cjs');
 const {REST,KEYS}=require('./ik_motion.cjs');
 const mid=(HOP_LAUNCH+HOP_GRIP)/2;
 assert(Math.abs(hopPose(mid,5).hopLift-HOP_HEIGHT)<1e-9);
 assert.equal(hopPose(HOP_GRIP,5).hopLift,0);
 for(const cycles of [3,5,8]){
  let prev=null;
  for(let i=0;i<=1020;i++){
   const t=MOUNT*i/1020,p=hopPose(t,cycles);
   assert(p.error<1e-6);assert((p.hopLift||0)>=0&&(p.hopLift||0)<=HOP_HEIGHT+1e-8);
   if(t<HOP_LAUNCH||t>=2.24)assert.deepEqual(p,mountPose(t,cycles));
   if(t>=HOP_LAUNCH&&t<HOP_GRIP)assert.equal(p.planted,0);
   else if(t>=HOP_GRIP&&t<HOP_SECOND_GRIP){assert.equal(p.planted,1);assert(p.feet[0].contact);}
   else assert(p.planted>=2);
   for(const k of KEYS){
    const j=p.m.ikLegs[k],r=REST[k];
    const dist=(a,b)=>Math.hypot(a[0]-b[0],a[1]-b[1]);
    assert(Math.abs(dist(j.root,j.knee)-r.lengths[0])<1e-6);
    assert(Math.abs(dist(j.knee,j.wrist)-r.lengths[1])<1e-6);
    if(prev&&prev.feet[k].contact&&p.feet[k].contact)assert(dist(prev.feet[k].p,p.feet[k].p)<1e-7);
    if((k===4||k===12)&&t>=HOP_LAUNCH)assert(dist(j.root,j.wrist)/96>.18);
   }prev=p;
  }
  assert.deepEqual(sample(MOUNT+CYCLE/2,cycles,'hop'),sample(MOUNT+CYCLE/2,cycles));
  assert.deepEqual(sample(duration(cycles)-1.3,cycles,'hop'),sample(duration(cycles)-1.3,cycles));
 }
 assert(!valid({op:'climb',id:0,t:0,cycles:5,style:'invalid'}));
});
test('hop renderer fits the overlay and shares the normal climb after contact',async()=>{
 const render=await createRenderer();
 for(let i=0;i<=Math.ceil(MOUNT*30);i++){
  const t=Math.min(MOUNT,i/30),r=render({op:'climb',id:i,cycles:5,t,style:'hop'});
  assert.equal(r.style,'hop');
  assert.equal(Buffer.from(r.png,'base64').readUInt32BE(16),304);
  if(t>=2.24||t<1.12)assert.equal(r.png,render({op:'climb',id:i,cycles:5,t}).png);
 }
});
test('jump hind paws leave the floor once and grip fixed wall anchors directly',()=>{
 const {hopPose,mountPose,HOP_LAUNCH,HOP_GRIP}=require('./natural_climb.cjs');
 for(const cycles of [3,5,8]){
  const launch=mountPose(HOP_LAUNCH,cycles),landed={4:false,12:false};
  for(let i=0;i<=2040;i++){
   const t=MOUNT*i/2040,p=hopPose(t,cycles);
   for(const k of [4,12]){
    const f=p.feet[k],end=k===4?2.14:2.24,goal=mountPose(end,cycles).feet[k];
    if(t<HOP_LAUNCH)continue;
    assert.notEqual(f.surface,'ground');
    if(t>=HOP_GRIP&&t<end){
     assert(!f.contact);
     assert(f.p[1]<=launch.feet[k].p[1]-15,'hind paw must stay clear of the floor after catch');
    }
    if(t>=end){
     assert(f.contact&&f.surface==='wall');
     assert(Math.hypot(f.p[0]-goal.p[0],f.p[1]-goal.p[1])<1e-7);
     landed[k]=true;
    }else assert(!landed[k]&&!f.contact);
    const j=p.m.ikLegs[k];
    assert(Math.hypot(j.root[0]-j.wrist[0],j.root[1]-j.wrist[1])/96>.25);
   }
   assert(p.error<1e-6);
  }
  assert(landed[4]&&landed[12]);
 }
});
test('window crest grips top with forepaws first, maintains support, then steps onto top',()=>{
 const {crestPose,CREST,topWalk,WALK,CORNER}=require('./ledge_crest.cjs');
 const {REST,KEYS}=require('./ik_motion.cjs');
 for(const cycles of [3,6,7,12]){
  let prev=null;
  for(let i=0;i<=1600;i++){
   const t=CREST*i/1600,p=crestPose(t,cycles);
   assert(p.error<1e-6&&p.planted>=2);
   for(const k of KEYS){
    const f=p.feet[k],j=p.m.ikLegs[k],dist=(a,b)=>Math.hypot(a[0]-b[0],a[1]-b[1]);
    assert(Math.abs(dist(j.root,j.knee)-REST[k].lengths[0])<1e-6);
    assert(Math.abs(dist(j.knee,j.wrist)-REST[k].lengths[1])<1e-6);
    if(f.contact&&f.surface==='top'){assert(f.p[0]>CORNER.x);assert(f.p[1]<CORNER.y);}
    if(prev&&prev.feet[k].contact&&f.contact)assert(dist(prev.feet[k].p,f.p)<1e-7);
    if((k===4||k===12)&&f.surface==='top')assert(p.feet[0].surface==='top'||p.feet[8].surface==='top');
    if(f.surface==='air'&&f.p[0]>=CORNER.x)assert(f.p[1]<CORNER.y);
   }prev=p;
  }
  for(const k of KEYS)assert(Math.hypot(...prev.feet[k].p.map((v,j)=>v-topWalk(0).feet[k].p[j]))<1e-7);
 }
 let prev=null;
 for(let i=0;i<=1000;i++){const p=topWalk(WALK*i/1000);assert(p.error<1e-6&&p.planted>=3);
 for(const k of KEYS)if(prev&&prev.feet[k].contact&&p.feet[k].contact)assert.deepEqual(prev.feet[k].p,p.feet[k].p);
 prev=p;}
 assert.equal(prev.x,455);assert.equal(prev.planted,4);
});
test('ledge renderer calibrates actual heights and never clips crest or landing',async()=>{
 const {ledgeSample,ledgeDuration}=require('./edge_climb_worker.cjs');
 const render=await createRenderer(),idle=fs.readFileSync(path.join(__dirname,'../art/idle/0.png')).toString('base64');
 for(const [cycles,height] of [[3,232],[6,295],[7,305],[12,418]]){
  const D=ledgeDuration(cycles);
  for(let i=0;i<=Math.ceil(D*12);i++){const t=Math.min(D,i/12),r=render({op:'climb',id:i,t,cycles,height,style:'ledge'});
   assert.equal(r.style,'ledge');assert.equal(r.height,height);
   assert(r.dx>=-1e-7&&r.dx<=303+1e-7);assert(r.rise>=0&&r.rise<=height+1e-7);
  }
  const r=render({op:'climb',id:0,t:D,cycles,height,style:'ledge'});
  assert.equal(r.png,idle);assert(Math.abs(r.dx-303)<1e-7);assert.equal(r.rise,height);
  for(const stride of [23,33])for(let i=0;i<=400;i++)assert(ledgeSample(D*i/400,cycles,191+cycles*.58*stride).error<1e-6);
 }
 assert(!valid({op:'climb',id:0,t:0,cycles:6,style:'ledge',height:1000}));
});
test('refined lip pull has continuous corner reaches and flexed hind knees',()=>{
 const {crestPose,CREST}=require('./ledge_crest.cjs');
 const h=.005;
 for(const cycles of [3,6,7,12]){
  let a=null,b=null,acc=0,samples=0;
  for(let i=0;i<=Math.round(CREST/h);i++){
   const p=crestPose(i*h,cycles);
   for(const k of [4,12]){
    const j=p.m.ikLegs[k],d=Math.hypot(j.root[0]-j.wrist[0],j.root[1]-j.wrist[1]);
    assert(d>17,'hind knee must not collapse at the lip');
    if(!p.feet[k].contact)assert(d<90,'swinging hind leg should stay flexed');
   }
   if(a&&b){
    const acceleration=Math.hypot(p.x-2*b.x+a.x,p.y-2*b.y+a.y,40*(p.angle-2*b.angle+a.angle))/(h*h);
    acc+=acceleration**2;samples++;
   }a=b;b=p;
  }
  assert(Math.sqrt(acc/samples)<450,'body pull must not jerk between footholds');
  // The old two-part reach had zero velocity at 62% of each corner swing.
  for(const [k,start,end] of [[0,.10,.48],[8,.48,.86],[12,1.88,2.39],[4,2.39,2.88]]){
   const t=start+.62*(end-start),e=.0001;
   const a=crestPose(t-e,cycles).feet[k].p,b=crestPose(t+e,cycles).feet[k].p;
   assert(Math.hypot(a[0]-b[0],a[1]-b[1])/(2*e)>15,'paw must not pause mid-corner');
  }
 }
});
test('window leap uses ballistic displacement, hind launch, clear arc and cushioned front-first landing',()=>{
 const {jumpSample,jumpDuration,flightTime,WALK_IN,PREP,APEX}=require('./ledge_jump.cjs');
 const {KEYS,REST}=require('./ik_motion.cjs');
 for(const height of [160,295,420,540]){
  const D=jumpDuration(height);let peak=0,prior=null;
  for(let i=0;i<=3000;i++){
   const t=D*i/3000,p=jumpSample(t,height);peak=Math.max(peak,p.rise);
   assert(p.error<1e-6&&p.dx>=-1e-7&&p.dx<=310+1e-7);
   if(p.phase==='flight')assert.equal(p.planted,0);
   if(p.phase==='prepare')assert.equal(p.planted,t-WALK_IN<.52?4:2);
   if(p.phase==='landing')assert.equal(p.planted,t-WALK_IN-PREP-flightTime(height)<.16?2:4);
   for(const k of KEYS){
    const j=p.m.ikLegs[k],f=p.feet[k],dist=(a,b)=>Math.hypot(a[0]-b[0],a[1]-b[1]);
    assert(Math.abs(dist(j.root,j.knee)-REST[k].lengths[0])<1e-6);
    assert(Math.abs(dist(j.knee,j.wrist)-REST[k].lengths[1])<1e-6);
    if(p.phase==='flight'){
     const y=height-p.rise+f.p[1]-235,x=p.dx+f.p[0]-152;
     if(y>=0)assert(x>=155,'descending paw must clear the window edge');
    }
    if(prior&&p.phase===prior.phase&&['prepare','landing'].includes(p.phase)&&f.contact&&prior.feet[k].contact)
     assert(dist(f.p,prior.feet[k].p)<1e-7,'planted launch/landing paws cannot slide');
   }prior=p;
  }
  assert(Math.abs(peak-height-APEX)<.01);
  assert.equal(prior.rise,0);assert.equal(prior.dx,310);assert.equal(prior.planted,4);
 }
});
test('natural jump down renders full flight and exact idle endpoint without clipping',async()=>{
 const {jumpDuration}=require('./ledge_jump.cjs');
 const render=await createRenderer(),idle=fs.readFileSync(path.join(__dirname,'../art/idle/0.png')).toString('base64');
 for(const height of [160,295,540]){
  const D=jumpDuration(height);
  for(let i=0;i<=Math.ceil(D*30);i++){
   const t=Math.min(D,i/30),r=render({op:'climb',id:i,cycles:3,height,t,style:'ledgejump'});
   assert.equal(r.style,'ledgejump');assert.equal(r.height,height);
   if(t===0||t===D)assert.equal(r.png,idle);
  }
 }
 assert(!valid({op:'climb',id:0,cycles:3,t:0,height:700,style:'ledgejump'}));
});
