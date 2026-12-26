/** Runtime screen-edge climb excursion. Uses original renderer and artwork.
 * The PNG and its vertical root displacement are generated as one result. */
'use strict';
const {createCanvas,loadImage,Path2D}=require('@napi-rs/canvas');global.Path2D=Path2D;
const fs=require('node:fs'),path=require('node:path'),readline=require('node:readline');
const {clipPose,draw}=require('./full.js');
const {climbingPose,STRIDE,CYCLE}=require('./climb_pose.cjs');
const {KEYS,REST,solveTwoBone}=require('./ik_motion.cjs');
const W=304,H=240,S=.58,MOUNT=1.05,PAUSE=.45;
const clamp=(v,a=0,b=1)=>Math.max(a,Math.min(b,v));
const smooth=x=>{x=clamp(x);return x*x*(3-2*x)};
const lerp=(a,b,u)=>a+(b-a)*u;
function duration(cycles){return 2*MOUNT+2*cycles*CYCLE+PAUSE}
function mountPose(u,cycles){
 const v=smooth(u),base=clipPose('idle',0,5)[0],climb=climbingPose(0,cycles),m={...base};
 m.hip=lerp(base.hip,climb.m.hip,v);m.sy=lerp(base.sy,climb.m.sy,v);
 m.armFlex=0;m.paws={};m.ikLegs={};m.rigBody={};
 for(const key of ['tailBase','tailTip','tailLift'])m.rigBody[key]=v*(climb.m.rigBody[key]??0);
 for(const k of KEYS){
  const r=REST[k],root=[r.root[0],k%8===4?m.hip+3:m.sy],target=[r.paw[0]+r.distal[0],r.paw[1]+r.distal[1]];
  const c=solveTwoBone(root,target,...r.lengths,r.bend);
  if(c.reachError>1e-6)throw new RangeError('mount unreachable');
  m.ikLegs[k]={root,knee:c.knee,wrist:c.wrist,target,reachError:c.reachError,contact:false};
  m.paws[k]=[...r.paw,0];
 }
 return {m,angle:-Math.PI/2*v,x:lerp(W/2,W-4,v),y:lerp(H-5,121,v),rise:0,planted:u<=0?4:u>=1?4:0};
}
function sample(t,cycles){
 const D=duration(cycles),up=cycles*CYCLE;t=clamp(t,0,D);
 if(t<MOUNT)return {...mountPose(t/MOUNT,cycles),phase:'mount',t};
 if(t>D-MOUNT)return {...mountPose((D-t)/MOUNT,cycles),phase:'dismount',t};
 let p,phase;
 if(t<MOUNT+up){p=climbingPose(t-MOUNT,cycles);phase='ascend'}
 else if(t<MOUNT+up+PAUSE){p=climbingPose(up,cycles);phase='pause'}
 else{p=climbingPose(D-MOUNT-t,cycles);phase='descend'}
 if(Object.values(p.chains).some(c=>c.reachError>1e-6))throw new RangeError('unreachable climb');
 return {m:p.m,angle:-Math.PI/2,x:W-4,y:121,rise:p.travel*S,planted:KEYS.filter(k=>p.feet[k].contact).length,phase,t};
}
function valid(r){return r&&r.op==='climb'&&Number.isSafeInteger(r.id)&&r.id>=0&&Number.isFinite(r.t)&&r.t>=0&&r.t<=30&&Number.isInteger(r.cycles)&&r.cycles>=3&&r.cycles<=8}
async function createRenderer(){
 const sheet=await loadImage(path.join(__dirname,'kitten.png')),idle=fs.readFileSync(path.join(__dirname,'../art/idle/0.png'));
 const c=createCanvas(W*2,H*2),g=c.getContext('2d'),out=createCanvas(W,H),o=out.getContext('2d');
 return r=>{
  if(!valid(r))throw new RangeError('invalid climb request');
  const D=duration(r.cycles),p=sample(r.t,r.cycles);let png=idle;
  if(p.t>0&&p.t<D){
   g.clearRect(0,0,c.width,c.height);o.clearRect(0,0,W,H);
   g.save();g.translate(p.x*2,p.y*2);g.rotate(p.angle);draw(g,sheet,p.m,0,0,S*2);g.restore();
   o.drawImage(c,0,0,W*2,H*2,0,0,W,H);
   const image=o.getImageData(0,0,W,H),d=image.data;let visible=0;
   for(let i=3;i<d.length;i+=4){
    if(d[i]>=120){d[i]=255;visible++;const x=(i>>2)%W,y=Math.floor((i>>2)/W);
     if(x===0||x===W-1||y===0||y===H-1)throw new RangeError('climb pose clipped at '+p.phase+' '+p.t.toFixed(3)+' '+x+','+y);
    }else d[i]=d[i-1]=d[i-2]=d[i-3]=0;
   }
   if(visible<1000)throw new RangeError('empty climb frame');
   o.putImageData(image,0,0);png=out.toBuffer('image/png');
  }
  return {id:r.id,cycles:r.cycles,t:p.t,duration:D,rise:p.rise,phase:p.phase,planted:p.planted,png:png.toString('base64')};
 };
}
async function main(){
 const render=await createRenderer(),rl=readline.createInterface({input:process.stdin,crlfDelay:Infinity});
 for await(const line of rl){let r;try{if(line.length>1024)throw new RangeError('request too large');r=JSON.parse(line);const result=render(r);if(!process.stdout.write(JSON.stringify(result)+'\n'))await new Promise(resolve=>process.stdout.once('drain',resolve));}catch(e){process.stdout.write(JSON.stringify({id:r?.id??null,error:String(e.message).slice(0,160)})+'\n');}}
}
if(require.main===module)main().catch(e=>{console.error(e);process.exitCode=1});
module.exports={createRenderer,sample,duration,valid,MOUNT,PAUSE};
