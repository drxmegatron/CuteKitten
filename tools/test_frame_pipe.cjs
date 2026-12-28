'use strict';
const {test}=require('node:test');
const assert=require('node:assert/strict');
const {createCanvas,loadImage}=require('@napi-rs/canvas');

async function pixels(buffer,[x,y]=[0,0]){
 const image=await loadImage(buffer);
 const ctx=createCanvas(304,240).getContext('2d');
 ctx.drawImage(image,x,y);
 return Buffer.from(ctx.getImageData(0,0,304,240).data);
}
for(const [name,requests] of [
 ['live_rig',[null,'hunt','probe','investigate'].map(play=>({
   op:'render',seed:22,mood:'curious',expressions:true,...(play?{play}:{})}))],
 ['edge_climb',[{op:'climb',cycles:4},{op:'climb',style:'hop',cycles:4},
  {op:'climb',style:'ledge',cycles:6,height:295},{op:'climb',style:'ledgejump',height:295,cycles:3}]]
]){
 test(name+' binary transport preserves all RGBA pixels and motion metadata',async()=>{
  const make=require('./'+name+'_worker.cjs').createRenderer;
  const original=await make(),fast=await make();
  for(const request of requests){
   for(const t of [0,.7,1.6,3.7,5,7,9,12,24]){
    const r={...request,id:1,t};
    const {png,...a}=original(r);
    const {png:tile,offset,...b}=fast({...r,binary:true});
    assert.deepEqual(a,b);
    assert((await pixels(Buffer.from(png,'base64'))).equals(await pixels(tile,offset)),JSON.stringify(r));
   }
  }
 });
}
