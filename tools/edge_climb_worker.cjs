/** Runtime screen-edge climb excursion. Uses original renderer and artwork.
 * The PNG and its vertical root displacement are generated as one result. */
'use strict';
const {encoder,send}=require('./frame_pipe.cjs');
const {createCanvas,loadImage,Path2D}=require('@napi-rs/canvas');global.Path2D=Path2D;
const fs=require('node:fs'),path=require('node:path'),readline=require('node:readline');
const {draw}=require('./full.js');
const {CYCLE}=require('./climb_pose.cjs');
const {mountPose,hopPose,wallPose,S,MOUNT,PAUSE}=require('./natural_climb.cjs');
const {crestPose,CREST,topWalk,WALK,crestOffset}=require("./ledge_crest.cjs");
const {jumpSample,jumpDuration}=require("./ledge_jump.cjs");
const W=304,H=240;
const clamp=(v,a=0,b=1)=>Math.max(a,Math.min(b,v));
function duration(cycles){return 2*MOUNT+2*cycles*CYCLE+PAUSE}
function sample(t,cycles,style="step"){
 const D=duration(cycles),up=cycles*CYCLE;t=clamp(t,0,D);
 let p,phase;
 if(t<MOUNT){p=(style==="hop"?hopPose:mountPose)(t,cycles);phase='mount';}
 else if(t>D-MOUNT){p=mountPose(D-t,cycles);phase='dismount';}
 else if(t<MOUNT+up){p=wallPose(t-MOUNT,cycles);phase='ascend';}
 else if(t<MOUNT+up+PAUSE){p=wallPose(up,cycles);phase='pause';}
 else{p=wallPose(D-MOUNT-t,cycles);phase='descend';}
 if(p.error>1e-6)throw new RangeError('unreachable climb pose');
 return {...p,phase,t};
}
function ledgeDuration(cycles){return MOUNT+cycles*CYCLE+CREST+WALK;}
function ledgeSample(t,cycles,height){
 const D=ledgeDuration(cycles),up=cycles*CYCLE,ascent=height-191,stride=ascent/(cycles*S);
 t=clamp(t,0,D);let p,phase,dx=0,rise=0;
 if(t<MOUNT){p=mountPose(t,cycles);phase='mount';}
 else if(t<MOUNT+up){p=wallPose(t-MOUNT,cycles,stride);phase='ascend';rise=p.rise;}
 else if(t<MOUNT+up+CREST){const local=t-MOUNT-up;p=crestPose(local,cycles,stride);phase='crest';const offset=crestOffset(local,p);dx=offset.dx;rise=ascent-offset.dy;p={...p,x:p.x-dx,y:p.y-offset.dy};}
 else {p=topWalk(t-MOUNT-up-CREST);phase='topwalk';dx=p.x-152;rise=height;p={...p,x:152,y:235};}
 if(p.error>1e-6)throw new RangeError('unreachable ledge pose');
 return {...p,t,phase,dx,rise};
}
function valid(r){
 if(!(r&&r.op==='climb'&&Number.isSafeInteger(r.id)&&r.id>=0&&Number.isFinite(r.t)&&r.t>=0&&r.t<=30&&Number.isInteger(r.cycles)&&r.cycles>=3))return false;
 if(r.style==='ledgejump')return r.cycles===3&&Number.isFinite(r.height)&&r.height>=160&&r.height<=540;
 if(r.style==='ledge'){const stride=(r.height-191)/(r.cycles*S);return r.cycles<=12&&Number.isFinite(r.height)&&stride>=23-1e-8&&stride<=33+1e-8;}
 return r.cycles<=8&&(r.style===undefined||r.style==='step'||r.style==='hop');
}
async function createRenderer(){
 const encode=encoder(W,H);
 const sheet=await loadImage(path.join(__dirname,'kitten.png')),idle=fs.readFileSync(path.join(__dirname,'../art/idle/0.png'));
 const c=createCanvas(W*2,H*2),g=c.getContext('2d'),out=createCanvas(W,H),o=out.getContext('2d');
 return r=>{
  if(!valid(r))throw new RangeError('invalid climb request');
  const ledge=r.style==="ledge",jump=r.style==="ledgejump",D=jump?jumpDuration(r.height):ledge?ledgeDuration(r.cycles):duration(r.cycles),p=jump?jumpSample(r.t,r.height):ledge?ledgeSample(r.t,r.cycles,r.height):sample(r.t,r.cycles,r.style);let png=idle,offset;
  if(p.t>0&&p.t<D){
   g.clearRect(0,0,c.width,c.height);o.clearRect(0,0,W,H);
   g.save();g.translate(p.x*2,p.y*2);g.rotate(p.angle);draw(g,sheet,p.m,0,0,S*2);g.restore();
   o.drawImage(c,0,0,W*2,H*2,0,0,W,H);
   const image=o.getImageData(0,0,W,H),d=image.data;let visible=0,left=W,top=H,right=0,bottom=0;
   for(let i=3;i<d.length;i+=4){
    if(d[i]>=120){d[i]=255;visible++;const x=(i>>2)%W,y=Math.floor((i>>2)/W);
     left=Math.min(left,x);top=Math.min(top,y);right=Math.max(right,x);bottom=Math.max(bottom,y);
     if(x===0||x===W-1||y===0||y===H-1)throw new RangeError('climb pose clipped at '+p.phase+' '+p.t.toFixed(3)+' '+x+','+y);
    }else d[i]=d[i-1]=d[i-2]=d[i-3]=0;
   }
   if(visible<1000)throw new RangeError('empty climb frame');
   if(r.binary===true){offset=[left,top];png=encode(d,left,top,right-left+1,bottom-top+1);}
   else {o.putImageData(image,0,0);png=out.toBuffer('image/png');}
  }
  return {id:r.id,cycles:r.cycles,style:r.style||"step",t:p.t,duration:D,rise:p.rise,...((ledge||jump)?{dx:p.dx,height:r.height}:{}),phase:p.phase,planted:p.planted,...(offset?{offset}:{}),png:r.binary===true?png:png.toString('base64')};
 };
}
async function main(){
 const render=await createRenderer(),rl=readline.createInterface({input:process.stdin,crlfDelay:Infinity});
 for await(const line of rl){let r;try{if(line.length>1024)throw new RangeError('request too large');r=JSON.parse(line);await send(render(r));
  }catch(e){process.stdout.write(JSON.stringify({id:r?.id??null,error:String(e.message).slice(0,160)})+'\n');}}
}
if(require.main===module)main().catch(e=>{console.error(e);process.exitCode=1});
module.exports={createRenderer,sample,duration,valid,MOUNT,PAUSE,ledgeSample,ledgeDuration};
