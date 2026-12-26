/** Development preview, no desktop runtime changes. Requires @napi-rs/canvas. */
'use strict';
const {createCanvas,loadImage,Path2D}=require('@napi-rs/canvas');global.Path2D=Path2D;
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {buildSequence,drawSequence}=require('./motion_sequence.cjs');
const W=900,H=520,X=240,Y=450,S=.96,FPS=30;
const LABEL={observe:'Watching and listening',stalk:'Cautious stalk',pounce:'Pounce',long_stretch:'Long stretch',paw_probe:'Curious paw investigation'};
async function main(){
 const seq=buildSequence({seed:23,mood:'curious'}),img=await loadImage(path.join(__dirname,'kitten.png'));
 const dir=path.join(__dirname,'../sequence_preview_frames');fs.mkdirSync(dir,{recursive:true});
 const c=createCanvas(W,H),g=c.getContext('2d'),out=createCanvas(W,H),og=out.getContext('2d');
 const n=Math.ceil(seq.duration*FPS);let edges=0;
 const contact=createCanvas(900,680),cg=contact.getContext('2d');cg.fillStyle='#edf3f7';cg.fillRect(0,0,900,680);
 const actions=seq.segments.filter(s=>s.kind==='action');
 for(let i=0;i<n;i++){
  const t=Math.min(i/FPS,seq.duration);g.clearRect(0,0,W,H);const p=drawSequence(g,img,seq,t,X,Y,S);
  const a=g.getImageData(0,0,W,H).data;
  for(let j=3;j<a.length;j+=4)if(a[j]&&((j>>2)%W===0||(j>>2)%W===W-1||(j>>2)<W||(j>>2)>=W*(H-1))){edges++;break;}
  og.fillStyle='#f2f5fa';og.fillRect(0,0,W,H);og.fillStyle='#23344a';og.font='bold 26px sans-serif';og.fillText('Ginger’s curious little adventure',24,34);
  const label=p.segment.kind==='transition'?p.segment.name.split(' → ').map(x=>LABEL[x]).join(' → '):LABEL[p.segment.name];
  og.fillStyle='#53677f';og.font='16px sans-serif';og.fillText(label,25,58);
  og.strokeStyle='#d5dce4';og.beginPath();og.moveTo(25,Y+2);og.lineTo(W-25,Y+2);og.stroke();og.drawImage(c,0,0);
  og.fillStyle='#53677f';og.font='13px sans-serif';og.fillText('One continuous sequence • original Ginger artwork',24,503);
  og.fillStyle='#d5dce4';og.fillRect(580,492,290,4);og.fillStyle='#507fa5';og.fillRect(580,492,290*t/seq.duration,4);
  fs.writeFileSync(path.join(dir,String(i).padStart(4,'0')+'.png'),out.toBuffer('image/png'));
  for(const [j,s] of actions.entries())if(i===Math.round((s.start+s.duration*.5)*FPS)){
   const xx=(j%3)*300,yy=Math.floor(j/3)*340;cg.drawImage(out,0,0,W,H,xx,yy,300,173);
   cg.fillStyle='#23344a';cg.font='14px sans-serif';cg.fillText(LABEL[s.name],xx+10,yy+190);
  }
 }
 fs.writeFileSync(path.join(__dirname,'../sequence_contact.png'),contact.toBuffer('image/png'));
 assert.equal(edges,0,'preview clipped');
 console.log({frames:n,duration:seq.duration,edges,segments:seq.segments.map(s=>({name:s.name,start:s.start,end:s.endTime}))});
}
main().catch(e=>{console.error(e);process.exit(1)});
