const {createCanvas,loadImage,Path2D}=require('@napi-rs/canvas');global.Path2D=Path2D;
const {sprite}=require('./full.js'),fs=require('fs');
const stats={idle:[5,12],walk:[4.8,30],pet:[1.6,25],play:[3,30],feed:[3,24],stretch:[5.6,25],bed:[6,25],sleep:[5,6],wake:[3.6,25]};
const dir=require('path').resolve(__dirname,'../art');
const W=304,H=240,S=.58;
loadImage(require('path').join(__dirname,'kitten.png')).then(img=>{
 let c=createCanvas(W*2,H*2),g=c.getContext('2d'),m=createCanvas(W,H),h=m.getContext('2d'),manifest={},contact=createCanvas(W*4,H*3),o=contact.getContext('2d'),index=0;
 o.fillStyle='#ffe8d0';o.fillRect(0,0,W*4,H*3);
 for(let [name,[len,fps]] of Object.entries(stats)){
 let n=Math.round(len*fps),x=[],edge=0;
 fs.mkdirSync(dir+'/'+name,{recursive:true});
 for(let i=0;i<n;i++){
  if(process.argv[2]==='check'&&![0.14,.46,.62,.88].map(v=>Math.floor(v*n)).includes(i))continue;
  g.clearRect(0,0,W*2,H*2);x.push(sprite(g,img,name,i/fps,len,W,H*2-10,2*S)/2);
  h.clearRect(0,0,W,H);h.drawImage(c,0,0,W,H);
  if(['play','feed','pet'].includes(name)&&[.14,.46,.62,.88].map(v=>Math.floor(v*n)).includes(i)){
   o.drawImage(m,W*(index%4),H*Math.floor(index/4));index++}
  const a=h.getImageData(0,0,W,H),p=a.data;
  for(let j=3;j<p.length;j+=4){
    if(p[j]>=120){p[j]=255;if(j<W*4||j>=(H-1)*W*4||j%(4*W)<4||j%(4*W)>=4*W-4)edge++}
    else p[j]=p[j-1]=p[j-2]=p[j-3]=0
  }
  h.putImageData(a,0,0);
  if(!process.argv[2])fs.writeFileSync(dir+'/'+name+'/'+i+'.png',m.toBuffer('image/png'));
 }
 console.log(name,n,'edge pixels',edge);
 manifest[name]={fps,n,len};if(name==='walk')manifest[name].x=x;
 }
 fs.writeFileSync('contact.png',contact.toBuffer('image/png'));
 if(!process.argv[2])fs.writeFileSync(dir+'/manifest.json',JSON.stringify(manifest,null,2))
})
