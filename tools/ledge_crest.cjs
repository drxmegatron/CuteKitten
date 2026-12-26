/** Stage 15.4: independent contact-constrained window lip transfer. */
'use strict';
const {wallPose,solve,S}=require('./natural_climb.cjs');
const {clipPose}=require('./full.js');
const {KEYS,REST}=require('./ik_motion.cjs');
const clamp=x=>Math.max(0,Math.min(1,x));
const smooth=x=>{x=clamp(x);return x*x*(3-2*x)};
const mix=(a,b,u)=>a+(b-a)*u;
const CORNER={x:300,y:44},CREST=3.2;
const top=(x,k)=>({p:[x,CORNER.y+REST[k].paw[1]*S],angle:0,surface:'top'});
const side=(y,k)=>({p:[k<8?291.88:294.78,y],angle:-Math.PI/2,surface:'wall'});
const plan={
 0:[[.10,.48,top(307,0)],[1.12,1.52,top(345,0)],[2.46,2.82,top(389.12,0)]],
 8:[[.48,.86,top(309,8)],[1.55,1.95,top(343,8)],[2.83,3.16,top(379.84,8)]],
 4:[[.86,1.15,side(86,4)],[2.42,2.84,top(325.9,4)]],
 12:[[1.50,1.85,side(86,12)],[1.96,2.42,top(316.04,12)]]
};
// Calibrated control points for the shoulder pull and hind-leg push.
// Cubic interpolation avoids velocity resets between control points.
const BODY=[
  [298.9308556372182,130.25588745552864,-1.3407963267948966],[298.9318,130.1446,-1.3402],[298.9349,129.7749,-1.3384],[298.94,129.165,-1.3354],
  [298.9467,128.3669,-1.3315],[298.9545,127.4371,-1.3269],[299.1452,125.9622,-1.304],[299.976,122.1578,-1.2095],
  [300.5271,118.8693,-1.1455],[300.8381,117.417,-1.1239],[301.516,116.8006,-1.1009],[302.3949,116.4321,-1.072],
  [302.9141,116.3271,-1.0562],[302.9792,116.2225,-1.0586],[302.974,115.6646,-1.0671],[303.1329,114.9879,-1.0789],
  [303.2546,113.9855,-1.0946],[303.3715,112.7968,-1.1121],[303.4761,111.5255,-1.1297],[303.5608,110.2959,-1.1456],
  [303.6388,109.2388,-1.1572],[304.358,107.8963,-1.1271],[304.5426,107.5348,-1.122],[304.7326,107.2333,-1.1265],
  [305.2402,106.551,-1.1288],[306.2903,105.2957,-1.1143],[307.6071,103.7373,-1.0942],[309.0585,102.0218,-1.0718],
  [310.5404,100.2705,-1.0489],[311.9529,98.6011,-1.0271],[313.1969,97.1309,-1.0079],[314.3152,96.284,-1.0057],
  [315.0785,95.9121,-1.0111],[315.3823,95.8273,-1.0153],[315.8625,95.6548,-1.0196],[318.5213,95.7091,-1.0058],
  [321.2359,95.6652,-0.9954],[323.4573,95.3282,-0.9941],[324.6419,94.2468,-1.0009],[323.4973,91.1091,-0.9899],
  [323.8421,87.7861,-0.9252],[323.1868,83.1777,-0.8563],[324.6946,79.6397,-0.7868],[326.9283,77.9924,-0.7209],
  [328.5272,77.5833,-0.6829],[329.4182,76.6973,-0.6629],[329.8788,76.148,-0.6527],[330.0776,75.8857,-0.6479],
  [330.5693,75.1863,-0.6349],[331.4449,73.9358,-0.6118],[332.6433,72.2239,-0.5801],[334.082,70.1686,-0.5421],
  [335.5554,69.3385,-0.5586],[337.055,68.5063,-0.5792],[338.5071,67.6394,-0.6],[339.8412,66.7927,-0.62],
  [340.9924,66.0267,-0.6379],[341.8995,65.4046,-0.6528],[342.5019,64.9909,-0.6635],[342.7515,64.8388,-0.6691],
  [342.9471,64.7463,-0.6735],[343.2953,64.2543,-0.6677],[343.6595,61.9548,-0.5917],[344.3068,58.3404,-0.4651],
  [345.072,55.3448,-0.2976],[344.1252,56.0086,-0.2395],[343.7718,56.1419,-0.2238],[343.539,56.214,-0.2144],
  [343.3381,56.2617,-0.2067],[343.1707,56.2894,-0.2007],[343.0576,56.3005,-0.1968],[343.0633,56.2205,-0.1942],
  [344.1196,54.4543,-0.1641],[346.3493,51.0628,-0.1072],[349.2967,47.2375,-0.0448],[351.5424,44.5483,-0.0073],
  [351.9356,44.0771,-0.001],[351.9909,44.0108,-0.0001],[351.9987,44.0015,-0.0],[351.9948,44.0285,0.0004],
  [352,44,0],
];
function bodyAt(t,start){
 if(t===0)return {x:start.x,y:start.y,angle:start.angle};
 const at=t/.04,i=Math.min(BODY.length-2,Math.floor(at)),u=at-i;
 const a=BODY[Math.max(0,i-1)],b=BODY[i],c=BODY[i+1],d=BODY[Math.min(BODY.length-1,i+2)];
 const q=b.map((v,j)=>{const m0=i===0?0:(c[j]-a[j])/2,m1=i===BODY.length-2?0:(d[j]-v)/2;
 return (2*u**3-3*u*u+1)*v+(u**3-2*u*u+u)*m0+(-2*u**3+3*u*u)*c[j]+(u**3-u*u)*m1;});
 return {x:q[0],y:q[1],angle:q[2]};
}
function crestPose(t,cycles=6,stride=28){
 t=Math.max(0,Math.min(CREST,t));
 const start=wallPose(cycles*.82,cycles,stride),neutral=clipPose('idle',0,5)[0];
 const pose=bodyAt(t,start);
 const u=smooth((t-.48)/(2.82-.48)),m=structuredClone(start.m);
 for(const k of ['hip','sy','x','y','r'])m[k]=mix(start.m[k],neutral[k],u);
 for(const k in m.rigBody)m.rigBody[k]*=1-u;
 const feet={};
 for(const k of KEYS){let f=start.feet[k];for(const [a,b,g] of plan[k]){
  if(t<a)break;if(t>=b){f={...g,contact:true};continue}
  const from=f; const v=(t-a)/(b-a),w=smooth(v),lift=8*Math.sin(Math.PI*v)**2;
  f={p:[mix(f.p[0],g.p[0],w),mix(f.p[1],g.p[1],w)-lift],angle:mix(f.angle,g.angle,w),surface:'air',contact:false};
  if(g.surface==='wall'){f.p[0]-=lift;f.p[1]+=lift;}
  else if(from.surface==='wall'){
    const cross=.62,via=[CORNER.x-8,g.p[1]-5];
    if(v<cross){const q=smooth(v/cross);f.p=[mix(from.p[0],via[0],q)-4*Math.sin(Math.PI*v/cross)**2,mix(from.p[1],via[1],q)];}
    else{const q=smooth((v-cross)/(1-cross));f.p=[mix(via[0],g.p[0],q),mix(via[1],g.p[1],q)];}
  }break;
 }feet[k]=f}
 return solve(m,pose,feet);
}
// Root advances far enough to put the entire ordinary overlay on the ledge.
// One foot swings at a time, each stance target remains fixed.
const WALK=6*.72,WALK_DISTANCE=103;
function topWalk(t){
 const u=Math.max(0,Math.min(6,t/.72)),progress=u<.25?u*u*(2*.25-u)/(.25*.25):u>5.75?6-(6-u)**2*(.5-(6-u))/(.25*.25):u,
       pose={x:352+WALK_DISTANCE*progress/6,y:CORNER.y,angle:0},
       m=clipPose('idle',0,5)[0],feet={},order=[8,4,0,12];
 for(const k of KEYS){
  const start=352+REST[k].paw[0]*S,offset=.025+order.indexOf(k)*.245;
  let x=start,dy=0,contact=true;
  for(let i=0;i<6;i++){
   const a=i+offset,b=a+.20,target=start+(i+1)*WALK_DISTANCE/6;
   if(progress<a)break;
   if(progress<b){const w=(progress-a)/(b-a);x=mix(x,target,smooth(w));dy=6*Math.sin(Math.PI*w)**2;contact=false;break;}
   x=target;
  }feet[k]={...top(x,k),p:[x,top(x,k).p[1]-dy],surface:contact?'top':'air',contact};
 }
 return solve(m,pose,feet);
}
// Paired overlay offsets, smooth within each section. These are camera
// coordinates only: all paw anchors and body positions stay in world space.
const Y_OFFSETS=[0,-7,-34,-40,-39,-48,-60,-70,-80,-105,-120,-125,-130,-160,-175,-188,-191];
function crestOffset(t){
 const u=Math.max(0,Math.min(16,t/.2)),i=Math.min(15,Math.floor(u)),v=u-i;
 return {dx:200*smooth(t/CREST)+12*Math.sin(Math.PI*clamp(t/.8))**2,dy:mix(Y_OFFSETS[i],Y_OFFSETS[i+1],v)};
}
module.exports={crestPose,CREST,CORNER,topWalk,WALK,WALK_DISTANCE,crestOffset};
