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
 4:[[.84,1.20,side(79,4)],[2.39,2.88,top(325.9,4)]],
 12:[[1.32,1.77,side(84,12)],[1.88,2.39,top(316.04,12)]]
};
// Calibrated control points for the shoulder pull and hind-leg push.
// Cubic interpolation avoids velocity resets between control points.
const BODY=[
  [298.9308556372182,130.25588745552864,-1.3407963267948966],[299.11569,129.29464,-1.32094],[299.51471,127.19355,-1.27777],[299.90072,125.09578,-1.23524],
  [300.18517,123.43693,-1.20258],[300.41821,121.94499,-1.17431],[300.64221,120.38651,-1.14574],[300.8445,118.80538,-1.11805],
  [300.999,117.31288,-1.09383],[301.08755,115.97548,-1.07483],[301.09999,114.81489,-1.0619],[301.03232,113.83993,-1.05543],
  [300.90399,113.01567,-1.05391],[300.74019,112.29652,-1.0554],[300.56394,111.64231,-1.05824],[300.39606,111.01834,-1.06105],
  [300.25218,110.39518,-1.06273],[300.12759,109.76357,-1.06322],[300.01304,109.11955,-1.06275],[299.9126,108.46544,-1.0616],
  [299.84364,107.80986,-1.06012],[299.82823,107.16084,-1.05861],[299.90509,106.52309,-1.05726],[300.11823,105.90048,-1.05619],
  [300.53838,105.29695,-1.05555],[301.26294,104.71645,-1.05546],[302.36499,104.1603,-1.05595],[303.81575,103.61928,-1.05662],
  [305.56008,103.08135,-1.05697],[307.52266,102.5312,-1.05647],[309.60803,101.95029,-1.05457],[311.72422,101.3141,-1.05056],
  [313.79673,100.57498,-1.04307],[315.75581,99.68085,-1.03066],[317.53996,98.61155,-1.01353],[319.09597,97.37875,-0.99358],
  [320.38993,95.99819,-0.97252],[321.46386,94.49608,-0.95114],[322.37904,92.90077,-0.92995],[323.20333,91.22822,-0.90875],
  [324.01119,89.48205,-0.88662],[324.86309,87.67208,-0.86295],[325.76243,85.83508,-0.83846],[326.69845,84.01412,-0.81416],
  [327.66351,82.24179,-0.7909],[328.65312,80.54024,-0.76936],[329.66201,78.92872,-0.75013],[330.68147,77.41668,-0.73357],
  [331.70184,76.01098,-0.71999],[332.71246,74.71521,-0.70947],[333.70162,73.52969,-0.70192],[334.65683,72.45345,-0.69712],
  [335.56264,71.48107,-0.69452],[336.40296,70.60573,-0.69347],[337.16449,69.81497,-0.69298],[337.83663,69.09069,-0.69175],
  [338.41013,68.41419,-0.68847],[338.88041,67.76539,-0.68182],[339.24443,67.12344,-0.6705],[339.50708,66.45735,-0.65294],
  [339.68113,65.72594,-0.62733],[339.7797,64.89718,-0.5923],[339.81586,63.97717,-0.54828],[339.80268,62.9823,-0.49619],
  [339.75311,61.94639,-0.43803],[339.68003,60.92069,-0.37689],[339.59731,59.95587,-0.31587],[339.52267,59.09729,-0.25794],
  [339.47599,58.3868,-0.20596],[339.50384,57.81564,-0.16123],[339.67948,57.32447,-0.12356],[340.06988,56.842,-0.09244],
  [340.71221,56.25797,-0.06669],[341.63246,55.45834,-0.04491],[342.77089,54.46591,-0.02629],[343.98203,53.44029,-0.0106],
  [345.20019,52.41659,0.00194],[346.69367,50.90789,0.00923],[348.77952,48.35045,0.00893],[350.97549,45.41364,0.00346],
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
  const from=f,v=(t-a)/(b-a),w=smooth(v),lift=8*Math.sin(Math.PI*v)**2,rear=k%8===4;
  const bezier=(A,B,C,D,u)=>A.map((q,i)=>(1-u)**3*q+3*(1-u)**2*u*B[i]+3*(1-u)*u*u*C[i]+u**3*D[i]);
  let point=[mix(from.p[0],g.p[0],w),mix(from.p[1],g.p[1],w)-lift];
  if(g.surface==='wall'){
    // Lead with a flexed hock, lift clear of the wall, then extend for the push.
    point=bezier(from.p,[from.p[0]-26,from.p[1]-9],[g.p[0]-22,g.p[1]+7],g.p,w);
  }else if(from.surface==='wall'){
    // One continuous rounded reach around the lip: no intermediate stop.
    // Rear paws swing inward under the hip before clearing the corner.
    point=bezier(from.p,[from.p[0]-(rear?34:13),from.p[1]-(rear?19:13)],
      [CORNER.x-(rear?13:4),g.p[1]-(rear?22:15)],g.p,w);
  }
  f={p:point,angle:mix(from.angle,g.angle,w),surface:'air',contact:false};
  break;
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
const Y_OFFSETS=[0,-21,-34,-40,-39,-48,-60,-70,-80,-105,-120,-125,-130,-160,-175,-188,-191];
function crestOffset(t){
 const u=Math.max(0,Math.min(16,t/.2)),i=Math.min(15,Math.floor(u)),v=u-i;
 return {dx:200*smooth(t/CREST)+12*Math.sin(Math.PI*clamp(t/.8))**2,dy:mix(Y_OFFSETS[i],Y_OFFSETS[i+1],v)};
}
module.exports={crestPose,CREST,CORNER,topWalk,WALK,WALK_DISTANCE,crestOffset};
