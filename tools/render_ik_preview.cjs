'use strict';
const {createCanvas,loadImage,Path2D}=require('@napi-rs/canvas');global.Path2D=Path2D;
const fs=require('fs'),assert=require('node:assert/strict');
process.chdir(__dirname);
const current=require('./full.js'),{DURATIONS,drawAction}=require('./ik_motion.cjs');
const W=720,H=520,S=1.02,X=240,Y=450;
function pixels(c){return Buffer.from(c.getContext('2d').getImageData(0,0,c.width,c.height).data);}
async function main(){
 const img=await loadImage('kitten.png');
 fs.mkdirSync('../ik_preview_frames',{recursive:true});const c=createCanvas(W,H),g=c.getContext('2d'),out=createCanvas(W,H),og=out.getContext('2d');
 const contact=createCanvas(1040,585),cg=contact.getContext('2d');cg.fillStyle='#edf3f7';cg.fillRect(0,0,1040,585);
 const desc={stalk:['Curious stalk','Slow, low steps with planted paws'],pounce:['Crouch and pounce','Anticipation, lift-off, landing and recovery'],long_stretch:['Long stretch','Front paws reach while hind paws stay planted']};
 let index=0,checked=0,edge=0,seams=0;
 for(const [row,[n,len]] of Object.entries(DURATIONS).entries()){
  const fps=30,frames=Math.round(len*fps),picks=[.14,.30,.45,.60,.76,.90].map(v=>Math.round(v*frames));
  for(let j=0;j<=frames;j++){
   const t=Math.min(j/fps,len);g.clearRect(0,0,W,H);const p=drawAction(g,img,n,t,X,Y,S);
   const data=pixels(c);checked++;
   for(let q=3;q<data.length;q+=4)if(data[q]&&((q>>2)%W===0||(q>>2)%W===W-1||(q>>2)<W||(q>>2)>=W*(H-1))){edge++;break}
   if(j===0||j===frames){
    const v=createCanvas(W,H);current.draw(v.getContext('2d'),img,current.clipPose('idle',0,5)[0],X+p.body.x*S,Y,S);
    assert(pixels(v).equals(data),'neutral seam mismatch '+n);seams++;
   }
   if(j<frames){
    og.fillStyle='#f2f5fa';og.fillRect(0,0,W,H);og.fillStyle='#23344a';og.font='bold 24px sans-serif';og.fillText(desc[n][0],22,32);
    og.fillStyle='#53677f';og.font='15px sans-serif';og.fillText(desc[n][1],23,55);
    og.strokeStyle='#d5dce4';og.lineWidth=1;og.beginPath();og.moveTo(24,Y+2);og.lineTo(W-24,Y+2);og.stroke();
    og.drawImage(c,0,0);og.fillStyle='#53677f';og.font='13px sans-serif';og.fillText('Stage 8 experiment — original Ginger renderer',22,502);
    fs.writeFileSync('../ik_preview_frames/'+String(index++).padStart(4,'0')+'.png',out.toBuffer('image/png'));
   }
   if(picks.includes(j)){
    const p=picks.indexOf(j);cg.drawImage(c,0,65,W,H-65,p*173,row*195+20,173,160);
   }
  }
  cg.fillStyle='#25354b';cg.font='bold 15px sans-serif';cg.fillText(desc[n][0],10,row*195+17);
 }
 fs.writeFileSync('../ik_preview_contact.png',contact.toBuffer('image/png'));
 console.log({checked,edge,seams,videoFrames:index});
 assert.equal(edge,0,'preview clipped');
}
main().catch(e=>{console.error(e);process.exit(1)});
