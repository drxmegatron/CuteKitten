'use strict';
const {test}=require('node:test'),assert=require('node:assert/strict');
const {climbingPose,STRIDE,CYCLE,drawClimb}=require('./climb_pose.cjs');
const {KEYS,REST}=require('./ik_motion.cjs');
const dist=(a,b)=>Math.hypot(a[0]-b[0],a[1]-b[1]);
test('wall gait keeps at least three paws planted with exact limb lengths and no contact slip',()=>{
 let samples=0,contacts=0;
 for(const cycles of [1,2,5,8,12]){
  let prev;
  for(let i=0;i<=cycles*180;i++){
   const p=climbingPose(cycles*CYCLE*i/(cycles*180),cycles);
   assert(KEYS.filter(k=>p.feet[k].contact).length>=3);
   for(const k of KEYS){
    const c=p.chains[k],r=REST[k];assert(c.reachError<1e-6);
    assert(Math.abs(dist(c.root,c.knee)-r.lengths[0])<1e-6);
    assert(Math.abs(dist(c.knee,c.wrist)-r.lengths[1])<1e-6);
    if(prev&&p.feet[k].contact&&prev.feet[k].contact){
     assert(dist(p.feet[k].anchor,prev.feet[k].anchor)<1e-6);contacts++;
    }
   }
   if(prev)assert(p.travel>=prev.travel);prev=p;samples++;
  }
  assert(Math.abs(prev.travel-cycles*STRIDE)<1e-6);
  assert(KEYS.every(k=>prev.feet[k].contact));
 }
 console.log({samples,contacts});
});
test('climbing does not modify approved head pose parameters or scale',()=>{
 const {clipPose}=require('./full.js'),base=clipPose('idle',0,5)[0];
 for(let i=0;i<100;i++){
  const p=climbingPose(i*CYCLE/10,10);
  for(const k of ['x','y','r','shut','gaze','view','yawn','tongue','ear'])assert.deepEqual(p.m[k],base[k]);
 }
 for(const bad of [0,13,1.5])assert.throws(()=>climbingPose(0,bad));
 assert.throws(()=>climbingPose(NaN));
});
test('original artwork renders upright on either vertical wall without clipping',async()=>{
 const {createCanvas,loadImage,Path2D}=require('@napi-rs/canvas');global.Path2D=Path2D;
 const path=require('node:path'),sheet=await loadImage(path.join(__dirname,'kitten.png')),canvas=createCanvas(600,640),g=canvas.getContext('2d');
 for(const side of ['left','right'])for(let i=0;i<=12;i++){
  g.clearRect(0,0,600,640);
  drawClimb(g,sheet,climbingPose(i*8*CYCLE/12,8),side==='left'?160:440,475,.8,side);
  const d=g.getImageData(0,0,600,640).data;let visible=0;
  for(let j=3;j<d.length;j+=4)if(d[j]>=120){
   const x=(j>>2)%600,y=Math.floor((j>>2)/600);
   assert(x>0&&x<599&&y>0&&y<639);visible++;
  }
  assert(visible>1000);
 }
});
