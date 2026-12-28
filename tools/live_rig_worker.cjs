/** Stage 11: on-demand skeletal poses using the preserved Stage 9 renderer.
 * No frame cache. A single worker accepts one request at a time over stdio.
 */
'use strict';
const {encoder,send}=require('./frame_pipe.cjs');
const {createCanvas,loadImage,Path2D}=require('@napi-rs/canvas');global.Path2D=Path2D;
const fs=require('node:fs'),path=require('node:path'),readline=require('node:readline');
const {MotionDirector,TARGETS,MAX_TRAVEL}=require('./motion_director.cjs');
const {draw}=require('./full.js');
const {sceneExpression}=require('./body_expression.cjs');
const W=304,H=240,S=.58;
const MOODS=new Set(['curious','playful','relaxed']);
function validRequest(r){
 return r&&r.op==='render'&&Number.isSafeInteger(r.id)&&r.id>=0&&
  Number.isInteger(r.seed)&&r.seed>=0&&r.seed<=0xffffffff&&MOODS.has(r.mood)&&Number.isFinite(r.t)&&r.t>=0&&r.t<=120&&
  (r.limit===undefined||(Number.isFinite(r.limit)&&r.limit>=0&&r.limit<=MAX_TRAVEL))&&
  (r.redirect===undefined||TARGETS.has(r.redirect))&&
  (r.play===undefined||(!r.ambient&&['investigate','probe','hunt'].includes(r.play)))&&
  (r.look===undefined||(r.play==='hunt'&&Number.isFinite(r.look)&&Math.abs(r.look)<=1))&&
  (r.expressions===undefined||typeof r.expressions==='boolean')&&
  (r.ambient===undefined||typeof r.ambient==='boolean')&&
  (r.attention===undefined||(Number.isFinite(r.attention)&&r.attention>=0&&r.attention<=40))&&
  (!r.ambient||(r.limit===0&&r.expressions===true));
}
async function createRenderer(){
 const encode=encoder(W,H);
 const sheet=await loadImage(path.join(__dirname,'kitten.png'));
 const idle=fs.readFileSync(path.join(__dirname,'../art/idle/0.png'));
 const c=createCanvas(W*2,H*2+240),g=c.getContext('2d'),out=createCanvas(W,H),o=out.getContext('2d');
 let current=null;
 return function render(r){
  if(!validRequest(r))throw new RangeError('invalid pose request');
  if(!current||current.seed!==r.seed||current.mood!==r.mood||current.ambient!==!!r.ambient||current.sequence.play!==(r.play??null))
   current=new MotionDirector(r.seed,r.mood,r.limit??MAX_TRAVEL,!!r.ambient,r.play);
  if(r.limit!==undefined&&r.limit!==current.limit)throw new RangeError('changed reserved travel');
  const decision=r.redirect===undefined?null:current.redirect(r.redirect,r.t,r.id);
  const t=Math.min(r.t,current.duration),base=current.sample(t),p=r.expressions?sceneExpression(base,r.seed,r.mood,t,r.attention??null,current.duration):base;
  if(r.look && p.segment.kind==='action' && ['observe','stalk'].includes(p.segment.name)){
   const edge=Math.min(1,(t-p.segment.start)/.35,(p.segment.endTime-t)/.35);
   const tilt=r.look*edge*edge*(3-2*edge);
   p.m.r+=.12*tilt;
   p.m.y+=5*tilt;
  }
  if(Object.values(p.chains).some(c=>c.reachError>1e-6))throw new RangeError('unreachable paw');
  let png=idle,offset;
  if(t>0&&t<current.duration){
   g.clearRect(0,0,c.width,c.height);o.clearRect(0,0,W,H);
   draw(g,sheet,p.m,W,H*2-10+p.body.y*2*S,2*S);
   o.drawImage(c,0,0,W*2,H*2,0,0,W,H);
   const a=o.getImageData(0,0,W,H),d=a.data;let visible=0,left=W,top=H,right=0,bottom=0;
   for(let j=3;j<d.length;j+=4){
    if(d[j]>=120){
     d[j]=255;visible++;const x=(j>>2)%W,y=Math.floor((j>>2)/W);
     left=Math.min(left,x);top=Math.min(top,y);right=Math.max(right,x);bottom=Math.max(bottom,y);
     if(x===0||x===W-1||y===0||y===H-1)throw new RangeError('pose clipped');
    }else d[j]=d[j-1]=d[j-2]=d[j-3]=0;
   }
   if(visible<1000)throw new RangeError('empty pose');
   if(r.binary===true){offset=[left,top];png=encode(d,left,top,right-left+1,bottom-top+1);}
   else {o.putImageData(a,0,0);png=out.toBuffer('image/png');}
  }
  return {id:r.id,seed:r.seed,mood:r.mood,t,duration:current.duration,distance:current.distance,revision:current.revision,decision,ambient:current.ambient,expressions:!!r.expressions,
   x:p.body.x*S,phase:p.segment.name,planted:Object.values(p.feet).every(f=>f.contact),
   ...(offset?{offset}:{}),png:r.binary===true?png:png.toString('base64')};
 };
}
async function main(){
 const render=await createRenderer(),rl=readline.createInterface({input:process.stdin,crlfDelay:Infinity});
 for await(const line of rl){
  let r;
  try{
   if(line.length>2048)throw new RangeError('request too large');
   r=JSON.parse(line);await send(render(r));
  }catch(e){process.stdout.write(JSON.stringify({id:r?.id??null,error:String(e.message).slice(0,160)})+'\n');}
 }
}
if(require.main===module)main().catch(e=>{console.error(e.message);process.exitCode=1});
module.exports={createRenderer,validRequest};
