const {createCanvas,loadImage,Path2D}=require('@napi-rs/canvas');global.Path2D=Path2D;
const {sprite}=require('./full.js'),fs=require('fs'),path=require('path');
const dir=path.resolve(__dirname,'../art'),W=304,H=240,S=.58;
const stats={idle:[5,12],sit:[5,20],sit_front:[5,20],sit_three:[5,20],bed:[6,25],sleep:[5,6],wake:[3.6,25]};
const tracked=new Set(['idle','sit','sit_front','sit_three']);
const check=process.argv.includes('check');
loadImage(path.join(__dirname,'kitten.png')).then(async img=>{
 const c=createCanvas(W*2,H*2),g=c.getContext('2d'),m=createCanvas(W,H),h=m.getContext('2d'),manifest=JSON.parse(fs.readFileSync(dir+'/manifest.json'));
 const contact=createCanvas(W*5,(H+22)*7),o=contact.getContext('2d');o.fillStyle='#eaf0f8';o.fillRect(0,0,contact.width,contact.height);
 const fixes={};let row=0;
 function render(name,i,fps,len,gaze){
  g.clearRect(0,0,c.width,c.height);sprite(g,img,name,i/fps,len,W,H*2-10,2*S,gaze);
  h.clearRect(0,0,W,H);h.drawImage(c,0,0,W,H);
  const a=h.getImageData(0,0,W,H),p=a.data;let edge=0;
  for(let j=3;j<p.length;j+=4){
   if(p[j]>=120){p[j]=255;if(j<W*4||j>=(H-1)*W*4||j%(4*W)<4||j%(4*W)>=4*W-4)edge++}
   else p[j]=p[j-1]=p[j-2]=p[j-3]=0;
  }
  h.putImageData(a,0,0);return {a,edge};
 }
 for(const [name,[len,fps]] of Object.entries(stats)){
  let n=Math.round(len*fps),edge=0;
  const selected=[.1,.30,.46,.62,.9].map(v=>Math.floor(v*n));
  fs.mkdirSync(dir+'/'+name,{recursive:true});fixes[name]={};
  for(let i=0;i<n;i++){
   if(check&&!selected.includes(i))continue;
   const neutral=render(name,i,fps,len,tracked.has(name)?[0,0]:null);edge+=neutral.edge;
   const png=m.toBuffer('image/png');
   if(!check)fs.writeFileSync(dir+'/'+name+'/'+i+'.png',png);
   if(selected.includes(i)){
    let k=selected.indexOf(i);o.drawImage(await loadImage(png),k*W,row*(H+22));o.fillStyle='#31456a';o.font='15px sans-serif';o.fillText(name+' '+(i/fps).toFixed(2),k*W+10,row*(H+22)+H+17);
   }
   if(check||!tracked.has(name)||(name!=='idle'&&(i<25||i>45)))continue;
   const fd=dir+'/gaze/'+name+'/'+i;fs.mkdirSync(fd,{recursive:true});
   fixes[name][i]={};
   for(let gy=-1;gy<=1;gy++)for(let gx=-1;gx<=1;gx++){
    if(gx===0&&gy===0)continue;
    const other=render(name,i,fps,len,[gx,gy]).a.data,base=neutral.a.data;
    let l=W,r=-1,t=H,b=-1;
    for(let y=0;y<H;y++)for(let x=0;x<W;x++){
     const j=(y*W+x)*4;if(other[j]!==base[j]||other[j+1]!==base[j+1]||other[j+2]!==base[j+2]||other[j+3]!==base[j+3]){l=Math.min(l,x);r=Math.max(r,x);t=Math.min(t,y);b=Math.max(b,y)}
    }
    if(r<l)continue;
    const patch=createCanvas(r-l+1,b-t+1),ph=patch.getContext('2d');
    ph.putImageData(h.getImageData(l,t,r-l+1,b-t+1),0,0);
    const id=gx+'_'+gy;fs.writeFileSync(fd+'/'+id+'.png',patch.toBuffer('image/png'));fixes[name][i][id]=[l,t,r-l+1,b-t+1];
   }
  }
  manifest[name]={fps,n,len};console.log(name,'frames',n,'edge',edge);row++;
 }
 fs.writeFileSync(path.resolve(__dirname,'../../contact.png'),contact.toBuffer('image/png'));
 if(!check){delete manifest.roll;fs.writeFileSync(dir+'/manifest.json',JSON.stringify(manifest,null,2));fs.writeFileSync(dir+'/gaze.json',JSON.stringify(fixes));fs.rmSync(dir+'/roll',{recursive:true,force:true});}
});
