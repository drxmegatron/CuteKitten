const PI=Math.PI,T=PI*2,{sin,cos,max,min,abs}=Math;
const clamp=x=>max(0,min(1,x)),mix=(a,b,f)=>a+(b-a)*f, ease=x=>(x=clamp(x),x*x*(3-2*x));
const pulse=(x,a,b,c,d)=>ease((x-a)/(b-a))*(1-ease((x-c)/(d-c)));
function keys(t,...k){for(let i=2;i<k.length;i+=2)if(t<=k[i])return mix(k[i-1],k[i+1],ease((t-k[i-2])/(k[i]-k[i-2])));return k.at(-1)}
let g;
function group(x,y,r=0,sx=1,sy=1){g.save();g.translate(x,y);g.rotate(r);g.scale(sx,sy)}
function end(){g.restore()}
function finish(p,f,s,w=1.8){if(f){g.fillStyle=f;g.fill(p)}if(s){g.strokeStyle=s;g.lineWidth=w;g.stroke(p)}}
function path(d,...a){finish(new Path2D(d),...a)}
function line(d,s=ink,w=1.4){path(d,null,s,w)}
function ell(x,y,rx,ry,f,s,w,r=0){let p=new Path2D();p.ellipse(x,y,rx,ry,r,0,T);finish(p,f,s,w)}
function grad(h,cs){cs.forEach((s,i)=>h.addColorStop(i/(cs.length-1),s));return h}
function lin(x,y,X,Y,...c){return grad(g.createLinearGradient(x,y,X,Y),c)}
function rad(x,y,r,...c){return grad(g.createRadialGradient(x,y,0,x,y,r),c)}
function clip(d){g.save();g.clip(new Path2D(d))}
// Adapted from the user-supplied Kawaii Fluffy Kitten sheet.
// Joint tracks adapted from Orange Tabby by vinish.dev, CC BY 4.0.
// https://vinish.dev/free-3d-models/cats  https://creativecommons.org/licenses/by/4.0/
const ink='#505e85',dark='#374971',hi='#dce6f6';
const track=[[[116.25, 174.05], [63.22, 157.64], [69.66, 60.16], [57.17, 29.66], [-137.62, 219.05], [-57.67, 156.06], [-127.62, 61.53], [-114.12, 12.26], [116.25, 174.05], [72.2, 140.27], [88.98, 44.03], [97.73, 12.26], [-137.62, 219.05], [-108.51, 121.52], [-209.66, 61.53], [-196.16, 12.26]], [[116.22, 173.02], [63.56, 155.46], [90.89, 61.66], [74.73, 32.94], [-137.86, 218.16], [-60.22, 152.48], [-134.81, 61.56], [-121.31, 12.29], [116.27, 172.93], [70.79, 141.09], [81.85, 44.03], [90.6, 12.26], [-137.39, 217.82], [-113.98, 118.7], [-216.75, 61.5], [-203.25, 12.23]], [[116.17, 171.69], [65.62, 148.75], [110.17, 61.78], [93.65, 33.28], [-138.07, 216.98], [-62.91, 148.63], [-141.99, 61.6], [-128.5, 12.34], [116.26, 171.52], [69.52, 141.58], [74.72, 44.03], [83.47, 12.26], [-137.18, 216.33], [-119.6, 115.96], [-223.85, 61.47], [-210.36, 12.21]], [[116.11, 170.45], [69.26, 140.69], [125.28, 60.64], [111.7, 30.62], [-138.25, 215.88], [-65.93, 144.68], [-149.18, 61.64], [-135.69, 12.38], [116.25, 170.21], [68.61, 141.71], [67.58, 44.03], [76.33, 12.26], [-136.99, 214.97], [-125.55, 113.69], [-230.95, 61.45], [-217.47, 12.19]], [[116.07, 169.67], [73.44, 134.12], [134.04, 57.47], [126.66, 25.35], [-138.38, 215.22], [-69.44, 140.85], [-156.35, 61.66], [-142.88, 12.42], [116.23, 169.37], [68.28, 141.4], [60.45, 44.03], [69.2, 12.26], [-136.86, 214.11], [-113.28, 114.91], [-221.66, 69.18], [-216.41, 18.38]], [[116.04, 169.58], [77.15, 129.97], [134.89, 51.15], [136.32, 18.23], [-138.46, 215.2], [-73.53, 137.35], [-163.5, 61.68], [-150.04, 12.43], [116.22, 169.25], [68.74, 140.49], [53.32, 44.03], [62.07, 12.26], [-136.78, 213.98], [-93.64, 121.56], [-202.25, 76.36], [-206.55, 25.47]], [[116.03, 170.21], [79.29, 128.61], [128.21, 44.03], [136.96, 12.26], [-138.47, 215.85], [-78.22, 134.33], [-170.63, 61.68], [-157.17, 12.44], [116.22, 169.88], [70.29, 138.69], [46.18, 44.03], [54.93, 12.26], [-136.76, 214.6], [-75.13, 133.33], [-180.23, 80.5], [-191.47, 30.67]], [[116.05, 171.39], [77.48, 131.47], [121.08, 44.03], [129.83, 12.26], [-138.43, 216.98], [-83.41, 131.79], [-177.75, 61.67], [-164.28, 12.42], [116.22, 171.07], [73.72, 135.36], [39.05, 44.03], [47.8, 12.26], [-136.81, 215.8], [-60.99, 147.58], [-158.79, 82.2], [-173.38, 33.25]], [[116.09, 172.75], [76.2, 134.15], [113.95, 44.03], [122.7, 12.26], [-138.32, 218.25], [-88.93, 129.6], [-184.85, 61.64], [-171.37, 12.39], [116.24, 172.48], [82.0, 128.78], [32.33, 44.66], [41.08, 12.89], [-136.92, 217.22], [-52.48, 160.04], [-140.45, 81.95], [-154.48, 32.83]], [[116.14, 173.91], [75.17, 136.47], [106.82, 44.03], [115.57, 12.26], [-138.16, 219.27], [-94.59, 127.53], [-191.94, 61.61], [-178.45, 12.35], [116.26, 173.7], [80.64, 131.12], [28.3, 48.63], [36.76, 16.78], [-137.08, 218.48], [-48.93, 167.27], [-127.39, 79.65], [-137.01, 29.48]], [[116.19, 174.52], [74.11, 138.33], [99.68, 44.03], [108.43, 12.26], [-137.97, 219.73], [-100.23, 125.33], [-199.02, 61.58], [-185.53, 12.31], [116.27, 174.39], [68.18, 146.65], [39.44, 53.28], [38.22, 20.35], [-137.28, 219.23], [-49.36, 167.72], [-121.36, 74.73], [-123.17, 23.68]], [[116.24, 174.39], [72.88, 139.73], [92.55, 44.03], [101.3, 12.26], [-137.74, 219.46], [-105.77, 122.86], [-206.11, 61.54], [-192.61, 12.27], [116.26, 174.34], [63.8, 156.21], [59.02, 58.63], [49.59, 27.05], [-137.51, 219.29], [-53.73, 161.4], [-123.42, 66.67], [-115.21, 16.25]], [[116.26, 173.55], [71.5, 140.73], [85.42, 44.03], [94.17, 12.26], [-137.51, 218.49], [-111.24, 120.12], [-213.2, 61.51], [-199.7, 12.24], [116.24, 173.6], [63.17, 157.29], [80.39, 61.12], [65.64, 31.65], [-137.74, 218.66], [-58.94, 154.31], [-131.21, 61.54], [-117.71, 12.27]], [[116.27, 172.24], [70.12, 141.38], [78.28, 44.03], [87.03, 12.26], [-137.28, 217.08], [-116.76, 117.3], [-220.3, 61.49], [-206.8, 12.22], [116.19, 172.37], [64.37, 152.48], [100.91, 61.86], [84.16, 33.49], [-137.97, 217.58], [-61.54, 150.58], [-138.4, 61.58], [-124.9, 12.31]], [[116.26, 170.82], [69.0, 141.69], [71.15, 44.03], [79.9, 12.26], [-137.08, 215.61], [-122.53, 114.74], [-227.4, 61.46], [-213.91, 12.2], [116.14, 171.03], [67.29, 144.68], [118.39, 61.4], [102.92, 32.31], [-138.16, 216.39], [-64.37, 146.66], [-145.58, 61.62], [-132.1, 12.36]], [[116.24, 169.71], [68.36, 141.62], [64.02, 44.03], [72.77, 12.26], [-136.92, 214.45], [-122.32, 113.57], [-229.2, 64.41], [-218.68, 14.44], [116.09, 169.98], [71.37, 137.11], [130.58, 59.38], [119.7, 28.28], [-138.32, 215.48], [-67.61, 142.73], [-152.76, 61.65], [-139.29, 12.4]], [[116.22, 169.22], [68.4, 141.03], [56.88, 44.03], [65.63, 12.26], [-136.81, 213.94], [-103.56, 117.54], [-212.51, 73.17], [-212.27, 22.1], [116.05, 169.53], [75.37, 131.77], [135.51, 54.76], [132.29, 21.96], [-138.43, 215.12], [-71.41, 139.05], [-159.93, 61.67], [-146.46, 12.43]], [[116.22, 169.48], [69.35, 139.73], [49.75, 44.03], [58.5, 12.26], [-136.76, 214.2], [-84.01, 126.91], [-191.35, 78.77], [-199.53, 28.36], [116.03, 169.81], [78.91, 128.55], [132.16, 46.62], [138.47, 14.27], [-138.47, 215.45], [-75.81, 135.78], [-167.07, 61.68], [-153.61, 12.44]], [[116.22, 170.42], [71.68, 137.29], [42.62, 44.03], [51.37, 12.26], [-136.78, 215.15], [-67.37, 140.4], [-169.27, 81.61], [-182.66, 32.32], [116.04, 170.75], [78.3, 130.05], [124.65, 44.03], [133.4, 12.26], [-138.46, 216.37], [-80.76, 133.01], [-174.19, 61.67], [-160.73, 12.43]], [[116.23, 171.77], [77.07, 132.43], [35.48, 44.03], [44.23, 12.26], [-136.86, 216.51], [-56.05, 154.29], [-149.09, 82.31], [-163.89, 33.42], [116.07, 172.07], [76.79, 132.85], [117.52, 44.03], [126.27, 12.26], [-138.38, 217.62], [-86.14, 130.67], [-181.3, 61.65], [-167.83, 12.41]], [[116.25, 173.14], [81.28, 130.02], [30.2, 46.75], [38.95, 14.98], [-136.99, 217.9], [-50.16, 164.45], [-133.14, 81.09], [-145.43, 31.51], [116.11, 173.38], [75.67, 135.36], [110.38, 44.03], [119.13, 12.26], [-138.25, 218.81], [-91.75, 128.57], [-188.39, 61.63], [-174.91, 12.37]], [[116.26, 174.13], [75.5, 136.45], [31.42, 49.26], [34.99, 16.5], [-137.18, 218.94], [-48.68, 168.37], [-123.41, 77.56], [-129.49, 26.84], [116.17, 174.3], [74.65, 137.46], [103.25, 44.03], [112.0, 12.26], [-138.07, 219.59], [-97.42, 126.46], [-195.48, 61.59], [-181.99, 12.33]], [[116.27, 174.46], [65.2, 152.69], [48.81, 56.38], [43.18, 23.91], [-137.39, 219.35], [-51.01, 165.35], [-121.34, 71.1], [-118.32, 20.1], [116.22, 174.55], [73.52, 139.08], [96.12, 44.03], [104.87, 12.26], [-137.86, 219.69], [-103.01, 124.14], [-202.57, 61.56], [-189.07, 12.29]]];
function joints(u){
 const n=track.length,i=Math.floor(u*n),f=u*n-i;
 return track[i].map((a,k)=>a.map((v,j)=>{
   const sample=m=>track[(i+m+n)%n][k][j];
   // Periodic cubic B-spline keeps velocity and acceleration continuous.
   return (sample(-1)*(1-f)**3+v*(4-6*f*f+3*f**3)+sample(1)*(1+3*f+3*f*f-3*f**3)+sample(2)*f**3)/6
 }))
}
function foot(u,k){
 const rear=k%8===4,start=[5.83,-.21,17.33,11.29][k/4];
 const phase=(u-start/23+1)%1,stance=.584,v=clamp((phase-stance)/(1-stance));
 // A planted paw travels exactly opposite the trunk. Swing has zero relative
 // ground velocity at both ends. Roll at the toes is confined to the swing.
 const s=v-sin(T*v)/T, lift=sin(PI*v)**2;
 return [(rear?-57:54)+(k<8?3:-3)+118.2*(.5*stance-phase+s),-9-(k<8?5:0)-lift*(rear?16:18),.31*sin(T*v)*lift*.8]
}
// The back flows into the inner tail edge. A delayed wave travels to the tip.
// The underside rejoins the thigh at (-99,hy+4), without any closing stroke.
function plume(a,hy,low,rig){
 const sw=11*sin(a-.38)+4*sin(3*a-.72)+(rig?.tailBase||0), tip=15*sin(a-1.04)+7*sin(3*a-1.55)+(rig?.tailTip||0), lift=7*cos(2*a-.65)+(rig?.tailLift||0);
 
 const L=(x,y,w=0)=>{
 let h=low*ease((-x-94-y*.77)/42);
 const X=x+h*y*.68+(1-.82*h)*(w*sw+w*w*(tip-sw)),Y=y+h*(-.82*(x+99)-.46*y)+w*lift*(1-h*.65);
 if(!rig?.climbTail)return [X,hy+y+h*(-.82*(x+99)-.46*y)+w*lift*(1-h*.65)];
 const bend=(rig?.climbTail||0)*ease(Math.hypot(x+99,y+25)/92);
 return [-99+(X+99)*cos(bend)-(Y+25)*sin(bend),hy-25+(X+99)*sin(bend)+(Y+25)*cos(bend)]
 };
 const boundary=' C'+L(-73,-37)+' '+L(-79,-34)+' '+L(-91,-39)
 +' C'+L(-117,-50,.18)+' '+L(-115,-89,.45)+' '+L(-99,-96,.79)
 +' Q'+L(-90,-101,.94)+' '+L(-82,-100,1)
 +' C'+L(-81,-128,1)+' '+L(-116,-147,1)+' '+L(-146,-128,.85)
 +' C'+L(-173,-112,.63)+' '+L(-183,-83,.54)+' '+L(-170,-51,.36)
 +' Q'+L(-174,-54,.34)+' '+L(-176,-58,.32)
 +' C'+L(-174,-35,.23)+' '+L(-148,-14,.13)+' '+L(-124,-13,.04)
 +' L'+L(-130+6*low,-9-4*low,.05)+' Q'+L(-99+4*low,-6-4*low,.03)+' '+L(-99,4);
 function markings(){
  const region='M'+L(-54,-38)+boundary+' Q'+L(-68,-6)+' '+L(-54,-38)+'Z';
  clip(region);
  path(region,lin(0,hy-137,0,hy-5,'#e9f1fd','#c8d7ed','#a9bede','#c5d4ec'));
  path('M'+L(-185,-98,.5)+' Q'+L(-169,-66,.42)+' '+L(-148,-68,.52)+' C'+L(-154,-84,.65)+' '+L(-121,-100,.7)+' '+L(-103,-76,.55)+' L'+L(-100,-53,.36)+' Q'+L(-118,-74,.45)+' '+L(-134,-54,.36)+' Q'+L(-169,-41,.32)+' '+L(-185,-65,.4),'#8fa6cdaf');
  path('M'+L(-180,-62,.35)+' Q'+L(-156,-24,.18)+' '+L(-124,-33,.13)+' Q'+L(-130,-46,.24)+' '+L(-116,-48,.26)+' Q'+L(-91,-42,.12)+' '+L(-106,-27,.09)+' Q'+L(-123,-4)+' '+L(-174,-28,.12),'#899fc898');
  path('M'+L(-171,-77,.48)+' Q'+L(-164,-128,.8)+' '+L(-126,-133,.93)+' Q'+L(-95,-137,1)+' '+L(-85,-105,1)+' Q'+L(-111,-140,1)+' '+L(-151,-93,.68)+' L'+L(-145,-108,.73)+'Z','#ffffffdf');
  path('M'+L(-93,-43,.07)+' Q'+L(-105,-56,.26)+' '+L(-105,-76,.52)+' Q'+L(-117,-55,.26)+' '+L(-103,-34,.08)+'Z','#ffffff61');
  end()
 }
 return {boundary,markings}
}
// Solve a bent leg between the moving hip and the hock. The paw stays planted
// until lift-off. Swing flexes the lower leg and rolls the toes independently.
// Anatomical contours share corresponding landmarks at the joints.
function blendCurve(a,b,f){
 if(f<=0)return a;if(f>=1)return b;
 const num=/-?(?:\d+\.?\d*|\.\d+)(?:e[-+]?\d+)?/ig;
 const v=b.match(num);let i=0;
 const out=a.replace(num,x=>mix(+x,+v[i++],f));
 if(i!==v.length)throw Error('landmark mismatch '+i+' '+v.length);
 return out
}
function hind(l,n){
 let {ax,ay,fx,fy,roll,far}=l;
 const swing=clamp((-9-(far?5:0)-fy)/16);
 const angle=.33+.17*swing+.004*(fx-ax);
 const joint=l.joint,ik=l.ik;
 const hx=ik?ik.wrist[0]:mix(fx-31*sin(angle),-76+(far?9:0),n)+(joint?.wristX||0), yy=ik?ik.wrist[1]:mix(fy-31*cos(angle),-14-(far?5:0),n)+(joint?.wristY||0);
 const dx=hx-ax,dy=yy-(ay+3),dist=Math.hypot(dx,dy);
 const arc=Math.sqrt(max(0,48*48-dist*dist*.25));
 const kx=ik?ik.knee[0]:mix(ax+.5*dx+arc*dy/Math.max(dist,1e-6),-23,n)+(joint?.kneeX||0),ky=ik?ik.knee[1]:mix(ay+3+.5*dy-arc*dx/Math.max(dist,1e-6),-37,n)+(joint?.kneeY||0);
 const root=far?ax-37:-99;
 
 const co=cos(roll),sn=sin(roll),P=(x,y)=>[fx+x*co-y*sn,fy+x*sn+y*co];
 const A=[ax+2,ay-14];
 const B=[kx+6,Math.min(ky-5,yy-25)];
 const C=[mix(hx+13,-29,n),mix(yy+4,-22,n)];
 const q=[B[0]+9,B[1]-17],r=[ax+20,ay-14];
 const p=[B[0]-9,B[1]+17],s=[mix(hx+8,-21,n),mix(yy-10,-32,n)];
 const fold='M'+A+' C'+r+' '+q+' '+B+' C'+p+' '+s+' '+C;
 const d='M'+[root,ay+4]
  +' C'+[root-1,ay+34-6*n]+' '+[hx-17,yy-26+35*n]+' '+[hx-13,yy+3]
  +' C'+[hx-11,yy+12-3*n]+' '+P(-16,-12)+' '+P(-16,-4)
  +' Q'+P(-17,8)+' '+P(-6,8)+' L'+P(13,8)
  +' C'+P(28,8)+' '+P(23,-13)+' '+P(12,-16)
  +' Q'+P(6,-16)+' '+C+' C'+s+' '+p+' '+B+' C'+q+' '+r+' '+A
  +' Q'+[ax-24,ay-28]+' '+[root,ay+4]+'Z';
 
 // Mount-specific contour follows the real hip–knee–hock chain.
 // Blend the original landmarks rather than changing the art or rest pose.
 if(!n&&ik&&l.mountHind){
  const H=[ax,ay+3],K=[kx,ky],W=[hx,yy];
  const unit=(a,b)=>{const x=b[0]-a[0],y=b[1]-a[1],v=Math.hypot(x,y)||1;return [x/v,y/v]};
  const t1=unit(H,K),t2=unit(K,W),n1=[-t1[1],t1[0]],n2=[-t2[1],t2[0]];
  const sum=[n1[0]+n2[0],n1[1]+n2[1]],sl=Math.hypot(...sum),nk=sl>.15?sum.map(v=>v/sl):n1;
  const V=(v,n,w,t,along=0)=>[v[0]+n[0]*w+t[0]*along,v[1]+n[1]*w+t[1]*along];
  const HB=V(H,n1,32,t1,-8),HF=V(H,n1,-26,t1,-5);
  const KB=V(K,nk,22,t1),KF=V(K,nk,-21,t1);
  const WB=V(W,n2,16,t2),WF=V(W,n2,-16,t2);
  const c1=V(H,n1,33,t1,13),c2=V(K,nk,22,t1,-12);
  const c3=V(K,nk,22,t2,12),c4=V(W,n2,16,t2,-8);
  const c5=V(W,n2,-16,t2,-8),c6=V(K,nk,-21,t2,12);
  const c7=V(K,nk,-21,t1,-12),c8=V(H,n1,-26,t1,14);
  const shaped='M'+HB+' C'+c1+' '+c2+' '+KB
   +' C'+c3+' '+c4+' '+WB
   +' Q'+P(-17,8)+' '+P(-6,8)+' L'+P(13,8)
   +' C'+P(28,8)+' '+P(23,-13)+' '+P(12,-16)
   +' Q'+P(6,-16)+' '+WF+' C'+c5+' '+c6+' '+KF+' C'+c7+' '+c8+' '+HF
   +' Q'+V(H,n1,0,t1,-32)+' '+HB+'Z';
  const crease='M'+HF+' C'+c8+' '+c7+' '+KF+' C'+c6+' '+c5+' '+WF;
  return {...l,d:blendCurve(d,shaped,l.mountHind),knee:blendCurve(fold,crease,l.mountHind),kx,ky,wx:hx,wy:yy};
 }
 if(!n)return {...l,d,knee:fold,kx,ky,wx:hx,wy:yy}
 const f=ease(n),xo=far?4:0,yo=far?-5:0;
 // At rest, the ankle lies along the ground. Only the tips of the
 // tucked toes emerge in front of the rounded thigh.
 const U=(x,y)=>[x+xo,y+yo];
 const top=[ax-9,ay-23],k1=[ax+13,ay-30],k2=U(-14,-63),k3=U(-15,-39);
 const k4=U(-15,-27),k5=U(-26,-19),k6=U(-40,-14);
 const curl='M'+[root,ay+4]+' C'+[root-2,ay+33]+' '+U(-89,-1)+' '+U(-68,-1)
 +' C'+U(-58,-1)+' '+U(-51,-1)+' '+U(-47,-1)
 +' Q'+U(-43,-1)+' '+U(-36,-1)+' L'+U(-20,-1)
 +' C'+U(-4,-1)+' '+U(-10,-18)+' '+U(-24,-18)
 +' Q'+U(-32,-18)+' '+k6+' C'+k5+' '+k4+' '+k3+' C'+k2+' '+k1+' '+top
 +' Q'+[root+2,ay-20]+' '+[root,ay+4]+'Z';
 const crease='M'+top+' C'+k1+' '+k2+' '+k3+' C'+k4+' '+k5+' '+k6;
 return {...l,d:blendCurve(d,curl,f),knee:blendCurve(fold,crease,f),kx,ky,wx:hx,wy:yy,folded:f}
}
function chest(x,y,r,a,drop,ribs=0){
 group(x,y,r,1,1-.72*drop);
 // Optional live breathing only: expand the bib below the collar.
 if(ribs)group(0,0,0,1+ribs*.003,1+ribs*.004);
 const bib='M-41 -1 Q-40 11 -57 20 L-34 17 Q-43 24 -40 36 L-29 29 Q-31 47 -19 56 L-16 44 Q-13 59 3 69 L4 60 Q16 72 17 83 Q37 68 39 52 L44 62 Q52 52 49 37 L55 42 Q57 22 39 10 L32 -6Z';
 path(bib,lin(0,-2,0,83,'#b8c2da','#fff','#efeef5','#cacddd'),ink,1.8);
 path('M-40 12 L-17 15 Q-35 27 -21 47 L-16 36 Q-12 49 -3 51 L-8 37 Q0 48 3 56 L6 42 L19 72 Q24 57 20 49 L31 60 Q40 44 33 36 L45 43 Q40 32 29 27 L44 28 L29 6Z','#fff');
 if(ribs)end();
 path('M-43 -8 Q-7 -3 39 -12 Q46 -12 45 6 Q5 19 -43 7Z',lin(0,-8,0,12,'#172e60','#2465ae','#16366b'),dark,2);
 g.setLineDash([3,2]);line('M-40 4 Q4 14 41 3','#83acf0',.8);g.setLineDash([]);
 
 group(40-10*drop,3,0,1,1/(1-.72*drop));
 group(0,0,.26*drop+(.17*sin(6*a-.9)+.11*sin(3*a))*(1-drop));
 g.globalAlpha=1-ease((drop-.29)/.34);
 line('M-4 -3 Q2 -1 0 9','#915224',4);line('M-4 -3 Q2 -1 0 9','#ffcf56',2);
 group(6,18,-.37);
 ell(0,1,12.8,13,'#75472e41');
 ell(0,0,12.1,12,rad(-3,-6,19,'#fff7b8','#ffc648','#b15d23'),'#884e1f',1.55);
 line('M-12 0 Q0 -2 12 0','#915227',1.6);line('M-11 -1 Q0 -3 11 -1','#fff0ae',1.2);
 ell(2,3,2.3,2.4,'#482914');line('M2 4 L2 11','#492412',1.9);
 ell(-2,-7,4,2,'#fffdf1',null,0,-.3);end();end();end();end()
}
const vuena=require('./vuena_motion.json');
function sample(key,v){
 const a=vuena[key],u=clamp(v)*(a.length-1),i=Math.floor(u);
 return mix(a[i],a[min(a.length-1,i+1)],u-i);
}
const frontOutline='M154 37 Q181 33 249 72 Q271 54 296 54 L266 38 Q299 35 325 60 L315 39 Q355 44 375 69 Q438 38 491 37 Q503 36 507 83 Q514 144 486 203 Q494 216 513 219 L502 225 Q513 238 525 244 Q519 254 497 257 Q509 265 515 279 Q500 299 474 308 L479 316 Q456 332 427 333 Q355 347 316 346 Q244 343 209 333 Q182 331 163 320 L177 313 Q151 309 131 281 Q141 275 153 267 Q128 263 120 246 Q139 239 150 226 L129 221 Q143 217 156 202 Q129 148 134 87 Q138 48 154 37Z';
function pupilEye(cx,cy,rx,ry,gx,gy,blink,outer,inner,fur){
 const cover=blink>.001;
 if(cover){
  if(cx<500){
   // Generous mask over source lashes, with feather-matched fur fill.
   const coverD='M'+[cx-rx-31,cy-4]+' Q'+[cx-rx-15,cy-21]+' '+[cx-rx-6,cy-38]
    +' Q'+[cx,cy-58]+' '+[cx+rx+6,cy-38]+' Q'+[cx+rx+12,cy-10]+' '+[cx+rx+23,cy-5]
    +' Q'+[cx+rx+14,cy+14]+' '+[cx+rx+4,cy+30]+' Q'+[cx,cy+49]+' '+[cx-rx-7,cy+32]
    +' Q'+[cx-rx-18,cy+13]+' '+[cx-rx-31,cy-4]+'Z';
   path(coverD,fur);
  }else path(outer,fur);
  if(blink>.94){line('M'+[cx-rx*.95,cy-2]+' Q'+[cx,cy+ry*.36]+' '+[cx+rx*.94,cy-2],'#222f49',4.8);return}
 }
 g.save();
 if(cover){g.translate(0,cy);g.scale(1,1-.94*blink);g.translate(0,-cy)}
 if(cover)path(outer,'#121a31');
 clip(inner);path(inner,'#f6f8ff');
 const X=cx+gx*10,Y=cy+gy*10+3;
 ell(X,Y,rx*.98,ry*.96,lin(0,Y-ry,0,Y+ry,'#14254b','#244c85','#3aa5dd'),'#1b355c',2.1);
 ell(X,Y-4,rx*.66,ry*.71,'#081226');
 ell(X+rx*.27,Y-ry*.48,rx*.28,ry*.24,'#fff');
 ell(X-rx*.52,Y+ry*.48,rx*.16,ry*.14,'#a5e4f9');
 end();g.restore();
}
function frontFace(sheet,x,y,r,b,yaw,gx,gy,ear,scale=1,mouth=0,tongue=0){
 const sq=.54*scale;
 group(x,y,r,sq,sq);
 // Front reference, asymmetric foreshortening of the far half for a
 // stylized three-quarter view; no foreign character artwork.
 const paintHalf=(side)=>{
  g.save();
  g.scale(side<0?1+.40*yaw:1-.78*yaw,1);
  g.translate(-330,-336);
  g.beginPath();g.rect(side<0?106:330,15,side<0?224:215,345);g.clip();
  clip(frontOutline);g.drawImage(sheet,110,15,430,334,110,15,430,334);
  // Ear tips move subtly using the CC0 idle-alt joint motion.
  if(Math.abs(ear)>.02){
   const edge=side<0?'M135 88 Q138 48 154 37 Q175 35 216 59 L236 81 Q187 106 154 166 Q139 136 135 88Z':'M432 61 Q473 38 491 37 Q502 44 506 91 Q505 137 485 174 Q468 112 432 61Z';
   clip(edge);group(side<0?165:492,150,ear*(side<0?1:-1)*.14);
   g.drawImage(sheet,110,15,430,334,110,15,430,334);end();end();
  }
  const e1='M193 221 Q206 225 217 205 C234 170 280 174 294 211 C310 255 277 269 254 263 C232 261 216 247 209 231Z';
  const i1='M217 224 C217 198 238 185 259 188 C286 188 298 214 296 238 C291 260 268 266 248 259 C228 252 220 240 217 224Z';
  const e2='M360 220 C364 176 405 165 428 188 Q443 207 447 220 Q455 223 462 218 L450 231 Q443 264 407 264 C378 264 359 247 360 220Z';
  const i2='M365 224 C368 195 391 185 411 188 C437 193 445 214 443 236 C438 256 420 266 399 261 C378 258 367 244 365 224Z';
  if(side<0)pupilEye(258,225,35,38,gx,gy,b,e1,i1,lin(195,190,309,246,'#cbd6ea','#d9e3f3','#f5f7fc'));
  else pupilEye(403,225,35,38,gx,gy,b,e2,i2,lin(352,190,460,246,'#f5f7fc','#d9e3f3','#ccd7eb'));
  if(mouth>.005){
   const q=mouth;
   path('M312 283 Q330 276 348 283 Q'+(351+4*q)+' '+(301+12*q)+' 330 '+(290+29*q)+' Q'+(309-4*q)+' '+(301+12*q)+' 312 283Z','#553648','#673e54',1.8);
   if(q>.25)ell(330,286+18*q,12*q,7*q,'#e495a1');
  }
  if(tongue>.005)ell(330,290+7*tongue,6*tongue,11*tongue,'#e891a2','#aa627d',1);
  end();g.restore();
 };
 paintHalf(-1);paintHalf(1);end();
}
function face(sheet,x,y,r,b,yawn=0,tongue=0,gaze=null,ear=0){
 group(x,y,r,.54,.54);g.translate(-845,-336);
 const outline='M793 60 Q814 36 842 27 Q855 25 872 55 Q907 52 929 89 Q917 85 907 86 C950 111 966 150 973 197 Q975 214 987 215 Q1009 218 1004 237 L1002 241 Q1002 254 995 263 Q984 310 927 332 Q896 343 850 342 L805 345 L765 332 Q735 326 719 316 L729 309 Q699 306 680 279 Q693 276 694 266 Q677 263 670 247 L680 246 Q675 224 679 212 Q667 211 662 198 Q676 193 680 185 L663 185 Q661 181 666 181 Q674 181 678 173 Q679 143 703 108 Q711 67 737 39 Q745 28 793 60Z';
 clip(outline);
 g.drawImage(sheet,650,15,367,342,650,15,367,342);
 if(Math.abs(ear)>.015){
  clip('M734 43 Q766 48 813 105 Q798 135 779 190 Q758 218 743 213 Q707 172 714 113 Q720 62 734 43Z');
  group(760,185,ear*.11);g.translate(-760,-185);
  g.drawImage(sheet,650,15,367,342,650,15,367,342);end();end();
 }
 if(gaze!==null){
 const e="M853 210 Q872 217 876 191 C891 142 949 159 955 216 C959 264 903 269 881 237 Q875 232 858 230Z";
 const inner="M882 215 Q883 184 900 177 Q927 163 945 191 Q958 218 949 239 Q936 258 914 250 Q896 245 882 215Z";
 pupilEye(918,216,29,38,gaze[0],gaze[1],b,e,inner,lin(861,183,955,237,'#c7d3eb','#dce5f4','#ffffff'));
 }else if(b>.0001){
 const eye='M853 210 Q872 217 876 191 C891 142 949 159 955 216 C959 264 903 269 881 237 Q875 232 858 230Z';
 clip(eye);path(eye,lin(861,183,955,237,'#d0dcf0','#d5dff0','#dce6f5'));
 path('M931 160 Q960 185 961 261 L922 261 Q962 240 931 160','#ffffff');
 group(911,226,0,1,1-b*.9999);g.translate(-911,-226);clip(eye);g.drawImage(sheet,855,157,101,103,855,157,101,103);end();end();end();
 if(b>.76){g.globalAlpha=ease((b-.76)/.22);line('M864 221 Q878 226 883 223 Q913 238 948 221','#151a34',5);g.globalAlpha=1}
 }
 if(yawn>.005){
  // Open lower muzzle, nose remains anchored to the reference drawing.
  const q=yawn;
  path('M976 239 Q991 240 1000 248 Q1001 '+(252+27*q)+' 980 '+(252+26*q)+' Q965 '+(250+17*q)+' 976 239Z','#553648','#673e54',1.8);
  if(q>.25)ell(988,251+13*q,6*q,5*q,'#e495a1');
 }
 if(tongue>.005){ell(997,250+7*tongue,5*tongue,10*tongue,'#e891a2','#aa627d',1)}
 end();end()
}
const duration=22;
function pose(t){
 const ramp=(x,w)=>x<=0?0:x>=w?x-w/2:x*x/(2*w);
 const gate=(a,b,c,d)=>pulse(t,a,b,c,d);
 const walk=gate(3.3,3.84,7.56,8.10);
 const dist=(ramp(t-3.3,8/15)-ramp(t-7.566666666666666,8/15))*15/16;
 const cycle=dist+.035,u=cycle%1,pts=joints(u);
 const breath=sin(T*t*7/duration),a=T*(t/duration*3+dist*.25);
 const stretch=gate(9.2,10.84,11.58,13.16);
 const down=gate(9.28,10.8,19.23,20.72);
 const nap=gate(11.6,13.58,19.58,20.73);
 const tuck=gate(11.98,13.43,19.36,20.58);
 const rest=gate(12.88,14.28,18.55,19.94);
 const reach=gate(9,10.53,11.63,13.52);
 const lift=gate(1.48,2.06,2.64,3.23);
 const curious=gate(.76,1.74,2.73,3.48);
 const attention=gate(4.67,5.45,6.14,7.78);
 const startle=gate(18.52,18.88,19.01,19.54);
 const shift=gate(8.56,9.08,9.16,9.53);
 const jump=gate(2.52,2.68,2.77,3.16);
 const hip=-106-(pts[4][1]-217)*.86*walk-1.8*breath*(1-walk)-14*stretch+58*nap+shift*4;
 const sy=-94-(pts[0][1]-172)*.87*walk-2.15*breath*(1-walk)+54*down+5*nap+6*shift-6*lift-7*startle;
 const bend=gate(9.46,10.88,11.55,12.84);
 const r=-.022+.021*sin(6*a-.8)*walk-.18*curious-.135*attention+.12*jump+.16*shift+.20*bend+.27*rest-.22*startle+.045*sin(2*a)*(1-walk);
 const x=61+1.2*sin(T*cycle)*walk+5*lift-5*jump+20*bend+13*down-12*rest-7*startle;
 const y=sy-32+1.5*sin(2*T*cycle-1.05)*walk-3*attention-3*curious+9*jump+7*bend+12*down+22*rest-7*startle;
 const shut=Math.max(...[.41,2.58,4.02,7.41,8.71,12.54,19.12,20.93].map(v=>gate(v,v+.08,v+.119,v+.233)),gate(9.62,10.31,11.86,12.32),gate(12.89,13.72,18.42,18.77),gate(14,14.1,18.44,18.96)*.43,gate(19.51,19.74,19.87,20.26)*.58);
 const tailDown=gate(11.03,13.58,19.2,20.91);
 return {t,walk,dist,cycle,u,pts,a,breath,stretch,down,nap,tuck,rest,reach,lift,hip,sy,r,x,y,shut,tailDown,startle}
}
function pawAt(m,k){
 const rear=k%8===4,far=k<8;
 const [fx,fy,roll]=foot(m.u,k),w=m.walk;
 const back=rear?(-56+(far?11:-6)):(54+(far?10:-6));
 let x=mix(back,fx,w),y=mix(-9-(far?5:0),fy,w),r=roll*w;
 if(rear){
  x+=m.tuck*(far?16:29)-m.stretch*3;
  y-=sin(m.tuck*PI)*5
 }else{
  const push=pulse(m.t,far?9.24:8.99,far?10.63:10.41,far?11.65:11.9,far?12.84:13.23);
  const fold=pulse(m.t,far?11.91:12.25,far?13.29:13.65,19.14,20.36);
  // Stepped reach, weight on the pads, then draw each wrist under the chin.
  x+=push*(far?111:102)+fold*(far?25:19)+(!far?m.lift*15:0);
  y-=sin(push*PI)*(m.t<11?7:2)+(!far?m.lift*31:0);
  r+=!far?m.lift*.47:0
 }
 if(m.paws&&m.paws[k])return m.paws[k];
 if(m.air){x+=m.air*(rear?(far?-18:-26):(far?24:36));y-=m.air*(rear?(far?6:11):(far?25:34));r+=m.air*(rear?.25:-.33)}
 return [x,y,r]
}

function cat(sheet,m){
 const {u,a,pts,cycle,down,nap,tuck,walk,reach,lift}=m;
 const ch=m.rigBody?.climbHip||0,cs=m.rigBody?.climbShoulder||0;
 let h=-56+ch,hy=m.hip, s=58+cs,sy=m.sy;
 let back=hy-37,withers=sy-45;

 const tail=plume(a,hy,m.tailDown,m.rigBody);
 const spine=m.rigBody?.spine||0;
 const ribs=m.rigBody?.ribExpansion||0, belly=m.rigBody?.bellyExpansion||0;
 const torso='M-54 '+back+tail.boundary
 +' C-90 '+(hy+27)+' -76 '+(hy+43+6*nap)+' -38 '+(hy+45+nap+1.5*nap*m.breath+belly*.75)
 +' C'+(10+ch*.5)+' '+(hy+46+1*nap+15*reach+1.8*nap*m.breath+spine*.45+belly*.6+ribs*.65)+' '+(18+cs*.5)+' '+(sy+47-25*down+11*nap+2.15*nap*m.breath+spine*.45+ribs)+' '+(67+cs)+' '+(sy+36-17*down+6*nap+ribs*.20)
 +' C'+(113+cs)+' '+(sy+29-5*down)+' '+(113+cs)+' '+(sy-69)+' '+(56+cs)+' '+(withers-11)
 +' C'+(16+cs*.5)+' '+(withers+10-15*reach+spine-ribs*.24)+' -20 '+(back+spine-belly*.10)+' -54 '+back+'Z';
 let coat=lin(0,back,0,-6,'#d4e0f3','#c2d1e9','#aebfdc','#91a7ce');
 let paths=[];
 for(let k of [0,4,8,12]){
 let rear=k%8===4,far=k<8;
 let [a,e,w,p]=pts.slice(k,k+4),off=far?3:-3;
 let [fx,fy,roll]=pawAt(m,k);
 let wx=fx+(w[0]-p[0])*.53,wy=fy-(w[1]-p[1])*.49;
 let ex=(e[0]-(rear?-138:116))*.52+(rear?h-5:s+8)+off;
 let ey=(rear?hy:sy)+(a[1]-e[1])*(rear?.40:.56);
 let ax=(rear?h:s)+off,ay=rear?hy:sy;

 
 if(rear){
  let l=hind({ax,ay,fx,fy,far,rear,roll,joint:m.rigLegs?.[k],ik:m.ikLegs?.[k],mountHind:m.rigBody?.mountHind||0},nap);
  
  paths.push(l);continue
 }
 ex=mix(42+reach*39+12*down,ex,walk);
 ey=mix(-64+down*35-(!far?lift*6:0),ey,walk);
 wx=mix(fx-5-14*down-(!far?lift*10:0),wx,walk);
 wy=mix(fy-17+10*down,wy,walk);
 if(m.elbows&&m.elbows[k]){
  const [X,Y,U,V]=m.elbows[k];ex=X;ey=Y;wx=U;wy=V;
 }
 const joint=m.rigLegs?.[k];
 if(joint){ex+=joint.kneeX||0;ey+=joint.kneeY||0;wx+=joint.wristX||0;wy+=joint.wristY||0;}
 const ik=m.ikLegs?.[k];
 if(ik){[ex,ey]=ik.knee;[wx,wy]=ik.wrist;}

 let d=
 `M${ax-22} ${ay-22}
 C${ax-24} ${ay} ${ex-19} ${ey-10} ${ex-16} ${ey+7}
 Q${wx-13} ${wy+6*reach} ${fx-13} ${fy+1}
 Q${fx} ${fy+7} ${fx+14} ${fy}
 C${wx+12} ${wy-9*reach} ${ex+19} ${ey+12-12*reach} ${ex+21} ${ey+1}
 Q${ax+40} ${ay-36} ${ax-22} ${ay-22}Z`;
 let co=cos(roll),sn=sin(roll),P=(x,y)=>[fx+x*co-y*sn,fy+x*sn+y*co];
 let pawD='M'+P(-14,-7)+' Q'+P(-18,9)+' '+P(-6,8)+' L'+P(11,8)+' Q'+P(27,8)+' '+P(20,-5)+' C'+P(14,-18)+' '+P(-11,-20)+' '+P(-14,-7)+'Z';
  const flex=(m.armFlex!==undefined?m.armFlex:ease(clamp((down+.27*reach)*1.12)));
 const blend=ease(clamp((fx-98)/48));
 const dep=(far?5:0)+max(0,-fy-9-(far?5:0))*.55;
 const F=(x,y)=>[x,y-dep];
 const shoulder=[ax-25,ay-16];
 const bendX=mix(54,81,blend);
 const bottom='M'+shoulder+' C'+F(mix(26,43,blend),-27)+' '+F(mix(30,62,blend),-5)+' '+F(bendX,-3)
 +' Q'+F((bendX+fx)*.5,-1)+' '+F(fx-9,-2);
 const relaxed=bottom+' Q'+F(fx+5,-1)+' '+F(fx+14,-5)
 +' C'+F(fx+9,-26)+' '+F(mix(53,99,blend),-33)+' '+F(65,-53)
 +' Q'+F(52,-67)+' '+shoulder+'Z';
 let inner='M'+[ax-22,ay-22]+' C'+[ax-24,ay]+' '+[ex-19,ey-10]+' '+[ex-16,ey+7]+' Q'+[wx-13,wy]+' '+[fx-13,fy+1];
 d=blendCurve(d,relaxed,flex);
 
 paths.push({rear,far,fx,fy,wx,wy,ex,ey,ax,ay,d,pawD,roll,flex,inner:blendCurve(inner,bottom,flex)})

 }

 function toes(l){
 let {fx,fy,far}=l;group(fx,fy,l.roll);
 line('M6 7 Q4 3 7 1 M15 7 Q13 4 15 1',far?'#697b9e':'#969bb4',1.12);end()
 }
 function paint(l){
 const {d,pawD,fx,fy,wx,wy,ex,ey,ax,ay,rear,far}=l;
 const fur=far?lin(0,-85,0,0,'#485e8b','#7389b1','#9aaccb'):coat;
 path(d,fur);if(pawD)path(pawD,fur);
 for(let sh of [d,pawD].filter(Boolean)){
 clip(sh);
 if(l.flex>0){
  // Sweep a soft scalloped cuff round the wrist, aligned to the local paw.
  const f=l.flex;
  const old='M'+[fx-35,fy-16]+' q16 4 23 -3 l-2 4 q9 -4 13 -9 l-1 6 q10 -4 19 -1 l22 -1 v41 h-80Z';
  const cuff='M'+[fx-26,fy+14]+' q10 -8 10 -18 l3 4 q0 -11 8 -17 l-1 5 q8 -7 18 -6 l25 -2 v49 h-80Z';
  path(blendCurve(old,cuff,f),lin(0,fy-17,0,fy+8,...(far?['#a8b7d0','#e3e6ef']:['#fff','#fffdfe','#dcdde9'])));
  end();continue
 }
 if(l.folded){
  const f=l.folded;
  const footColor=lin(0,-19,0,0,'#ffffff','#dfe2ee');
  let sock='M'+[fx-35+f*22,fy-16+f*13]+' q16 4 23 -3 l-2 4 q9 -4 13 -9 l-1 6 q10 -4 19 -1 l22 -1 v41 h-80Z';
  path(blendCurve(sock,'M-42 -13 q5 -3 9 -4 l-3 4 q4 -6 9 -8 l-1 4 q10 -6 17 -2 l27 -2 v45 h-80Z',f),footColor);end();continue
 }
 if(l.mountHind){
  // Keep the original white cuff aligned with the actual ankle/paw
  // when the floor-to-wall motion rolls the hind pad.
  group(fx,fy,l.roll*l.mountHind);
  path('M-35 -16 q16 4 23 -3 l-2 4 q9 -4 13 -9 l-1 6 q10 -4 19 -1 l22 -1 v41 h-80Z',lin(0,-20,0,8,...(far?['#a8b7d0','#e3e6ef']:['#fff','#fffdfe','#dcdde9'])));end();end();continue
 }
 path(`M${fx-35} ${fy-16} q16 4 23 -3 l-2 4 q9 -4 13 -9 l-1 6 q10 -4 19 -1 l22 -1 v41 h-80Z`,lin(0,fy-20,0,fy+8,...(far?['#a8b7d0','#e3e6ef']:['#fff','#fffdfe','#dcdde9'])));end()
 }
 clip(d);
 if(rear&&!far){let x=l.kx,y=l.ky;path(`M${ax-44} ${ay+14} Q${ax-33} ${ay+50} ${x+8} ${y-4} L${x+28} ${y+6} L${wx+14} ${wy+7} L${wx-24} ${wy+5}Z`,lin(0,ay+20,0,wy+7,"#839fc000","#6685b342"));} if(!rear){g.globalAlpha=1-l.flex*.72;group(mix(ex,wx,.46),mix(ey,wy,.46),Math.atan2(wy-ey,wx-ex)-PI/2);
 path('M-13 4 Q-16 -10 -5 -6 Q6 -3 8 3 Q8 7 0 5 Q-7 2 -13 4Z',far?'#546a9566':'#859dc599');end()}
 end();toes(l)
 }
 for(let l of paths.slice(0,2)){
 for(let d of [l.d,l.pawD].filter(Boolean))path(d,ink,ink,3.5);
 paint(l)
 }
 // Ink under a common coat joins the shoulder and thigh to the torso.
 for(let d of [torso,...paths.slice(2).filter(l=>l.rear||!m.foregroundPaw).flatMap(l=>[l.d,l.pawD].filter(Boolean))])path(d,ink,ink,3.9);
 path(torso,coat);clip(torso);tail.markings();
 for(let j=0;j<3;j++){group(-57+j*34,mix(back,withers-15*reach,j*.30)-5-j*1.3,.12*down);path('M-13 -3 Q-11 11 -6 23 Q-1 34 4 29 Q10 25 10 -3Z','#96aacf');end()}
 
 group(0,48*down+8*nap);path('M-81 -40 Q-59 -60 -24 -68 L-30 -64 Q12 -68 38 -86 L30 -76 Q72 -82 89 -120 L122 -42 L-66 -21Z',lin(0,-85,0,-47,'#dee6f7','#fcfdff'));end();end();
 for(let l of paths.slice(2)){
 if(m.foregroundPaw&&!l.rear)continue;
 paint(l);
 let {rear,ex,ey,ax,ay,wx,wy,fx,fy}=l;
 
 if(rear){
 if(l.folded){
  g.save();g.globalAlpha=ease((l.folded-.965)/.035);
  line('M-27 -17 C-12 -22 -4 -2 -20 -1',lin(0,-18,0,-1,'#7684a8','#505e85'),1.6);g.restore()
 }
 line(l.knee,lin(0,ay-16,0,wy+6,'#64789c00','#66799ed0','#505e85'),1.55);
 group(ax+4+(l.kx-ax-24)*.28,ay+3+.17*(l.ky-ay-30)-11*nap,.013*(l.kx-ax-24));path('M-31 9 Q-21 -13 -4 -6 Q5 -2 3 4 Q2 9 -7 6 Q-18 5 -27 14 Q-32 20 -31 9 M-33 22 Q-26 17 -21 20 Q-13 28 -26 29Z','#87a0c799');end()
 }else{
 g.save();g.globalAlpha=1-l.flex*.74;line(l.inner||`M${ax-22} ${ay-22} C${ax-24} ${ay} ${ex-19} ${ey-10} ${ex-16} ${ey+7} Q${wx-13} ${wy} ${fx-13} ${fy+1}`,lin(0,ay-12,0,ey+16,'#6c7fa500','#51658884','#4b5e89'),1.6);g.restore()
 }
 }


 const headLift=m.rigBody?.climbHead||0,neckShift=m.rigBody?.climbNeck||0;
 chest(m.x+cs-neckShift*.90,m.y+neckShift-5*nap,m.r*.36+headLift*.7,a,down*.76+.24*m.rest,ribs);
 // During a climb the near foreleg passes across the bib, not behind it.
 // The existing paw, fur, outline and calibrated joints are reused.
 if(m.rigBody?.climbArm){
  const l=paths[2];g.save();g.globalAlpha=m.rigBody.climbArm;
  const {ax,ay,ex,ey,wx,wy,fx,fy}=l;
  const elbow=[ex,ey],wrist=[wx,wy],mid=[(ex+wx)/2,(ey+wy)/2];
  const arm='M'+[ax,ay]+' Q'+elbow+' '+mid+' Q'+wrist+' '+[fx,fy];
  path(arm,null,ink,29);path(arm,null,coat,26);
  const tip='M'+[mix(wx,fx,.45),mix(wy,fy,.45)]+' L'+[fx,fy];
  path(tip,null,lin(0,fy-16,0,fy+10,'#fff','#e4e7f2'),23);
  path(l.pawD,lin(0,fy-15,0,fy+10,'#fff','#e1e4ee'),ink,1.5);
  toes(l);g.restore();
 }
 if(m.view!==undefined && m.view<.91){
  const z=m.view, xx=m.x-12*(1-z)+52*z, yy=m.y+(m.frontSleep?5:0);
  frontFace(sheet,xx,yy,m.r*(.35+.65*z),m.shut,z,m.gaze?.[0]||0,m.gaze?.[1]||0,m.ear||0,m.frontSleep?.92:1,m.yawn||0,m.tongue||0);
 }else face(sheet,m.x+cs-neckShift*.90,m.y+neckShift,m.r+headLift,m.shut,m.yawn,m.tongue,m.gaze||null,m.ear||0)
 // During a face wash the connected foreleg passes in front of the cheek.
 if(m.foregroundPaw){
  const l=paths[2],{ax,ay,ex,ey,fx,fy,wx,wy}=l;
  const root=[mix(ax,ex,.27),mix(ay,ey,.27)];
  const arm='M'+root+' L'+[ex,ey]+' L'+[wx,wy];
  const upper='M'+root+' L'+[ex,ey];
  path(upper,null,lin(ax,ay,ex,ey,ink+'00',ink,ink),30);
  path('M'+[ex,ey]+' L'+[wx,wy],null,ink,30);
  path(arm,null,lin(ax-12,ay-8,fx+8,fy,'#b4c7e4','#c9d7ed','#e8edf7'),26);
  const tip='M'+[wx,wy]+' L'+[fx,fy];
  path(tip,null,lin(0,fy-9,0,fy+14,'#fff','#e4e7f2'),24);
  path(l.pawD,lin(0,fy-15,0,fy+10,'#ffffff','#e1e4ee'),ink,1.7);
  toes(l);
 }
}
function draw(ctx,sheet,cycle,x,y,size){g=ctx;g.save();g.lineCap=g.lineJoin='round';group(x,y,0,size,size);cat(sheet,cycle);end();end()}
if(typeof module!=='undefined')module.exports={draw,foot};
function room(t,scroll,m){
 const a=T*t/22, sleepy=pulse(t,11.9,15,18.63,21.48);
 g.fillStyle=lin(0,0,0,305,'#f3ccaf','#fff0d6','#ffdeba');g.fillRect(0,0,720,405);
 const pg=194*scroll/472.8;
 group(-pg,0);
 // Late afternoon window and the soft silhouettes of the garden
 path('M-5 -20H1100V259H-5Z','#fffdf6');
 path('M-5 -10H1080V246H-5Z',lin(0,0,0,246,'#c5dae7','#fcf3dc','#fff5d0'));
 clip('M-5 -10H1080V246H-5Z');
 for(let i=0;i<32;i++){
  const x=(i*143.27)%910+pg,y=240-45*cos(i*9.7)+6*sin(a+i),z=42+33*sin(i*23);
  ell(x,y,z+30,z,'#adbc9a42')
 }
 for(let i=0;i<24;i++)ell(pg+828-(i*278.43)%801,155+68*sin(i*7.28),3+i%6*3,3+i%6*3,'#ffffff64')
 end()
 for(let i=0;i<6;i++){g.fillStyle='#fffff6';g.fillRect(53+i*194,-5,10,255)}
 path('M0 94H1080V104H0Z','#fffdf3');
 path('M25 245H1100V262H25Z','#fffdf4');path('M0 262H1100V273H0Z','#cd987c4d');
 end()
 // A softly scalloped curtain at each side
 for(let s of [-1,1]){
 group(s<0?720:0,0,0,s,1);
 let edge=59+13*sin(a*2+s);
 path('M-4 -4H100 Q'+edge+' 115 37 164 Q57 222 66 302 H-4Z',lin(0,0,90,0,'#f1b7a3','#ffe0c7','#f4b8a5','#ffe6cc'));
 path('M8 -5H45Q14 164 29 168Q36 221 39 313H16Q15 196 21 163Z','#f4c3ad');
 line('M0 161 Q17 169 39 164','#d4916f',9);line('M0 159 Q17 167 39 162','#ffdea0',3);end()
 }
 g.fillStyle=lin(0,291,0,405,'#edbd98','#ffdfb9','#edb592');g.fillRect(0,291,720,114);
 line('M0 291H720','#fff4d6',4);
 for(let j=0;j<3;j++){
 const v=[291,326,374,421];line('M0 '+v[j]+' H720','#ce906957',1.1);
 for(let i=-1;i<7;i++){let x=236.4*i-scroll+78*j-48;line('M'+x+' '+v[j]+' l-24 '+(v[j+1]-v[j]),'#bb795238',1)}
 }
 for(let i=0;i<7;i++){
 group(220*i-81-220*scroll/472.8,0);
 path('M84 -5 H271 L75 291 L-8 405 H-184 L-105 291Z','#ffffef3d');end()
 }
 for(let i=0;i<36;i++){
 const xx=(i*119+890+8*cos(a+i)+10*sin(a+i))%890-85,yy=26+((i*791)%253)+9*sin(2*a+i);
 ell(xx,yy,1+i%3*.6,1+i%3*.6,'#fffffff0')
 }
 g.fillStyle='rgba(92,80,152,'+(.24*sleepy)+')';g.fillRect(0,0,720,405)
}
function visitor(t,m,x,y,z){
 let dx=keys(t,0,880,.42,766,1.25,562,2.18,455,2.7,464,3.4,558,4.5,585,5.7,576,6.9,620,8.33,659,9.4,764,11,833,13.7,830,14.9,631,15.9,529,17,460,18.65,441,19.2,566,20.3,801,22,880);
 let dy=keys(t,0,75,.5,65,1.35,128,2.24,134,2.75,109,3.38,179,4.1,199,5.65,86,6.96,165,8.36,94,9.5,30,13.5,34,14.94,92,15.9,159,17,126,18.54,102,19.2,87,20.5,183);
 const perch=pulse(t,1.36,2.1,2.48,2.85),ear=pulse(t,15.98,16.99,18.35,18.83);
 function onFace(u,v,f){
  dx=mix(dx,x+z*(m.x+u*cos(m.r)-v*sin(m.r)),f);
  dy=mix(dy,y+z*(m.y+u*sin(m.r)+v*cos(m.r))-5,f)
 }
 onFace(83,-61,perch);onFace(-55,-160,ear);
 const w=1-max(perch,ear);
 group(dx+11*w*sin(7*t),dy+7*w*sin(9*t),-.29+.32*w*cos(t*5),.78,.78);
 const flap=mix(.53+.39*cos(t*5),.64+.34*cos(t*29),w);
 for(let s of [-1,1]){
 group(0,0,0,s*flap,1);
 path('M0 2 C3 -25 33 -32 32 -16 Q31 -5 20 1 C33 18 7 25 0 2Z',lin(0,-23,0,18,'#ffd969','#ff9562','#eb6b5d'),'#a14a42',2);
 path('M4 -4 Q11 -21 27 -19 Q29 -10 4 -4 M8 6Q21 0 17 11 Q11 13 8 6','#fff5ba');end()}
 ell(0,0,2.5,8,'#793d3a');line('M0 -6 Q-3 -14 -8 -13 M0 -6 Q3 -14 8 -13','#793d3a',1.3);end()
}
function stage(ctx,sheet,t,clear=false,center=false){
 g=ctx;g.save();g.scale(g.canvas.width/720,g.canvas.height/405);g.clearRect(0,0,720,405);
 const m=pose(t),x=center?360:285+137*m.dist/4-137*ease((t-9)/6),y=349,z=1;
 if(!clear){
 room(t,285+118.2*m.dist-x,m);
 group(x,y-1,0,1+m.nap*.21,.092+.026*m.nap);ell(0,0,172,172,rad(0,0,172,'#753d4b91','#a654443b','#aa503000'));end();
 for(let k of [0,4,8,12]){
  let [px,py]=pawAt(m,k);group(x+px*z,y-(k<8?5:0),0,1,.15);g.globalAlpha=clamp((py+(k<8?5:0)+26)/17);ell(0,0,32,32,rad(0,0,32,'#83564ab0','#95504b00'));end()
 }
 }
 draw(ctx,sheet,m,x,y,z);
 if(!clear)visitor(t,m,x,y,z);
 g.restore()
}
if(typeof module!=='undefined')module.exports={draw,stage,pose,pawAt,duration}

const runTrack=require('./run.json');
function runJoints(u){
 const n=runTrack.length,i=Math.floor(u*n),f=u*n-i;
 return runTrack[i].map((p,k)=>p.map((v,j)=>{
  const sample=m=>runTrack[(i+m+n)%n][k][j];
  return (sample(-1)*(1-f)**3+v*(4-6*f*f+3*f**3)+sample(1)*(1+3*f+3*f*f-3*f**3)+sample(2)*f**3)/6;
 }))
}
function still(m){m.a=0;m.shut=0;m.breath=0;return m}
function put(m,k,x,y,r=0){m.paws??={};m.paws[k]=[x,y,r]}
function limb(m,k,x,y,r=0,ex,ey,wx,wy){put(m,k,x,y,r);m.elbows??={};m.elbows[k]=[ex,ey,wx,wy]}
function sitPose(m,f,v){
 m.hip+=57*f;m.sy-=8*f;m.y-=8*f;m.x-=10*f;m.nap=.94*f;m.tailDown=.82*f;
 m.r-=.09*f;m.armFlex=0;m.sy-=1.5*f*sin(T*2*v);m.y-=1.5*f*sin(T*2*v);
 for(const k of [0,8]){
  const far=k===0,bx=54+(far?10:-6),by=-9-(far?5:0);
  put(m,k,bx-9*f,by,0);
 }
 return m
}
// Solve the planted pose once per breath, then flex in joint space.
function groomArm(m,l,lick,view,wash){
 if(!l)return;
 const ax=55,ay=m.sy,dx=34-ax,dy=-26-ay;
 const base=Math.atan2(dy,dx),d=Math.hypot(dx,dy);
 const upper=base+Math.acos(clamp((d*d+39*39-44*44)/(78*d)));
 const lower=base-Math.acos(clamp((d*d+44*44-39*39)/(88*d)));
 const sweep=wash?.31*(lick-.5*l):0;
 const a=mix(upper,2.29-1.34*view-(wash?.36:.14*view)+.95*view*(1-view),l)+sweep;
 const b=mix(lower,-1.40+.80*view-(wash?.32:0),l)+.09*lick+sweep;
 const c=mix(Math.atan2(17,5),-1.55+.86*view,l)-.17*lick;
 const ex=ax+39*cos(a),ey=ay+39*sin(a),wx=ex+44*cos(b),wy=ey+44*sin(b);
 limb(m,8,wx+Math.hypot(5,17)*cos(c),wy+Math.hypot(5,17)*sin(c),-.62*l,ex,ey,wx,wy);
 m.raisePaw=l;m.foregroundPaw=true;
}
function newPose(name,t,len){
 const v=t/len,m=still(pose(0)),P=(a,b,c,d)=>pulse(v,a,b,c,d);
 m.a=.4*sin(T*v);m.shut=P(.13,.15,.164,.19);
 let Y=0,travel=0;
 if(name==='run'){
  const ramp=(x,w)=>x<=0?0:x>=w?x-w/2:x*x/(2*w);
  const amount=(ramp(t,.32)-ramp(t-(len-.32),.32))/.66;
  const phase=(amount+.035)%1,f=P(0,.115,.885,1),j=runJoints(phase);
  m.walk=f;m.pts=j;m.u=phase;m.cycle=amount;m.a=T*(amount*.6);
  m.hip+=((217-j[4][1])*.66+2)*f;m.sy+=((172-j[0][1])*.65+4)*f;
  m.x+=12*f;m.y+=m.sy+94+5*f;m.r+=.12*f;
  for(const k of [0,4,8,12]){
   const rear=k%8===4,far=k<8,bx=rear?(-56+(far?11:-6)):(54+(far?10:-6)),by=-9-(far?5:0);
   const [px,py]=j[k+3],xx=(rear?-56:54)+(px-(rear?-167:94))*(rear?.58:.60);
   put(m,k,mix(bx,xx,f),mix(by,by-max(0,py-12)*.59,f),0);
  }
  Y=-5*f*max(0,sin(T*phase-.6)); travel=amount*231;
 }
 if(name==='jump'){
  const crouch=P(.04,.23,.27,.36),land=P(.65,.72,.76,.94);
  const h=clamp((v-.31)/.36),air=sin(PI*h),arc=4*h*(1-h),low=crouch+land;
  m.hip+=29*low-7*air;m.sy+=35*low-12*air;m.x+=9*air;m.y+=36*low-16*air;
  m.r-=.22*air-.17*land;m.air=air;m.tailDown=.25*crouch+.26*land;
  Y=-78*arc;travel=118*ease(h);
  for(const k of [0,4,8,12]){
   const rear=k%8===4,far=k<8,bx=rear?(-56+(far?11:-6)):(54+(far?10:-6)),by=-9-(far?5:0);
   put(m,k,bx+air*(rear?-17:29)+low*(rear?12:-8),by-air*(rear?18:27),air*(rear?.25:-.25));
  }
 }
 if(name==='sit'||name==='groom'||name==='yawn'){
  const f=P(0,.19,.78,1);sitPose(m,f,v);
  m.shut=max(m.shut,P(.58,.60,.62,.65));
  if(name==='groom'){
   const lift=P(.19,.31,.68,.79),lick=lift*(.5+.5*cos(T*5*(v-.32)));
   m.x+=10*lift;m.y+=19*lift+10*lick;m.r+=.57*lift+.07*lick;m.shut=max(m.shut,.88*lick);
   m.tongue=lick;
   groomArm(m,lift,lick,1,false);
  }
  if(name==='yawn'){
   const q=P(.28,.43,.56,.71);
   m.y-=13*q;m.r-=.20*q;m.yawn=q;m.shut=max(m.shut,q);
  }
 }
 return [m,Y,travel];
}
// Living seated posture: every micro-action starts and ends at the same
// approved seat landmark (frame 25). This keeps planted paws and hips fixed
// while the head, ears, tail, face and one foreleg animate independently.
function seatedDetail(view,action,t,len){
 const [m]=clipPose(view,1.25,5),v=clamp(t/len);
 const P=(a,b,c,d)=>pulse(v,a,b,c,d),env=P(0,.16,.84,1);
 m.a+=env*(.85*sin(T*v)+.32*sin(3*T*v));
 const breath=env*sin(T*v*1.6);
 m.sy-=1.9*breath;m.y-=2.5*breath;
 m.shut=max(m.shut,P(.21,.25,.28,.33),P(.73,.75,.77,.80)*.95);
 m.ear=(m.ear||0)+env*(.4*sin(T*v*2)+.6*P(.58,.61,.64,.69));
 if(action==='look'){
  m.r+=.18*P(.10,.26,.39,.53)-.16*P(.47,.62,.78,.96);
  m.x+=6*P(.12,.28,.42,.54)-5*P(.5,.64,.75,.95);
  m.y+=8*P(.11,.29,.4,.53)-8*P(.47,.63,.78,.96);
  if(m.view!==undefined)m.view+=.29*P(.13,.3,.42,.56)-min(.22,m.view)*P(.52,.65,.76,.96);
 }
 if(action==='yawn'){
  const q=P(.14,.36,.57,.88);m.y-=9*q;m.r-=.17*q;m.shut=max(m.shut,q);m.yawn=q;
 }
 if(action==='groom'||action==='wash'){
  const l=P(.06,.23,.73,.94),wave=.5+.5*cos(T*4.2*(v-.26));
  const lick=l*wave;
  const profile=view==='sit',wash=action==='wash';
  groomArm(m,l,lick,profile?1:m.view,wash);
  m.r+=(profile?.40:.16)*l+.09*lick;
  m.y+= (wash?3:21)*l+5*lick;
  m.x+= (profile?5:-2)*l;
  m.shut=max(m.shut,(wash?.94:.7)*lick);
  if(!wash)m.tongue=lick*.76;

 }
 return [m,0];
}
function clipPose(name,t,len){
 if(name.startsWith('seat_')){
  const [,view,action]=name.split('_');
  return seatedDetail(view==='front'?'sit_front':view==='three'?'sit_three':'sit',action,t,len);
 }
 if(name==='sleep_stir'){
  const [m]=clipPose('sleep',0,5),v=clamp(t/len),env=pulse(v,0,.18,.78,1);
  m.y+=4*env*sin(T*v);m.x+=3*env*sin(T*v);m.r+=.10*env*sin(T*v);
  m.a+=.48*env*sin(T*v*2);m.ear+=1.05*pulse(v,.12,.21,.29,.4);
  // A brief drowsy peek, before the eyes close again.
  m.shut=1-.42*pulse(v,.40,.54,.65,.79);
  return [m,0];
 }
 if(['run','jump','sit','sit_front','sit_three','groom','yawn'].includes(name)){
  const base=name.startsWith('sit')?'sit':name;
  const [m,Y,x]=newPose(base,t,len);
  if(base==='sit'){
   const v=t/len,f=pulse(v,0,.19,.78,1);
   m.r+=.16+.16*sample('head_sit',v);m.ear=sample('ear_l',v);m.shut=max(m.shut,pulse(v,.33,.35,.37,.40));
   if(name!=='sit')m.view=1-(name==='sit_front'?1:.46)*pulse(v,.04,.23,.77,.98);
  }
  return [m,Y,x]
 }

 let v=t/len,b=sin(T*v),m=pose(0),Y=0;
 const g1=(a,c,d,e)=>pulse(v,a,c,d,e);
 if(name==='walk')return [pose(3.3+t),0];
 if(name==='stretch')return [pose(8.3+min(t,len-t)),0];
 if(name==='bed'){
  m=pose(8.3+t); const f=ease((t-3.3)/2.0);m.view=1-f;m.frontSleep=f>.1;
  m.shut=max(m.shut,f);m.r+=.10*(1-f);return [m,0];
 }
 if(name==='wake'){
  m=pose(18.4+t);const f=1-ease(t/2.1);m.view=1-f;m.frontSleep=f>.1;
  m.shut=max(m.shut,f);m.r+=.10*(1-f);return [m,0];
 }
 if(name==='sleep'){
   m=pose(15.3+1.01*b);m.a=pose(15.3).a+.25*b;m.view=0;m.frontSleep=true;m.shut=1;m.ear=.35*sample('sleep_ear',v);m.y+=8*sample('sleep_breath',v);
   return [m,0]
 }
 m.a=T*v;
 m.sy-=1.9*b;m.hip-=1.35*b;m.y-=2.2*b;m.r+=.044*b;
 m.shut=g1(.23,.252,.266,.296);
 if(name==='idle'){m.r+=.15+.22*sample('head_idle',v);m.ear=sample('ear_l',v);m.r-=.045*g1(.55,.7,.75,.9)}
 if(name==='pet'){
   const p=g1(0,.16,.72,1);
   m.r-=.14*p;m.y-=7*p;m.shut=p;m.lift=.44*p;m.a=.52*b;
 }
 if(name==='feed'){
  const eat=g1(.09,.31,.73,.94),chew=sin(PI*14*v)*eat;
  m.sy+=31*eat;m.hip+=7*eat;m.x-=15*eat;
  m.r+=.83*eat+.045*chew;m.y+=47*eat+3*chew;
  m.shut=eat;m.down=.21*eat;m.a=.6*b;
 }
 if(name==='play'){
  const ready=g1(.19,.28,.31,.362),land=g1(.54,.60,.62,.73),h=clamp((v-.35)/.23);
  const arc=4*h*(1-h),low=ready+land;
  m.air=sin(PI*h); Y=-82*arc;
  m.hip+=24*low+8*m.air;m.sy+=29*low-7*m.air;
  m.y+=30*low-6*m.air;m.x+=9*m.air;m.lift=g1(.06,.12,.15,.23);
  m.r-=.23*g1(0,.17,.44,.58)-.13*land;
  m.shut=max(g1(.565,.586,.61,.65),g1(.8,.83,.84,.87));m.a+=.38*low;
 }
 return [m,Y]
}
function effects(name,t,len,m){
 const v=t/len;
 if(name==='feed'){
   const s=pulse(v,0,.095,.88,1);
   if(s>0){
    group(146,-1,0,s,s*1.19);
    path('M-40 0 L-34 -24 Q-32 -29 -27 -29 H27 Q32 -29 34 -24 L40 0Z',lin(0,-29,0,0,'#c2eeee','#80c8ca','#5595a9'),ink,2);
    ell(0,-27,33,6,'#fcfbeb',ink,1.6);ell(0,-27,28,4,'#9f6340');
    for(let i=0;i<13-ceilFood(v);i++)ell((i%7-3)*7,-27-(i>6?5:1),5,4,i%2?'#ea9850':'#d36d35','#995831',1);
    path('M-3 -8 Q-11 -12 -5 -16 Q0 -20 5 -16 Q11 -12 3 -8 Z','#fff8df');
    for(let i=-1;i<=1;i++)ell(i*6,-19+abs(i)*2,2.2,2.8,'#fff8df');
    end()
   }
 }
 if(name==='pet'){
  for(let j=0;j<3;j++){
   let u=(v-.09*j)/.8;if(u<=0||u>=1)continue;
   const z=1.6*pulse(u,0,.24,.8,1);
   group(164+22*j+8*sin(T*u),-190-84*u-17*j,-.22+.22*j,z,z);
   path('M0 -5 C-7 -16 -20 -4 0 10 C20 -4 7 -16 0 -5Z',lin(0,-10,0,10,'#ff9b9a','#ee5577'),'#a83e57',1.2);
   ell(-4,-5,1.6,1.2,'white');end()
  }
 }
 if(name==='play'){
  let z=pulse(v,0,.08,.91,1);
  if(z>0){
   group(189+25*cos(4*PI*v),-206-125*sin(PI*v)**2+19*sin(5*T*v),-.42+.25*bob(v),z,z);
   const flap=.61+.34*cos(30*T*v);
   for(let s of [-1,1]){
    group(0,0,0,s*flap,1);
    path('M0 2 C3 -25 33 -32 32 -16 Q31 -5 20 1 C33 18 7 25 0 2Z',lin(0,-23,0,18,'#ffd969','#ff9562','#eb6b5d'),'#a14a42',2);
    path('M4 -4 Q11 -21 27 -19 Q29 -10 4 -4 M8 6Q21 0 17 11 Q11 13 8 6','#fff5ba');end()}
   ell(0,0,2.5,8,'#793d3a');line('M0 -6 Q-3 -14 -8 -13 M0 -6 Q3 -14 8 -13','#793d3a',1.3);end()
  }
 }
}
const ceilFood=v=>Math.floor(9*ease((v-.26)/.5)),bob=v=>sin(6*T*v);
function sprite(ctx,sheet,name,t,len,x,y,z,gaze=null){
 const [m,Y,travel]=clipPose(name,t,len);
 if(gaze!==null)m.gaze=gaze;
 draw(ctx,sheet,m,x,y+Y*z,z);
 group(x,y,0,z,z);effects(name,t,len,m);end();return travel===undefined?m.dist*118.2*z:travel*z;
}
module.exports={sprite,clipPose,draw,pawAt};
