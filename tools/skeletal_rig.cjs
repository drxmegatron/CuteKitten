/**
 * Stage 7 development-only body controls for Ginger's approved procedural art.
 * No runtime dependency and no change to normal sprite() calls.
 * Coordinates are original drawing units, not 3D-model units.
 */
'use strict';
const {clipPose,pawAt,draw,sprite}=require('./full.js');
const curves=require('./rig_curves.json').clips;
const KEYS=Object.freeze([0,4,8,12]);
const LEG_NAMES=Object.freeze({0:'FrontL',4:'BackL',8:'FrontR',12:'BackR'});
const BASE=Object.freeze({0:Object.freeze([64,-14]),4:Object.freeze([-45,-14]),8:Object.freeze([48,-9]),12:Object.freeze([-62,-9])});
const LIMITS=Object.freeze({spine:4,tailBase:7,tailTip:9,tailLift:4,pawX:12,pawY:7,kneeX:6,kneeY:5,wristX:4,wristY:4});
const PHASE=Object.freeze({walk:56/120,run:7/120}); // Stage 6 fitted offsets
const clamp=(x,a,b)=>Math.max(a,Math.min(b,x));
const unit=x=>Number.isFinite(x)?clamp(x,-1,1):0;
const ease=x=>{x=clamp(x,0,1);return x*x*(3-2*x)};
const mod=x=>((x%1)+1)%1;
const lerp=(a,b,u)=>a+(b-a)*u;
function sample(array,phase){
 const q=mod(phase)*(array.length-1),i=Math.floor(q),f=q-i;
 const a=array[i],b=array[Math.min(array.length-1,i+1)];
 return Array.isArray(a)?a.map((v,j)=>lerp(v,b[j],f)):lerp(a,b,f);
}
function sourceControls(clip,m,t,len){
 const c=curves[clip==='idle'?'idle_alt':clip];
 const u=clip==='idle'?t/len:m.u+PHASE[clip];
 const body={spine:sample(c.spine,u),tailBase:sample(c.tailBase,u),tailTip:sample(c.tailTip,u),tailLift:sample(c.tailLift,u)};
 const legs={};
 if(clip!=='idle')for(const k of KEYS){
  const {paw,knee,wrist}=c[LEG_NAMES[k]],p=sample(paw,u),q=sample(knee,u),r=sample(wrist,u);
  const base=BASE[k],original=pawAt(m,k),rear=k%8===4;
  const stride=clip==='walk'?65:80,lift=clip==='walk'?(rear?16:18):(rear?32:30);
  const target=[base[0]+stride*p[0]*.5,base[1]-lift*(p[1]+1)*.5];
  legs[k]={pawX:unit((target[0]-original[0])/LIMITS.pawX),pawY:unit((target[1]-original[1])/LIMITS.pawY),
   kneeX:q[0],kneeY:-q[1],wristX:r[0],wristY:-r[1]};
 }
 return {body,legs};
}
/** Manual controls normalized [-1,1]; source motion opt-in via automatic. */
function rigPose(clip,t,len,{strength=0,automatic=false,body={},legs={}}={}){
 if(!Number.isFinite(t)||!Number.isFinite(len)||len<=0)throw new RangeError('Invalid animation time');
 t=clamp(t,0,len);
 const result=clipPose(clip,t,len),m=result[0];
 const power=clamp(Number.isFinite(strength)?strength:0,0,1);
 // The original seated/head-tracking and all other actions are untouched.
 if(!power||!['idle','walk','run'].includes(clip)||t===0||t===len)return result;
 const envelope=power*(clip==='idle'?Math.sin(Math.PI*t/len)**2:clamp(m.walk,0,1));
 if(!envelope)return result;
 const auto=automatic?sourceControls(clip,m,t,len):{body:{},legs:{}};
 const rb={};
 for(const k of ['spine','tailBase','tailTip','tailLift']){
  const v=unit(body[k]??auto.body[k])*LIMITS[k]*envelope;
  if(v!==0)rb[k]=v;
 }
 if(Object.keys(rb).length)m.rigBody=rb;
 if(clip==='idle')return result; // keep all four stationary paws exactly as approved
 for(const k of KEYS){
  const a=pawAt(m,k),height=BASE[k][1]-a[1];
  // Existing contact position and original ground-motion timing are authoritative.
  const swing=ease((height-2.5)/8)*envelope;
  if(!swing)continue;
  const values={...auto.legs[k],...legs[k]},d={};
  for(const j of ['kneeX','kneeY','wristX','wristY']){
   const v=unit(values[j])*LIMITS[j]*swing;if(v!==0)d[j]=v;
  }
  if(Object.keys(d).length)(m.rigLegs??={})[k]=d;
  const dx=unit(values.pawX)*LIMITS.pawX*swing,dy=unit(values.pawY)*LIMITS.pawY*swing;
  if(dx!==0||dy!==0)(m.paws??={})[k]=[a[0]+dx,Math.min(BASE[k][1]-2.5,a[1]+dy),a[2]];
 }
 return result;
}
function drawRig(ctx,sheet,clip,t,len,x,y,size,options){
 const [m,Y,travel]=rigPose(clip,t,len,options);
 if(!['idle','walk','run'].includes(clip))return sprite(ctx,sheet,clip,t,len,x,y,size);
 draw(ctx,sheet,m,x,y+Y*size,size);
 return travel===undefined?m.dist*118.2*size:travel*size;
}
module.exports={rigPose,drawRig,sourceControls,KEYS,BASE,LIMITS};
