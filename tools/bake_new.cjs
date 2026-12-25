const {createCanvas,loadImage,Path2D}=require('@napi-rs/canvas');global.Path2D=Path2D;
const {sprite}=require('./full.js'),fs=require('fs'),path=require('path');
const stats={run:[3.2,30],jump:[2.4,30],sit:[5,20],groom:[6,24],yawn:[4,24]};
const dir=path.resolve(__dirname,'../art'),W=304,H=240,S=.58;
loadImage(path.join(__dirname,'kitten.png')).then(async img=>{
 const c=createCanvas(W*2,H*2+240),g=c.getContext('2d'),m=createCanvas(W,H),h=m.getContext('2d'),manifest=JSON.parse(fs.readFileSync(dir+'/manifest.json')),contact=createCanvas(W*6,(H+24)*6),o=contact.getContext('2d');
 o.fillStyle='#edf0f6';o.fillRect(0,0,contact.width,contact.height);
 let row=0;
 for(const [name,[len,fps]] of Object.entries(stats)){
  let n=Math.round(len*fps),x=[],edge=0;
  fs.mkdirSync(dir+'/'+name,{recursive:true});
  const samples=[.12,.24,.35,.45,.57,.72].map(v=>Math.floor(v*n));
  for(let i=0;i<n;i++){
   if(process.argv.includes('check')&&!samples.includes(i))continue;
   g.clearRect(0,0,c.width,c.height);x.push(sprite(g,img,name,i/fps,len,W,H*2-10,2*S)/2);
   let bottom=H*2;
   h.clearRect(0,0,W,H);h.drawImage(c,0,bottom-H*2,W*2,H*2,0,0,W,H);
   let a=h.getImageData(0,0,W,H),p=a.data;
   for(let j=3;j<p.length;j+=4){
    if(p[j]>=120){p[j]=255;if(j<W*4||j>=(H-1)*W*4||j%(4*W)<4||j%(4*W)>=4*W-4)edge++}
    else p[j]=p[j-1]=p[j-2]=p[j-3]=0;
   }
   h.putImageData(a,0,0);
   if(samples.includes(i)){
    let k=samples.indexOf(i);o.drawImage(await loadImage(m.toBuffer('image/png')),k*W,row*(H+24));o.fillStyle='#31456a';o.font='16px sans-serif';o.fillText(name+' '+(i/fps).toFixed(2),k*W+10,row*(H+24)+H+18);
   }
   if(!process.argv.includes('check'))fs.writeFileSync(dir+'/'+name+'/'+i+'.png',m.toBuffer('image/png'));
  }
  console.log(name,n,'edge pixels',edge);
  manifest[name]={fps,n,len};if(['run','jump'].includes(name))manifest[name].x=x;
  row++;
 }
 fs.writeFileSync(path.resolve(__dirname,'../../contact.png'),contact.toBuffer('image/png'));
 if(!process.argv.includes('check'))fs.writeFileSync(dir+'/manifest.json',JSON.stringify(manifest,null,2));
})
