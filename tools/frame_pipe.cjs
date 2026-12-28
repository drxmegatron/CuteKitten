'use strict';
const {deflateSync,crc32}=require('node:zlib');
const {once}=require('node:events');

// The canvas already contains thresholded, unpremultiplied RGBA. Send those
// exact pixels without uploading them to Skia again or filtering empty rows.
function chunk(type,data){
 const bytes=Buffer.allocUnsafe(12+data.length);
 bytes.writeUInt32BE(data.length);bytes.write(type,4,4,'ascii');
 data.copy(bytes,8);
 bytes.writeUInt32BE(crc32(bytes.subarray(4,-4)),bytes.length-4);
 return bytes;
}
function encoder(w,h){
 const ihdr=Buffer.alloc(13);
 ihdr.writeUInt32BE(w);ihdr.writeUInt32BE(h,4);ihdr[8]=8;ihdr[9]=6;
 const signature=Buffer.from('89504e470d0a1a0a','hex');
 const end=chunk('IEND',Buffer.alloc(0));
 const stride=4*w,rows=Buffer.alloc(h*(stride+1));
 return (pixels,left,top,width,height)=>{
  if(pixels.byteLength!==stride*h)throw new RangeError('invalid frame');
  const src=Buffer.from(pixels.buffer,pixels.byteOffset,pixels.byteLength);
  ihdr.writeUInt32BE(width);ihdr.writeUInt32BE(height,4);
  const prefix=Buffer.concat([signature,chunk('IHDR',ihdr)]);
  const pitch=width*4+1;
  for(let i=0;i<height;i++){
   rows[i*pitch]=0;
   const start=(top+i)*stride+4*left;
   src.copy(rows,1+i*pitch,start,start+width*4);
  }
  return Buffer.concat([prefix,chunk('IDAT',deflateSync(rows.subarray(0,height*pitch),{level:1})),end]);
 };
}
async function send(result){
 const {png,...meta}=result;
 const packet=Buffer.isBuffer(png)?
  Buffer.concat([Buffer.from(JSON.stringify({...meta,bytes:png.length})+'\n'),png]):
  JSON.stringify(result)+'\n';
 if(!process.stdout.write(packet))await once(process.stdout,'drain');
}
module.exports={encoder,send};
