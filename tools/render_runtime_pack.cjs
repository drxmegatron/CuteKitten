// Build optional native-size frame cache from the unchanged procedural artwork.
'use strict';
const {createCanvas,loadImage,Path2D}=require('@napi-rs/canvas');global.Path2D=Path2D;
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {buildSequence,sequencePose}=require('./motion_sequence.cjs');
const {draw}=require('./full.js');
const W=304,H=240,S=.58,FPS=20;
async function main(){
 const dir=path.resolve(process.argv[2]??'lifelike_frames'),img=await loadImage(path.join(__dirname,'kitten.png'));
 fs.mkdirSync(dir,{recursive:true});const manifest={version:1,width:W,height:H,stories:{}};
 const c=createCanvas(W*2,H*2+240),g=c.getContext('2d'),out=createCanvas(W,H),o=out.getContext('2d');
 const idle=fs.readFileSync(path.join(__dirname,'../art/idle/0.png'));
 for(const [mood,seed] of [['curious',23],['playful',1234],['relaxed',4]]){
  const seq=buildSequence({mood,seed}),n=Math.ceil(seq.duration*FPS),frames=[];
  fs.mkdirSync(path.join(dir,mood),{recursive:true});
  for(let i=0;i<=n;i++){
   const t=seq.duration*i/n,p=sequencePose(seq,t);
   g.clearRect(0,0,c.width,c.height);o.clearRect(0,0,W,H);
   draw(g,img,p.m,W,H*2-10+p.body.y*2*S,2*S);
   o.drawImage(c,0,0,W*2,H*2,0,0,W,H);
   const a=o.getImageData(0,0,W,H),data=a.data;let visible=0;
   for(let j=3;j<data.length;j+=4){
    if(data[j]>=120){data[j]=255;visible++;const px=(j>>2)%W,py=Math.floor((j>>2)/W);assert(px>0&&px<W-1&&py>0&&py<H-1,mood+' clipped at '+i);}
    else data[j]=data[j-1]=data[j-2]=data[j-3]=0;
   }
   assert(visible>1000);o.putImageData(a,0,0);
   const file=mood+'/'+i+'.png';
   fs.writeFileSync(path.join(dir,file),i===0||i===n?idle:out.toBuffer('image/png'));
   frames.push({x:+(p.body.x*S).toFixed(4),phase:p.segment.name,planted:Object.values(p.feet).every(f=>f.contact)});
  }
  manifest.stories[mood]={duration:seq.duration,frames};
  console.log(mood,n+1,'frames',seq.duration.toFixed(2),'seconds');
 }
 fs.writeFileSync(path.join(dir,'manifest.json'),JSON.stringify(manifest));
}
main().catch(e=>{console.error(e);process.exitCode=1});
