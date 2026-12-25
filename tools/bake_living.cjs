const {createCanvas,loadImage,Path2D}=require('@napi-rs/canvas');global.Path2D=Path2D;
const {sprite}=require('./full.js'),fs=require('fs'),path=require('path');
const dir=path.resolve(__dirname,'../art'),W=304,H=240,S=.58;
const stats={};
for(const view of ['front','three','side'])for(const [act,len,fps] of [['breathe',4,12],['look',3.5,16],['groom',4.5,20],['wash',4,20],['yawn',3,16]])stats['seat_'+view+'_'+act]=[len,fps];
stats.sleep_stir=[4.5,12];
const check=process.argv.includes('check');
(async()=>{
 const img=await loadImage(path.join(__dirname,'kitten.png')),c=createCanvas(W*2,H*2),g=c.getContext('2d'),m=createCanvas(W,H),h=m.getContext('2d'),manifest=JSON.parse(fs.readFileSync(dir+'/manifest.json')),fixes=JSON.parse(fs.readFileSync(dir+'/gaze.json'));
 const contact=createCanvas(W*5,(H+22)*Object.keys(stats).length),o=contact.getContext('2d');o.fillStyle='#eaf0f8';o.fillRect(0,0,contact.width,contact.height);
 let row=0;
 function render(name,t,len,gaze){
  g.clearRect(0,0,c.width,c.height);sprite(g,img,name,t,len,W,H*2-10,2*S,gaze);
  h.clearRect(0,0,W,H);h.drawImage(c,0,0,W,H);
  const a=h.getImageData(0,0,W,H),p=a.data;let edge=0;
  for(let j=3;j<p.length;j+=4){if(p[j]>=120){p[j]=255;if(j<W*4||j>=(H-1)*W*4||j%(4*W)<4||j%(4*W)>=4*W-4)edge++}else p[j]=p[j-1]=p[j-2]=p[j-3]=0}
  h.putImageData(a,0,0);return {a,edge};
 }
 for(const [name,[len,fps]] of Object.entries(stats)){
  const n=Math.round(len*fps)+1,tracked=/_(breathe|look)$/.test(name);
  let edge=0;
  const selected=[0,.25,.46,.62,.85].map(v=>Math.round(v*(n-1)));
  fs.mkdirSync(dir+'/'+name,{recursive:true});if(tracked)fixes[name]={};
  for(let i=0;i<n;i++){
   if(check&&!selected.includes(i))continue;
   const t=Math.min(len,i/fps),neutral=render(name,t,len,[0,0]);edge+=neutral.edge;
   const png=m.toBuffer('image/png');
   if(!check)fs.writeFileSync(dir+'/'+name+'/'+i+'.png',png);
   if(selected.includes(i)){
    const k=selected.indexOf(i);o.drawImage(await loadImage(png),k*W,row*(H+22));o.fillStyle='#31456a';o.font='15px sans-serif';o.fillText(name+' '+t.toFixed(2),k*W+10,row*(H+22)+H+17);
   }
   if(check||!tracked)continue;
   const fd=dir+'/gaze/'+name+'/'+i;fs.mkdirSync(fd,{recursive:true});fixes[name][i]={};
   for(let gy=-1;gy<=1;gy++)for(let gx=-1;gx<=1;gx++){
    if(gx===0&&gy===0)continue;
    const other=render(name,t,len,[gx,gy]).a.data,base=neutral.a.data;let l=W,r=-1,top=H,b=-1;
    for(let y=0;y<H;y++)for(let x=0;x<W;x++){const j=(y*W+x)*4;if(other[j]!==base[j]||other[j+1]!==base[j+1]||other[j+2]!==base[j+2]||other[j+3]!==base[j+3]){l=Math.min(l,x);r=Math.max(r,x);top=Math.min(top,y);b=Math.max(b,y)}}
    if(r<l)continue;
    const patch=createCanvas(r-l+1,b-top+1),ph=patch.getContext('2d');ph.putImageData(h.getImageData(l,top,r-l+1,b-top+1),0,0);
    const id=gx+'_'+gy;fs.writeFileSync(fd+'/'+id+'.png',patch.toBuffer('image/png'));fixes[name][i][id]=[l,top,r-l+1,b-top+1];
   }
  }
  manifest[name]={fps,n,len:n/fps};console.log(name,n,'edge',edge);row++;
 }
 fs.writeFileSync(path.resolve(__dirname,'../../contact.png'),contact.toBuffer('image/png'));
 if(!check){fs.writeFileSync(dir+'/manifest.json',JSON.stringify(manifest,null,2));fs.writeFileSync(dir+'/gaze.json',JSON.stringify(fixes));}
})().catch(e=>{console.error(e);process.exit(1)});
