const {createCanvas,loadImage,Path2D}=require('@napi-rs/canvas');global.Path2D=Path2D;
const {sprite,clipPose}=require('./full.js'),fs=require('fs'),manifest=require('../art/manifest.json');
// Same fur mask as build_coats.py. Keep eyes, ears and highlights intact.
function smooth(a,b,v){
 const t=Math.max(0,Math.min(1,(v-a)/(b-a)));
 return t*t*(3-2*t);
}
function tint(p,i,style){
 const r=p[i],g=p[i+1],b=p[i+2],ch=b-r;
 const mask=smooth(3,15,ch)*smooth(0,10,b-g)*smooth(65,125,b)
  *(1-smooth(.46,.69,ch/Math.max(1,b)))*(1-smooth(245,255,Math.min(r,g,b)));
 const target=style==='purple'?[r+ch*.28+3,g-ch*.43-5,b+10]:
  style==='pink'?[b+8,g-ch*.48-6,g+ch*.30+2]:[r-ch*.46-7,g+ch*.09+2,b+(255-b)*.16];
 for(let k=0;k<3;k++)p[i+k]+=(target[k]-p[i+k])*mask;
}
(async()=>{
 const img=await loadImage(__dirname+'/kitten.png'),c=createCanvas(608,480),g=c.getContext('2d'),m=createCanvas(304,240),h=m.getContext('2d');
 const patch=createCanvas(120,116),ctx=patch.getContext('2d');
 for(const [name,{len,fps,n}] of Object.entries(manifest)){
  if(!/^(groom|seat_(front|side|three)_(groom|wash))$/.test(name))continue;
  for(let i=0;i<n;i++){
   if(!clipPose(name,i/fps,len)[0].foregroundPaw)continue;
   g.clearRect(0,0,608,480);sprite(g,img,name,i/fps,len,304,470,1.16);
   h.clearRect(0,0,304,240);h.drawImage(c,0,0,304,240);
   const a=h.getImageData(136,124,120,116),p=a.data;
   for(let j=3;j<p.length;j+=4){
    if(p[j]>=120)p[j]=255;
    else p[j]=p[j-1]=p[j-2]=p[j-3]=0;
   }
   const silver=p.slice();
   for(const style of ['silver','purple','pink','blue']){
    p.set(silver);
    if(style!=='silver')for(let j=0;j<p.length;j+=4)if(p[j+3])tint(p,j,style);
    ctx.putImageData(a,0,0);
    fs.writeFileSync(process.argv[2]+'/'+style+'-'+name+'-'+i+'.png',patch.toBuffer('image/png'));
   }
  }
 }
})();
